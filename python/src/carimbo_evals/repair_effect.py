"""First pass against final: what the repair loop did, read from the attempts already recorded.

CONTEXT D-12 as corrected by DECISIONS D-66. A run with repair budget 2 stores every attempt, so
``attempts[0]`` can be graded exactly like the final candidate. That view is what repair budget 0
yields on the same first answers. It is not an independent repair-0 run: it shares the first
answers with the repair-2 run, so a literal repair-0 run is never paired with it. Pure and offline.
"""

from __future__ import annotations

import re
from collections import Counter
from decimal import Decimal
from typing import Any

REPAIR_EFFECT_DEFINITION = (
    "first_pass is attempt 0 graded like the final candidate: what repair budget 0 yields on the "
    "same first answers; not an independent run (D-66). Item and installment values are matched "
    "separately for the first pass and the final answer, so a fixed or damaged item value is "
    "counted by path and may pair different rows; fixed_fields and damaged_fields collapse the "
    "row index, exact for header fields and approximate for items and installments."
)

_ROW_INDEX = re.compile(r"\[\+?\d+\]")


def field_key(path: str) -> str:
    """``items[0].cfop`` and ``items[+0].cfop`` both become ``items[].cfop``."""
    return _ROW_INDEX.sub("[]", path)


def first_pass_grade(
    response: dict[str, Any], truth: Any, tolerance: Decimal
) -> dict[str, Any] | None:
    """Grade ``attempts[0]`` of a stored response like the final candidate, or ``None``.

    ``None`` when the response has no attempts list or attempt 0 has no string status. Otherwise
    ``{"status", "correct", "wrong"}``: for a graded status the wrong paths come from the same
    ``diff_invoice`` as the final grade and ``correct`` is a success with no wrong value; a refusal
    or truncation (any other non-excluded status) is not correct and has no wrong paths; an
    excluded status has ``correct`` null.
    """
    # Imported here: grader and summary import this module, and these names live in them.
    from carimbo_evals.grader import diff_invoice
    from carimbo_evals.summary import EXCLUDED_STATUSES, GRADED_STATUSES

    attempts = response.get("attempts")
    if not isinstance(attempts, list) or not attempts or not isinstance(attempts[0], dict):
        return None
    first = attempts[0]
    status = first.get("status")
    if not isinstance(status, str):
        return None
    if status in GRADED_STATUSES:
        diff = diff_invoice(status, first.get("invoice"), truth, tolerance)
        wrong = [value["path"] for value in diff["wrong"]]
        return {"status": status, "correct": status == "success" and not wrong, "wrong": wrong}
    if status in EXCLUDED_STATUSES:
        return {"status": status, "correct": None, "wrong": []}
    return {"status": status, "correct": False, "wrong": []}


def _paths(case: dict[str, Any]) -> set[str]:
    return {value["path"] for value in case.get("wrong") or [] if isinstance(value, dict)}


def _count_by_field(paths: list[str]) -> dict[str, int]:
    counts = Counter(field_key(path) for path in paths)
    return {key: counts[key] for key in sorted(counts)}


def repair_effect_block(cases: list[dict[str, Any]]) -> dict[str, Any]:
    """First pass and final over the same cases, with what repair fixed and damaged.

    Over the cases that carry a ``first_pass`` and have a verdict in both views (``correct`` not
    null for the first pass and the final answer); ``left_out`` counts the others that carry a
    ``first_pass``. ``first_pass`` and ``final`` are :func:`summary.correct_row` rows, so the
    Wilson n is distinct invoices. ``repair_fixed`` counts cases wrong at first pass and correct at
    the end. ``repair_damaged_cases`` counts repaired cases where a path wrong at the end was not
    wrong at first pass, and the ``*_values`` counts and ``*_fields`` maps cover the paths that
    changed either way, over repaired cases whose both answers were graded field by field.
    """
    from carimbo_evals.summary import GRADED_STATUSES, correct_row

    carrying = [case for case in cases if isinstance(case.get("first_pass"), dict)]
    compared = [
        case
        for case in carrying
        if case["first_pass"].get("correct") is not None and case.get("correct") is not None
    ]
    first_rows = [
        {**case, "correct": case["first_pass"]["correct"], "status": case["first_pass"]["status"]}
        for case in compared
    ]
    repaired = [case for case in compared if (case.get("attempt_count") or 0) > 1]
    graded = [
        case
        for case in repaired
        if case["first_pass"]["status"] in GRADED_STATUSES and case["status"] in GRADED_STATUSES
    ]
    fixed_paths: list[str] = []
    damaged_paths: list[str] = []
    damaged_cases = 0
    for case in graded:
        first = set(case["first_pass"].get("wrong") or [])
        final = _paths(case)
        fixed_paths.extend(sorted(first - final))
        damaged = sorted(final - first)
        damaged_paths.extend(damaged)
        damaged_cases += 1 if damaged else 0
    return {
        "definition": REPAIR_EFFECT_DEFINITION,
        "first_pass": correct_row(first_rows),
        "final": correct_row(compared),
        "left_out": len(carrying) - len(compared),
        "repaired_cases": len(repaired),
        "repair_fixed": sum(
            1
            for case in repaired
            if case["first_pass"]["correct"] is False and case["correct"] is True
        ),
        "repair_damaged_cases": damaged_cases,
        "repair_fixed_values": len(fixed_paths),
        "repair_damaged_values": len(damaged_paths),
        "fixed_fields": _count_by_field(fixed_paths),
        "damaged_fields": _count_by_field(damaged_paths),
    }
