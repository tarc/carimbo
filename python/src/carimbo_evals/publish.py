"""Publish a graded run with the cache entries it used (EVAL-09, CI-04, D-18, D-19).

``publish_run`` writes two sibling directories from one graded run directory:

- ``<reports_root>/<name>/``: ``summary.json``, ``summary.md`` and ``run.json`` copied byte for
  byte, plus ``scores.csv``, a compact per-case table. ``cases.jsonl`` is never copied: the raw
  records stay out of git.
- ``<fixtures_root>/<name>/``: every cache entry an attempt of the run references, copied byte for
  byte, plus ``MANIFEST.json`` (``fixtures-manifest-1``) with the SHA-256 of each entry, so a
  tampered fixture is found before it is replayed (T-06-19).

Both are built under temporary names and renamed into place together, and an existing name is
refused: a published directory is never rewritten (T-06-21).

A decision run (its summary says ``decision-summary-1``) is published the same way, with its own
``scores.csv`` columns and the cache keys of its model steps (``response.steps[].cache.key``)
instead of an extraction attempt's (D-65).
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import secrets
import shutil
import subprocess
from pathlib import Path
from typing import Any

from carimbo_evals.decision_summary import SUMMARY_VERSION as DECISION_SUMMARY_VERSION

MANIFEST_VERSION = "fixtures-manifest-1"
MANIFEST_NAME = "MANIFEST.json"
REPORTS_ROOT = Path("evals/reports")
FIXTURES_ROOT = Path("evals/fixtures")
# The files a published report holds, and nothing else.
REPORT_FILES = ("run.json", "scores.csv", "summary.json", "summary.md")
# What a graded run directory must hold before it can be published.
RUN_FILES = ("summary.json", "summary.md", "run.json", "cases.jsonl")
SCORES_COLUMNS = (
    "case_id",
    "split",
    "rendering",
    "base_case",
    "status",
    "correct",
    "wrong_count",
    "silent",
    "failure_tags",
    "attempts",
    "cost_usd",
    "latency_ms",
    "model_returned",
    "render_hazards",
)
# The per-case table of a decision run: the label, both views of the decision (the final one and
# the model alone), who decided, and what the case cost.
DECISION_SCORES_COLUMNS = (
    "case_id",
    "expected",
    "decision",
    "correct",
    "model_decision_correct",
    "decided_by",
    "guard_overridden",
    "recipient_guard_overridden",
    "steps",
    "cost_usd",
    "latency_ms",
)
# A cache key is a SHA-256 hex digest; anything else is never used as a file name.
KEY_RE = re.compile(r"[0-9a-f]{64}", re.ASCII)
NAME_RE = re.compile(r"[a-z0-9][a-z0-9.-]*", re.ASCII)


class PublishRefusal(ValueError):
    """A publish the tool refuses to do, with nothing written."""


def _flag(value: bool | None) -> str:
    return "" if value is None else ("true" if value else "false")


def _joined(values: Any) -> str:
    items = values if isinstance(values, list) else []
    return ";".join(sorted({str(item) for item in items}))


def _text(value: Any, column: str, case_id: str) -> str:
    """A string cell as it is; a null as an empty cell; a number is refused for ``cost_usd``.

    Money stays the decimal string the summary holds (``0.00510000`` stays ``0.00510000``), never
    through a float.
    """
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    raise PublishRefusal(f"summary case {case_id}: {column} is not a string or null")


def _integer(value: Any, column: str, case_id: str) -> str:
    if value is None:
        return ""
    if isinstance(value, int) and not isinstance(value, bool):
        return str(value)
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    raise PublishRefusal(f"summary case {case_id}: {column} is not an integer or null")


def score_row(case: dict[str, Any]) -> list[str]:
    """One ``scores.csv`` row of one graded case, in ``SCORES_COLUMNS`` order."""
    case_id = str(case["case_id"])
    wrong = case.get("wrong")
    wrong_count = len(wrong) if isinstance(wrong, list) else 0
    correct = case.get("correct")
    silent = case.get("status") == "success" and wrong_count > 0
    return [
        case_id,
        _text(case.get("split"), "split", case_id),
        _text(case.get("rendering"), "rendering", case_id),
        _text(case.get("base_case"), "base_case", case_id),
        _text(case.get("status"), "status", case_id),
        _flag(correct if isinstance(correct, bool) else None),
        str(wrong_count),
        _flag(silent),
        _joined(case.get("failure_tags")),
        _integer(case.get("attempt_count"), "attempts", case_id),
        _text(case.get("cost_usd"), "cost_usd", case_id),
        _integer(case.get("latency_ms"), "latency_ms", case_id),
        _text(case.get("model_returned"), "model_returned", case_id),
        _joined(case.get("render_hazards")),
    ]


def is_decision_summary(summary: dict[str, Any]) -> bool:
    """Whether ``summary`` is the summary of a decision run (``decision-summary-1``)."""
    return summary.get("summary_version") == DECISION_SUMMARY_VERSION


def decision_score_row(case: dict[str, Any]) -> list[str]:
    """One ``scores.csv`` row of one graded decision case, in ``DECISION_SCORES_COLUMNS`` order."""
    case_id = str(case["case_id"])

    def flag(key: str) -> str:
        value = case.get(key)
        return _flag(value if isinstance(value, bool) else None)

    return [
        case_id,
        _text(case.get("expected_decision"), "expected", case_id),
        _text(case.get("decision"), "decision", case_id),
        flag("decision_correct"),
        flag("model_decision_correct"),
        _text(case.get("decided_by"), "decided_by", case_id),
        flag("guard_overridden"),
        flag("recipient_guard_overridden"),
        _integer(case.get("steps"), "steps", case_id),
        _text(case.get("cost_usd"), "cost_usd", case_id),
        _integer(case.get("latency_ms"), "latency_ms", case_id),
    ]


def write_scores_csv(summary: dict[str, Any], path: Path) -> int:
    """Write ``scores.csv``: one header row and one row per entry of ``summary.cases``.

    Rows follow the order of ``summary.cases`` (the grader sorts them by case id). LF line endings.
    A decision summary gets ``DECISION_SCORES_COLUMNS``, any other ``SCORES_COLUMNS``. Returns the
    number of case rows.
    """
    cases = summary.get("cases")
    if not isinstance(cases, list):
        raise PublishRefusal("summary.json has no cases list")
    decision = is_decision_summary(summary)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(DECISION_SCORES_COLUMNS if decision else SCORES_COLUMNS)
        for case in cases:
            writer.writerow(decision_score_row(case) if decision else score_row(case))
    return len(cases)


def _attempt_keys(record: dict[str, Any], *, decision: bool = False) -> tuple[list[str], bool]:
    """The cache keys of one record's model calls, and whether any answer has no key to replay.

    An extraction record's calls are ``response.attempts``, a decision record's are
    ``response.steps`` (one per model call of the agent loop).
    """
    response = record.get("response")
    member = "steps" if decision else "attempts"
    attempts = response.get(member) if isinstance(response, dict) else None
    if record.get("status") != "completed" or not isinstance(attempts, list):
        return [], True
    keys: list[str] = []
    unkeyed = False
    for attempt in attempts:
        cache = attempt.get("cache") if isinstance(attempt, dict) else None
        key = cache.get("key") if isinstance(cache, dict) else None
        if isinstance(key, str):
            keys.append(key)
        else:
            unkeyed = True
    return keys, unkeyed


def collect_keys(
    cases_path: Path, *, decision: bool = False
) -> tuple[dict[str, list[str]], list[str]]:
    """The cache keys a run's attempts (a decision run's steps) reference, with the cases that
    used each, and the cases that cannot be replayed (a record that is not completed, or a call
    with no cache key)."""
    cases_by_key: dict[str, set[str]] = {}
    without_answer: set[str] = set()
    for number, line in enumerate(cases_path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except ValueError as exc:
            raise PublishRefusal(f"{cases_path}: line {number} is not JSON ({exc})") from exc
        if not isinstance(record, dict) or not isinstance(record.get("case_id"), str):
            raise PublishRefusal(f"{cases_path}: line {number} is not a run record")
        keys, unkeyed = _attempt_keys(record, decision=decision)
        if unkeyed:
            without_answer.add(record["case_id"])
        for key in keys:
            if KEY_RE.fullmatch(key) is None:
                raise PublishRefusal(
                    f"{cases_path}: line {number} has a cache key {key!r} that "
                    "is not 64 lowercase hex characters"
                )
            cases_by_key.setdefault(key, set()).add(record["case_id"])
    return {key: sorted(ids) for key, ids in cases_by_key.items()}, sorted(without_answer)


def _json_text(value: Any) -> str:
    return json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False) + "\n"


def verify_fixtures(fixtures_dir: Path) -> list[str]:
    """Problems with an exported fixtures directory, one per line; ``[]`` when it is intact.

    Reports a missing or unparsable ``MANIFEST.json``, a key that is not 64 lowercase hex, a
    missing entry file, an entry whose SHA-256 differs from the manifest and any extra file.
    """
    manifest_path = fixtures_dir / MANIFEST_NAME
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return [f"{manifest_path}: missing or not readable JSON ({exc})"]
    entries = manifest.get("entries") if isinstance(manifest, dict) else None
    if not isinstance(entries, dict):
        return [f"{manifest_path}: no entries object"]
    problems: list[str] = []
    expected = {MANIFEST_NAME}
    for key in sorted(entries):
        if KEY_RE.fullmatch(key) is None:
            problems.append(f"key {key!r} is not 64 lowercase hex characters")
            continue
        expected.add(f"{key}.json")
        path = fixtures_dir / f"{key}.json"
        if not path.is_file():
            problems.append(f"missing entry {key}")
            continue
        recorded = entries[key].get("sha256") if isinstance(entries[key], dict) else None
        if hashlib.sha256(path.read_bytes()).hexdigest() != recorded:
            problems.append(f"sha256 mismatch for key {key}")
    problems.extend(
        f"extra file {path.name}"
        for path in sorted(fixtures_dir.iterdir())
        if path.name not in expected
    )
    return problems


def _git_head() -> str:
    try:
        done = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=Path(__file__).resolve().parent,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return done.stdout.strip() if done.returncode == 0 else ""


def _entry_version(key: str, data: bytes) -> str:
    try:
        entry = json.loads(data)
    except ValueError as exc:
        raise PublishRefusal(f"cache entry {key} is not JSON ({exc})") from exc
    version = entry.get("entry_version") if isinstance(entry, dict) else None
    if not isinstance(version, str):
        raise PublishRefusal(f"cache entry {key} has no entry_version")
    return version


def publish_run(
    run_dir: Path,
    name: str,
    cache_dir: Path,
    reports_root: Path = REPORTS_ROOT,
    fixtures_root: Path = FIXTURES_ROOT,
) -> dict[str, Any]:
    """Publish the graded run in ``run_dir`` as ``name`` with the cache entries it used.

    Raises ``PublishRefusal`` before writing anything for a name outside ``[a-z0-9][a-z0-9.-]*``,
    a run without ``summary.json``, ``summary.md``, ``run.json`` or ``cases.jsonl``, an existing
    ``<reports_root>/<name>`` or ``<fixtures_root>/<name>``, and a referenced cache entry that is
    missing from ``cache_dir`` (the message names the key). Both directories are built under
    temporary names and renamed into place; any failure removes whatever was created.
    """
    if NAME_RE.fullmatch(name) is None:
        raise PublishRefusal(f"name {name!r} must match [a-z0-9][a-z0-9.-]*")
    for required in RUN_FILES:
        if not (run_dir / required).is_file():
            raise PublishRefusal(f"{run_dir / required} not found: grade the run first")
    report_dir, fixtures_dir = reports_root / name, fixtures_root / name
    for target in (report_dir, fixtures_dir):
        if target.exists() or target.is_symlink():
            raise PublishRefusal(
                f"{target} already exists: a published directory is never rewritten"
            )
    try:
        summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise PublishRefusal(f"{run_dir / 'summary.json'} is not readable JSON ({exc})") from exc
    if not isinstance(summary, dict) or not isinstance(summary.get("cases"), list):
        raise PublishRefusal(f"{run_dir / 'summary.json'} has no cases list")

    cases_by_key, without_answer = collect_keys(
        run_dir / "cases.jsonl", decision=is_decision_summary(summary)
    )
    entries: dict[str, bytes] = {}
    for key in sorted(cases_by_key):
        source = cache_dir / f"{key}.json"
        if not source.is_file():
            raise PublishRefusal(f"cache entry {key} not found in {cache_dir}")
        entries[key] = source.read_bytes()
    versions = sorted({_entry_version(key, data) for key, data in entries.items()})
    manifest = {
        "manifest_version": MANIFEST_VERSION,
        "run": name,
        "run_id": summary.get("run_id"),
        "recorded_at_commit": _git_head(),
        "entry_versions": versions,
        "entries": {
            key: {"sha256": hashlib.sha256(data).hexdigest(), "cases": cases_by_key[key]}
            for key, data in entries.items()
        },
        "cases_without_answer": without_answer,
    }

    suffix = secrets.token_hex(4)
    tmp_report = reports_root / f".tmp-{name}-{suffix}"
    tmp_fixtures = fixtures_root / f".tmp-{name}-{suffix}"
    placed: list[Path] = []
    try:
        reports_root.mkdir(parents=True, exist_ok=True)
        fixtures_root.mkdir(parents=True, exist_ok=True)
        tmp_report.mkdir()
        tmp_fixtures.mkdir()
        for copied in ("summary.json", "summary.md", "run.json"):
            shutil.copyfile(run_dir / copied, tmp_report / copied)
        write_scores_csv(summary, tmp_report / "scores.csv")
        for key, data in entries.items():
            (tmp_fixtures / f"{key}.json").write_bytes(data)
        (tmp_fixtures / MANIFEST_NAME).write_text(_json_text(manifest), encoding="utf-8")
        tmp_report.rename(report_dir)
        placed.append(report_dir)
        tmp_fixtures.rename(fixtures_dir)
        placed.append(fixtures_dir)
    except BaseException:
        for leftover in (tmp_report, tmp_fixtures, *placed):
            shutil.rmtree(leftover, ignore_errors=True)
        raise
    return {
        "name": name,
        "report_dir": report_dir,
        "fixtures_dir": fixtures_dir,
        "cases": len(summary["cases"]),
        "entries": len(entries),
        "cases_without_answer": without_answer,
    }
