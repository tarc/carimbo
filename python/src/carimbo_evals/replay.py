"""Replay a published run keyless and compare its scores with the published (CI-04, D-11, D-12).

``replay_report`` rebuilds the request overrides of a published run from its ``run.json`` and
``summary.json``, forces ``cache_mode: read_only``, refuses unless ``GET /eval/mode`` says the host
replays, sends the cases the published summary graded through ``run_cases`` with a cost cap and
reserve of 0, grades the records with the one grader, and compares the score projection of the two
summaries.

The D-11 exemption lives here and nowhere else: ``carimbo-evals run`` refuses a ``test``-split case
without ``--allow-test-split`` (D-49), because the CLI cannot know the host cannot spend. ``replay``
has no such flag and needs none: it sends nothing until the host has proved it is a replay host, a
host whose gateway cannot call a provider and whose cache is locked to ``read_only`` (plan 06-07).
Cost is capped at 0 as a second barrier, and the fixtures directory is only ever read.

``replay_decision_report`` does the same for a published decision run (``decision-summary-1``):
the cases go to ``POST /eval/decisions`` with the recorded model and replicate salt, and the
projection compared is the decision one (D-06, D-65).
"""

from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

import httpx2

from carimbo_evals import decision_grader, decision_summary
from carimbo_evals.grader import DEFAULT_TOLERANCE, grade_run
from carimbo_evals.publish import verify_fixtures
from carimbo_evals.runner import (
    DECISION_SPEC,
    EXTRACTION_SPEC,
    RunReport,
    RunSpec,
    discover_cases,
    discover_decision_cases,
    read_ci_subset,
    run_cases,
)
from carimbo_evals.stats import DEFAULT_RESAMPLES
from carimbo_evals.summary import EXCLUDED_STATUSES, OUTCOME_STATUSES, write_summary

MODE_PATH = "/eval/mode"
MODE_TIMEOUT_S = 10.0
# Top-level projection sections a summary graded before they existed does not hold; they are
# compared only when the published summary has them.
OPTIONAL_SECTIONS = ("supplementary",)
# The statuses a decision replay counts as one ``excluded`` status, as an extraction replay does.
EXCLUDED_DECISION_STATUSES = ("infrastructure_failure", "harness_error")
GUARD_KEYS = ("checked", "overridden")


class ReplayRefusal(ValueError):
    """A replay the tool refuses to start: nothing was sent and nothing was written to --out."""


class CaseFilesRefusal(ReplayRefusal):
    """A refusal because the case files do not cover the selection.

    ``missing`` is how many selected cases have no files, or ``None`` when the directory itself is
    unreadable as a case set. The message names ids; ``count_misses`` re-raises it without them.
    """

    def __init__(self, message: str, *, missing: int | None = None) -> None:
        super().__init__(message)
        self.missing = missing


@dataclass(frozen=True)
class ReplayResult:
    """One replay: the run report, the new summary and how it differs from the published one."""

    report: RunReport
    summary: dict[str, Any]
    differences: list[str]
    selected: int
    published: int


def read_json_object(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ReplayRefusal(f"{path} is missing or not readable JSON ({exc})") from exc
    if not isinstance(value, dict):
        raise ReplayRefusal(f"{path} is not a JSON object")
    return value


# Members of a summary that ``score_projection`` reads as objects, and the ones nested in them.
_PROJECTED_OBJECTS = ("headline", "field_accuracy", "items", "silent_errors", "failure_tags")


def projection_shape_problem(summary: dict[str, Any]) -> str | None:
    """Why ``score_projection`` cannot read ``summary``, or ``None`` when it can.

    The projected members are absent or null (an older summary), or objects; a list or a scalar
    there would raise inside the projection instead of being refused (IN-03).
    """
    for key in _PROJECTED_OBJECTS:
        if summary.get(key) is not None and not isinstance(summary[key], dict):
            return f"{key} is not an object"
    tags = summary.get("failure_tags")
    counts = tags.get("counts") if isinstance(tags, dict) else None
    if counts is not None and not isinstance(counts, dict):
        return "failure_tags.counts is not an object"
    return None


def read_published_summary(path: Path) -> dict[str, Any]:
    """The ``summary.json`` of a published report, refused when its scores cannot be projected."""
    summary = read_json_object(path)
    problem = projection_shape_problem(summary)
    if problem is not None:
        raise ReplayRefusal(f"{path} is not a graded summary: {problem}")
    return summary


def _single(summary: dict[str, Any], config_key: str) -> list[Any]:
    config = summary.get("config")
    values = config.get(config_key) if isinstance(config, dict) else None
    if not isinstance(values, list):
        return []
    return [value for value in values if value is not None]


def build_overrides(
    run_json: dict[str, Any], summary: dict[str, Any], *, rebuild_barcode: bool = True
) -> dict[str, Any]:
    """The overrides a replay sends: the run's own, minus its cache mode, plus ``read_only``.

    ``model``, ``prompt_version``, ``max_repairs`` (as an integer) and ``effort`` missing from
    ``run.json`` are filled from the summary's single-valued config lists. A needed list with more
    than one value is refused, and so is a model found nowhere: replaying with the host's default
    model would not be the recorded run.

    ``access_key_barcode`` (D-64) is rebuilt the same way from ``config.access_key_barcodes``: a
    report graded before Phase 7 has no such entry and was produced with no barcode check, so it
    replays with the switch off (the host's default is on, which would change the request and miss
    every fixture). A single ``"true"`` or ``"false"`` is sent as that boolean; more than one
    value, or any other value, is refused. ``rebuild_barcode=False`` skips that step and leaves
    ``access_key_barcode`` as ``run.json`` has it (absent when it has none): ``count_misses`` sets
    the switch itself, so a report whose recorded switch is not one value must not be refused there.
    """
    recorded = run_json.get("overrides")
    overrides = dict(recorded) if isinstance(recorded, dict) else {}
    overrides.pop("cache_mode", None)
    fills: tuple[tuple[str, str, bool], ...] = (
        ("model", "models_requested", True),
        ("prompt_version", "prompt_versions", False),
        ("max_repairs", "max_repairs", False),
        ("effort", "efforts", False),
    )
    for key, config_key, required in fills:
        if overrides.get(key) is not None:
            continue
        values = _single(summary, config_key)
        if len(values) > 1:
            raise ReplayRefusal(
                f"summary config {config_key} holds {len(values)} values "
                f"({', '.join(str(value) for value in values)}): cannot rebuild overrides.{key}"
            )
        if not values:
            if required:
                raise ReplayRefusal(
                    f"overrides.{key} is in neither run.json nor summary config {config_key}"
                )
            overrides.pop(key, None)
            continue
        if key == "max_repairs":
            try:
                overrides[key] = int(values[0])
            except (TypeError, ValueError):
                raise ReplayRefusal(
                    f"summary config {config_key} value {values[0]!r} is not an integer"
                ) from None
        else:
            overrides[key] = values[0]
    if rebuild_barcode and overrides.get("access_key_barcode") is None:
        overrides["access_key_barcode"] = _recorded_barcode_switch(summary)
    overrides["cache_mode"] = "read_only"
    return overrides


def _recorded_barcode_switch(summary: dict[str, Any]) -> bool:
    """The barcode switch the published run was graded with (D-64): absent means it was off."""
    values = _single(summary, "access_key_barcodes")
    if len(values) > 1:
        raise ReplayRefusal(
            f"summary config access_key_barcodes holds {len(values)} values "
            f"({', '.join(str(value) for value in values)}): cannot rebuild "
            "overrides.access_key_barcode"
        )
    if not values:
        return False
    if values[0] == "true":
        return True
    if values[0] == "false":
        return False
    raise ReplayRefusal(
        f'summary config access_key_barcodes value {values[0]!r} is neither "true" nor "false"'
    )


def select_case_ids(
    summary: dict[str, Any],
    cases_dir: Path,
    *,
    ci_subset: bool = False,
    exclude: tuple[str, ...] = (),
) -> list[str]:
    """The case ids a replay sends: the cases the published summary graded (D-53).

    Not ``run.json``'s ``case_ids``, which also lists cases a cost cap never reached and so have no
    answer to replay. ``ci_subset`` intersects with the manifest's ``ci_subset``; each ``exclude``
    is removed and must name a selected case. Never selected by split.
    """
    graded = summary.get("cases")
    if not isinstance(graded, list):
        raise ReplayRefusal("the published summary has no cases list")
    selected = [str(case["case_id"]) for case in graded if isinstance(case, dict)]
    if ci_subset:
        subset = set(read_ci_subset(cases_dir))
        if not subset:
            raise ReplayRefusal(f"{cases_dir / 'manifest.json'} has no ci_subset")
        selected = [case_id for case_id in selected if case_id in subset]
    unknown = sorted(set(exclude) - set(selected))
    if unknown:
        raise ReplayRefusal(f"--exclude names case(s) not in the selection: {', '.join(unknown)}")
    selected = [case_id for case_id in selected if case_id not in set(exclude)]
    if not selected:
        raise ReplayRefusal("no case left to replay")
    return selected


def check_replay_host(base_url: str, *, transport: httpx2.BaseTransport | None = None) -> None:
    """Refuse (``ReplayRefusal``) unless ``GET /eval/mode`` answers ``{"mode": "replay"}``.

    A host that answers another mode, a status other than 200, a body that is not that object or
    nothing at all cannot prove it is unable to spend, so no case is sent to it.
    """
    try:
        with httpx2.Client(
            base_url=base_url, timeout=MODE_TIMEOUT_S, transport=transport
        ) as client:
            response = client.get(MODE_PATH)
    except httpx2.HTTPError as exc:
        raise ReplayRefusal(
            f"{base_url}{MODE_PATH} did not answer ({type(exc).__name__}): replay needs a host "
            "that proves it is in replay mode"
        ) from exc
    if response.status_code != 200:
        raise ReplayRefusal(
            f"{base_url}{MODE_PATH} answered HTTP {response.status_code}, not mode replay: this "
            "host cannot prove it replays, so no case is sent"
        )
    try:
        body = response.json()
    except ValueError:
        body = None
    mode = body.get("mode") if isinstance(body, dict) else None
    if mode != "replay":
        raise ReplayRefusal(
            f"{base_url}{MODE_PATH} answered mode {mode!r}, not replay: start the Api with "
            "Llm__Replay=true over the fixtures"
        )


def _int(row: Any, key: str) -> int | None:
    value = row.get(key) if isinstance(row, dict) else None
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _rows(block: Any) -> dict[str, dict[str, int | None]]:
    """``{row name: {cases, invoices, excluded, correct}}`` of one scope of ``headline``."""
    rows = block if isinstance(block, dict) else {}
    return {
        str(name): {key: _int(row, key) for key in ("cases", "invoices", "excluded", "correct")}
        for name, row in sorted(rows.items())
    }


def _case_projection(case: dict[str, Any]) -> dict[str, Any]:
    status = case.get("status")
    wrong = case.get("wrong")
    pairs = sorted(
        (
            str(value.get("path") if value.get("path") is not None else value.get("column")),
            str(value.get("tag")),
        )
        for value in (wrong if isinstance(wrong, list) else [])
        if isinstance(value, dict)
    )
    return {
        "status": "excluded" if status in EXCLUDED_STATUSES else status,
        "correct": case.get("correct"),
        "wrong": [list(pair) for pair in pairs],
    }


def score_projection(summary: dict[str, Any]) -> dict[str, Any]:
    """The scores of a summary as integers and strings, nothing that can move between a run and
    its replay.

    Left out: ``run_id``, ``meta``, the cache block, totals, the config's ``cache_modes`` and
    ``pricing_versions``, latency and cost, and every rate, interval and bootstrap value (they
    derive from the integer counts kept here). ``infrastructure_failure`` and ``harness_error``
    are one ``excluded`` status: both leave the denominator, and a replay turns a provider failure
    into a cache miss.
    """
    counts = summary.get("counts") if isinstance(summary.get("counts"), dict) else {}
    graded = [status for status in OUTCOME_STATUSES if status not in EXCLUDED_STATUSES]
    projection: dict[str, Any] = {
        "counts": {
            **{status: _int(counts, status) for status in graded},
            "excluded": sum(_int(counts, status) or 0 for status in EXCLUDED_STATUSES),
            "total": _int(counts, "total"),
        },
        "headline": {
            str(scope): _rows(block)
            for scope, block in sorted((summary.get("headline") or {}).items())
        },
        "field_accuracy": {
            str(field): {"correct": _int(entry, "correct"), "n": _int(entry, "n")}
            for field, entry in sorted((summary.get("field_accuracy") or {}).items())
        },
        "items": {
            str(scope): {
                key: _int(block, key) for key in ("matched", "predicted_rows", "true_rows")
            }
            for scope, block in sorted((summary.get("items") or {}).items())
        },
        "silent_errors": {
            str(scope): {key: _int(block, key) for key in ("silent", "payment", "other")}
            for scope, block in sorted((summary.get("silent_errors") or {}).items())
        },
        "failure_tag_counts": dict(
            sorted(((summary.get("failure_tags") or {}).get("counts") or {}).items())
        ),
        "cases": {
            str(case["case_id"]): _case_projection(case)
            for case in summary.get("cases") or []
            if isinstance(case, dict)
        },
    }
    supplementary = summary.get("supplementary_rows")
    rows = supplementary.get("rows") if isinstance(supplementary, dict) else None
    if isinstance(rows, dict):
        projection["supplementary"] = {
            str(scope): _rows(block) for scope, block in sorted(rows.items())
        }
    return projection


def _walk(expected: Any, actual: Any, path: str, found: list[str]) -> None:
    if isinstance(expected, dict) and isinstance(actual, dict):
        for key in sorted({*expected, *actual}, key=str):
            child = f"{path}.{key}" if path else str(key)
            if key not in expected:
                found.append(f"{child}: expected absent, actual {json.dumps(actual[key])}")
            elif key not in actual:
                found.append(f"{child}: expected {json.dumps(expected[key])}, actual absent")
            else:
                _walk(expected[key], actual[key], child, found)
    elif expected != actual:
        found.append(f"{path}: expected {json.dumps(expected)}, actual {json.dumps(actual)}")


def projection_differences(expected: dict[str, Any], actual: dict[str, Any]) -> list[str]:
    """Each difference between two projections, one line naming the case or key with both values.

    A case line reads ``case nfe-0001 status: expected 'success', actual 'refused'``. Sections in
    ``OPTIONAL_SECTIONS`` are skipped when ``expected`` lacks them (a summary graded before they
    existed).
    """
    found: list[str] = []
    for section in sorted({*expected, *actual}):
        if section in OPTIONAL_SECTIONS and section not in expected:
            continue
        if section == "cases":
            _case_differences(expected.get(section, {}), actual.get(section, {}), found)
        else:
            _walk(expected.get(section), actual.get(section), section, found)
    return found


def _case_differences(expected: dict[str, Any], actual: dict[str, Any], found: list[str]) -> None:
    for case_id in sorted({*expected, *actual}):
        if case_id not in expected:
            found.append(f"case {case_id}: not in the published summary, present in the replay")
        elif case_id not in actual:
            found.append(f"case {case_id}: in the published summary, absent from the replay")
        else:
            members = [
                *expected[case_id],
                *(m for m in actual[case_id] if m not in expected[case_id]),
            ]
            for member in members:
                if expected[case_id].get(member) != actual[case_id].get(member):
                    found.append(
                        f"case {case_id} {member}: expected "
                        f"{json.dumps(expected[case_id].get(member))}, actual "
                        f"{json.dumps(actual[case_id].get(member))}"
                    )


def restrict_to_cases(projection: dict[str, Any], case_ids: list[str]) -> dict[str, Any]:
    """Only the per-case part of a projection, for the ``case_ids`` of a narrowed replay."""
    cases = projection.get("cases", {})
    return {"cases": {case_id: cases[case_id] for case_id in case_ids if case_id in cases}}


def _money(value: str) -> Decimal:
    try:
        return Decimal(value)
    except InvalidOperation:
        raise ReplayRefusal(f"summary tolerance {value!r} is not a decimal") from None


def _send(
    run_json: dict[str, Any],
    overrides: dict[str, Any],
    selected_ids: list[str],
    *,
    cases_dir: Path,
    base_url: str,
    api_key: str,
    out_dir: Path,
    concurrency: int,
    transport: httpx2.AsyncBaseTransport | None,
    on_record: Any,
    spec: RunSpec = EXTRACTION_SPEC,
) -> RunReport:
    """Send ``selected_ids`` to a host that proved replay mode and store the run in ``out_dir``.

    It refuses (before any request and before ``out_dir`` is touched) a selection with a case
    missing from ``cases_dir`` and a host that does not answer replay, and sends with a cost cap and
    reserve of 0. It does not grade.
    """
    discovered = discover_decision_cases if spec is DECISION_SPEC else discover_cases
    try:
        available = {case.case_id: case for case in discovered(cases_dir)}
    except ValueError as exc:
        raise CaseFilesRefusal(str(exc)) from exc
    missing = [case_id for case_id in selected_ids if case_id not in available]
    if missing:
        raise CaseFilesRefusal(
            f"no case files in {cases_dir} for: {', '.join(missing)}", missing=len(missing)
        )
    check_replay_host(base_url, transport=_sync_view(transport))

    reference_date = run_json.get("reference_date")
    return asyncio.run(
        run_cases(
            [available[case_id] for case_id in selected_ids],
            base_url=base_url,
            api_key=api_key,
            out_dir=out_dir,
            run_id=out_dir.name,
            concurrency=concurrency,
            max_cost_usd=Decimal(0),
            reserve_usd=Decimal(0),
            reference_date=reference_date if isinstance(reference_date, str) else None,
            overrides=overrides,
            transport=transport,
            on_record=on_record,
            spec=spec,
        )
    )


def _send_and_grade(
    summary: dict[str, Any],
    run_json: dict[str, Any],
    overrides: dict[str, Any],
    selected_ids: list[str],
    *,
    cases_dir: Path,
    base_url: str,
    api_key: str,
    out_dir: Path,
    concurrency: int,
    transport: httpx2.AsyncBaseTransport | None,
    on_record: Any,
) -> tuple[RunReport, dict[str, Any]]:
    """Send ``selected_ids`` as ``_send`` does, then grade and store the run.

    The shared tail of ``replay_report`` and ``replay_baseline``; it grades with the published
    summary's tolerance and resamples.
    """
    report = _send(
        run_json,
        overrides,
        selected_ids,
        cases_dir=cases_dir,
        base_url=base_url,
        api_key=api_key,
        out_dir=out_dir,
        concurrency=concurrency,
        transport=transport,
        on_record=on_record,
    )
    stats = summary.get("stats")
    bootstrap = stats.get("bootstrap") if isinstance(stats, dict) else None
    resamples = bootstrap.get("resamples") if isinstance(bootstrap, dict) else None
    replayed = grade_run(
        out_dir,
        cases_dir,
        tolerance=_money(str(summary.get("tolerance", DEFAULT_TOLERANCE))),
        resamples=resamples if isinstance(resamples, int) else DEFAULT_RESAMPLES,
    )
    write_summary(out_dir, replayed)
    return report, replayed


def replay_report(
    report_dir: Path,
    fixtures_dir: Path,
    *,
    cases_dir: Path,
    base_url: str,
    api_key: str,
    out_dir: Path,
    ci_subset: bool = False,
    exclude: tuple[str, ...] = (),
    concurrency: int = 2,
    transport: httpx2.AsyncBaseTransport | None = None,
    on_record: Any = None,
) -> ReplayResult:
    """Replay a published report against a replay host and compare the scores.

    Refuses (``ReplayRefusal``, before any request and before ``out_dir`` is touched) a report
    that lacks ``summary.json`` or ``run.json``, fixtures that fail ``verify_fixtures``, a
    selection with a case missing from ``cases_dir``, and a host that does not answer replay. The
    fixtures directory is only read. ``run_cases`` gets a cost cap and a reserve of 0, so an
    incurred cost stops the replay at once.
    """
    summary = read_published_summary(report_dir / "summary.json")
    run_json = read_json_object(report_dir / "run.json")
    problems = verify_fixtures(fixtures_dir)
    if problems:
        raise ReplayRefusal(f"fixtures {fixtures_dir} failed verification: " + "; ".join(problems))
    overrides = build_overrides(run_json, summary)
    selected_ids = select_case_ids(summary, cases_dir, ci_subset=ci_subset, exclude=exclude)
    report, replayed = _send_and_grade(
        summary,
        run_json,
        overrides,
        selected_ids,
        cases_dir=cases_dir,
        base_url=base_url,
        api_key=api_key,
        out_dir=out_dir,
        concurrency=concurrency,
        transport=transport,
        on_record=on_record,
    )
    expected, actual = score_projection(summary), score_projection(replayed)
    narrowed = len(selected_ids) != len(expected["cases"])
    if narrowed:
        expected, actual = (
            restrict_to_cases(expected, selected_ids),
            restrict_to_cases(actual, selected_ids),
        )
    return ReplayResult(
        report=report,
        summary=replayed,
        differences=projection_differences(expected, actual),
        selected=len(selected_ids),
        published=len(summary["cases"]),
    )


def replay_baseline(
    baseline: dict[str, Any],
    *,
    cases_dir: Path,
    base_url: str,
    api_key: str,
    out_dir: Path,
    concurrency: int = 2,
    transport: httpx2.AsyncBaseTransport | None = None,
    on_record: Any = None,
) -> ReplayResult:
    """Replay the CI subset a gate baseline names, against a replay host.

    The selection is the baseline's cases minus its declared exclusions, the overrides and the
    reference date come from the baseline's source report and the fixtures from the baseline. The
    result's ``differences`` is always empty: comparing the scores is the gate's job
    (``gate.check_baseline``), which also reads the cache-miss count this replay leaves in its
    summary. Refuses as ``replay_report`` does.
    """
    report_dir, fixtures_dir = Path(baseline["source"]), Path(baseline["fixtures"])
    summary = read_published_summary(report_dir / "summary.json")
    run_json = read_json_object(report_dir / "run.json")
    problems = verify_fixtures(fixtures_dir)
    if problems:
        raise ReplayRefusal(f"fixtures {fixtures_dir} failed verification: " + "; ".join(problems))
    excluded = {str(entry["case_id"]) for entry in baseline["declared_exclusions"]}
    selected_ids = [case_id for case_id in baseline["cases"] if case_id not in excluded]
    if not selected_ids:
        raise ReplayRefusal("no case left to replay")
    sent, replayed = _send_and_grade(
        summary,
        run_json,
        build_overrides(run_json, summary),
        selected_ids,
        cases_dir=cases_dir,
        base_url=base_url,
        api_key=api_key,
        out_dir=out_dir,
        concurrency=concurrency,
        transport=transport,
        on_record=on_record,
    )
    return ReplayResult(
        report=sent,
        summary=replayed,
        differences=[],
        selected=len(selected_ids),
        published=len(baseline["cases"]),
    )


def is_decision_report(report_dir: Path) -> bool:
    """Whether the published report in ``report_dir`` is a decision run (``decision-summary-1``)."""
    summary = read_json_object(report_dir / "summary.json")
    return summary.get("summary_version") == decision_summary.SUMMARY_VERSION


def _object(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _accuracy_counts(block: Any) -> dict[str, int | None]:
    return {key: _int(block, key) for key in ("n", "correct")}


def _decision_case_projection(case: dict[str, Any]) -> dict[str, Any]:
    status = case.get("status")
    return {
        "status": "excluded" if status in EXCLUDED_DECISION_STATUSES else status,
        "decision": case.get("decision"),
        "cause": case.get("cause"),
        "correct": case.get("decision_correct"),
        "model_decision_correct": case.get("model_decision_correct"),
        "decided_by": case.get("decided_by"),
        "guard_overridden": case.get("guard_overridden"),
        "recipient_guard_overridden": case.get("recipient_guard_overridden"),
    }


def decision_projection(summary: dict[str, Any]) -> dict[str, Any]:
    """The scores of a decision summary as integers, booleans and strings, nothing that can move
    between a run and its replay.

    Per case: the status, the final decision and its cause, whether it was correct, whether the
    model alone was correct, who decided and whether each guard overrode. Over the run: the
    correct and graded counts of ``accuracy`` and ``model_accuracy`` and the checked and overridden
    counts of both guards. Left out: ``run_id``, ``meta``, cost, latency, tokens, the cache block,
    ``citations`` and every rate (they derive from the counts kept here). ``infrastructure_failure``
    and ``harness_error`` are one ``excluded`` status, as for an extraction run: a replay turns a
    provider failure into a cache miss.
    """
    return {
        "accuracy": _accuracy_counts(summary.get("accuracy")),
        "model_accuracy": _accuracy_counts(summary.get("model_accuracy")),
        "guard": {key: _int(_object(summary.get("guard")), key) for key in GUARD_KEYS},
        "recipient_guard": {
            key: _int(_object(summary.get("recipient_guard")), key) for key in GUARD_KEYS
        },
        "cases": {
            str(case["case_id"]): _decision_case_projection(case)
            for case in summary.get("cases") or []
            if isinstance(case, dict)
        },
    }


def build_decision_overrides(run_json: dict[str, Any], summary: dict[str, Any]) -> dict[str, Any]:
    """The overrides a decision replay sends: the run's own, minus its cache mode, plus
    ``read_only``.

    ``model`` missing from ``run.json`` is filled from the summary's single-valued
    ``config.models``; more than one value, or none, is refused (replaying with the host's default
    model would not be the recorded run). ``replicate_salt`` is the recorded one.
    """
    recorded = run_json.get("overrides")
    overrides = dict(recorded) if isinstance(recorded, dict) else {}
    overrides.pop("cache_mode", None)
    if overrides.get("model") is None:
        values = _single(summary, "models")
        if len(values) > 1:
            raise ReplayRefusal(
                f"summary config models holds {len(values)} values "
                f"({', '.join(str(value) for value in values)}): cannot rebuild overrides.model"
            )
        if not values:
            raise ReplayRefusal("overrides.model is in neither run.json nor summary config models")
        overrides["model"] = values[0]
    overrides["cache_mode"] = "read_only"
    return overrides


def replay_decision_report(
    report_dir: Path,
    fixtures_dir: Path,
    *,
    cases_dir: Path,
    base_url: str,
    api_key: str,
    out_dir: Path,
    concurrency: int = 2,
    transport: httpx2.AsyncBaseTransport | None = None,
    on_record: Any = None,
) -> ReplayResult:
    """Replay a published decision report against a replay host and compare the decision scores.

    Refuses (``ReplayRefusal``, before any request and before ``out_dir`` is touched) a report
    that lacks ``summary.json`` or ``run.json``, fixtures that fail ``verify_fixtures``, a case
    missing from ``cases_dir`` and a host that does not answer replay. The model and the replicate
    salt are the recorded ones, ``cache_mode`` is ``read_only``, the cost cap and the reserve are 0.
    There is no option that narrows, waives or loosens the comparison (D-11, D-53).
    """
    summary = read_json_object(report_dir / "summary.json")
    if summary.get("summary_version") != decision_summary.SUMMARY_VERSION:
        raise ReplayRefusal(f"{report_dir / 'summary.json'} is not a decision summary")
    run_json = read_json_object(report_dir / "run.json")
    problems = verify_fixtures(fixtures_dir)
    if problems:
        raise ReplayRefusal(f"fixtures {fixtures_dir} failed verification: " + "; ".join(problems))
    overrides = build_decision_overrides(run_json, summary)
    selected_ids = select_case_ids(summary, cases_dir)
    report = _send(
        run_json,
        overrides,
        selected_ids,
        cases_dir=cases_dir,
        base_url=base_url,
        api_key=api_key,
        out_dir=out_dir,
        concurrency=concurrency,
        transport=transport,
        on_record=on_record,
        spec=DECISION_SPEC,
    )
    try:
        replayed = decision_grader.grade_run(out_dir, cases_dir)
    except ValueError as exc:
        raise ReplayRefusal(str(exc)) from exc
    decision_summary.write_summary(out_dir, replayed)
    return ReplayResult(
        report=report,
        summary=replayed,
        differences=projection_differences(
            decision_projection(summary), decision_projection(replayed)
        ),
        selected=len(selected_ids),
        published=len(summary["cases"]),
    )


class MissCountIncomplete(RuntimeError):
    """A miss count that did not finish cleanly (harness errors or a cost stop): no count."""


@dataclass(frozen=True)
class MissCount:
    """How many recorded requests the current pipeline would re-ask (D-67).

    ``first_miss_at`` maps an attempt index (0 the initial call, 1 and 2 the repairs) to the number
    of cases whose first cache miss is that attempt. ``new_attempts_at_most`` adds, per missed case,
    the attempts from the missed one to the last the repair budget allows: an upper bound on the
    calls a live run would make that the fixtures do not hold.
    """

    cases: int
    with_miss: int
    first_miss_at: dict[int, int]
    new_attempts_at_most: int


# The repair budget of the host when a report records none (``Extraction:MaxRepairs``).
DEFAULT_MAX_REPAIRS = 2


def _first_miss_index(record: dict[str, Any]) -> int | None:
    """The attempt index of a read-only cache miss in a stored record, ``None`` when it has none."""
    response = record.get("response")
    outcome = response.get("outcome") if isinstance(response, dict) else None
    if record.get("status") != "completed" or not isinstance(outcome, dict):
        return None
    failure = outcome.get("failure")
    if outcome.get("status") != "infrastructure_failure" or not isinstance(failure, dict):
        return None
    if failure.get("kind") != "cache_miss":
        return None
    attempts = response.get("attempts") if isinstance(response, dict) else None
    return max(len(attempts) - 1, 0) if isinstance(attempts, list) else 0


def _read_stored_records(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").split("\n"):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except ValueError:
            continue
        if isinstance(record, dict):
            records.append(record)
    return records


def count_misses(
    report_dir: Path,
    fixtures_dir: Path,
    *,
    cases_dir: Path,
    base_url: str,
    api_key: str,
    work_dir: Path,
    concurrency: int = 2,
    transport: httpx2.AsyncBaseTransport | None = None,
) -> MissCount:
    """Count the recorded requests the current pipeline would re-ask, without grading anything.

    Re-sends the report's graded cases to a replay host as ``replay_report`` does, except that
    ``access_key_barcode`` is true (the pipeline under test) instead of the recorded switch. A
    request the new pipeline changes finds no fixture and ends in a read-only cache miss; the count
    is how many, and at which attempt. Nothing is graded and no per-case value is returned, so no
    result of a held-out case can leave this function; the run is stored only under ``work_dir``,
    which the caller owns and removes (D-67). Refuses as ``replay_report`` does, before any case is
    sent, and raises ``MissCountIncomplete`` when harness errors or a cost stop leave a case
    unanswered.
    """
    summary = read_published_summary(report_dir / "summary.json")
    run_json = read_json_object(report_dir / "run.json")
    problems = verify_fixtures(fixtures_dir)
    if problems:
        raise ReplayRefusal(f"fixtures {fixtures_dir} failed verification: " + "; ".join(problems))
    overrides = build_overrides(run_json, summary, rebuild_barcode=False)
    overrides["access_key_barcode"] = True
    max_repairs = overrides.get("max_repairs")
    budget = max_repairs if isinstance(max_repairs, int) else DEFAULT_MAX_REPAIRS
    selected_ids = select_case_ids(summary, cases_dir)
    out_dir = work_dir / "count"
    try:
        sent = _send(
            run_json,
            overrides,
            selected_ids,
            cases_dir=cases_dir,
            base_url=base_url,
            api_key=api_key,
            out_dir=out_dir,
            concurrency=concurrency,
            transport=transport,
            on_record=None,
        )
    except CaseFilesRefusal as exc:
        # The ordinary refusal names the case ids; a count-misses refusal must not (D-67), so it
        # says how many cases lack files and nothing about which.
        if exc.missing is None:
            raise ReplayRefusal(
                f"the case files in {cases_dir} are not a readable case set"
            ) from None
        raise ReplayRefusal(
            f"{exc.missing} graded case(s) have no case files in {cases_dir}"
        ) from None
    if sent.harness_errors or sent.stopped_reason is not None:
        raise MissCountIncomplete(
            "the replay did not finish cleanly (harness errors or a cost stop): no count"
        )
    first_miss_at = dict.fromkeys(range(budget + 1), 0)
    new_attempts = 0
    for record in _read_stored_records(out_dir / "cases.jsonl"):
        index = _first_miss_index(record)
        if index is None:
            continue
        first_miss_at[index] = first_miss_at.get(index, 0) + 1
        new_attempts += max(budget + 1 - index, 1)
    return MissCount(
        cases=len(selected_ids),
        with_miss=sum(first_miss_at.values()),
        first_miss_at=first_miss_at,
        new_attempts_at_most=new_attempts,
    )


def _sync_view(transport: httpx2.AsyncBaseTransport | None) -> httpx2.BaseTransport | None:
    """The same transport for the synchronous mode check: ``MockTransport`` serves both."""
    return transport if isinstance(transport, httpx2.BaseTransport) else None
