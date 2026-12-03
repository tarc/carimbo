"""``carimbo-evals gate``: the exact integer baseline over the replayed CI subset (CI-02, D-08).

Offline: summaries are small dicts, the fixtures directory holds an empty manifest and the cases
directory a manifest with a ``ci_subset`` list. The same gate over real HTTP is in
``test_e2e_replay.py``.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest
import typer.main
from typer.testing import CliRunner

from carimbo_evals import gate
from carimbo_evals.cli import app
from carimbo_evals.gate import (
    BASELINE_VERSION,
    GateRefusal,
    check_baseline,
    init_baseline,
    update_baseline,
)
from carimbo_evals.replay import score_projection

IDS = [f"nfe-{n:04d}" for n in range(1, 21)]
IDENTITY_CONFIG = {
    "models_requested": ["claude-haiku-5-5"],
    "prompt_versions": ["extract-003"],
    "max_repairs": ["2"],
    "efforts": ["medium"],
    "max_tokens": ["32000"],
    "schema_sha256s": ["a" * 64],
    "replicate_salts": [],
    "cache_modes": ["read_write"],
    "pricing_versions": ["anthropic-2026-11-01"],
}


def _case(case_id: str, status: str = "success", correct: bool | None = True) -> dict[str, Any]:
    return {"case_id": case_id, "status": status, "correct": correct, "wrong": []}


def _summary(
    ids: list[str] | None = None,
    *,
    statuses: dict[str, str] | None = None,
    cache_miss: int = 0,
    incomplete: bool = False,
    **overrides: Any,
) -> dict[str, Any]:
    chosen = IDS if ids is None else ids
    statuses = statuses or {}
    cases = []
    for case_id in chosen:
        status = statuses.get(case_id, "success")
        excluded = status in ("infrastructure_failure", "harness_error")
        cases.append(_case(case_id, status, None if excluded else status == "success"))
    counts = {
        "success": sum(case["status"] == "success" for case in cases),
        "validation_failed": 0,
        "refused": sum(case["status"] == "refused" for case in cases),
        "truncated": 0,
        "schema_invalid": 0,
        "infrastructure_failure": sum(case["status"] == "infrastructure_failure" for case in cases),
        "harness_error": 0,
        "total": len(cases),
    }
    detail: dict[str, Any] = {"infrastructure_failure": counts["infrastructure_failure"]}
    if cache_miss:
        detail["cache_miss"] = cache_miss
    summary: dict[str, Any] = {
        "run_id": "run",
        "grader_version": "grader-003",
        "tags_version": "tags-001",
        "tolerance": "0.01",
        "dataset": {"manifest_sha256": "b" * 64, "name": "dataset", "version": "dataset-001"},
        "config": copy.deepcopy(IDENTITY_CONFIG),
        "counts": counts,
        "headline": {"dev": {"text": {"cases": 20, "invoices": 20, "excluded": 0, "correct": 19}}},
        "field_accuracy": {"issuer.cnpj": {"correct": 19, "n": 20}},
        "items": {"overall": {"matched": 40, "predicted_rows": 41, "true_rows": 40}},
        "silent_errors": {"overall": {"silent": 0, "payment": 0, "other": 0}},
        "failure_tags": {"counts": {"wrong_total": 1}},
        "cases": cases,
        "incomplete": incomplete or bool(cache_miss),
        "incomplete_detail": detail,
    }
    summary.update(overrides)
    return summary


@pytest.fixture
def sources(tmp_path: Path) -> dict[str, Path]:
    """A published-looking report, an empty fixtures set and a cases directory with a subset."""
    report = tmp_path / "reports" / "scripted"
    report.mkdir(parents=True)
    fixtures = tmp_path / "fixtures" / "scripted"
    fixtures.mkdir(parents=True)
    (fixtures / "MANIFEST.json").write_text(json.dumps({"entries": {}}), encoding="utf-8")
    cases = tmp_path / "cases"
    cases.mkdir()
    (cases / "manifest.json").write_text(json.dumps({"ci_subset": IDS}), encoding="utf-8")
    return {"report": report, "fixtures": fixtures, "cases": cases, "root": tmp_path}


def _write_summary(report: Path, summary: dict[str, Any]) -> None:
    (report / "summary.json").write_text(json.dumps(summary), encoding="utf-8")


def _init(sources: dict[str, Path], summary: dict[str, Any], *excludes: str) -> dict[str, Any]:
    _write_summary(sources["report"], summary)
    return init_baseline(sources["report"], sources["fixtures"], sources["cases"], tuple(excludes))


def _ready(sources: dict[str, Path]) -> tuple[dict[str, Any], dict[str, Any]]:
    """A baseline with metrics, and the replay summary they came from."""
    summary = _summary()
    baseline = update_baseline(_init(sources, summary), summary)
    return baseline, summary


# --- init ------------------------------------------------------------------------------------


def test_init_names_the_source_the_identity_the_subset_and_leaves_metrics_null(
    sources: dict[str, Path],
) -> None:
    baseline = _init(sources, _summary())
    assert baseline["baseline_version"] == BASELINE_VERSION == "gate-baseline-1"
    assert baseline["cases"] == sorted(IDS)
    assert baseline["declared_exclusions"] == []
    assert baseline["metrics"] is None
    assert baseline["source"].endswith("reports/scripted")
    assert baseline["fixtures"].endswith("fixtures/scripted")
    identity = baseline["identity"]
    assert identity["manifest_sha256"] == "b" * 64
    assert identity["dataset_version"] == "dataset-001"
    assert identity["grader_version"] == "grader-003"
    assert identity["tags_version"] == "tags-001"
    assert identity["tolerance"] == "0.01"
    assert identity["config"]["efforts"] == ["medium"]
    assert identity["config"]["max_tokens"] == ["32000"]
    assert identity["config"]["schema_sha256s"] == ["a" * 64]
    assert "cache_modes" not in identity["config"]
    assert "pricing_versions" not in identity["config"]


def test_init_takes_the_exclusion_reasons_from_the_source_summary(
    sources: dict[str, Path],
) -> None:
    ids_without_last = IDS[:-1]
    summary = _summary(ids_without_last, statuses={IDS[0]: "infrastructure_failure"})
    baseline = _init(sources, summary, IDS[0], IDS[-1])
    assert baseline["declared_exclusions"] == [
        {"case_id": IDS[0], "reason": "source status infrastructure_failure"},
        {"case_id": IDS[-1], "reason": "not run in the source run"},
    ]


def test_init_refuses_an_exclusion_outside_the_subset(sources: dict[str, Path]) -> None:
    with pytest.raises(GateRefusal, match="nfe-9999"):
        _init(sources, _summary(), "nfe-9999")


def test_init_refuses_a_subset_case_the_source_did_not_grade_unless_it_is_excluded(
    sources: dict[str, Path],
) -> None:
    summary = _summary(IDS[:-1])
    with pytest.raises(GateRefusal, match=IDS[-1]):
        _init(sources, summary)
    assert _init(sources, summary, IDS[-1])["declared_exclusions"][0]["case_id"] == IDS[-1]


def test_init_refuses_a_failed_source_case_that_is_not_excluded(sources: dict[str, Path]) -> None:
    with pytest.raises(GateRefusal, match=IDS[0]):
        _init(sources, _summary(statuses={IDS[0]: "infrastructure_failure"}))


def test_init_refuses_fixtures_that_fail_verification(sources: dict[str, Path]) -> None:
    (sources["fixtures"] / "MANIFEST.json").unlink()
    with pytest.raises(GateRefusal, match="MANIFEST"):
        _init(sources, _summary())


def test_init_refuses_a_cases_directory_without_a_subset(sources: dict[str, Path]) -> None:
    (sources["cases"] / "manifest.json").write_text("{}", encoding="utf-8")
    with pytest.raises(GateRefusal, match="ci_subset"):
        _init(sources, _summary())


# --- update ----------------------------------------------------------------------------------


def test_update_fills_the_metrics_with_the_score_projection(sources: dict[str, Path]) -> None:
    summary = _summary()
    baseline = update_baseline(_init(sources, summary), summary)
    assert baseline["metrics"] == score_projection(summary)
    assert baseline["metrics"]["counts"]["success"] == 20


@pytest.mark.parametrize(
    ("summary", "needle"),
    [
        (_summary(cache_miss=1), "cache miss"),
        (_summary(incomplete=True), "incomplete"),
        (_summary(grader_version="grader-004"), "grader_version"),
        (_summary(IDS[:-1]), "case set"),
    ],
    ids=["cache-miss", "incomplete", "identity", "case-set"],
)
def test_update_refuses_a_summary_that_is_not_the_baselines_complete_replay(
    sources: dict[str, Path], summary: dict[str, Any], needle: str
) -> None:
    baseline = _init(sources, _summary())
    with pytest.raises(GateRefusal, match=needle):
        update_baseline(baseline, summary)


MALFORMED_MEMBERS = [
    {"headline": [1]},
    {"field_accuracy": "all"},
    {"items": [{"matched": 1}]},
    {"silent_errors": 3},
    {"failure_tags": [1]},
    {"failure_tags": {"counts": [1]}},
]
MALFORMED_IDS = [
    "headline-list",
    "field-accuracy-string",
    "items-list",
    "silent-errors-number",
    "failure-tags-list",
    "failure-tag-counts-list",
]


@pytest.mark.parametrize("members", MALFORMED_MEMBERS, ids=MALFORMED_IDS)
def test_a_summary_with_a_malformed_projected_member_is_refused_not_a_traceback(
    sources: dict[str, Path], members: dict[str, Any]
) -> None:
    baseline, _ = _ready(sources)
    malformed = _summary(**members)
    with pytest.raises(GateRefusal, match="not an object"):
        check_baseline(baseline, malformed)
    with pytest.raises(GateRefusal, match="not an object"):
        update_baseline(baseline, malformed)
    with pytest.raises(GateRefusal, match="not an object"):
        _init(sources, malformed)
    with pytest.raises(GateRefusal, match="not an object"):
        gate.read_summary(sources["report"])


def test_a_summary_without_the_optional_projected_members_still_projects(
    sources: dict[str, Path],
) -> None:
    older = _summary()
    for key in ("headline", "field_accuracy", "items", "silent_errors", "failure_tags"):
        del older[key]
    baseline = update_baseline(_init(sources, older), older)
    assert check_baseline(baseline, older) == []


@pytest.mark.parametrize("members", MALFORMED_MEMBERS, ids=MALFORMED_IDS)
def test_gate_check_exits_2_on_a_malformed_summary_member(
    tmp_path: Path, sources: dict[str, Path], members: dict[str, Any]
) -> None:
    baseline, _ = _ready(sources)
    path = tmp_path / "ci-subset.json"
    gate.write_baseline(path, baseline)
    _write_summary(tmp_path, _summary(**members))
    done = _invoke("check", "--summary", str(tmp_path / "summary.json"), "--baseline", str(path))
    assert done.exit_code == 2, done.output
    assert "not an object" in done.output
    assert "Traceback" not in done.output


# --- check -----------------------------------------------------------------------------------


def test_check_passes_on_the_summary_the_metrics_came_from(sources: dict[str, Path]) -> None:
    baseline, summary = _ready(sources)
    assert check_baseline(baseline, summary) == []


def test_a_cache_miss_fails_with_the_re_record_path(sources: dict[str, Path]) -> None:
    baseline, _ = _ready(sources)
    missed = _summary(statuses={IDS[0]: "infrastructure_failure"}, cache_miss=1)
    violations = check_baseline(baseline, missed)
    assert violations
    first = violations[0]
    for needle in (
        "just eval-run",
        "carimbo-evals publish",
        "gate init",
        "just replay-gate update",
    ):
        assert needle in first, needle


def test_an_incomplete_replay_without_a_cache_miss_fails_and_names_the_path_too(
    sources: dict[str, Path],
) -> None:
    baseline, _ = _ready(sources)
    violations = check_baseline(baseline, _summary(incomplete=True))
    assert violations
    assert "incomplete" in violations[0]
    assert "just replay-gate update" in violations[0]


@pytest.mark.parametrize(
    ("change", "key"),
    [
        ({"grader_version": "grader-004"}, "grader_version"),
        ({"tags_version": "tags-002"}, "tags_version"),
        ({"tolerance": "0.02"}, "tolerance"),
        ({"dataset": {"manifest_sha256": "c" * 64, "version": "dataset-001"}}, "manifest_sha256"),
    ],
    ids=["grader", "tags", "tolerance", "manifest"],
)
def test_an_identity_difference_fails_naming_the_key(
    sources: dict[str, Path], change: dict[str, Any], key: str
) -> None:
    baseline, summary = _ready(sources)
    violations = check_baseline(baseline, {**summary, **change})
    assert any(key in line for line in violations), violations


@pytest.mark.parametrize(
    "key", ["efforts", "schema_sha256s", "models_requested", "max_repairs", "max_tokens"]
)
def test_a_config_difference_fails_naming_the_key(sources: dict[str, Path], key: str) -> None:
    baseline, summary = _ready(sources)
    changed = copy.deepcopy(summary)
    changed["config"][key] = ["different"]
    violations = check_baseline(baseline, changed)
    assert any(key in line for line in violations), violations


@pytest.mark.parametrize(
    ("baseline_switch", "replay_switch"),
    [(["false"], ["true"]), (["true"], ["false"]), ([], ["true"]), (["true"], [])],
)
def test_a_barcode_switch_that_differs_is_an_identity_violation_naming_the_key(
    sources: dict[str, Path], baseline_switch: list[str], replay_switch: list[str]
) -> None:
    recorded = _summary()
    recorded["config"]["access_key_barcodes"] = baseline_switch
    baseline = update_baseline(_init(sources, recorded), recorded)
    replayed = copy.deepcopy(recorded)
    replayed["config"]["access_key_barcodes"] = replay_switch

    violations = check_baseline(baseline, replayed)

    assert any("access_key_barcodes" in line for line in violations), violations
    assert check_baseline(baseline, recorded) == []


def test_a_replay_at_another_max_tokens_is_an_identity_violation_naming_max_tokens(
    sources: dict[str, Path],
) -> None:
    baseline, summary = _ready(sources)
    changed = copy.deepcopy(summary)
    changed["config"]["max_tokens"] = ["16000"]
    violations = check_baseline(baseline, changed)
    assert any("max_tokens" in line for line in violations), violations


def test_a_summary_without_max_tokens_reads_as_empty_and_matches_a_baseline_of_the_same_run(
    sources: dict[str, Path],
) -> None:
    older = _summary()
    del older["config"]["max_tokens"]
    baseline = update_baseline(_init(sources, older), older)
    assert baseline["identity"]["config"]["max_tokens"] == []
    assert check_baseline(baseline, older) == []


def test_a_config_value_outside_identity_does_not_matter(sources: dict[str, Path]) -> None:
    baseline, summary = _ready(sources)
    changed = copy.deepcopy(summary)
    changed["config"]["cache_modes"] = ["read_only"]
    changed["config"]["pricing_versions"] = ["anthropic-2027-01-01"]
    assert check_baseline(baseline, changed) == []


def test_a_case_set_that_differs_from_the_baseline_fails(sources: dict[str, Path]) -> None:
    baseline, _ = _ready(sources)
    violations = check_baseline(baseline, _summary(IDS[:-1]))
    assert any("case set" in line and IDS[-1] in line for line in violations), violations


def test_the_case_set_is_the_baseline_cases_minus_the_declared_exclusions(
    sources: dict[str, Path],
) -> None:
    source = _summary(statuses={IDS[0]: "infrastructure_failure"})
    baseline = update_baseline(_init(sources, source, IDS[0]), _summary(IDS[1:]))
    assert check_baseline(baseline, _summary(IDS[1:])) == []
    assert any("case set" in line for line in check_baseline(baseline, _summary()))


def test_an_improvement_fails_until_the_baseline_is_updated(sources: dict[str, Path]) -> None:
    weaker = _summary(statuses={IDS[0]: "refused"})
    baseline = update_baseline(_init(sources, weaker), weaker)
    violations = check_baseline(baseline, _summary())
    assert any(IDS[0] in line for line in violations), violations
    assert any("counts.success" in line for line in violations), violations


def test_a_flipped_case_flag_names_the_case(sources: dict[str, Path]) -> None:
    baseline, summary = _ready(sources)
    flipped = copy.deepcopy(baseline)
    flipped["metrics"]["cases"][IDS[1]]["correct"] = False
    violations = check_baseline(flipped, summary)
    assert any(IDS[1] in line and "correct" in line for line in violations), violations


def test_a_metric_difference_prints_the_key_with_the_baseline_and_actual_values(
    sources: dict[str, Path],
) -> None:
    baseline, summary = _ready(sources)
    moved = copy.deepcopy(baseline)
    moved["metrics"]["counts"]["success"] = 19
    violations = check_baseline(moved, summary)
    [line] = [line for line in violations if "counts.success" in line]
    assert "baseline 19" in line
    assert "actual 20" in line


def test_a_float_difference_that_the_projection_does_not_hold_is_not_compared(
    sources: dict[str, Path],
) -> None:
    baseline, summary = _ready(sources)
    changed = copy.deepcopy(summary)
    changed["totals"] = {"cost_usd": "9.99"}
    changed["latency_ms"] = {"p95": 12345}
    changed["headline"]["dev"]["text"]["rate"] = 0.5
    changed["cache"] = {"hit_rate": 0.1}
    assert check_baseline(baseline, changed) == []


def test_the_baseline_holds_no_float(sources: dict[str, Path]) -> None:
    baseline, _ = _ready(sources)

    def walk(value: Any) -> None:
        assert not isinstance(value, float)
        if isinstance(value, dict):
            for child in value.values():
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)

    walk(baseline)


def test_check_refuses_a_baseline_without_metrics(sources: dict[str, Path]) -> None:
    with pytest.raises(GateRefusal, match="gate update"):
        check_baseline(_init(sources, _summary()), _summary())


# --- the file --------------------------------------------------------------------------------


def test_the_writer_dumps_sorted_keys_two_space_indent_lf_and_one_trailing_newline(
    tmp_path: Path, sources: dict[str, Path]
) -> None:
    baseline, _ = _ready(sources)
    path = tmp_path / "gate" / "ci-subset.json"
    gate.write_baseline(path, baseline)
    text = path.read_bytes().decode("utf-8")
    assert text.endswith("}\n") and not text.endswith("\n\n")
    assert "\r" not in text
    assert text == json.dumps(baseline, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    assert gate.load_baseline(path) == baseline


@pytest.mark.parametrize(
    "content",
    [None, "not json", "[]", json.dumps({"baseline_version": "gate-baseline-2"})],
    ids=["missing", "unparsable", "not-an-object", "wrong-version"],
)
def test_load_refuses_a_missing_unparsable_or_foreign_file(
    tmp_path: Path, content: str | None
) -> None:
    path = tmp_path / "ci-subset.json"
    if content is not None:
        path.write_text(content, encoding="utf-8")
    with pytest.raises(GateRefusal):
        gate.load_baseline(path)


# --- the commands ----------------------------------------------------------------------------


def _invoke(*args: str) -> Any:
    return CliRunner().invoke(app, ["gate", *args])


def test_gate_check_prints_the_exclusions_line_first_and_exits_0_on_equality(
    tmp_path: Path, sources: dict[str, Path]
) -> None:
    baseline, summary = _ready(sources)
    path = tmp_path / "ci-subset.json"
    gate.write_baseline(path, baseline)
    _write_summary(tmp_path, summary)
    done = _invoke("check", "--summary", str(tmp_path / "summary.json"), "--baseline", str(path))
    assert done.exit_code == 0, done.output
    lines = done.output.splitlines()
    assert lines[0] == "gate: declared exclusions: 0"
    assert "20 cases" in done.output


def test_gate_check_exits_1_on_a_violation_and_2_on_a_metric_less_baseline(
    tmp_path: Path, sources: dict[str, Path]
) -> None:
    baseline, summary = _ready(sources)
    path = tmp_path / "ci-subset.json"
    gate.write_baseline(path, baseline)
    _write_summary(tmp_path, {**summary, "grader_version": "grader-004"})
    failed = _invoke("check", "--summary", str(tmp_path / "summary.json"), "--baseline", str(path))
    assert failed.exit_code == 1
    assert failed.output.splitlines()[0] == "gate: declared exclusions: 0"
    assert "grader_version" in failed.output
    gate.write_baseline(path, {**baseline, "metrics": None})
    refused = _invoke("check", "--summary", str(tmp_path / "summary.json"), "--baseline", str(path))
    assert refused.exit_code == 2
    assert "gate update" in refused.output


def test_gate_check_exits_2_on_a_missing_baseline_naming_the_file(tmp_path: Path) -> None:
    _write_summary(tmp_path, _summary())
    done = _invoke(
        "check",
        "--summary",
        str(tmp_path / "summary.json"),
        "--baseline",
        str(tmp_path / "ci-subset.json"),
    )
    assert done.exit_code == 2
    assert "ci-subset.json" in done.output


def test_the_exclusions_line_names_the_ids(tmp_path: Path, sources: dict[str, Path]) -> None:
    source = _summary(statuses={IDS[0]: "infrastructure_failure"})
    baseline = update_baseline(_init(sources, source, IDS[0]), _summary(IDS[1:]))
    path = tmp_path / "ci-subset.json"
    gate.write_baseline(path, baseline)
    _write_summary(tmp_path, _summary(IDS[1:]))
    done = _invoke("check", "--summary", str(tmp_path / "summary.json"), "--baseline", str(path))
    assert done.exit_code == 0, done.output
    assert done.output.splitlines()[0] == f"gate: declared exclusions: 1 ({IDS[0]})"


def test_gate_init_and_update_write_the_baseline_and_print_the_exclusions_line_first(
    tmp_path: Path, sources: dict[str, Path]
) -> None:
    _write_summary(sources["report"], _summary())
    path = tmp_path / "gate" / "ci-subset.json"
    init = _invoke(
        "init",
        "--report",
        str(sources["report"]),
        "--fixtures",
        str(sources["fixtures"]),
        "--cases",
        str(sources["cases"]),
        "--baseline",
        str(path),
    )
    assert init.exit_code == 0, init.output
    assert init.output.splitlines()[0] == "gate: declared exclusions: 0"
    assert gate.load_baseline(path)["metrics"] is None
    _write_summary(tmp_path, _summary())
    update = _invoke("update", "--summary", str(tmp_path / "summary.json"), "--baseline", str(path))
    assert update.exit_code == 0, update.output
    assert update.output.splitlines()[0] == "gate: declared exclusions: 0"
    assert gate.load_baseline(path)["metrics"] == score_projection(_summary())


def test_gate_init_refuses_an_exclusion_outside_the_subset_without_writing(
    tmp_path: Path, sources: dict[str, Path]
) -> None:
    _write_summary(sources["report"], _summary())
    path = tmp_path / "ci-subset.json"
    done = _invoke(
        "init",
        "--report",
        str(sources["report"]),
        "--fixtures",
        str(sources["fixtures"]),
        "--cases",
        str(sources["cases"]),
        "--baseline",
        str(path),
        "--exclude",
        "nfe-9999",
    )
    assert done.exit_code == 2
    assert "nfe-9999" in done.output
    assert not path.exists()


def test_gate_update_refuses_a_cache_miss_and_leaves_the_baseline_untouched(
    tmp_path: Path, sources: dict[str, Path]
) -> None:
    baseline, _ = _ready(sources)
    path = tmp_path / "ci-subset.json"
    gate.write_baseline(path, baseline)
    before = path.read_bytes()
    _write_summary(tmp_path, _summary(statuses={IDS[0]: "infrastructure_failure"}, cache_miss=1))
    done = _invoke("update", "--summary", str(tmp_path / "summary.json"), "--baseline", str(path))
    assert done.exit_code == 2
    assert "cache miss" in done.output
    assert path.read_bytes() == before


def test_no_gate_command_has_an_option_that_waives_skips_or_loosens() -> None:
    root = typer.main.get_command(app)
    gate_group = root.commands["gate"]  # type: ignore[attr-defined]
    assert sorted(gate_group.commands) == ["check", "init", "update"]
    names = {
        name
        for command in gate_group.commands.values()
        for parameter in command.params
        for name in (*parameter.opts, parameter.name or "")
    }
    forbidden = ("waive", "skip", "ignore", "allow", "force", "tolerance", "override", "label")
    assert not [name for name in names if any(word in name for word in forbidden)], names
    assert {"--summary", "--baseline", "--report", "--fixtures", "--cases", "--exclude"} <= names


def test_replay_takes_a_baseline_exclusive_with_a_report(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CARIMBO_EVAL_API_KEY", "test-eval-key-do-not-leak-0123456789")
    baseline = str(tmp_path / "b.json")
    both = CliRunner().invoke(app, ["replay", "--baseline", baseline, "--report", str(tmp_path)])
    assert both.exit_code == 2
    assert "exclusive" in both.output
    neither = CliRunner().invoke(app, ["replay"])
    assert neither.exit_code == 2
    assert "--baseline" in neither.output and "--report" in neither.output
    for extra in (["--fixtures", str(tmp_path)], ["--ci-subset"], ["--exclude", "nfe-0001"]):
        mixed = CliRunner().invoke(app, ["replay", "--baseline", baseline, *extra])
        assert mixed.exit_code == 2, extra
        assert extra[0] in mixed.output, extra
