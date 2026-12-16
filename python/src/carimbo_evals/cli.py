"""``carimbo-evals`` command line: ``run`` a case directory against the eval endpoint.

Exit codes of ``run`` and ``decisions``: 0 every selected case has a completed record, 2 usage or
configuration error (including a missing key, and for ``run`` a selection with a test-split case
and no ``--allow-test-split``, D-49), 3 stopped at the cost cap, 4 harness errors remain.
``grade`` and ``grade-decisions`` re-grade a stored run offline and exit 2 on missing input.
``compare`` reads two ``summary.json`` files: 0 whenever the comparison ran, even with regressions
(the gate belongs to Phase 6), 2 when it refuses (runs that are not comparable, or a file that is
not a usable summary). It has no option that overrides a refusal.
``results`` renders (``--write``) or checks (``--check``) the marked blocks of markdown files: 0
clean, 1 when a check finds problems (one per line on stdout), 2 on a usage error (a missing file,
both or neither mode, and for ``--write`` a block the tool refuses to render).
``publish`` copies a graded run into ``evals/reports/NAME`` and its cache entries into
``evals/fixtures/NAME``: 0 published, 2 refused (an existing name, a run that is not graded, a
missing cache entry; nothing is written). ``replay`` re-sends a published report's graded cases to a
replay-mode host (D-11) and compares the score projection: 0 match, 1 differences (one per line),
2 refusal (the host does not answer replay, a fixture fails verification, a missing key or file),
3 never (a replay has a cost cap of 0), 4 harness errors or a stop at the cap. ``replay
--baseline`` replays the CI subset a gate baseline names instead (fixtures, overrides and cases from
the baseline) and leaves the score comparison to ``gate``: 0 replayed, 2 and 4 as above. A
published decision run replays the same way over ``data/decision`` (D-06): it needs a replay host
with the Tools host behind it, and ``--ci-subset`` and ``--exclude`` are refused for it.
``count-misses`` sends a report's graded cases with the barcode on and prints one line of counts,
never a grade or a case id (D-67): 0 counted, 2 refusal, 4 harness errors.
``gate init`` writes a ``gate-baseline-1`` file from a published report (metrics null), ``gate
update`` fills its metrics from a complete replay summary and ``gate check`` compares a replay
summary with it for equality: 0 equal, 1 any difference (one per line; a cache miss, an incomplete
replay, an identity or case-set difference, a changed metric or a flipped case, an improvement
included), 2 a refusal (a missing, foreign or metric-less baseline, an unusable summary). Each
prints the declared exclusions first, and none has an option that waives, skips or loosens a check
(D-08).
"""

from __future__ import annotations

import asyncio
import os
import re
import secrets
import tempfile
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Annotated, Any
from urllib.parse import urlsplit

import typer

from carimbo_evals import compare as compare_runs
from carimbo_evals import decision_grader, decision_summary, gate
from carimbo_evals import results as result_tables
from carimbo_evals.grader import DEFAULT_SCHEMA_PATH, DEFAULT_TOLERANCE, cache_counts, grade_run
from carimbo_evals.paths import DATASET_DIR, DECISION_DIR, SKELETON_DIR
from carimbo_evals.publish import FIXTURES_ROOT, REPORTS_ROOT, PublishRefusal, publish_run
from carimbo_evals.replay import (
    MissCountIncomplete,
    ReplayRefusal,
    count_misses,
    is_decision_report,
    replay_baseline,
    replay_decision_report,
    replay_report,
)
from carimbo_evals.runner import (
    DECISION_SPEC,
    DEFAULT_MAX_COST_USD,
    DEFAULT_RESERVE_USD,
    STOPPED_COST_CAP,
    CorruptRunError,
    RunConfigMismatchError,
    discover_cases,
    discover_decision_cases,
    read_as_of_date,
    read_case_splits,
    read_ci_subset,
    run_cases,
)
from carimbo_evals.stats import DEFAULT_RESAMPLES
from carimbo_evals.summary import write_summary

API_KEY_ENV = "CARIMBO_EVAL_API_KEY"
EXIT_USAGE = 2
EXIT_COST_CAP = 3
EXIT_HARNESS_ERRORS = 4
CACHE_MODES = ("off", "read_write", "read_only", "refresh")
# The same alphabet and length as the endpoint's overrides.replicate_salt (D-29); fullmatch, so a
# trailing newline cannot slip past.
REPLICATE_SALT_RE = re.compile(r"[A-Za-z0-9._-]{1,64}", re.ASCII)
# The endpoint's hard ceiling on a request's repair budget (ExtractionSettings.MaxRepairsLimit).
# Which models and prompt versions exist stays the endpoint's call: it answers an unknown one
# with a 400.
MAX_REPAIRS_LIMIT = 5
# The largest output cap the endpoint's overrides.max_tokens accepts (D-59); it validates again.
MAX_TOKENS_LIMIT = 128000
# The effort levels the endpoint's overrides.effort accepts (D-07); it validates again.
EFFORTS = ("low", "medium", "high", "xhigh", "max")
# The manifest splits of data/dataset a run can be limited to (D-19). Which one a recipe may pass to
# a live run is the justfile's call.
SPLITS = ("dev", "test")
# The held-out split. A run over any case of it is a human decision (D-48, D-49): `run` refuses it
# unless --allow-test-split is passed, and no justfile recipe passes that flag.
TEST_SPLIT = "test"

app = typer.Typer(
    no_args_is_help=True,
    add_completion=False,
    help="Run the extraction eval and grade stored results.",
)


LOOPBACK_HOSTS = frozenset({"127.0.0.1", "::1", "localhost"})


def _require_local_or_https(base_url: str) -> None:
    """Refuse a --base-url the eval key must not travel to (D-13).

    Allowed: https to any host, or http to 127.0.0.1, ::1 or localhost. Anything else, including a
    value with no scheme or no host, exits 2 before the key is read. There is no override, and the
    message does not repeat the value, which may carry credentials.
    """
    try:
        parts = urlsplit(base_url)
        scheme = parts.scheme.lower()
        host = (parts.hostname or "").lower()
    except ValueError:
        scheme, host = "", ""
    if host and (scheme == "https" or (scheme == "http" and host in LOOPBACK_HOSTS)):
        return
    typer.echo("error: --base-url must be https, or http to 127.0.0.1, ::1 or localhost", err=True)
    raise typer.Exit(EXIT_USAGE)


@app.callback()
def main() -> None:
    """Run the extraction eval and grade stored results."""


def _money(option: str, value: str) -> Decimal:
    try:
        amount = Decimal(value)
    except InvalidOperation:
        raise typer.BadParameter(f"{value!r} is not a decimal amount", param_hint=option) from None
    if not amount.is_finite() or amount < 0:
        raise typer.BadParameter(f"{value!r} must be a non-negative amount", param_hint=option)
    return amount


def _cache_mode(value: str | None) -> str | None:
    if value is not None and value not in CACHE_MODES:
        raise typer.BadParameter(
            f"{value!r} must be one of {', '.join(CACHE_MODES)}", param_hint="--cache-mode"
        )
    return value


def _effort(value: str | None) -> str | None:
    if value is not None and value not in EFFORTS:
        raise typer.BadParameter(
            f"{value!r} must be one of {', '.join(EFFORTS)}", param_hint="--effort"
        )
    return value


def _split(value: str | None) -> str | None:
    if value is not None and value not in SPLITS:
        raise typer.BadParameter(
            f"{value!r} must be one of {', '.join(SPLITS)}", param_hint="--split"
        )
    return value


def _replicate_salt(value: str | None) -> str | None:
    if value is not None and REPLICATE_SALT_RE.fullmatch(value) is None:
        raise typer.BadParameter(
            "must be 1 to 64 characters of A-Z, a-z, 0-9, '.', '_' or '-'",
            param_hint="--replicate-salt",
        )
    return value


def _default_run_id() -> str:
    return f"{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}-{secrets.token_hex(3)}"


def _line(record: dict[str, Any]) -> str:
    response = record.get("response")
    response = response if isinstance(response, dict) else {}
    outcome = response.get("outcome")
    outcome_status = outcome.get("status") if isinstance(outcome, dict) else "-"
    # cost is the notional cost; incurred is what the run paid (the notional cost for a record
    # without the field, "-" when unknown).
    cost = response.get("cost_usd")
    incurred = response.get("incurred_cost_usd", cost)
    hits, answered = cache_counts(response)
    return (
        f"{record['case_id']}  {record['status']}  {outcome_status}  "
        f"cost={cost or '-'} incurred={incurred or '-'} hits={hits}/{answered}"
    )


def _decision_line(record: dict[str, Any]) -> str:
    response = record.get("response")
    response = response if isinstance(response, dict) else {}
    outcome = response.get("outcome")
    outcome = outcome if isinstance(outcome, dict) else {}
    decision = outcome.get("decision")
    decision = decision if isinstance(decision, dict) else {}
    decided = f"{decision.get('outcome', '-')}/{decision.get('cause', '-')}"
    steps = response.get("steps")
    step_count = len(steps) if isinstance(steps, list) else 0
    cost = response.get("cost_usd")
    incurred = response.get("incurred_cost_usd", cost)
    hits, answered = decision_grader.step_cache_counts(response)
    return (
        f"{record['case_id']}  {record['status']}  {outcome.get('status', '-')}  {decided}  "
        f"steps={step_count} cost={cost or '-'} incurred={incurred or '-'} hits={hits}/{answered}"
    )


@app.command()
def run(
    cases: Annotated[
        Path, typer.Option(help="Directory of {case_id}.pdf/.xml pairs.")
    ] = SKELETON_DIR,
    base_url: Annotated[
        str, typer.Option(help="Eval endpoint base URL.")
    ] = "http://127.0.0.1:5080",
    out: Annotated[
        Path | None, typer.Option(help="Run directory (default evals/runs/<run-id>).")
    ] = None,
    run_id: Annotated[
        str | None, typer.Option(help="Run id (default UTC time plus 6 hex).")
    ] = None,
    concurrency: Annotated[int, typer.Option(min=1, help="Maximum requests in flight.")] = 2,
    max_cost_usd: Annotated[
        str,
        typer.Option(
            help="Per-run cost cap in US dollars. Dispatch checks it against the running "
            "total; the assumed_usd reported at close is an upper bound that can exceed "
            "it without a cap stop, and in-flight requests can overshoot it by at most "
            "concurrency times the largest case cost."
        ),
    ] = str(DEFAULT_MAX_COST_USD),
    reserve_usd: Annotated[
        str, typer.Option(help="Assumed cost of the next case when none has been seen yet.")
    ] = str(DEFAULT_RESERVE_USD),
    resume: Annotated[
        bool,
        typer.Option(
            "--resume",
            help="Continue a run: skip completed cases. "
            "assumed_usd is rebuilt from every earlier record in cases.jsonl; "
            "a fresh run directory starts from zero.",
        ),
    ] = False,
    case: Annotated[
        list[str] | None, typer.Option("--case", help="Only run this case id (repeatable).")
    ] = None,
    split: Annotated[
        str | None,
        typer.Option("--split", help="Only run the cases of this manifest split: dev or test."),
    ] = None,
    ci_subset: Annotated[
        bool,
        typer.Option(
            "--ci-subset", help="Only the cases of the manifest's ci_subset (after --split)."
        ),
    ] = False,
    allow_test_split: Annotated[
        bool,
        typer.Option(
            "--allow-test-split",
            help="Allow cases of the held-out test split in the selection. Running them is a "
            "human decision (D-48); no recipe passes this flag.",
        ),
    ] = False,
    cache_mode: Annotated[
        str | None,
        typer.Option(
            "--cache-mode",
            help="Response cache mode for every request: off, read_write, read_only or refresh "
            "(default: the host's).",
        ),
    ] = None,
    replicate_salt: Annotated[
        str | None,
        typer.Option(
            "--replicate-salt",
            help="Salt that changes the cache key, so a rerun is a separate replicate "
            "(1 to 64 characters of A-Z a-z 0-9 . _ -).",
        ),
    ] = None,
    model: Annotated[
        str | None,
        typer.Option(
            "--model",
            help="Model id for every request; it must be priced by the endpoint's pricing table "
            "(default: the host's).",
        ),
    ] = None,
    prompt_version: Annotated[
        str | None,
        typer.Option(
            "--prompt-version",
            help="Catalogued extraction prompt version for every request, for example "
            "extract-002 (default: the host's).",
        ),
    ] = None,
    max_repairs: Annotated[
        int | None,
        typer.Option(
            "--max-repairs",
            min=0,
            max=MAX_REPAIRS_LIMIT,
            help="Repair attempts after a failed first attempt, 0 to 5 (default: the host's).",
        ),
    ] = None,
    effort: Annotated[
        str | None,
        typer.Option(
            "--effort",
            help="Effort for every request, sent as overrides.effort: low, medium, high, xhigh "
            "or max (default: the host's, which sends none).",
        ),
    ] = None,
    max_tokens: Annotated[
        int | None,
        typer.Option(
            "--max-tokens",
            min=1,
            max=MAX_TOKENS_LIMIT,
            help="Output cap for every attempt, sent as overrides.max_tokens, 1 to 128000 "
            "(default: the host's).",
        ),
    ] = None,
    test_split_barcode_off: Annotated[
        bool,
        typer.Option(
            "--test-split-barcode-off",
            help="Send overrides.access_key_barcode false with every selected test-split case, "
            "for scripted runs before the D-64 freeze. Cases of other splits are sent nothing; "
            "it does not lift the D-48 refusal.",
        ),
    ] = False,
) -> None:
    """Run the selected cases through the eval endpoint and store one JSONL record per case.

    The eval key is read only from the CARIMBO_EVAL_API_KEY environment variable.
    """
    _require_local_or_https(base_url)
    api_key = os.environ.get(API_KEY_ENV, "")
    if not api_key:
        typer.echo(
            f"error: set {API_KEY_ENV} in the environment (there is no key option)", err=True
        )
        raise typer.Exit(EXIT_USAGE)
    cap = _money("--max-cost-usd", max_cost_usd)
    reserve = _money("--reserve-usd", reserve_usd)
    _split(split)
    overrides: dict[str, Any] = {}
    if _cache_mode(cache_mode) is not None:
        overrides["cache_mode"] = cache_mode
    if _replicate_salt(replicate_salt) is not None:
        overrides["replicate_salt"] = replicate_salt
    if model is not None:
        overrides["model"] = model
    if prompt_version is not None:
        overrides["prompt_version"] = prompt_version
    if max_repairs is not None:
        overrides["max_repairs"] = max_repairs
    if _effort(effort) is not None:
        overrides["effort"] = effort
    if max_tokens is not None:
        overrides["max_tokens"] = max_tokens

    try:
        selected = discover_cases(cases)
    except (OSError, ValueError) as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(EXIT_USAGE) from exc
    if split is not None:
        splits = read_case_splits(cases)
        if not splits:
            typer.echo(f"error: {cases / 'manifest.json'} has no split for its cases", err=True)
            raise typer.Exit(EXIT_USAGE)
        selected = [c for c in selected if splits.get(c.case_id) == split]
    if ci_subset:
        subset = set(read_ci_subset(cases))
        if not subset:
            typer.echo(f"error: {cases / 'manifest.json'} has no ci_subset", err=True)
            raise typer.Exit(EXIT_USAGE)
        selected = [c for c in selected if c.case_id in subset]
    if case:
        known = {c.case_id for c in selected}
        unknown = sorted(set(case) - known)
        if unknown:
            typer.echo(f"error: unknown case id(s): {', '.join(unknown)}", err=True)
            raise typer.Exit(EXIT_USAGE)
        selected = [c for c in selected if c.case_id in set(case)]
    if not selected:
        typer.echo(f"error: no cases found in {cases}", err=True)
        raise typer.Exit(EXIT_USAGE)
    if not allow_test_split:
        # Checked on the final selection, so --split test, a run with no --split over a directory
        # whose manifest has test cases and --case naming a test case are all refused, before any
        # request is sent and before anything is written to --out.
        splits = read_case_splits(cases)
        held_out = [c.case_id for c in selected if splits.get(c.case_id) == TEST_SPLIT]
        if held_out:
            typer.echo(
                f"error: {len(held_out)} selected case(s) belong to the held-out test split "
                f"({', '.join(held_out[:3])}{', ...' if len(held_out) > 3 else ''}). A test-split "
                "run is a human decision (D-48): select the dev split with --split dev, or pass "
                "--allow-test-split.",
                err=True,
            )
            raise typer.Exit(EXIT_USAGE)

    # D-64 test-split hygiene: no gate run before FREEZE_SHA may decode a test-split PDF. Only
    # cases the manifest calls test get the entry; dev, skeleton and split-less cases get none.
    case_overrides: dict[str, dict[str, Any]] | None = None
    if test_split_barcode_off:
        splits = read_case_splits(cases)
        case_overrides = {
            c.case_id: {"access_key_barcode": False}
            for c in selected
            if splits.get(c.case_id) == TEST_SPLIT
        }

    resolved_run_id = run_id or _default_run_id()
    out_dir = out or Path("evals") / "runs" / resolved_run_id
    try:
        report = asyncio.run(
            run_cases(
                selected,
                base_url=base_url,
                api_key=api_key,
                out_dir=out_dir,
                run_id=resolved_run_id,
                concurrency=concurrency,
                max_cost_usd=cap,
                reserve_usd=reserve,
                resume=resume,
                reference_date=read_as_of_date(cases),
                overrides=overrides or None,
                case_overrides=case_overrides,
                on_record=lambda record: typer.echo(_line(record)),
            )
        )
    except (FileExistsError, CorruptRunError, RunConfigMismatchError) as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(EXIT_USAGE) from exc

    typer.echo(
        f"run {report.run_id}: completed={report.completed} harness_errors={report.harness_errors} "
        f"skipped={report.skipped} spent={report.spent_usd:f} "
        f"notional={report.notional_usd:f} assumed={report.assumed_usd:f} "
        f"(assumed_harness_errors={report.assumed_harness_errors} "
        f"assumed_unknown_calls={report.assumed_unknown_calls}) "
        f"unpriced={report.unpriced_cases} stopped_reason={report.stopped_reason}  -> {out_dir}"
    )
    if report.stopped_reason == STOPPED_COST_CAP:
        raise typer.Exit(EXIT_COST_CAP)
    if report.harness_errors:
        raise typer.Exit(EXIT_HARNESS_ERRORS)


def _is_published_summary(target: Path) -> bool:
    """Whether ``target`` is a directory under ``evals/results`` or ``evals/reports`` that already
    holds a summary.json.

    The committed runs under ``evals/results`` are verbatim copies of what the run and grade
    produced, and ``evals/reports`` holds what ``publish`` wrote; no command rewrites either
    (CONTEXT, research finding 4; D-18, D-19).
    """
    parts = target.resolve().parts
    under_published = any(
        parts[i] == "evals" and parts[i + 1] in ("results", "reports")
        for i in range(len(parts) - 1)
    )
    return under_published and (target / "summary.json").exists()


@app.command()
def grade(
    run: Annotated[Path, typer.Option(help="Run directory containing cases.jsonl.")],
    cases: Annotated[
        Path, typer.Option(help="Directory with the ground-truth XML.")
    ] = SKELETON_DIR,
    tolerance: Annotated[str, typer.Option(help="Allowed totals.* difference.")] = str(
        DEFAULT_TOLERANCE
    ),
    schema: Annotated[Path, typer.Option(help="Canonical invoice JSON Schema.")] = (
        DEFAULT_SCHEMA_PATH
    ),
    out: Annotated[
        Path | None,
        typer.Option(help="Write summary.json and summary.md here instead of the run directory."),
    ] = None,
    resamples: Annotated[
        int, typer.Option(min=1, help="Bootstrap resamples for pooled row metrics.")
    ] = DEFAULT_RESAMPLES,
) -> None:
    """Re-grade a stored run offline and write summary.json and summary.md.

    They go next to the run, or into --out. A directory under evals/results that already holds a
    summary.json is a published run and is never rewritten: regrade it into a new --out directory.
    """
    allowed = _money("--tolerance", tolerance)
    if not (run / "cases.jsonl").is_file():
        typer.echo(f"error: {run / 'cases.jsonl'} not found", err=True)
        raise typer.Exit(EXIT_USAGE)
    target = out if out is not None else run
    if _is_published_summary(target):
        typer.echo(
            f"error: {target} holds a published summary; regrade into a new directory with --out",
            err=True,
        )
        raise typer.Exit(EXIT_USAGE)
    try:
        summary = grade_run(run, cases, tolerance=allowed, schema_path=schema, resamples=resamples)
    except (OSError, ValueError) as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(EXIT_USAGE) from exc
    target.mkdir(parents=True, exist_ok=True)
    write_summary(target, summary)
    typer.echo((target / "summary.md").read_text(encoding="utf-8"), nl=False)


@app.command()
def publish(
    run: Annotated[Path, typer.Option(help="Graded run directory (summary.json, cases.jsonl).")],
    name: Annotated[str, typer.Option(help="Name of the published run, [a-z0-9][a-z0-9.-]*.")],
    cache: Annotated[Path, typer.Option(help="Response cache directory the run used.")] = Path(
        ".cache/llm"
    ),
    reports_root: Annotated[Path, typer.Option(help="Where reports are published.")] = REPORTS_ROOT,
    fixtures_root: Annotated[
        Path, typer.Option(help="Where the cache entries of a run are exported.")
    ] = FIXTURES_ROOT,
) -> None:
    """Publish a graded run: summary, scores.csv and run.json plus the cache entries it used.

    Writes REPORTS_ROOT/NAME (summary.json, summary.md and run.json copied byte for byte,
    scores.csv; never cases.jsonl) and FIXTURES_ROOT/NAME (every cache entry the run's attempts
    reference, copied byte for byte, and MANIFEST.json). An existing name is refused: a published
    directory is never rewritten.
    """
    try:
        result = publish_run(run, name, cache, reports_root, fixtures_root)
    except PublishRefusal as exc:
        typer.echo(f"refused: {exc}", err=True)
        raise typer.Exit(EXIT_USAGE) from exc
    skipped = len(result["cases_without_answer"])
    typer.echo(
        f"published {name}: {result['cases']} cases, {result['entries']} fixtures, "
        f"{skipped} case(s) without a stored answer  -> {result['report_dir']}, "
        f"{result['fixtures_dir']}"
    )


@app.command()
def replay(
    report: Annotated[
        Path | None, typer.Option(help="Published report directory (evals/reports/NAME).")
    ] = None,
    baseline: Annotated[
        Path | None,
        typer.Option(
            help="Replay the CI subset a gate baseline names (exclusive with --report): fixtures, "
            "overrides and cases come from the baseline."
        ),
    ] = None,
    fixtures: Annotated[
        Path | None,
        typer.Option(help="Its fixtures directory (default evals/fixtures/<report name>)."),
    ] = None,
    cases: Annotated[
        Path | None,
        typer.Option(
            help="Directory of {case_id}.pdf/.xml pairs (default data/dataset), or of a decision "
            "report's cases (default data/decision)."
        ),
    ] = None,
    base_url: Annotated[
        str, typer.Option(help="Replay-mode Api base URL (GET /eval/mode must answer replay).")
    ] = "http://127.0.0.1:5080",
    out: Annotated[
        Path | None,
        typer.Option(help="Replay run directory (default evals/runs/replay-<name>-<UTC>)."),
    ] = None,
    ci_subset: Annotated[
        bool,
        typer.Option("--ci-subset", help="Only the published cases in the manifest's CI subset."),
    ] = False,
    exclude: Annotated[
        list[str] | None,
        typer.Option("--exclude", help="Leave this published case out (repeatable)."),
    ] = None,
    concurrency: Annotated[int, typer.Option(min=1, help="Maximum requests in flight.")] = 2,
) -> None:
    """Replay a published run keyless and compare its scores with the published ones.

    Sends the cases the published summary graded, with overrides rebuilt from run.json and the
    summary and cache_mode read_only, to a host that answers replay on GET /eval/mode; it refuses
    any other host before a case is sent. The replay barrier is the host's proof of replay mode,
    not a flag (D-11, D-53). The eval key is read only from CARIMBO_EVAL_API_KEY. With --baseline
    it replays the cases of a gate baseline instead and does not compare: `gate check` does. A
    published decision run (decision-summary-1) is replayed through POST /eval/decisions with its
    recorded model and replicate salt and compared on the decision projection.
    """
    _require_local_or_https(base_url)
    if (report is None) == (baseline is None):
        typer.echo(
            "error: give exactly one of --report and --baseline (they are exclusive)", err=True
        )
        raise typer.Exit(EXIT_USAGE)
    if baseline is not None:
        stray = [
            option
            for option, given in (
                ("--fixtures", fixtures is not None),
                ("--ci-subset", ci_subset),
                ("--exclude", bool(exclude)),
            )
            if given
        ]
        if stray:
            typer.echo(
                f"error: {', '.join(stray)} cannot be combined with --baseline: the baseline "
                "names the fixtures and the cases",
                err=True,
            )
            raise typer.Exit(EXIT_USAGE)
    api_key = os.environ.get(API_KEY_ENV, "")
    if not api_key:
        typer.echo(
            f"error: set {API_KEY_ENV} in the environment (there is no key option)", err=True
        )
        raise typer.Exit(EXIT_USAGE)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    try:
        decision = report is not None and is_decision_report(report)
        if decision and (ci_subset or exclude):
            raise ReplayRefusal(
                "--ci-subset and --exclude cannot be combined with a decision report: a decision "
                "replay sends every case the published summary graded"
            )
        cases_dir = cases if cases is not None else (DECISION_DIR if decision else DATASET_DIR)
        if baseline is not None:
            name = "gate-baseline"
            out_dir = out if out is not None else Path("evals") / "runs" / f"replay-gate-{stamp}"
            result = replay_baseline(
                gate.load_baseline(baseline),
                cases_dir=cases_dir,
                base_url=base_url,
                api_key=api_key,
                out_dir=out_dir,
                concurrency=concurrency,
                on_record=lambda record: typer.echo(_line(record)),
            )
        else:
            assert report is not None
            name = report.resolve().name
            fixtures_dir = fixtures if fixtures is not None else FIXTURES_ROOT / name
            out_dir = out if out is not None else Path("evals") / "runs" / f"replay-{name}-{stamp}"
            if decision:
                result = replay_decision_report(
                    report,
                    fixtures_dir,
                    cases_dir=cases_dir,
                    base_url=base_url,
                    api_key=api_key,
                    out_dir=out_dir,
                    concurrency=concurrency,
                    on_record=lambda record: typer.echo(_decision_line(record)),
                )
            else:
                result = replay_report(
                    report,
                    fixtures_dir,
                    cases_dir=cases_dir,
                    base_url=base_url,
                    api_key=api_key,
                    out_dir=out_dir,
                    ci_subset=ci_subset,
                    exclude=tuple(exclude or ()),
                    concurrency=concurrency,
                    on_record=lambda record: typer.echo(_line(record)),
                )
    except (
        ReplayRefusal,
        gate.GateRefusal,
        FileExistsError,
        CorruptRunError,
        RunConfigMismatchError,
        OSError,
    ) as exc:
        typer.echo(f"refused: {exc}", err=True)
        raise typer.Exit(EXIT_USAGE) from exc
    report_run = result.report
    typer.echo(
        f"replay {name}: completed={report_run.completed} "
        f"harness_errors={report_run.harness_errors} spent={report_run.spent_usd:f} "
        f"stopped_reason={report_run.stopped_reason}  -> {out_dir}"
    )
    if report_run.harness_errors or report_run.stopped_reason == STOPPED_COST_CAP:
        typer.echo(
            "error: the replay did not finish cleanly (harness errors or a cost stop)", err=True
        )
        raise typer.Exit(EXIT_HARNESS_ERRORS)
    if baseline is not None:
        typer.echo(f"replayed the gate baseline: {result.selected} of {result.published} cases")
        return
    if result.differences:
        for difference in result.differences:
            typer.echo(difference)
        raise typer.Exit(1)
    scope = (
        f"{result.selected} cases"
        if result.selected == result.published
        else f"{result.selected} of {result.published} published cases"
    )
    typer.echo(f"replay matches {name}: {scope}")


@app.command("count-misses")
def count_misses_command(
    report: Annotated[Path, typer.Option(help="Published report directory (evals/reports/NAME).")],
    fixtures: Annotated[
        Path | None,
        typer.Option(help="Its fixtures directory (default evals/fixtures/<report name>)."),
    ] = None,
    cases: Annotated[
        Path, typer.Option(help="Directory of {case_id}.pdf/.xml pairs.")
    ] = DATASET_DIR,
    base_url: Annotated[
        str, typer.Option(help="Replay-mode Api base URL (GET /eval/mode must answer replay).")
    ] = "http://127.0.0.1:5080",
    concurrency: Annotated[int, typer.Option(min=1, help="Maximum requests in flight.")] = 2,
) -> None:
    """Count, keyless, the recorded requests the current pipeline would re-ask (D-67).

    Re-sends the published report's graded cases with the access-key barcode on and read_only to a
    host that answers replay on GET /eval/mode, and prints one line of counts: cases, cases with a
    cache miss, the attempt each first missed at and the new attempts a live run would make at
    most. It grades nothing and prints no case id, status or score; the run lives in a temporary
    directory that is removed, and nothing is written under evals/. The eval key is read only from
    CARIMBO_EVAL_API_KEY. Exit 0 counted, 2 refusal, 4 harness errors.
    """
    _require_local_or_https(base_url)
    api_key = os.environ.get(API_KEY_ENV, "")
    if not api_key:
        typer.echo(
            f"error: set {API_KEY_ENV} in the environment (there is no key option)", err=True
        )
        raise typer.Exit(EXIT_USAGE)
    name = report.resolve().name
    fixtures_dir = fixtures if fixtures is not None else FIXTURES_ROOT / name
    try:
        with tempfile.TemporaryDirectory(prefix="carimbo-count-misses-") as work:
            counted = count_misses(
                report,
                fixtures_dir,
                cases_dir=cases,
                base_url=base_url,
                api_key=api_key,
                work_dir=Path(work),
                concurrency=concurrency,
            )
    except MissCountIncomplete as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(EXIT_HARNESS_ERRORS) from exc
    except (
        ReplayRefusal,
        FileExistsError,
        CorruptRunError,
        RunConfigMismatchError,
        OSError,
    ) as exc:
        typer.echo(f"refused: {exc}", err=True)
        raise typer.Exit(EXIT_USAGE) from exc
    first = ",".join(f"{index}:{count}" for index, count in sorted(counted.first_miss_at.items()))
    typer.echo(
        f"count-misses {name}: cases={counted.cases} with_miss={counted.with_miss} "
        f"first_miss_at={first} new_attempts_at_most={counted.new_attempts_at_most}"
    )


gate_app = typer.Typer(
    no_args_is_help=True,
    add_completion=False,
    help="The exact-baseline gate over the replayed CI subset (D-08 to D-10).",
)
app.add_typer(gate_app, name="gate")


def _gate_refused(exc: Exception) -> typer.Exit:
    typer.echo(f"refused: {exc}", err=True)
    return typer.Exit(EXIT_USAGE)


@gate_app.command("init")
def gate_init(
    report: Annotated[Path, typer.Option(help="Published report directory (evals/reports/NAME).")],
    fixtures: Annotated[Path, typer.Option(help="Its fixtures directory (evals/fixtures/NAME).")],
    cases: Annotated[
        Path, typer.Option(help="Dataset directory holding manifest.json.")
    ] = DATASET_DIR,
    baseline: Annotated[Path, typer.Option(help="The baseline file to write.")] = (
        gate.DEFAULT_BASELINE
    ),
    exclude: Annotated[
        list[str] | None,
        typer.Option("--exclude", help="Declare a CI-subset case with no answer (repeatable)."),
    ] = None,
) -> None:
    """Write a baseline for the manifest's CI subset from a published report; metrics stay null.

    Replay it with `replay --baseline`, then fill the metrics with `gate update`. A subset case
    the report did not answer must be declared with --exclude (D-10); each reason is taken from
    the report's summary.
    """
    excludes = tuple(exclude or ())
    typer.echo(gate.exclusions_line(set(excludes)))
    try:
        written = gate.init_baseline(report, fixtures, cases, excludes)
    except gate.GateRefusal as exc:
        raise _gate_refused(exc) from exc
    gate.write_baseline(baseline, written)
    typer.echo(
        f"gate init: wrote {baseline}: {len(written['cases'])} cases, "
        f"{len(written['declared_exclusions'])} declared exclusions, metrics null "
        "(replay it with `replay --baseline`, then run `gate update`)"
    )


@gate_app.command("check")
def gate_check(
    summary: Annotated[Path, typer.Option(help="summary.json (or its run directory) of a replay.")],
    baseline: Annotated[Path, typer.Option(help="The baseline file.")] = gate.DEFAULT_BASELINE,
) -> None:
    """Fail unless the replay summary equals the baseline in every counted way.

    Exit 0 equal, 1 any difference (a cache miss, an incomplete replay, an identity or case-set
    difference, a changed metric or a flipped case; an improvement too), 2 a refusal. There is no
    option that waives, skips or loosens a check.
    """
    try:
        loaded = gate.load_baseline(baseline)
    except gate.GateRefusal as exc:
        raise _gate_refused(exc) from exc
    typer.echo(gate.exclusions_line(gate.exclusion_ids(loaded)))
    try:
        violations = gate.check_baseline(loaded, gate.read_summary(summary))
    except gate.GateRefusal as exc:
        raise _gate_refused(exc) from exc
    for line in gate.render_lines(loaded, violations):
        typer.echo(line)
    if violations:
        raise typer.Exit(1)


@gate_app.command("update")
def gate_update(
    summary: Annotated[Path, typer.Option(help="summary.json (or its run directory) of a replay.")],
    baseline: Annotated[Path, typer.Option(help="The baseline file.")] = gate.DEFAULT_BASELINE,
) -> None:
    """Fill the baseline's metrics from a complete replay of its own cases.

    Refuses a summary that is incomplete, has a cache miss or does not share the baseline's
    identity and case set. The change is a diff to commit in the same pull request as its cause.
    """
    try:
        loaded = gate.load_baseline(baseline)
    except gate.GateRefusal as exc:
        raise _gate_refused(exc) from exc
    typer.echo(gate.exclusions_line(gate.exclusion_ids(loaded)))
    try:
        updated = gate.update_baseline(loaded, gate.read_summary(summary))
    except gate.GateRefusal as exc:
        raise _gate_refused(exc) from exc
    gate.write_baseline(baseline, updated)
    cases = len(gate.expected_case_ids(updated))
    typer.echo(f"gate update: wrote the metrics of {cases} cases to {baseline}")


@app.command()
def compare(
    first: Annotated[Path, typer.Option(help="First run directory or its summary.json.")],
    second: Annotated[Path, typer.Option(help="Second run directory or its summary.json.")],
    out: Annotated[
        Path | None, typer.Option(help="Directory for compare.json and compare.md.")
    ] = None,
) -> None:
    """Compare two graded runs case by case, reading their summary.json files only."""
    try:
        before, after = compare_runs.load_summary(first), compare_runs.load_summary(second)
        compare_runs.check_comparable(before, after)
        comparison = compare_runs.compare_summaries(before, after)
    except compare_runs.CompareRefusal as exc:
        typer.echo(f"refused: {exc}", err=True)
        raise typer.Exit(EXIT_USAGE) from exc
    if out is not None:
        compare_runs.write_comparison(out, comparison)
    typer.echo(compare_runs.render_markdown(comparison), nl=False)


@app.command()
def results(
    write: Annotated[
        list[Path] | None,
        typer.Option("--write", help="Re-render every results block of this file (repeatable)."),
    ] = None,
    check: Annotated[
        list[Path] | None,
        typer.Option("--check", help="Check the blocks and figures of this file (repeatable)."),
    ] = None,
    root: Annotated[
        Path, typer.Option(help="Repository root that block sources are relative to.")
    ] = result_tables.REPO_ROOT,
) -> None:
    """Render the results blocks of markdown files from committed summaries, or check them.

    Exactly one of --write and --check. Bytes outside the blocks are never changed. --check also
    recomputes every figure anchor and lints the figures (the whole of a file named RESULTS.md, the
    figures region of any other file).
    """
    if bool(write) == bool(check):
        typer.echo("error: pass exactly one of --write and --check", err=True)
        raise typer.Exit(EXIT_USAGE)
    problems: list[str] = []
    for path in write or check or []:
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            typer.echo(f"error: {path}: {exc}", err=True)
            raise typer.Exit(EXIT_USAGE) from exc
        if write:
            try:
                rendered = result_tables.rewrite(text, root)
            except result_tables.ResultsError as exc:
                typer.echo(f"error: {path}: {exc}", err=True)
                raise typer.Exit(EXIT_USAGE) from exc
            if rendered != text:
                path.write_text(rendered, encoding="utf-8")
        else:
            found = result_tables.block_problems(text, root) + result_tables.figure_problems(
                text, root, lint_whole=path.name == "RESULTS.md"
            )
            problems += [f"{path}: {problem}" for problem in found]
    for problem in problems:
        typer.echo(problem)
    if problems:
        raise typer.Exit(1)


@app.command()
def decisions(
    cases: Annotated[
        Path, typer.Option(help="Directory with manifest.json, cases/ and expected.json.")
    ] = DECISION_DIR,
    base_url: Annotated[
        str, typer.Option(help="Eval endpoint base URL.")
    ] = "http://127.0.0.1:5080",
    out: Annotated[
        Path | None, typer.Option(help="Run directory (default evals/runs/<run-id>).")
    ] = None,
    run_id: Annotated[
        str | None, typer.Option(help="Run id (default UTC time plus 6 hex).")
    ] = None,
    concurrency: Annotated[int, typer.Option(min=1, help="Maximum requests in flight.")] = 2,
    max_cost_usd: Annotated[
        str,
        typer.Option(
            help="Per-run cost cap in US dollars. Dispatch checks it against the running "
            "total; the assumed_usd reported at close is an upper bound that can exceed "
            "it without a cap stop, and in-flight requests can overshoot it by at most "
            "concurrency times the largest case cost."
        ),
    ] = str(DEFAULT_MAX_COST_USD),
    reserve_usd: Annotated[
        str, typer.Option(help="Assumed cost of the next case when none has been seen yet.")
    ] = str(DEFAULT_RESERVE_USD),
    resume: Annotated[
        bool,
        typer.Option(
            "--resume",
            help="Continue a run: skip completed cases. "
            "assumed_usd is rebuilt from every earlier record in cases.jsonl; "
            "a fresh run directory starts from zero.",
        ),
    ] = False,
    case: Annotated[
        list[str] | None, typer.Option("--case", help="Only run this case id (repeatable).")
    ] = None,
    cache_mode: Annotated[
        str | None,
        typer.Option(
            "--cache-mode",
            help="Response cache mode for every request: off, read_write, read_only or refresh "
            "(default: the host's).",
        ),
    ] = None,
    replicate_salt: Annotated[
        str | None,
        typer.Option(
            "--replicate-salt",
            help="Salt that changes the cache key, so a rerun is a separate replicate "
            "(1 to 64 characters of A-Z a-z 0-9 . _ -).",
        ),
    ] = None,
    model: Annotated[
        str | None,
        typer.Option(
            "--model",
            help="Model id for every request; it must be priced by the endpoint's pricing table "
            "(default: the host's).",
        ),
    ] = None,
) -> None:
    """Run the decision cases through POST /eval/decisions, one JSONL record per case.

    The eval key is read only from the CARIMBO_EVAL_API_KEY environment variable.
    """
    _require_local_or_https(base_url)
    api_key = os.environ.get(API_KEY_ENV, "")
    if not api_key:
        typer.echo(
            f"error: set {API_KEY_ENV} in the environment (there is no key option)", err=True
        )
        raise typer.Exit(EXIT_USAGE)
    cap = _money("--max-cost-usd", max_cost_usd)
    reserve = _money("--reserve-usd", reserve_usd)
    overrides: dict[str, Any] = {}
    if _cache_mode(cache_mode) is not None:
        overrides["cache_mode"] = cache_mode
    if _replicate_salt(replicate_salt) is not None:
        overrides["replicate_salt"] = replicate_salt
    if model is not None:
        overrides["model"] = model

    try:
        selected = discover_decision_cases(cases)
    except (OSError, ValueError) as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(EXIT_USAGE) from exc
    if case:
        known = {c.case_id for c in selected}
        unknown = sorted(set(case) - known)
        if unknown:
            typer.echo(f"error: unknown case id(s): {', '.join(unknown)}", err=True)
            raise typer.Exit(EXIT_USAGE)
        selected = [c for c in selected if c.case_id in set(case)]
    if not selected:
        typer.echo(f"error: no cases found in {cases}", err=True)
        raise typer.Exit(EXIT_USAGE)

    resolved_run_id = run_id or _default_run_id()
    out_dir = out or Path("evals") / "runs" / resolved_run_id
    try:
        report = asyncio.run(
            run_cases(
                selected,
                spec=DECISION_SPEC,
                base_url=base_url,
                api_key=api_key,
                out_dir=out_dir,
                run_id=resolved_run_id,
                concurrency=concurrency,
                max_cost_usd=cap,
                reserve_usd=reserve,
                resume=resume,
                overrides=overrides or None,
                on_record=lambda record: typer.echo(_decision_line(record)),
            )
        )
    except (FileExistsError, CorruptRunError, RunConfigMismatchError) as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(EXIT_USAGE) from exc

    typer.echo(
        f"run {report.run_id}: completed={report.completed} harness_errors={report.harness_errors} "
        f"skipped={report.skipped} spent={report.spent_usd:f} "
        f"notional={report.notional_usd:f} assumed={report.assumed_usd:f} "
        f"(assumed_harness_errors={report.assumed_harness_errors} "
        f"assumed_unknown_calls={report.assumed_unknown_calls}) "
        f"unpriced={report.unpriced_cases} stopped_reason={report.stopped_reason}  -> {out_dir}"
    )
    if report.stopped_reason == STOPPED_COST_CAP:
        raise typer.Exit(EXIT_COST_CAP)
    if report.harness_errors:
        raise typer.Exit(EXIT_HARNESS_ERRORS)


@app.command(name="grade-decisions")
def grade_decisions(
    run: Annotated[Path, typer.Option(help="Run directory containing cases.jsonl.")],
    cases: Annotated[
        Path, typer.Option(help="Directory with manifest.json and expected.json.")
    ] = DECISION_DIR,
) -> None:
    """Re-grade a stored decision run offline and write summary.json and summary.md next to it."""
    if not (run / "cases.jsonl").is_file():
        typer.echo(f"error: {run / 'cases.jsonl'} not found", err=True)
        raise typer.Exit(EXIT_USAGE)
    try:
        summary = decision_grader.grade_run(run, cases)
    except (OSError, ValueError) as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(EXIT_USAGE) from exc
    decision_summary.write_summary(run, summary)
    typer.echo((run / "summary.md").read_text(encoding="utf-8"), nl=False)
