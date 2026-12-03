"""The PR gate: an exact baseline over the replayed CI subset (CI-02, D-08 to D-10, D-55).

``gate-baseline-1`` is a committed JSON file written only by :func:`init_baseline` and
:func:`update_baseline` (through the ``carimbo-evals gate`` commands). It names the published
report and fixtures the CI subset replays from, the identity a replay must share with them, the
case ids, the declared exclusions with their reasons, and the metrics: the integer
:func:`~carimbo_evals.replay.score_projection` of a complete replay summary, or ``null`` between
``init`` and ``update``.

:func:`check_baseline` is equality and nothing else. A cache miss, an incomplete replay, an
identity difference, a case set that is not the baseline's, a metric that differs or a case whose
flag flipped is a violation, and so is an improvement: an intended change updates the baseline in
the same pull request. No float, rate, interval, cost or latency is compared (the projection holds
none), and nothing here accepts a waiver, a skip or a tolerance.
"""

from __future__ import annotations

import json
import os
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from carimbo_evals.publish import verify_fixtures
from carimbo_evals.replay import (
    projection_differences,
    projection_shape_problem,
    score_projection,
)
from carimbo_evals.runner import read_ci_subset
from carimbo_evals.summary import EXCLUDED_STATUSES

BASELINE_VERSION = "gate-baseline-1"
DEFAULT_BASELINE = Path("evals/gate/ci-subset.json")
# The configuration values a replay must share with the published run. Cache modes and pricing
# versions are left out on purpose: a replay is read-only by construction and costs nothing.
IDENTITY_CONFIG_KEYS = (
    "models_requested",
    "prompt_versions",
    "max_repairs",
    "efforts",
    "max_tokens",
    "schema_sha256s",
    "replicate_salts",
    "access_key_barcodes",
)
RE_RECORD = (
    "re-record the answers: run the cases with just eval-run, publish the run with "
    "carimbo-evals publish, rebuild the baseline with carimbo-evals gate init, replay it and "
    "run just replay-gate update; commit the report, the fixtures and the baseline together. "
    "There is no waiver or skip"
)
INTENDED_CHANGE = (
    "if the change is intended, run just replay-gate update and commit the baseline in this pull "
    "request"
)


class GateRefusal(ValueError):
    """An input the gate cannot use: a missing or foreign baseline or summary, a metric-less
    baseline, an ``init`` or ``update`` it will not perform. Nothing is written."""


def _is_text(value: Any) -> bool:
    return isinstance(value, str)


def _as_baseline(line: str) -> str:
    """A projection difference worded for the gate: the expected side is the baseline."""
    return (
        line.replace(": expected ", ": baseline ", 1)
        .replace("not in the published summary, present in the replay", "not in the baseline")
        .replace(
            "in the published summary, absent from the replay", "in the baseline, not replayed"
        )
    )


def _repo_path(path: Path) -> str:
    """``path`` relative to the working directory when it is inside it, absolute otherwise."""
    resolved = path.resolve()
    try:
        return resolved.relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        return resolved.as_posix()


def read_summary(path: Path) -> dict[str, Any]:
    """The ``summary.json`` of a run directory, or of a file given directly, shape-checked."""
    target = path / "summary.json" if path.is_dir() else path
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError) as exc:
        raise GateRefusal(f"{target} is missing or not readable JSON ({exc})") from exc
    problem = _summary_problem(data)
    if problem is not None:
        raise GateRefusal(f"{target} is not a graded extraction summary: {problem}")
    return data  # type: ignore[no-any-return]


def _summary_problem(summary: Any) -> str | None:
    if not isinstance(summary, dict):
        return "not a JSON object"
    cases = summary.get("cases")
    if not isinstance(cases, list) or not all(
        isinstance(case, dict) and _is_text(case.get("case_id")) for case in cases
    ):
        return "no cases list"
    for key in ("counts", "dataset", "config"):
        if not isinstance(summary.get(key), dict):
            return f"no {key} object"
    return projection_shape_problem(summary)


def _require_summary(summary: Any) -> None:
    problem = _summary_problem(summary)
    if problem is not None:
        raise GateRefusal(f"the replay summary is not a graded extraction summary: {problem}")


def summary_identity(summary: dict[str, Any]) -> dict[str, Any]:
    """What a replay summary must share with the baseline: dataset, grader, tags, tolerance and
    the run configuration."""
    dataset, config = summary["dataset"], summary["config"]
    return {
        "manifest_sha256": dataset.get("manifest_sha256"),
        "dataset_version": dataset.get("version"),
        "grader_version": summary.get("grader_version"),
        "tags_version": summary.get("tags_version"),
        "tolerance": summary.get("tolerance"),
        "config": {
            key: config[key] if isinstance(config.get(key), list) else []
            for key in IDENTITY_CONFIG_KEYS
        },
    }


def _graded_statuses(summary: dict[str, Any]) -> dict[str, str]:
    return {str(case["case_id"]): str(case.get("status")) for case in summary["cases"]}


def init_baseline(
    report_dir: Path, fixtures_dir: Path, cases_dir: Path, excludes: tuple[str, ...]
) -> dict[str, Any]:
    """A baseline for the manifest's CI subset, taken from a published report, metrics ``null``.

    Refuses fixtures that fail verification, a cases directory with no ``ci_subset``, an exclusion
    that is not a subset case, and a subset case the source summary did not grade or ended as
    ``infrastructure_failure`` or ``harness_error`` unless it is excluded (D-10): a case with no
    answer to replay is a declared exclusion, never a manifest edit. Each exclusion's reason names
    the source status, or says the case was not run in the source run.
    """
    summary = read_summary(report_dir)
    problems = verify_fixtures(fixtures_dir)
    if problems:
        raise GateRefusal(f"fixtures {fixtures_dir} failed verification: " + "; ".join(problems))
    subset = sorted(set(read_ci_subset(cases_dir)))
    if not subset:
        raise GateRefusal(f"{cases_dir / 'manifest.json'} has no ci_subset")
    declared = set(excludes)
    outside = sorted(declared - set(subset))
    if outside:
        raise GateRefusal(f"--exclude names case(s) outside the CI subset: {', '.join(outside)}")
    statuses = _graded_statuses(summary)
    exclusions: list[dict[str, str]] = []
    unanswered: list[str] = []
    for case_id in subset:
        status = statuses.get(case_id)
        if case_id in declared:
            reason = "not run in the source run" if status is None else f"source status {status}"
            exclusions.append({"case_id": case_id, "reason": reason})
        elif status is None:
            unanswered.append(f"{case_id} (not run in the source run)")
        elif status in EXCLUDED_STATUSES:
            unanswered.append(f"{case_id} (source status {status})")
    if unanswered:
        raise GateRefusal(
            f"CI subset case(s) with no answer in {report_dir}: {', '.join(unanswered)}; "
            "declare each with --exclude or publish a run that answered it"
        )
    return {
        "baseline_version": BASELINE_VERSION,
        "source": _repo_path(report_dir),
        "fixtures": _repo_path(fixtures_dir),
        "identity": summary_identity(summary),
        "cases": subset,
        "declared_exclusions": exclusions,
        "metrics": None,
    }


def exclusion_ids(baseline: dict[str, Any]) -> list[str]:
    return [str(entry["case_id"]) for entry in baseline["declared_exclusions"]]


def exclusions_line(ids: Iterable[str]) -> str:
    """The first line of every gate run (D-10): how many cases are declared out, and which."""
    listed = sorted(ids)
    suffix = f" ({', '.join(listed)})" if listed else ""
    return f"gate: declared exclusions: {len(listed)}{suffix}"


def expected_case_ids(baseline: dict[str, Any]) -> list[str]:
    """The cases a replay must grade: the baseline's cases minus its declared exclusions."""
    excluded = set(exclusion_ids(baseline))
    return [case_id for case_id in baseline["cases"] if case_id not in excluded]


def _incomplete_violations(summary: dict[str, Any]) -> list[str]:
    detail = summary.get("incomplete_detail")
    detail = detail if isinstance(detail, dict) else {}
    misses = detail.get("cache_miss")
    if isinstance(misses, int) and not isinstance(misses, bool) and misses > 0:
        return [
            f"the replay had {misses} cache miss(es): a fixtures entry is missing for a replayed "
            f"request and the gate never calls a provider; {RE_RECORD}"
        ]
    if summary.get("incomplete") is not False:
        parts = ", ".join(
            f"{key} {detail[key]}"
            for key in (
                "infrastructure_failure",
                "harness_error",
                "cases_not_run",
                "stopped_reason",
            )
            if detail.get(key) not in (None, 0)
        )
        return [f"the replay is incomplete ({parts or 'no detail'}); {RE_RECORD}"]
    return []


def _identity_violations(baseline: dict[str, Any], summary: dict[str, Any]) -> list[str]:
    found = projection_differences(
        {"identity": baseline["identity"]}, {"identity": summary_identity(summary)}
    )
    return [_as_baseline(line) for line in found]


def _case_set_violations(baseline: dict[str, Any], summary: dict[str, Any]) -> list[str]:
    expected, actual = set(expected_case_ids(baseline)), set(_graded_statuses(summary))
    missing, extra = sorted(expected - actual), sorted(actual - expected)
    if not missing and not extra:
        return []
    parts = []
    if missing:
        parts.append(f"not replayed: {', '.join(missing)}")
    if extra:
        parts.append(f"not in the baseline: {', '.join(extra)}")
    return [f"case set differs from the baseline minus its exclusions ({'; '.join(parts)})"]


def _before_metrics(baseline: dict[str, Any], summary: dict[str, Any]) -> list[str]:
    return [
        *_incomplete_violations(summary),
        *_identity_violations(baseline, summary),
        *_case_set_violations(baseline, summary),
    ]


def check_baseline(baseline: dict[str, Any], summary: dict[str, Any]) -> list[str]:
    """Every way ``summary`` differs from ``baseline``, one line each; ``[]`` is a pass.

    Order: cache miss and incomplete (with the re-record path), identity, case set, then the
    metrics, including each case's status and correct flag. Raises :class:`GateRefusal` when the
    baseline holds no metrics yet or ``summary`` is not a graded extraction summary.
    """
    _require_summary(summary)
    if baseline.get("metrics") is None:
        raise GateRefusal(
            "the baseline holds no metrics yet: replay it and run gate update (just replay-gate "
            "update) before gate check"
        )
    violations = _before_metrics(baseline, summary)
    violations.extend(
        _as_baseline(line)
        for line in projection_differences(baseline["metrics"], score_projection(summary))
    )
    return violations


def update_baseline(baseline: dict[str, Any], summary: dict[str, Any]) -> dict[str, Any]:
    """``baseline`` with its metrics set from a complete replay of its own cases.

    Refuses a summary that is incomplete, has a cache miss, or whose identity or case set differs
    from the baseline's: the baseline records what the committed fixtures produce, nothing else.
    """
    _require_summary(summary)
    problems = _before_metrics(baseline, summary)
    if problems:
        raise GateRefusal("; ".join(problems))
    return {**baseline, "metrics": score_projection(summary)}


def render_lines(baseline: dict[str, Any], violations: list[str]) -> list[str]:
    """The lines a ``gate check`` prints after the exclusions line."""
    count = len(expected_case_ids(baseline))
    if not violations:
        return [f"gate: OK: {count} cases equal {BASELINE_VERSION}"]
    return [
        f"gate: FAILED: {len(violations)} difference(s) from {BASELINE_VERSION} over {count} cases",
        *(f"  - {violation}" for violation in violations),
        f"gate: {INTENDED_CHANGE}",
    ]


def write_baseline(path: Path, baseline: dict[str, Any]) -> None:
    """Write sorted keys, two-space indent, LF and one trailing newline, replacing atomically."""
    text = json.dumps(baseline, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.tmp")
    temporary.write_bytes(text.encode("utf-8"))
    os.replace(temporary, path)


def load_baseline(path: Path) -> dict[str, Any]:
    """The baseline at ``path``, or :class:`GateRefusal` when it is missing, not JSON, not
    ``gate-baseline-1`` or malformed. ``metrics`` may still be ``None``."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise GateRefusal(
            f"{path} is missing or not readable ({exc}); create it with carimbo-evals gate init"
        ) from exc
    except (ValueError, RecursionError) as exc:
        raise GateRefusal(f"{path} is not valid JSON ({exc})") from exc
    if not isinstance(data, dict) or data.get("baseline_version") != BASELINE_VERSION:
        raise GateRefusal(f"{path} is not a {BASELINE_VERSION} file")
    problem = _baseline_problem(data)
    if problem is not None:
        raise GateRefusal(f"{path} is malformed: {problem}")
    return data


def _baseline_problem(data: dict[str, Any]) -> str | None:
    for key in ("source", "fixtures"):
        if not _is_text(data.get(key)):
            return f"{key} is not a path"
    if not isinstance(data.get("identity"), dict):
        return "identity is not an object"
    cases = data.get("cases")
    if not isinstance(cases, list) or not cases or not all(_is_text(case) for case in cases):
        return "cases is not a non-empty list of ids"
    exclusions = data.get("declared_exclusions")
    if not isinstance(exclusions, list) or not all(
        isinstance(entry, dict) and entry.get("case_id") in cases and _is_text(entry.get("reason"))
        for entry in exclusions
    ):
        return "declared_exclusions is not a list of {case_id, reason} naming baseline cases"
    metrics = data.get("metrics")
    if metrics is not None and not isinstance(metrics, dict):
        return "metrics is neither null nor an object"
    return None
