---
phase: 08-grader-and-test-findings
reviewed: 2026-12-11T12:00:00Z
depth: standard
files_reviewed: 7
files_reviewed_list:
  - README.md
  - docs/DECISIONS.md
  - dotnet/tests/Carimbo.Domain.Tests/DomainTests.cs
  - python/src/carimbo_evals/grader.py
  - python/tests/test_dataset_text_equals_xml.py
  - python/tests/test_e2e_fake.py
  - python/tests/test_grader.py
findings:
  critical: 0
  warning: 0
  info: 1
  total: 1
  necessity: 0
status: issues_found
---

# Phase 8: Code Review Report (round 3)

**Reviewed:** 2026-12-11T12:00:00Z
**Depth:** standard
**Files Reviewed:** 7
**Status:** issues_found

## Summary

Round 3 reviewed the delta `37b5d7a..HEAD` (536b9fc IN-05, 9d1e4bc IN-06, 0c13d09 IN-07, fad8356 and 4dbcf89 WR-03, 8a0055a the .NET int32 pin). All five round-2 fixes do what they claim and none introduces a bug:

- IN-06: `_schema_grades` keeps the model from the strict pydantic parse and sets the flag to `_in_int32(number) and _in_int32(series)`. `number` and `series` are the only `int` fields of the generated `Invoice` (checked in `generated.py`), the parse is strict so a bool or float never reaches the bound check, and the `ValidationError` branch is unchanged. `_is_wire_int` now shares `_in_int32`, so the two flags use one bound. A duplicate key still short-circuits to `(False, False)` before pydantic runs. The tests cover number beyond int32 on both sides, series beyond int32 on both sides, and the int32 bounds themselves staying valid. The .NET theory pins the same bounds on `Invoice.Number` and `Invoice.Series`, so the Python mirror rests on a tested fact.
- IN-05: the fallback message is now neutral. No test or other file pinned the old "exact start" wording (grep over `python/`), and the comment above it matches the cases that reach it.
- IN-07: the module docstring is accurate. The pydantic verdict does refuse the same three things (repeated key through the shared `json.loads` hook, a float through strict mode, and the int32 range through the new bound).
- WR-03: the README bullet's counts agree with the two rounds (3 warnings and 7 info findings, 2+4 then 1+3), and the "Not measured yet" bullet and the D-69 amendment no longer describe the pydantic divergence as open.

Run here: `test_grader.py`, `test_dataset_text_equals_xml.py` and `test_readme_drift.py` (313 passed), `Carimbo.Domain.Tests` (196 passed).

One comment-wording nit remains. No critical issue and no warning.

## Info

### IN-08: The e2e comment lists the int32 overflow inside a sentence about differences left unfixed

**File:** `python/tests/test_e2e_fake.py:705-707`
**Issue:** The comment reads "That difference is known and left unfixed (an integer beyond the int32 range is closed in both flags)." The parenthesis says the opposite of the clause it hangs on: a reader can take the int32 overflow to be one of the unfixed differences, or take "closed" to refer to the oversized amount. Only the oversized amount remains open.
**Fix:** Split it, for example: "That difference is known and left unfixed. An integer beyond the int32 range is not one of them: the grader refuses it under both flags (D-69 amendment)."

## Note for the disposition ledger

README line 368 (the Phase 8 verification bullet) states "over two rounds, all 10 fixed". Once IN-08 is fixed or dispositioned, update that sentence to cover round 3 (the counts become 3 warnings and 8 info findings over three rounds). `test_readme_drift.py` does not check this sentence.

---

_Reviewed: 2026-12-11T12:00:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
