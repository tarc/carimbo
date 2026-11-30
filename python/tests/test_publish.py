"""``carimbo-evals publish``: scores.csv, fixtures, their manifest, refusals, atomic placement."""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from carimbo_evals import publish
from carimbo_evals.cli import _is_published_summary, app
from carimbo_evals.publish import (
    DECISION_SCORES_COLUMNS,
    MANIFEST_NAME,
    SCORES_COLUMNS,
    PublishRefusal,
    publish_run,
    verify_fixtures,
    write_scores_csv,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
KEY_A = "a" * 64
KEY_B = "b" * 64
KEY_C = "c" * 64


def _case(case_id: str, **extra: Any) -> dict[str, Any]:
    case: dict[str, Any] = {
        "case_id": case_id,
        "split": "dev",
        "rendering": "text",
        "base_case": case_id,
        "status": "success",
        "correct": True,
        "wrong": [],
        "failure_tags": [],
        "attempt_count": 1,
        "cost_usd": "0.00510000",
        "latency_ms": 1200,
        "model_returned": "claude-haiku-5-5",
        "render_hazards": [],
    }
    case.update(extra)
    return case


def _entry(key: str) -> bytes:
    entry = {"entry_version": "llm-cache-entry-3", "key": key, "key_fields": {}, "response": {}}
    return (json.dumps(entry, sort_keys=True, indent=2) + "\n").encode()


def _record(case_id: str, keys: list[str | None], status: str = "completed") -> dict[str, Any]:
    attempts = [
        {"index": index, "cache": None if key is None else {"key": key, "status": "hit"}}
        for index, key in enumerate(keys)
    ]
    return {"case_id": case_id, "status": status, "response": {"attempts": attempts}}


def make_run(tmp_path: Path, cases: list[dict[str, Any]] | None = None) -> tuple[Path, Path]:
    """A graded run directory and a cache directory holding the entries its attempts reference."""
    run_dir, cache_dir = tmp_path / "run", tmp_path / "cache"
    run_dir.mkdir()
    cache_dir.mkdir()
    graded = cases if cases is not None else [_case("c-001"), _case("c-002"), _case("c-003")]
    summary = {"run_id": "run-test", "counts": {"total": len(graded)}, "cases": graded}
    (run_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (run_dir / "summary.md").write_text("# summary\n", encoding="utf-8")
    (run_dir / "run.json").write_text(json.dumps({"run_id": "run-test"}), encoding="utf-8")
    records = [
        _record("c-001", [KEY_A]),
        _record("c-002", [KEY_A, KEY_B]),
        _record("c-003", [KEY_C]),
    ]
    (run_dir / "cases.jsonl").write_text(
        "".join(json.dumps(record) + "\n" for record in records), encoding="utf-8"
    )
    for key in (KEY_A, KEY_B, KEY_C):
        (cache_dir / f"{key}.json").write_bytes(_entry(key))
    return run_dir, cache_dir


def roots(tmp_path: Path) -> dict[str, Path]:
    return {"reports_root": tmp_path / "reports", "fixtures_root": tmp_path / "fixtures"}


def _rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


# --- scores.csv ----------------------------------------------------------------------------


def test_scores_csv_has_the_declared_header_and_one_row_per_case_in_summary_order(
    tmp_path: Path,
) -> None:
    cases = [_case("c-001"), _case("c-002"), _case("c-003")]
    path = tmp_path / "scores.csv"
    assert write_scores_csv({"cases": cases}, path) == 3
    text = path.read_text(encoding="utf-8")
    assert text.splitlines()[0] == (
        "case_id,split,rendering,base_case,status,correct,wrong_count,silent,failure_tags,"
        "attempts,cost_usd,latency_ms,model_returned,render_hazards"
    )
    assert tuple(text.splitlines()[0].split(",")) == SCORES_COLUMNS
    assert "\r" not in text
    assert [row["case_id"] for row in _rows(path)] == ["c-001", "c-002", "c-003"]


def test_a_case_with_no_wrong_value_has_wrong_count_zero_and_an_empty_failure_tags_cell(
    tmp_path: Path,
) -> None:
    path = tmp_path / "scores.csv"
    write_scores_csv({"cases": [_case("c-001")]}, path)
    row = _rows(path)[0]
    assert row["wrong_count"] == "0"
    assert row["failure_tags"] == ""
    assert row["silent"] == "false"
    assert row["correct"] == "true"


def test_correct_is_true_false_or_empty_and_silent_only_for_a_success_with_a_wrong_value(
    tmp_path: Path,
) -> None:
    wrong = [{"path": "issuer.name", "tag": "text_wrong"}]
    cases = [
        _case("c-001", correct=False, wrong=wrong),
        _case("c-002", status="validation_failed", correct=False, wrong=wrong),
        _case("c-003", status="infrastructure_failure", correct=None),
    ]
    path = tmp_path / "scores.csv"
    write_scores_csv({"cases": cases}, path)
    first, second, third = _rows(path)
    assert (first["correct"], first["silent"], first["wrong_count"]) == ("false", "true", "1")
    assert (second["correct"], second["silent"]) == ("false", "false")
    assert (third["correct"], third["silent"]) == ("", "false")


def test_failure_tags_and_render_hazards_are_sorted_unique_values_joined_by_semicolons(
    tmp_path: Path,
) -> None:
    case = _case(
        "c-001",
        failure_tags=["text_wrong", "digit_substitution", "text_wrong"],
        render_hazards=["wrapped_description", "clipped_total"],
    )
    path = tmp_path / "scores.csv"
    write_scores_csv({"cases": [case]}, path)
    row = _rows(path)[0]
    assert row["failure_tags"] == "digit_substitution;text_wrong"
    assert row["render_hazards"] == "clipped_total;wrapped_description"


def test_cost_stays_the_summarys_decimal_string_and_a_null_latency_is_an_empty_cell(
    tmp_path: Path,
) -> None:
    case = _case("c-001", cost_usd="0.00510000", latency_ms=None, model_returned=None)
    path = tmp_path / "scores.csv"
    write_scores_csv({"cases": [case]}, path)
    row = _rows(path)[0]
    assert row["cost_usd"] == "0.00510000"
    assert row["latency_ms"] == ""
    assert row["model_returned"] == ""
    assert row["attempts"] == "1"
    assert _rows(path)[0]["latency_ms"] != "1200.0"


def test_a_float_cost_is_refused_rather_than_written(tmp_path: Path) -> None:
    with pytest.raises(PublishRefusal, match="cost_usd"):
        write_scores_csv({"cases": [_case("c-001", cost_usd=0.0051)]}, tmp_path / "scores.csv")


# --- publish -------------------------------------------------------------------------------


def test_publish_writes_exactly_the_report_files_and_never_cases_jsonl(tmp_path: Path) -> None:
    run_dir, cache_dir = make_run(tmp_path)
    result = publish_run(run_dir, "demo", cache_dir, **roots(tmp_path))
    report = tmp_path / "reports" / "demo"
    assert sorted(path.name for path in report.iterdir()) == [
        "run.json",
        "scores.csv",
        "summary.json",
        "summary.md",
    ]
    for name in ("summary.json", "summary.md", "run.json"):
        assert (report / name).read_bytes() == (run_dir / name).read_bytes()
    assert not list((tmp_path / "reports").rglob("cases.jsonl"))
    assert not list((tmp_path / "fixtures").rglob("cases.jsonl"))
    assert len(_rows(report / "scores.csv")) == 3
    assert result["cases"] == 3
    assert result["entries"] == 3


def test_publish_exports_every_referenced_entry_byte_for_byte_with_a_manifest(
    tmp_path: Path,
) -> None:
    run_dir, cache_dir = make_run(tmp_path)
    (cache_dir / ("d" * 64 + ".json")).write_bytes(_entry("d" * 64))  # not referenced
    publish_run(run_dir, "demo", cache_dir, **roots(tmp_path))
    fixtures = tmp_path / "fixtures" / "demo"
    assert sorted(path.name for path in fixtures.iterdir()) == sorted(
        [MANIFEST_NAME, f"{KEY_A}.json", f"{KEY_B}.json", f"{KEY_C}.json"]
    )
    for key in (KEY_A, KEY_B, KEY_C):
        assert (fixtures / f"{key}.json").read_bytes() == (cache_dir / f"{key}.json").read_bytes()
    manifest = json.loads((fixtures / MANIFEST_NAME).read_text(encoding="utf-8"))
    assert manifest["manifest_version"] == "fixtures-manifest-1"
    assert manifest["run"] == "demo"
    assert manifest["run_id"] == "run-test"
    assert manifest["entry_versions"] == ["llm-cache-entry-3"]
    assert manifest["cases_without_answer"] == []
    assert manifest["entries"][KEY_A] == {
        "sha256": hashlib.sha256(_entry(KEY_A)).hexdigest(),
        "cases": ["c-001", "c-002"],
    }
    assert set(manifest) == {
        "manifest_version",
        "run",
        "run_id",
        "recorded_at_commit",
        "entry_versions",
        "entries",
        "cases_without_answer",
    }


def test_the_manifest_has_sorted_keys_two_space_indent_lf_and_one_trailing_newline(
    tmp_path: Path,
) -> None:
    run_dir, cache_dir = make_run(tmp_path)
    publish_run(run_dir, "demo", cache_dir, **roots(tmp_path))
    raw = (tmp_path / "fixtures" / "demo" / MANIFEST_NAME).read_bytes()
    parsed = json.loads(raw)
    assert raw == (json.dumps(parsed, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode()
    assert b"\r" not in raw
    assert raw.endswith(b"}\n") and not raw.endswith(b"\n\n")


def test_cases_without_answer_lists_incomplete_records_and_attempts_with_no_cache_key(
    tmp_path: Path,
) -> None:
    run_dir, cache_dir = make_run(tmp_path)
    records = [
        _record("c-001", [KEY_A]),
        _record("c-002", [KEY_B, None]),
        {"case_id": "c-003", "status": "harness_error", "response": None},
    ]
    (run_dir / "cases.jsonl").write_text(
        "".join(json.dumps(record) + "\n" for record in records), encoding="utf-8"
    )
    publish_run(run_dir, "demo", cache_dir, **roots(tmp_path))
    manifest = json.loads((tmp_path / "fixtures/demo" / MANIFEST_NAME).read_text(encoding="utf-8"))
    assert manifest["cases_without_answer"] == ["c-002", "c-003"]
    assert sorted(manifest["entries"]) == [KEY_A, KEY_B]


def _nothing_written(tmp_path: Path) -> None:
    assert not (tmp_path / "reports").exists() or not any((tmp_path / "reports").iterdir())
    assert not (tmp_path / "fixtures").exists() or not any((tmp_path / "fixtures").iterdir())


def test_publish_refuses_an_existing_reports_target_and_writes_nothing(tmp_path: Path) -> None:
    run_dir, cache_dir = make_run(tmp_path)
    (tmp_path / "reports" / "demo").mkdir(parents=True)
    with pytest.raises(PublishRefusal, match="already exists"):
        publish_run(run_dir, "demo", cache_dir, **roots(tmp_path))
    assert not (tmp_path / "fixtures").exists()
    assert list((tmp_path / "reports" / "demo").iterdir()) == []


def test_publish_refuses_an_existing_fixtures_target_and_writes_nothing(tmp_path: Path) -> None:
    run_dir, cache_dir = make_run(tmp_path)
    (tmp_path / "fixtures" / "demo").mkdir(parents=True)
    with pytest.raises(PublishRefusal, match="already exists"):
        publish_run(run_dir, "demo", cache_dir, **roots(tmp_path))
    assert not (tmp_path / "reports").exists()


@pytest.mark.parametrize("missing", ["summary.json", "summary.md", "run.json", "cases.jsonl"])
def test_publish_refuses_a_run_that_lacks_one_of_its_files(tmp_path: Path, missing: str) -> None:
    run_dir, cache_dir = make_run(tmp_path)
    (run_dir / missing).unlink()
    with pytest.raises(PublishRefusal, match=missing):
        publish_run(run_dir, "demo", cache_dir, **roots(tmp_path))
    _nothing_written(tmp_path)


@pytest.mark.parametrize("name", ["", "Demo", "-demo", "../demo", "de mo", "demo/x", "dé"])
def test_publish_refuses_a_name_outside_the_allowed_alphabet(tmp_path: Path, name: str) -> None:
    run_dir, cache_dir = make_run(tmp_path)
    with pytest.raises(PublishRefusal, match="must match"):
        publish_run(run_dir, name, cache_dir, **roots(tmp_path))
    _nothing_written(tmp_path)


def test_publish_accepts_dots_and_digits_in_a_name(tmp_path: Path) -> None:
    run_dir, cache_dir = make_run(tmp_path)
    publish_run(run_dir, "haiku-5.5-dev1", cache_dir, **roots(tmp_path))
    assert (tmp_path / "reports" / "haiku-5.5-dev1" / "scores.csv").is_file()


def test_publish_refuses_a_missing_cache_entry_naming_its_key_and_writes_nothing(
    tmp_path: Path,
) -> None:
    run_dir, cache_dir = make_run(tmp_path)
    (cache_dir / f"{KEY_B}.json").unlink()
    with pytest.raises(PublishRefusal, match=KEY_B):
        publish_run(run_dir, "demo", cache_dir, **roots(tmp_path))
    _nothing_written(tmp_path)


def test_publish_refuses_a_cache_key_that_is_not_64_lowercase_hex_before_touching_a_path(
    tmp_path: Path,
) -> None:
    run_dir, cache_dir = make_run(tmp_path)
    (run_dir / "cases.jsonl").write_text(
        json.dumps(_record("c-001", ["../../etc/passwd"])) + "\n", encoding="utf-8"
    )
    with pytest.raises(PublishRefusal, match="64 lowercase hex"):
        publish_run(run_dir, "demo", cache_dir, **roots(tmp_path))
    _nothing_written(tmp_path)


def test_an_exception_during_the_copy_leaves_neither_target_nor_a_temporary_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    run_dir, cache_dir = make_run(tmp_path)

    def boom(summary: dict[str, Any], path: Path) -> int:
        raise RuntimeError("interrupted")

    monkeypatch.setattr(publish, "write_scores_csv", boom)
    with pytest.raises(RuntimeError, match="interrupted"):
        publish_run(run_dir, "demo", cache_dir, **roots(tmp_path))
    assert list((tmp_path / "reports").iterdir()) == []
    assert list((tmp_path / "fixtures").iterdir()) == []


def test_an_exception_while_placing_the_second_directory_removes_the_first(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    run_dir, cache_dir = make_run(tmp_path)
    real_rename = Path.rename

    def rename(self: Path, target: Path | str) -> Path:
        if self.parent.name == "fixtures":
            raise OSError("disk full")
        return real_rename(self, target)

    monkeypatch.setattr(Path, "rename", rename)
    with pytest.raises(OSError, match="disk full"):
        publish_run(run_dir, "demo", cache_dir, **roots(tmp_path))
    assert list((tmp_path / "reports").iterdir()) == []
    assert list((tmp_path / "fixtures").iterdir()) == []


# --- verify_fixtures -----------------------------------------------------------------------


def _fresh_fixtures(tmp_path: Path) -> Path:
    run_dir, cache_dir = make_run(tmp_path)
    publish_run(run_dir, "demo", cache_dir, **roots(tmp_path))
    return tmp_path / "fixtures" / "demo"


def test_a_fresh_export_verifies_clean(tmp_path: Path) -> None:
    assert verify_fixtures(_fresh_fixtures(tmp_path)) == []


def test_verify_reports_a_missing_entry_file_once(tmp_path: Path) -> None:
    fixtures = _fresh_fixtures(tmp_path)
    (fixtures / f"{KEY_B}.json").unlink()
    assert verify_fixtures(fixtures) == [f"missing entry {KEY_B}"]


def test_verify_reports_a_hash_mismatch_naming_the_key(tmp_path: Path) -> None:
    fixtures = _fresh_fixtures(tmp_path)
    data = bytearray((fixtures / f"{KEY_C}.json").read_bytes())
    data[3] ^= 0x01
    (fixtures / f"{KEY_C}.json").write_bytes(bytes(data))
    assert verify_fixtures(fixtures) == [f"sha256 mismatch for key {KEY_C}"]


def test_verify_reports_an_extra_file_and_an_extra_directory(tmp_path: Path) -> None:
    fixtures = _fresh_fixtures(tmp_path)
    (fixtures / "notes.txt").write_text("x", encoding="utf-8")
    (fixtures / "sub").mkdir()
    assert verify_fixtures(fixtures) == ["extra file notes.txt", "extra file sub"]


def test_verify_reports_a_manifest_key_that_is_not_64_lowercase_hex(tmp_path: Path) -> None:
    fixtures = _fresh_fixtures(tmp_path)
    manifest = json.loads((fixtures / MANIFEST_NAME).read_text(encoding="utf-8"))
    manifest["entries"]["../escape"] = {"sha256": "0" * 64, "cases": []}
    (fixtures / MANIFEST_NAME).write_text(json.dumps(manifest), encoding="utf-8")
    assert verify_fixtures(fixtures) == ["key '../escape' is not 64 lowercase hex characters"]


def test_verify_reports_a_missing_or_unparsable_manifest(tmp_path: Path) -> None:
    fixtures = _fresh_fixtures(tmp_path)
    (fixtures / MANIFEST_NAME).write_text("{not json", encoding="utf-8")
    problems = verify_fixtures(fixtures)
    assert len(problems) == 1 and MANIFEST_NAME in problems[0]
    (fixtures / MANIFEST_NAME).unlink()
    problems = verify_fixtures(fixtures)
    assert len(problems) == 1 and MANIFEST_NAME in problems[0]


# --- the CLI and the published-directory guards --------------------------------------------


def test_the_cli_publishes_and_exits_0(tmp_path: Path) -> None:
    run_dir, cache_dir = make_run(tmp_path)
    result = CliRunner().invoke(
        app,
        [
            "publish",
            "--run",
            str(run_dir),
            "--name",
            "demo",
            "--cache",
            str(cache_dir),
            "--reports-root",
            str(tmp_path / "reports"),
            "--fixtures-root",
            str(tmp_path / "fixtures"),
        ],
    )
    assert result.exit_code == 0, result.output
    assert "published demo: 3 cases, 3 fixtures" in result.output


def test_the_cli_exits_2_on_a_refusal_and_names_it(tmp_path: Path) -> None:
    run_dir, cache_dir = make_run(tmp_path)
    args = [
        "publish",
        "--run",
        str(run_dir),
        "--name",
        "demo",
        "--cache",
        str(cache_dir),
        "--reports-root",
        str(tmp_path / "reports"),
        "--fixtures-root",
        str(tmp_path / "fixtures"),
    ]
    assert CliRunner().invoke(app, args).exit_code == 0
    second = CliRunner().invoke(app, args)
    assert second.exit_code == 2
    assert "already exists" in second.output


def test_grade_out_refuses_a_directory_under_evals_reports_that_holds_a_summary(
    tmp_path: Path,
) -> None:
    published = tmp_path / "evals" / "reports" / "demo"
    published.mkdir(parents=True)
    (published / "summary.json").write_text("{}", encoding="utf-8")
    assert _is_published_summary(published) is True
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "cases.jsonl").write_text("", encoding="utf-8")
    result = CliRunner().invoke(app, ["grade", "--run", str(run_dir), "--out", str(published)])
    assert result.exit_code == 2
    assert "published summary" in result.output
    assert (published / "summary.json").read_text(encoding="utf-8") == "{}"


def test_a_reports_directory_without_a_summary_and_other_places_are_not_published(
    tmp_path: Path,
) -> None:
    empty = tmp_path / "evals" / "reports" / "empty"
    empty.mkdir(parents=True)
    other = tmp_path / "evals" / "runs" / "x"
    other.mkdir(parents=True)
    (other / "summary.json").write_text("{}", encoding="utf-8")
    assert _is_published_summary(empty) is False
    assert _is_published_summary(other) is False


# --- the repository ------------------------------------------------------------------------


def test_every_published_report_and_fixture_set_in_the_repository_is_intact() -> None:
    """Vacuous until a run is published (plan 06-13); then it guards what is committed."""
    reports, fixtures = REPO_ROOT / "evals" / "reports", REPO_ROOT / "evals" / "fixtures"
    for report in sorted(reports.iterdir()) if reports.is_dir() else []:
        if report.is_dir():
            assert sorted(path.name for path in report.iterdir()) == [
                "run.json",
                "scores.csv",
                "summary.json",
                "summary.md",
            ], report
    assert not list(reports.rglob("*.jsonl")) if reports.is_dir() else True
    for fixture in sorted(fixtures.iterdir()) if fixtures.is_dir() else []:
        if fixture.is_dir():
            assert verify_fixtures(fixture) == [], fixture
            assert (reports / fixture.name).is_dir(), f"{fixture} has no report of the same name"


# --- decision runs (D-06, D-65) ------------------------------------------------------------


def _decision_case(case_id: str, **extra: Any) -> dict[str, Any]:
    case: dict[str, Any] = {
        "case_id": case_id,
        "status": "decided",
        "expected_decision": "approve",
        "decision": "approve",
        "decision_correct": True,
        "model_decision_correct": True,
        "decided_by": "model",
        "guard_overridden": False,
        "recipient_guard_overridden": False,
        "steps": 2,
        "cost_usd": "0.00400000",
        "latency_ms": 1500,
    }
    case.update(extra)
    return case


def _decision_record(
    case_id: str, keys: list[str | None], status: str = "completed"
) -> dict[str, Any]:
    steps = [
        {"cache": None if key is None else {"key": key, "status": "hit"}, "usage": {}}
        for key in keys
    ]
    return {
        "case_id": case_id,
        "status": status,
        "record_kind": "decision",
        "response": {"outcome": {"status": "decided"}, "steps": steps},
    }


def make_decision_run(tmp_path: Path) -> tuple[Path, Path]:
    """A graded decision run directory and a cache directory holding its step entries."""
    run_dir, cache_dir = tmp_path / "run", tmp_path / "cache"
    run_dir.mkdir()
    cache_dir.mkdir()
    cases = [
        _decision_case("dc-001"),
        _decision_case(
            "dc-004",
            expected_decision="reject",
            decision="reject",
            model_decision_correct=False,
            decided_by="recipient_guard",
            recipient_guard_overridden=True,
        ),
    ]
    summary = {
        "summary_version": "decision-summary-1",
        "run_id": "run-test",
        "counts": {"total": 2},
        "cases": cases,
    }
    (run_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (run_dir / "summary.md").write_text("# summary\n", encoding="utf-8")
    (run_dir / "run.json").write_text(json.dumps({"run_id": "run-test"}), encoding="utf-8")
    records = [_decision_record("dc-001", [KEY_A, KEY_B]), _decision_record("dc-004", [KEY_C])]
    (run_dir / "cases.jsonl").write_text(
        "".join(json.dumps(record) + "\n" for record in records), encoding="utf-8"
    )
    for key in (KEY_A, KEY_B, KEY_C):
        (cache_dir / f"{key}.json").write_bytes(_entry(key))
    return run_dir, cache_dir


def test_a_decision_run_publishes_with_the_decision_columns_and_exactly_its_step_keys(
    tmp_path: Path,
) -> None:
    run_dir, cache_dir = make_decision_run(tmp_path)
    (cache_dir / ("d" * 64 + ".json")).write_bytes(_entry("d" * 64))  # not referenced
    result = publish_run(run_dir, "demo", cache_dir, **roots(tmp_path))
    report = tmp_path / "reports" / "demo"
    assert sorted(path.name for path in report.iterdir()) == [
        "run.json",
        "scores.csv",
        "summary.json",
        "summary.md",
    ]
    text = (report / "scores.csv").read_text(encoding="utf-8")
    assert tuple(text.splitlines()[0].split(",")) == DECISION_SCORES_COLUMNS
    rows = {row["case_id"]: row for row in _rows(report / "scores.csv")}
    assert rows["dc-001"] == {
        "case_id": "dc-001",
        "expected": "approve",
        "decision": "approve",
        "correct": "true",
        "model_decision_correct": "true",
        "decided_by": "model",
        "guard_overridden": "false",
        "recipient_guard_overridden": "false",
        "steps": "2",
        "cost_usd": "0.00400000",
        "latency_ms": "1500",
    }
    assert rows["dc-004"]["decided_by"] == "recipient_guard"
    assert rows["dc-004"]["model_decision_correct"] == "false"
    fixtures = tmp_path / "fixtures" / "demo"
    assert sorted(path.name for path in fixtures.iterdir()) == sorted(
        [MANIFEST_NAME, f"{KEY_A}.json", f"{KEY_B}.json", f"{KEY_C}.json"]
    )
    for key in (KEY_A, KEY_B, KEY_C):
        assert (fixtures / f"{key}.json").read_bytes() == (cache_dir / f"{key}.json").read_bytes()
    manifest = json.loads((fixtures / MANIFEST_NAME).read_text(encoding="utf-8"))
    assert manifest["entries"][KEY_A]["cases"] == ["dc-001"]
    assert manifest["cases_without_answer"] == []
    assert result["entries"] == 3
    assert not verify_fixtures(fixtures)


def test_a_decision_step_without_a_cache_key_leaves_its_case_without_an_answer(
    tmp_path: Path,
) -> None:
    run_dir, cache_dir = make_decision_run(tmp_path)
    records = [
        _decision_record("dc-001", [KEY_A, None]),
        {"case_id": "dc-004", "status": "harness_error", "response": None},
    ]
    (run_dir / "cases.jsonl").write_text(
        "".join(json.dumps(record) + "\n" for record in records), encoding="utf-8"
    )
    publish_run(run_dir, "demo", cache_dir, **roots(tmp_path))
    manifest = json.loads((tmp_path / "fixtures/demo" / MANIFEST_NAME).read_text(encoding="utf-8"))
    assert manifest["cases_without_answer"] == ["dc-001", "dc-004"]
    assert sorted(manifest["entries"]) == [KEY_A]


def test_a_decision_step_entry_missing_from_the_cache_is_refused_with_nothing_written(
    tmp_path: Path,
) -> None:
    run_dir, cache_dir = make_decision_run(tmp_path)
    (cache_dir / f"{KEY_B}.json").unlink()
    with pytest.raises(PublishRefusal, match=KEY_B):
        publish_run(run_dir, "demo", cache_dir, **roots(tmp_path))
    assert not (tmp_path / "reports").exists() or not list((tmp_path / "reports").iterdir())
    assert not (tmp_path / "fixtures").exists() or not list((tmp_path / "fixtures").iterdir())


def test_an_extraction_run_keeps_its_scores_columns_and_reads_attempts_not_steps(
    tmp_path: Path,
) -> None:
    # An extraction summary (no decision-summary-1) never reads steps: its records have attempts.
    run_dir, cache_dir = make_run(tmp_path)
    publish_run(run_dir, "demo", cache_dir, **roots(tmp_path))
    text = (tmp_path / "reports" / "demo" / "scores.csv").read_text(encoding="utf-8")
    assert tuple(text.splitlines()[0].split(",")) == SCORES_COLUMNS
