"""DGEN-01: the grader records where each access key came from and the summary reports each source
as its own row (CONTEXT D-03, D-11), without moving a grade or breaking comparability."""

from __future__ import annotations

import copy
import json
from decimal import Decimal
from pathlib import Path
from typing import Any

from carimbo_evals import compare
from carimbo_evals.corruptions import stored_record
from carimbo_evals.grader import grade_run
from carimbo_evals.ground_truth import invoice_from_xml
from carimbo_evals.summary import render_markdown, write_summary

REPO_ROOT = Path(__file__).resolve().parents[2]
DATASET = REPO_ROOT / "data" / "dataset"
SCHEMA = REPO_ROOT / "schema" / "invoice.schema.json"
GOLDEN = REPO_ROOT / "data" / "contract" / "eval-responses"
PHASE_6_DEV = (
    REPO_ROOT / "evals" / "reports" / "claude-haiku-5-5-dev-20261129t032614z" / "summary.json"
)
EXACT = Decimal("0.00")

# Dev cases of data/dataset: two readable barcodes, one unreadable.
AGREED = "nfe-0001"
CORRECTED = "nfe-0002"
FALLBACK = "nfe-0093"
SWITCH_OFF = "nfe-0004"
INFRA = "nfe-0007"


def _truth(case_id: str) -> dict[str, Any]:
    return invoice_from_xml(DATASET / f"{case_id}.xml")


def _transposed(key: str) -> str:
    """The key with its first two different adjacent digits swapped."""
    for index in range(len(key) - 1):
        if key[index] != key[index + 1]:
            return key[:index] + key[index + 1] + key[index] + key[index + 2 :]
    raise AssertionError(key)


def _evidence(source: str, model_key: str, barcode: dict[str, Any]) -> dict[str, Any]:
    return {"key_source": source, "model_access_key": model_key, "barcode": barcode}


def _record(
    case_id: str,
    *,
    switch: bool | None,
    key: dict[str, Any] | None,
    status: str = "success",
) -> dict[str, Any]:
    """A stored record at contract 4 (``switch`` None leaves the member out, as before Phase 7)."""
    record = stored_record(case_id, _truth(case_id), status=status)
    response = record["response"]
    if switch is not None:
        response["contract_version"] = "4"
        response["effective"]["access_key_barcode"] = switch
        response["outcome"]["key"] = key
    return record


def _records() -> list[dict[str, Any]]:
    decoded = {"status": "decoded", "access_key": None, "dpi": 220, "reason": None}
    agreed_key = _truth(AGREED)["access_key"]
    corrected_key = _truth(CORRECTED)["access_key"]
    return [
        _record(
            AGREED,
            switch=True,
            key=_evidence("barcode_agreed", agreed_key, {**decoded, "access_key": agreed_key}),
        ),
        _record(
            CORRECTED,
            switch=True,
            key=_evidence(
                "barcode_corrected",
                _transposed(corrected_key),
                {**decoded, "access_key": corrected_key},
            ),
        ),
        _record(
            FALLBACK,
            switch=True,
            key=_evidence(
                "model_fallback",
                _truth(FALLBACK)["access_key"],
                {"status": "unreadable", "access_key": None, "dpi": None, "reason": "not_found"},
            ),
        ),
        _record(SWITCH_OFF, switch=False, key=None),
        _record(INFRA, switch=True, key=None, status="infrastructure_failure"),
    ]


def _grade(tmp_path: Path, records: list[dict[str, Any]], name: str = "run") -> dict[str, Any]:
    run_dir = tmp_path / name
    run_dir.mkdir()
    (run_dir / "cases.jsonl").write_text(
        "".join(json.dumps(r, sort_keys=True, ensure_ascii=False) + "\n" for r in records),
        encoding="utf-8",
    )
    return grade_run(run_dir, DATASET, tolerance=EXACT, schema_path=SCHEMA)


def _by_id(summary: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {case["case_id"]: case for case in summary["cases"]}


def test_tracer_each_case_records_its_key_source_and_the_model_key_verdict(tmp_path: Path) -> None:
    cases = _by_id(_grade(tmp_path, _records()))

    agreed, corrected, fallback = cases[AGREED], cases[CORRECTED], cases[FALLBACK]
    assert (agreed["access_key_barcode"], agreed["key_source"]) == ("true", "barcode_agreed")
    assert agreed["barcode_status"] == "decoded"
    assert agreed["model_access_key_correct"] is True
    assert corrected["key_source"] == "barcode_corrected"
    assert corrected["model_access_key_correct"] is False
    assert fallback["key_source"] == "model_fallback"
    assert (fallback["barcode_status"], fallback["model_access_key_correct"]) == (
        "unreadable",
        True,
    )
    off = cases[SWITCH_OFF]
    assert off["access_key_barcode"] == "false"
    assert (off["key_source"], off["barcode_status"], off["model_access_key_correct"]) == (
        None,
        None,
        None,
    )
    infra = cases[INFRA]
    assert infra["access_key_barcode"] == "true" and infra["key_source"] is None


def test_tracer_the_block_has_a_row_per_source_and_reconciles(tmp_path: Path) -> None:
    summary = _grade(tmp_path, _records())

    block = summary["key_source"]["overall"]
    assert list(block["rows"]) == ["barcode_agreed", "barcode_corrected", "model_fallback"]
    for name in block["rows"]:
        row = block["rows"][name]
        assert (row["cases"], row["invoices"], row["correct"], row["rate"]) == (1, 1, 1, 1.0)
        assert row["ci95"] is not None
    assert block["unassigned"] == 1
    assert block["model_key_correct"] == {"correct": 2, "n": 3}
    assert block["by_barcode_readable"] == {
        "true": {"barcode_agreed": 1, "barcode_corrected": 1},
        "false": {"model_fallback": 1},
    }
    switch_on = [c for c in summary["cases"] if c["access_key_barcode"] == "true"]
    in_rows = sum(row["cases"] + row["excluded"] for row in block["rows"].values())
    assert in_rows + block["unassigned"] == len(switch_on)
    assert summary["config"]["access_key_barcodes"] == ["false", "true"]
    assert summary["summary_version"] == 4 and summary["grader_version"] == "grader-003"


def test_a_key_object_without_a_source_leaves_the_model_key_verdict_null(tmp_path: Path) -> None:
    """The endpoint emits ``outcome.key`` for a refusal too, with no source and no model key."""
    nothing = {"status": "no_symbol", "access_key": None, "dpi": None, "reason": None}
    refused = _record(
        INFRA,
        switch=True,
        key={"key_source": None, "model_access_key": None, "barcode": nothing},
        status="refused",
    )

    summary = _grade(tmp_path, [*_records()[:3], refused])

    case = _by_id(summary)[INFRA]
    assert case["status"] == "refused" and case["key_source"] is None
    assert case["barcode_status"] == "no_symbol"
    assert case["model_access_key_correct"] is None
    block = summary["key_source"]["overall"]
    assert block["unassigned"] == 1
    assert block["model_key_correct"] == {"correct": 2, "n": 3}


def test_a_scope_without_key_evidence_has_empty_rows_and_zero_counts(tmp_path: Path) -> None:
    summary = _grade(tmp_path, [_record(AGREED, switch=None, key=None)])

    assert summary["key_source"]["overall"] == {
        "rows": {},
        "unassigned": 0,
        "model_key_correct": {"correct": 0, "n": 0},
        "by_barcode_readable": {"true": {}, "false": {}},
    }
    assert summary["config"]["access_key_barcodes"] == []


def test_a_contract_3_record_grades_as_before_with_the_four_fields_null(tmp_path: Path) -> None:
    old = _grade(tmp_path, [_record(AGREED, switch=None, key=None)], "old")
    new_record = _record(AGREED, switch=True, key=None)
    on_without_key = _grade(tmp_path, [new_record], "new")

    case = _by_id(old)[AGREED]
    for name in ("access_key_barcode", "key_source", "barcode_status", "model_access_key_correct"):
        assert case[name] is None
    graded = {"correct", "status", "fields", "wrong", "failure_tags", "items", "installments"}
    other = _by_id(on_without_key)[AGREED]
    assert {k: case[k] for k in graded} == {k: other[k] for k in graded}


def test_the_grades_do_not_depend_on_the_key_evidence(tmp_path: Path) -> None:
    with_evidence = _grade(tmp_path, _records(), "with")
    stripped = []
    for record in _records():
        record = copy.deepcopy(record)
        record["response"]["outcome"].pop("key", None)
        record["response"]["effective"].pop("access_key_barcode", None)
        stripped.append(record)
    without = _grade(tmp_path, stripped, "without")

    declared = {"access_key_barcode", "key_source", "barcode_status", "model_access_key_correct"}
    assert [{k: v for k, v in c.items() if k not in declared} for c in with_evidence["cases"]] == [
        {k: v for k, v in c.items() if k not in declared} for c in without["cases"]
    ]
    for key in ("overall", "headline", "slices", "silent_errors", "field_accuracy"):
        assert with_evidence[key] == without[key]


def test_the_markdown_lists_each_source_as_its_own_line(tmp_path: Path) -> None:
    text = render_markdown(_grade(tmp_path, _records()))

    assert "## Key source" in text
    assert "barcode_agreed 1 of 1, barcode_corrected 1 of 1, model_fallback 1 of 1" in text


def test_a_golden_contract_4_response_grades_into_the_corrected_row(tmp_path: Path) -> None:
    golden = json.loads((GOLDEN / "barcode_corrected.json").read_text(encoding="utf-8"))
    record = stored_record(CORRECTED, _truth(CORRECTED))
    record["response"] = {**record["response"], **golden, "case_id": CORRECTED}
    record["response"]["outcome"] = {**golden["outcome"], "invoice": _truth(CORRECTED)}
    record["response"]["outcome"]["key"]["model_access_key"] = _transposed(
        _truth(CORRECTED)["access_key"]
    )

    case = _by_id(_grade(tmp_path, [record]))[CORRECTED]

    assert (case["access_key_barcode"], case["key_source"]) == ("true", "barcode_corrected")
    assert (case["barcode_status"], case["model_access_key_correct"]) == ("decoded", False)


def _phase_7_shaped(phase_6: dict[str, Any]) -> dict[str, Any]:
    """The Phase 6 dev summary with the additive Phase 7 keys, as the new grader writes them."""
    summary = copy.deepcopy(phase_6)
    summary["config"]["access_key_barcodes"] = ["true"]
    for case in summary["cases"]:
        case.update(
            access_key_barcode="true",
            key_source="barcode_agreed" if case["status"] == "success" else None,
            barcode_status=None,
            model_access_key_correct=None,
        )
    summary["key_source"] = {"dev": {"rows": {}, "unassigned": 0}}
    return summary


def test_compare_accepts_a_phase_7_summary_beside_the_phase_6_dev_summary(tmp_path: Path) -> None:
    phase_6 = compare.load_summary(PHASE_6_DEV)
    shaped = tmp_path / "phase7" / "summary.json"
    shaped.parent.mkdir()
    shaped.write_text(json.dumps(_phase_7_shaped(phase_6)), encoding="utf-8")
    phase_7 = compare.load_summary(shaped)

    compare.check_comparable(phase_6, phase_7)
    comparison = compare.compare_summaries(phase_6, phase_7)

    assert comparison["changed"] == {"access_key_barcodes": {"first": [], "second": ["true"]}}
    assert comparison["regressed"] == [] and comparison["improved"] == []
    assert "access_key_barcodes" in compare.render_markdown(comparison)


def test_write_summary_round_trips_the_block(tmp_path: Path) -> None:
    summary = _grade(tmp_path, _records())
    out = tmp_path / "out"
    out.mkdir()

    write_summary(out, summary)

    assert (
        json.loads((out / "summary.json").read_text(encoding="utf-8"))["key_source"]
        == (summary["key_source"])
    )
