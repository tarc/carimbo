---
phase: 08-grader-and-test-findings
reviewed: 2026-12-10T15:00:00Z
depth: standard
files_reviewed: 8
files_reviewed_list:
  - README.md
  - docs/DECISIONS.md
  - dotnet/tests/Carimbo.Domain.Tests/DomainTests.cs
  - python/src/carimbo_evals/grader.py
  - python/tests/test_danfe_labels.py
  - python/tests/test_dataset_text_equals_xml.py
  - python/tests/test_e2e_fake.py
  - python/tests/test_grader.py
findings:
  critical: 0
  warning: 1
  info: 3
  total: 4
status: issues_found
---

# Phase 8: Code Review Report (round 2)

**Reviewed:** 2026-12-10T15:00:00Z
**Depth:** standard
**Files Reviewed:** 8
**Status:** issues_found

## Summary

Round 2 reviewed the delta `b6a7704..HEAD` (the fixes in 90ad32a, 4b6437a, a4a562d, 6b69708, 9afe541, 8fb158c, 7d808fe). All six round-1 fixes do what they claim and none introduces a bug:

- WR-01: `_is_wire_int` is wired in through `type_checker=...redefine("integer", ...)`. The committed schema uses `"type": "integer"` only for `number` and `series`, which are C# `int`, so the redefinition cannot over-reject elsewhere. A scan of every committed raw output under `evals/` finds no `number` or `series` that is a float or has 10 or more digits, so no published verdict moves; `just replay-gate` re-run here ends `gate: OK: 20 cases equal gate-baseline-1`.
- WR-02: both duplicate-key values now match the access-key pattern, so the test fails on a last-wins grader in both orders.
- IN-01 to IN-04: the Domain theory, the installment tail check and its new test, the missing-block message pins and the README bullet are correct.

Run here: `test_grader.py`, `test_danfe_labels.py`, `test_dataset_text_equals_xml.py` (320 passed), `test_readme_drift.py` (30 passed), `Carimbo.Domain.Tests` (187 passed).

What remains is one documentation mismatch and three small quality items. No critical issue.

## Warnings

### WR-03: README Phase 8 verification bullet still says the review findings are "all open"

**File:** `README.md:368`
**Issue:** The bullet says the code review "found 0 critical issues, 2 warnings and 4 info findings, all open in `08-REVIEW-DISPOSITION.md` at verification". The linked file now records all six as `fixed` with `open: 0` (and this is round 2 of the review). A reader who follows the link finds the opposite of what the bullet implies, and the sibling Phase 7 and Phase 6 bullets state the post-fix outcome. The README is the audience-facing evidence document and AGENTS.md requires its verification statements to match the committed artifacts. `test_readme_drift.py` does not check this sentence, so the drift is silent.
**Fix:** Rewrite to the final state, for example: "found 0 critical issues, 2 warnings and 4 info findings in round 1, all six fixed ([`08-REVIEW-FIX.md`], [`08-REVIEW-DISPOSITION.md`]); round 2 found ...". Update the counts again once this round's findings are dispositioned.

## Info

### IN-05: The fallback message of `_installment_problems` is misleading when the departure is not at the start

**File:** `python/tests/test_dataset_text_equals_xml.py:438`
**Issue:** When `printed.endswith(expected)` fails and every triple is still found in order (extra text after the last triple, or between two triples), the function returns `installments[0]: ... is not the exact start of the printed installments`. The comment says "extra text around the first triple", but trailing text or a gap between triples also lands here, so the message blames the wrong place. It never causes a false pass; it only misleads whoever debugs a failure.
**Fix:** Word the fallback neutrally ("installments are not the exact tail of the FATURA / DUPLICATAS region") or add a separate branch for `not printed.endswith(expected)` versus `len(printed) - len(expected) not in starts`.

### IN-06: The known pydantic-versus-.NET integer difference is pinned as expected behaviour and described as unfixable, though a bound check would close it

**File:** `python/tests/test_grader.py:548-549`, `python/src/carimbo_evals/grader.py:171`, `docs/DECISIONS.md` (D-69 amendment)
**Issue:** `test_an_integer_beyond_int32_is_schema_invalid_to_the_jsonschema_check` asserts `schema_valid_pydantic is True` for `99999999999` and its comment says "the grader cannot reproduce .NET there". That is not true: the same module already reproduces it for the other flag with a one-line bound, and `_schema_grades` could apply the same range check to `number` and `series` after the strict pydantic parse. Unlike the oversized-amount difference (which needs a schema change and so moves every cache key), this one has no such cost. The test also locks the divergence in, so a later fix would have to rewrite it.
**Fix:** Either close it (reject an out-of-range `number` or `series` in `_schema_grades` and flip the assertion to False, False), or reword the comment and the D-69 amendment to say the difference is accepted by choice, not that the grader cannot reproduce it.

### IN-07: The grader module docstring does not mention the duplicate-key and integer rules

**File:** `python/src/carimbo_evals/grader.py:3`
**Issue:** The docstring lists only "full-matches every `pattern` and checks `format: date`" as the ways the jsonschema verdict mirrors the .NET parse boundary. After Phase 8 it also rejects repeated keys (`_reject_duplicate_keys`, which applies to both flags) and non-int32 integers (`_is_wire_int`). The next reader of the module header will assume the verdict is looser than it is.
**Fix:** Add one sentence: "It also refuses a repeated JSON key and, for an integer field, a float or a value outside the int32 range."

---

_Reviewed: 2026-12-10T15:00:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
