---
phase: 08-grader-and-test-findings
fixed_at: 2026-12-10T00:00:00Z
review_path: /home/tarci/projects/carimbo/.planning/phases/08-grader-and-test-findings/08-REVIEW.md
iteration: 2
findings_in_scope: 1
fixed: 1
skipped: 0
status: all_fixed
---

# Phase 8: Code Review Fix Report

**Fixed at:** 2026-12-10
**Source review:** /home/tarci/projects/carimbo/.planning/phases/08-grader-and-test-findings/08-REVIEW.md
**Iteration:** 2

**Summary:**
- Findings in scope this round (round 2 of the review, `critical_warning` scope): 1 (WR-03)
- Fixed: 1
- Skipped: 0
- Out of scope this round: IN-05, IN-06 and IN-07 (Info), left untouched and still open.
- Carried over from round 1 (iteration 1, not counted in the frontmatter): WR-01, WR-02, IN-01, IN-02, IN-03 and IN-04, all fixed, with their original commits below, so this file stays the full record.

Edits and commits were made in the main checkout on `gsd/phase-08-grader-and-test-findings`, with no worktree. Verification ran in the main checkout, so the numbers are reproducible from it. Nothing was pushed.

## Fixed Issues

### WR-03: README Phase 8 verification bullet still says the review findings are "all open"

**Files modified:** `README.md`
**Commit:** fad8356
**Applied fix:** The Phase 8 bullet under Verification and UAT now states the final state of the review: 0 critical, 3 warnings and 7 info findings over two rounds; round 1 found 2 warnings and 4 info findings, all six fixed; round 2 found 1 warning and 3 info findings, the warning fixed and IN-05 to IN-07 open because they are outside the default fix scope. It links `08-REVIEW-FIX.md` and `08-REVIEW-DISPOSITION.md`. The "all open ... at verification" wording is gone. `uv run --project python pytest python/tests/test_readme_drift.py -q`: 30 passed. `08-REVIEW-DISPOSITION.md` still lists WR-03 as `open` until the orchestrator re-runs the disposition step.

### WR-01: Grader jsonschema verdict still accepts integer-field values that .NET rejects, and D-69 does not list them

**Files modified:** `python/src/carimbo_evals/grader.py`, `python/tests/test_grader.py`, `python/tests/test_e2e_fake.py`, `docs/DECISIONS.md`, `README.md`
**Commit:** 4b6437a (round 1; status: fixed: requires human verification, since it is a logic change)
**Applied fix:** (carried over from round 1)
- `_StrictValidator` redefines the Draft 2020-12 `integer` type with `_is_wire_int`: a non-bool `int` in -2^31 to 2^31-1. An integral float and an integer beyond int32 are now schema-invalid under the `jsonschema` flag. No committed schema, cache key or published score was touched.
- New tests in `python/tests/test_grader.py` for integral floats, values beyond int32 (the pydantic flag pinned True, the stated remaining difference) and the int32 bounds themselves.
- `docs/DECISIONS.md`: a bullet marked "Amendment, 2026-12-10" was added to D-69; `README.md` and a `test_e2e_fake.py` comment were aligned.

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

This round (WR-03):
- `uv run --project python pytest python/tests/test_readme_drift.py -q`: 30 passed, before the commit. Documentation-only change, so no replay or .NET run was needed.

Round 1 (carried over): `just replay-gate` exit 0 (`gate: OK: 20 cases equal gate-baseline-1`), `just replay-all` exit 0 (8 runs, 0 did not match), `just py-check` exit 0 (3821 passed), `just dotnet-check` exit 0 (2452 passed).

## Skipped Issues

None. IN-05, IN-06 and IN-07 were out of scope for `critical_warning` and were not attempted; they remain open in the review.

---

_Fixed: 2026-12-10_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 2_
