"""MEAS-01: first pass against final, from the attempts already recorded (D-12, DECISIONS D-66)."""

from __future__ import annotations

import copy
import json
from decimal import Decimal
from pathlib import Path
from typing import Any

from carimbo_evals.grader import GroundTruth, grade_case, load_ground_truth
from carimbo_evals.repair_effect import field_key, first_pass_grade, repair_effect_block
from carimbo_evals.stats import wilson
from carimbo_evals.summary import build_summary, render_markdown

REPO_ROOT = Path(__file__).resolve().parents[2]
SKELETON = REPO_ROOT / "data" / "skeleton"
TOLERANCE = Decimal("0.00")


def _truth() -> GroundTruth:
    return load_ground_truth(SKELETON / "case-001.xml")


def _good(truth: GroundTruth) -> dict[str, Any]:
    return copy.deepcopy(truth.invoice)


def _wrong_cnpj(truth: GroundTruth) -> dict[str, Any]:
    invoice = _good(truth)
    invoice["issuer"]["cnpj"] = "00000000000000"
    return invoice


def _wrong_quantity(truth: GroundTruth) -> dict[str, Any]:
    invoice = _good(truth)
    invoice["items"][0]["quantity"] = "999.0000"
    return invoice


def _record(
    case_id: str,
    attempts: list[tuple[str, dict[str, Any] | None]] | None,
    *,
    status: str,
    invoice: dict[str, Any] | None,
) -> dict[str, Any]:
    """A completed record whose final outcome is ``(status, invoice)`` and whose attempts are given.

    ``attempts`` None builds a contract 1 record: no ``attempts`` member at all.
    """
    response: dict[str, Any] = {
        "contract_version": "2",
        "case_id": case_id,
        "effective": {"model": "claude-haiku-4-5", "max_repairs": 2},
        "outcome": {
            "status": status,
            "invoice": invoice,
            "failure": None if status == "success" else {"kind": status},
            "raw_output": json.dumps(invoice) if invoice is not None else None,
            "findings": [],
        },
        "cost_usd": "0.0100",
        "latency_ms": 100,
    }
    if attempts is not None:
        response["attempts"] = [
            {
                "index": index,
                "kind": "initial" if index == 0 else "repair",
                "status": attempt_status,
                "invoice": attempt_invoice,
                "findings": [],
            }
            for index, (attempt_status, attempt_invoice) in enumerate(attempts)
        ]
    return {
        "record_version": 1,
        "run_id": "run-repair",
        "case_id": case_id,
        "status": "completed",
        "request": {"trace_id": "a" * 32},
        "http": {"status": 200, "wall_ms": 105, "error": None},
        "response": response,
    }


def _graded(case_id: str, base_case: str, record: dict[str, Any]) -> dict[str, Any]:
    return grade_case(record, _truth(), TOLERANCE, meta={"base_case": base_case, "split": "dev"})


def _cases() -> list[dict[str, Any]]:
    truth = _truth()
    wrong_total = _good(truth)
    wrong_total["totals"]["invoice_total"] = "1.00"
    return [
        # Right at once, so unchanged.
        _graded(
            "unchanged",
            "inv-1",
            _record(
                "unchanged",
                [("success", _good(truth))],
                status="success",
                invoice=_good(truth),
            ),
        ),
        # Caught at attempt 0 on a wrong total, right after one repair: fixed. Same base invoice
        # as the case above, so two cases make one invoice.
        _graded(
            "fixed",
            "inv-1",
            _record(
                "fixed",
                [("validation_failed", wrong_total), ("success", _good(truth))],
                status="success",
                invoice=_good(truth),
            ),
        ),
        # Attempt 0 wrong only on issuer.cnpj; the final answer fixed it and broke an item.
        _graded(
            "damaged",
            "inv-2",
            _record(
                "damaged",
                [("success", _wrong_cnpj(truth)), ("success", _wrong_quantity(truth))],
                status="success",
                invoice=_wrong_quantity(truth),
            ),
        ),
        # No answer to grade at all: excluded from every row.
        _graded(
            "infra",
            "inv-3",
            _record(
                "infra",
                [("infrastructure_failure", None)],
                status="infrastructure_failure",
                invoice=None,
            ),
        ),
        # A contract 1 record has no attempts, so no first pass.
        _graded(
            "old",
            "inv-4",
            _record("old", None, status="success", invoice=_good(truth)),
        ),
    ]


def test_first_pass_grades_attempt_zero_like_the_final_candidate() -> None:
    truth = _truth()
    cases = {case["case_id"]: case for case in _cases()}

    assert cases["unchanged"]["first_pass"] == {"status": "success", "correct": True, "wrong": []}
    assert cases["fixed"]["first_pass"] == {
        "status": "validation_failed",
        "correct": False,
        "wrong": ["totals.invoice_total"],
    }
    assert cases["damaged"]["first_pass"] == {
        "status": "success",
        "correct": False,
        "wrong": ["issuer.cnpj"],
    }
    assert cases["infra"]["first_pass"] == {
        "status": "infrastructure_failure",
        "correct": None,
        "wrong": [],
    }
    assert cases["old"]["first_pass"] is None
    # The final grade is unchanged by the new member.
    assert cases["fixed"]["correct"] is True
    assert [w["path"] for w in cases["damaged"]["wrong"]] == ["items[0].quantity"]
    assert first_pass_grade({"attempts": []}, truth, TOLERANCE) is None
    assert first_pass_grade({"attempts": [{"index": 0}]}, truth, TOLERANCE) is None


def test_a_refused_or_truncated_first_answer_is_not_correct_and_has_no_wrong_value() -> None:
    truth = _truth()
    for status in ("refused", "truncated"):
        response = {"attempts": [{"index": 0, "status": status, "invoice": None}]}
        assert first_pass_grade(response, truth, TOLERANCE) == {
            "status": status,
            "correct": False,
            "wrong": [],
        }


def test_a_schema_invalid_first_answer_is_wrong_on_every_field() -> None:
    truth = _truth()
    response = {"attempts": [{"index": 0, "status": "schema_invalid", "invoice": None}]}

    grade = first_pass_grade(response, truth, TOLERANCE)

    assert grade is not None
    assert grade["correct"] is False
    assert "access_key" in grade["wrong"]


def test_the_block_counts_fixed_damaged_unchanged_and_leaves_out_the_excluded() -> None:
    block = repair_effect_block(_cases())

    # Three cases are compared: unchanged, fixed and damaged. The infrastructure failure carries a
    # first pass but no verdict and the contract 1 record carries no first pass at all.
    assert block["first_pass"]["cases"] == block["final"]["cases"] == 3
    assert block["first_pass"]["correct"] == 1
    assert block["final"]["correct"] == 2
    assert block["left_out"] == 1
    assert block["repaired_cases"] == 2
    assert block["repair_fixed"] == 1
    assert block["repair_damaged_cases"] == 1
    assert block["repair_fixed_values"] == 2  # totals.invoice_total and issuer.cnpj
    assert block["repair_damaged_values"] == 1  # items[0].quantity
    assert block["fixed_fields"] == {"issuer.cnpj": 1, "totals.invoice_total": 1}
    assert block["damaged_fields"] == {"items[].quantity": 1}
    assert "same first answers" in block["definition"]
    assert "not an independent run" in block["definition"]


def test_the_intervals_count_distinct_invoices_not_cases() -> None:
    block = repair_effect_block(_cases())
    first, final = wilson(1, 3, 2), wilson(2, 3, 2)

    assert first is not None and final is not None
    assert block["first_pass"]["invoices"] == block["final"]["invoices"] == 2
    assert block["first_pass"]["ci95"] == [float(bound) for bound in first]
    assert block["final"]["ci95"] == [float(bound) for bound in final]


def test_a_block_without_a_first_pass_is_empty_not_an_error() -> None:
    block = repair_effect_block([_cases()[-1]])

    assert block["first_pass"]["cases"] == 0
    assert block["first_pass"]["rate"] is None
    assert block["repaired_cases"] == block["repair_fixed"] == 0
    assert block["fixed_fields"] == block["damaged_fields"] == {}


def test_field_key_collapses_row_and_extra_row_indexes() -> None:
    assert field_key("items[0].cfop") == "items[].cfop"
    assert field_key("items[+12].total") == "items[].total"
    assert field_key("installments[3].amount") == "installments[].amount"
    assert field_key("issuer.cnpj") == "issuer.cnpj"


def test_the_summary_carries_a_repair_effect_block_per_scope_and_the_markdown_says_what_it_is() -> (
    None
):
    summary = build_summary(_cases(), {"run_id": "r", "tolerance": TOLERANCE}, None)

    assert set(summary["repair_effect"]) == set(summary["silent_errors"])
    assert summary["repair_effect"]["overall"]["repaired_cases"] == 2
    assert summary["summary_version"] == 4
    text = render_markdown(summary)
    assert "## Repair effect" in text
    assert "not an independent repair-0 run" in text
    assert "first pass 1 of 3 correct, final 2 of 3, 1 fixed, 1 damaged of 2 repaired" in text
