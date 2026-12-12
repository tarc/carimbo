---
phase: 08-grader-and-test-findings
fixed_at: 2026-12-11T12:30:00Z
review_path: /home/tarci/projects/carimbo/.planning/phases/08-grader-and-test-findings/08-REVIEW.md
iteration: 4
findings_in_scope: 1
fixed: 1
skipped: 0
status: all_fixed
---

# Phase 8: Code Review Fix Report

**Fixed at:** 2026-12-11
**Source review:** /home/tarci/projects/carimbo/.planning/phases/08-grader-and-test-findings/08-REVIEW.md
**Iteration:** 4

**Summary:**
- Findings in scope this pass (round 3 of the review, `all` scope): 1 (IN-08)
- Fixed: 1
- Skipped: 0
- Carried over, not counted in the frontmatter: IN-05, IN-06 and IN-07 (fixed in iteration 3), WR-03 (fixed in iteration 2, commit fad8356) and the six round-1 findings WR-01, WR-02, IN-01, IN-02, IN-03 and IN-04 (fixed in iteration 1), all under the same headings with their original files and commits, so this file stays the full record. With this pass all 11 findings over the three rounds are fixed.

Edits and commits were made in the main checkout on `gsd/phase-08-grader-and-test-findings`, with no worktree. Verification ran in the main checkout, so the numbers are reproducible from it. Nothing was pushed.

## Fixed Issues

### IN-08: The e2e comment lists the int32 overflow inside a sentence about differences left unfixed

**Files modified:** `python/tests/test_e2e_fake.py`, `README.md`
**Commit:** 4556157
**Applied fix:** The comment now reads "That difference is known and left unfixed. An integer beyond the int32 range is not one of them: the grader refuses it under both flags (D-69 amendment)." Comment only, no behaviour change. As the review's ledger note asked, the README Phase 8 verification bullet (line 368) was updated to the final state: 0 critical, 3 warnings and 8 info findings over three rounds, all 11 fixed (round 1: 2 warnings and 4 info; round 2: 1 warning and 3 info; round 3: 1 info), keeping the links to `08-REVIEW-FIX.md` and `08-REVIEW-DISPOSITION.md`. No other README sentence states the Phase 8 review count. `test_readme_drift.py` and `test_repo_layout.py`: 97 passed; `test_e2e_fake.py -m e2e`: 7 passed; ruff check and ruff format --check clean.

### IN-05: The fallback message of `_installment_problems` is misleading when the departure is not at the start

**Files modified:** `python/tests/test_dataset_text_equals_xml.py`
**Commit:** 536b9fc
**Applied fix:** The fallback now reads `installments[0]: the printed installments are not the exact tail of the FATURA / DUPLICATAS region`, which no longer blames the start when the departure is trailing text or a gap between triples. The `installments[` field-path prefix is kept because the tests and `printed_problems` rely on it. The comment above it lists extra text before, between or after the triples, or a first triple that does not start its line. The check itself is unchanged. `pytest python/tests/test_dataset_text_equals_xml.py`: 116 passed; ruff check and format clean.

### IN-06: The known pydantic-versus-.NET integer difference is pinned as expected behaviour and described as unfixable, though a bound check would close it

**Files modified:** `python/src/carimbo_evals/grader.py`, `python/tests/test_grader.py`, `python/tests/test_e2e_fake.py`, `docs/DECISIONS.md`, `README.md`
**Commit:** 9d1e4bc (status: fixed: requires human verification, since it is a logic change)
**Applied fix:** I took the "close it" route. `_schema_grades` now keeps the parsed model from the strict pydantic parse and sets `pydantic_valid` only when `number` and `series` are inside int32 (a new `_in_int32` helper, shared with `_is_wire_int`). The committed schema has exactly two `"type": "integer"` fields, `number` and `series`, so nothing else needed the bound. `test_an_integer_beyond_int32_is_schema_invalid_to_the_jsonschema_check` became `test_an_integer_beyond_int32_is_schema_invalid_under_both_checks` and asserts False, False; a new `test_a_series_beyond_int32_is_schema_invalid_under_both_checks` covers `series`. The D-69 amendment, the README "still differ" bullet (about line 381) and the `test_e2e_fake.py` comment no longer list the integer overflow as a remaining difference; the oversized amount is the one left. `docs/RESULTS.md` had no such text, so it was not touched. No published verdict moved: `just replay-gate` ended `gate: OK: 20 cases equal gate-baseline-1` and `just replay-all` ended `replay-all: 8 run(s), 0 did not match`, both exit 0.

### IN-07: The grader module docstring does not mention the duplicate-key and integer rules

**Files modified:** `python/src/carimbo_evals/grader.py`
**Commit:** 0c13d09
**Applied fix:** The module docstring now says the verdict also refuses a repeated JSON key and, for an integer field, a float or a value outside the int32 range, and that the pydantic verdict refuses the same three (true after IN-06). `pytest python/tests/test_grader.py`: 167 passed; ruff check and format clean.

### WR-03: README Phase 8 verification bullet still says the review findings are "all open"

**Files modified:** `README.md`
**Commit:** fad8356 (carried over from iteration 2), updated in 4dbcf89
**Applied fix:** In iteration 2 the Phase 8 bullet was rewritten to state the post-fix outcome instead of "all open". In this pass (4dbcf89) it was updated to the final state: 0 critical, 3 warnings and 7 info findings over two rounds, all 10 fixed (round 1: 2 warnings and 4 info, all six fixed; round 2: 1 warning and 3 info, all four fixed). It keeps the links to `08-REVIEW-FIX.md` and `08-REVIEW-DISPOSITION.md`. `test_readme_drift.py`: 30 passed.

### WR-01: Grader jsonschema verdict still accepts integer-field values that .NET rejects, and D-69 does not list them

**Files modified:** `python/src/carimbo_evals/grader.py`, `python/tests/test_grader.py`, `python/tests/test_e2e_fake.py`, `docs/DECISIONS.md`, `README.md`
**Commit:** 4b6437a (round 1; status: fixed: requires human verification, since it is a logic change)
**Applied fix:** (carried over from round 1)
- `_StrictValidator` redefines the Draft 2020-12 `integer` type with `_is_wire_int`: a non-bool `int` in -2^31 to 2^31-1. An integral float and an integer beyond int32 are now schema-invalid under the `jsonschema` flag. No committed schema, cache key or published score was touched.
- New tests in `python/tests/test_grader.py` for integral floats, values beyond int32 and the int32 bounds themselves.
- `docs/DECISIONS.md`: a bullet marked "Amendment, 2026-12-10" was added to D-69; `README.md` and a `test_e2e_fake.py` comment were aligned. (The pydantic-flag half of the difference this recorded was closed afterwards by IN-06 above.)

### WR-02: The "invalid-last" duplicate-key grader test passes on the pre-phase lenient grader

**Files modified:** `python/tests/test_grader.py`, `dotnet/tests/Carimbo.Domain.Tests/DomainTests.cs`
**Commit:** 90ad32a (round 1)
**Applied fix:** (carried over from round 1) The Python test uses `other_key`, the real access key with its last digit changed, so both values match the pattern and only the duplicate rule can produce False, False in either order. The .NET twin was renamed to match, behaviour unchanged.

### IN-01: The no-echo enum theory depends on digits not occurring in a message that carries line numbers and byte positions

**Files modified:** `dotnet/tests/Carimbo.Domain.Tests/DomainTests.cs`
**Commit:** 8fb158c (round 1)
**Applied fix:** (carried over from round 1) The theory cuts the message at ` | LineNumber:` before the no-echo assertion and asserts the marker is present; the `CanOccurInTheMessage` helper and the `"0"` skip were removed.

### IN-02: Installment check has no leading boundary, so a renderer that prefixes extra characters to a number passes

**Files modified:** `python/tests/test_dataset_text_equals_xml.py`
**Commit:** 9afe541 (round 1)
**Applied fix:** (carried over from round 1) The check requires the stripped region to end with the exact concatenation of the expected triples, starting at a line start; a new test covers an extra leading character on an installment number.

### IN-03: The missing-block test accepts any single problem, so it cannot tell the two doctored pages apart

**Files modified:** `python/tests/test_danfe_labels.py`
**Commits:** 6b69708, 7d808fe (round 1; the second wraps a line past ruff's 100 columns)
**Applied fix:** (carried over from round 1) Each doctored page now asserts its own distinguishing substring is in the single problem and the other page's is not.

### IN-04: README Phase 4 verification bullet has a broken sentence

**Files modified:** `README.md`
**Commit:** a4a562d (round 1)
**Applied fix:** (carried over from round 1) Reworded so WR-01 (quick task 261203-upp, commit 21c4a29) and WR-02 (Phase 8) are fixed and the other 10 stay open.

## Verification

Run from the repo root in the main checkout.

This pass (iteration 4, IN-08): `test_readme_drift.py` and `test_repo_layout.py` 97 passed; `test_e2e_fake.py -m e2e` 7 passed; ruff check and ruff format --check clean. Nothing else was re-run.

Iteration 3:
- `uv run --project python pytest` on each touched test file before its commit: `test_dataset_text_equals_xml.py` 116 passed; `test_grader.py` 167 passed; `test_grader.py`, `test_e2e_fake.py` and `test_readme_drift.py` together 197 passed; `test_readme_drift.py` 30 passed. ruff check, ruff format --check and pyright (`-p python`) clean after the grader change.
- IN-06 gate check: `just replay-gate` exit 0 (`gate: OK: 20 cases equal gate-baseline-1`); `just replay-all` exit 0 (`replay-all: 8 run(s), 0 did not match`).
- Final `just py-check`: exit 0, 3823 passed, 40 deselected, 1 warning.

Round 1 (carried over): `just replay-gate` exit 0, `just replay-all` exit 0 (8 runs, 0 did not match), `just py-check` exit 0 (3821 passed), `just dotnet-check` exit 0 (2452 passed). No .NET file changed in this pass, so `just dotnet-check` was not re-run.

## Skipped Issues

None.

---

_Fixed: 2026-12-11_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 4_
