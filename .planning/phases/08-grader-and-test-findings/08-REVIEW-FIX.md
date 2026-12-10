---
phase: 08-grader-and-test-findings
fixed_at: 2026-12-10T00:00:00Z
review_path: /home/tarci/projects/carimbo/.planning/phases/08-grader-and-test-findings/08-REVIEW.md
iteration: 1
findings_in_scope: 2
fixed: 2
skipped: 0
status: all_fixed
---

# Phase 8: Code Review Fix Report

**Fixed at:** 2026-12-10
**Source review:** /home/tarci/projects/carimbo/.planning/phases/08-grader-and-test-findings/08-REVIEW.md
**Iteration:** 1

**Summary:**
- Findings in scope: 2 (WR-01, WR-02; IN-01 to IN-04 were out of scope and untouched)
- Fixed: 2
- Skipped: 0

Edits and commits were made in the main checkout on `gsd/phase-08-grader-and-test-findings`, not in a hand-rolled worktree, because the caller asked for verification from the repo root and for commits on the current branch. Every verification command below ran in the main checkout, so the numbers are reproducible from it. Nothing was pushed.

## Fixed Issues

### WR-01: Grader jsonschema verdict still accepts integer-field values that .NET rejects, and D-69 does not list them

**Files modified:** `python/src/carimbo_evals/grader.py`, `python/tests/test_grader.py`, `python/tests/test_e2e_fake.py`, `docs/DECISIONS.md`, `README.md`
**Commit:** 4b6437a (status: fixed: requires human verification, since it is a logic change)
**Applied fix:**
- `_StrictValidator` now redefines the Draft 2020-12 `integer` type with `_is_wire_int`: a non-bool `int` in -2^31 to 2^31-1. An integral float (`1.0`, `1e0`) and an integer beyond int32 are now schema-invalid under the `jsonschema` flag. No committed schema, cache key or published score was touched.
- New tests in `python/tests/test_grader.py`:
  - Integral floats `1.0`, `1e0` and `2.50e1` for `number`, and `2.0` for `series`: both flags False.
  - `2147483648`, `99999999999` and `-2147483649` for `number`: `jsonschema` False. The pydantic flag is pinned True, which is the stated remaining difference.
  - The int32 bounds themselves, `2147483647`, `-2147483648` and `0`: both flags True.
- `docs/DECISIONS.md`: D-69's original text is unchanged. A bullet marked "Amendment, 2026-12-10" was added to its Decision list. It says the `jsonschema` verdict now refuses integral floats and integers outside int32. It also says pydantic still accepts `99999999999`, which makes that a second known remaining difference (pydantic flag only) next to the oversized amount. Neither D-69 nor the rest of the file had an existing in-record amendment pattern.
- `README.md`: the "Not measured yet" bullet now states the pydantic-flag difference alongside the oversized amount. The Phase 8 "Grader schema verdict" bullet lists the new refusals.
- `python/tests/test_e2e_fake.py` comment: no longer claims the oversized amount is the only remaining difference.

### WR-02: The "invalid-last" duplicate-key grader test passes on the pre-phase lenient grader

**Files modified:** `python/tests/test_grader.py`, `dotnet/tests/Carimbo.Domain.Tests/DomainTests.cs`
**Commit:** 90ad32a
**Applied fix:**
- The Python test now uses `other_key`: the real access key with its last digit changed. Both values match the pattern, so only the duplicate rule can produce False, False in either order. The parametrization ids became `other-first` and `other-last`, because "invalid" no longer describes either value.
- The .NET twin renames the local `invalid` to `otherKey`, and `invalidFirst` and `invalidLast` to `otherFirst` and `otherLast`. Its behaviour is unchanged.

## Verification

Run from the repo root in the main checkout.

- WR-02 guard proof: with the duplicate hook removed locally (`json.loads(raw_output)`), `test_a_duplicate_json_key_is_schema_invalid_under_both_checks[other-first]` and `[other-last]` both FAIL. With the hook restored, both pass. The grader change was reverted with `git checkout`.
- WR-01 guard proof: with `grader.py` reverted to the old type check (the tests kept), the run showed 7 failed and 158 passed. The failures were the three integral-float `number` rows, the integral-float `series` test and the three int32-overflow rows. With the fix restored, 165 passed.
- Targeted tests: `uv run --project python pytest python/tests/test_grader.py python/tests/test_e2e_fake.py python/tests/test_readme_drift.py -q` gave 195 passed, 7 deselected (the e2e-marked ones).
- .NET: `dotnet test --project tests/Carimbo.Domain.Tests` gave 187 passed, 0 failed.
- `just py-check` (ruff, format, pyright, pytest): exit 0, 3819 passed, 40 deselected.
- `just dotnet-check`: exit 0, 2452 passed, 0 failed.
- `just docs-check`: `docs ok`.
- No published score moved (grader verdict changed, so replays were run before committing the WR-01 change):
  - `just replay-gate`: exit 0, `gate: declared exclusions: 0` and `gate: OK: 20 cases equal gate-baseline-1`.
  - `just replay-all`: exit 0, `replay-all: 8 run(s), 0 did not match`.

## Skipped Issues

None. Findings IN-01 to IN-04 were out of scope for this run and remain open in `08-REVIEW.md`.

---

_Fixed: 2026-12-10_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 1_
