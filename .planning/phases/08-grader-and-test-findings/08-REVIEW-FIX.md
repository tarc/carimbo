---
phase: 08-grader-and-test-findings
fixed_at: 2026-12-10T00:00:00Z
review_path: /home/tarci/projects/carimbo/.planning/phases/08-grader-and-test-findings/08-REVIEW.md
iteration: 1
findings_in_scope: 6
fixed: 6
skipped: 0
status: all_fixed
---

# Phase 8: Code Review Fix Report

**Fixed at:** 2026-12-10
**Source review:** /home/tarci/projects/carimbo/.planning/phases/08-grader-and-test-findings/08-REVIEW.md
**Iteration:** 1

**Summary:**
- Findings in scope: 6 (WR-01, WR-02, IN-01, IN-02, IN-03, IN-04)
- Fixed: 6
- Skipped: 0

WR-01 and WR-02 were fixed in an earlier pass and are carried over here with their commits. IN-01 to IN-04 were fixed in this pass. Edits and commits were made in the main checkout on `gsd/phase-08-grader-and-test-findings`, with no worktree. Every verification command below ran in the main checkout, so the numbers are reproducible from it. Nothing was pushed. No production code or generated file was touched in this pass, so no replay run was needed for IN-01 to IN-04.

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
- `docs/DECISIONS.md`: D-69's original text is unchanged. A bullet marked "Amendment, 2026-12-10" was added to its Decision list. It says the `jsonschema` verdict now refuses integral floats and integers outside int32, and that pydantic still accepts `99999999999`, which makes that a second known remaining difference (pydantic flag only) next to the oversized amount.
- `README.md`: the "Not measured yet" bullet now states the pydantic-flag difference alongside the oversized amount. The Phase 8 "Grader schema verdict" bullet lists the new refusals.
- `python/tests/test_e2e_fake.py` comment: no longer claims the oversized amount is the only remaining difference.

### WR-02: The "invalid-last" duplicate-key grader test passes on the pre-phase lenient grader

**Files modified:** `python/tests/test_grader.py`, `dotnet/tests/Carimbo.Domain.Tests/DomainTests.cs`
**Commit:** 90ad32a
**Applied fix:**
- The Python test now uses `other_key`: the real access key with its last digit changed. Both values match the pattern, so only the duplicate rule can produce False, False in either order. The parametrization ids became `other-first` and `other-last`.
- The .NET twin renames the local `invalid` to `otherKey`, and `invalidFirst` and `invalidLast` to `otherFirst` and `otherLast`. Its behaviour is unchanged.

### IN-01: The no-echo enum theory depends on digits not occurring in a message that carries line numbers and byte positions

**Files modified:** `dotnet/tests/Carimbo.Domain.Tests/DomainTests.cs`
**Commit:** 8fb158c
**Applied fix:**
- Measured the exact message with a scratch test (removed before committing). It reads `The JSON value could not be converted to Carimbo.Domain.Recipient. Path: $.recipient.tax_id_kind | LineNumber: 0 | BytePositionInLine: 308.`
- The theory now cuts the message at ` | LineNumber:` before the no-echo assertion, and asserts the marker is present so the cut can never silently become a no-op. What remains is the text and the path, which contain no digits, so the assertion no longer depends on the fixture's byte positions.
- The `CanOccurInTheMessage` helper, its "measured" comment and the `"0"` skip are removed, because `"0"` can no longer match. Only the empty spelling (`""` and `"\"\""`) stays skipped inline, since the empty string is a substring of every message. The intent is unchanged: the enum value is never echoed.

### IN-02: Installment check has no leading boundary, so a renderer that prefixes extra characters to a number passes

**Files modified:** `python/tests/test_dataset_text_equals_xml.py`
**Commit:** 9afe541
**Applied fix:**
- The tight fix passes on all 36 committed cases that have installments. I measured first that the FATURA / DUPLICATAS region is a fixed header (`NÚMERO`, `VALOR ORIGINAL`, `VALOR DO DESCONTO`, `VALOR LÍQUIDO` and their values) followed by the installment line, so the region is not purely the triples. The check therefore requires the stripped region to end with the exact concatenation of the expected triples and that concatenation to start at a line start, the same line-start idea `_item_problems` uses.
- When it fails, the first expected triple missing in order is named as `installments[N]`. If every triple is found, `installments[0]` is reported as not the exact start. The docstring and the module docstring now say "exact ordered tail ... starting a line".
- New test `test_an_extra_leading_character_on_an_installment_is_a_problem` (first and second installment number, each prefixed with `0`) on a case with two or more installments. I confirmed it fails on the old substring check (both parametrizations failed there with 0 problems reported) and passes on the new one.
- An earlier draft also had an amount-prefix test, which I dropped because the old check already caught it, so it showed nothing about this finding.

### IN-03: The missing-block test accepts any single problem, so it cannot tell the two doctored pages apart

**Files modified:** `python/tests/test_danfe_labels.py`
**Commits:** 6b69708, 7d808fe (a follow-up that wraps one line past ruff's 100 columns, which only `just py-check` caught)
**Applied fix:** For each doctored page the test now asserts that its own distinguishing substring is in the single problem and that the other page's substring is not. The substrings are `heading` for the page without the CÁLCULO DO IMPOSTO heading, and `no TRANSPORTADOR after` for the page cut before TRANSPORTADOR. These are the messages `_totals_block` produces.

### IN-04: README Phase 4 verification bullet has a broken sentence

**Files modified:** `README.md`
**Commit:** a4a562d
**Applied fix:** Reworded as the finding suggests: "WR-01 (quick task 261203-upp, commit 21c4a29) and WR-02 (Phase 8) are fixed, and the other 10 stay open". `python/tests/test_readme_drift.py` passes (it ran as part of `just py-check`).

## Verification

Run from the repo root in the main checkout.

Earlier pass (WR-01, WR-02):
- WR-02 guard proof: with the duplicate hook removed locally, `test_a_duplicate_json_key_is_schema_invalid_under_both_checks[other-first]` and `[other-last]` both FAIL; with the hook restored, both pass.
- WR-01 guard proof: with `grader.py` reverted to the old type check, 7 tests failed and 158 passed; with the fix, 165 passed.
- `just replay-gate`: exit 0, `gate: OK: 20 cases equal gate-baseline-1`. `just replay-all`: exit 0, `8 run(s), 0 did not match`.

This pass (IN-01 to IN-04):
- `uv run --project python pytest python/tests/test_danfe_labels.py -q`: 39 passed.
- `uv run --project python pytest python/tests/test_dataset_text_equals_xml.py -q`: 116 passed (114 before the two new rows).
- `dotnet test --project tests/Carimbo.Domain.Tests`: 187 passed, 0 failed. `dotnet format Carimbo.slnx --verify-no-changes`: clean.
- IN-02 guard proof: the new installment test, run against the pre-fix `_installment_problems`, FAILED on both rows; it passes on the fix.
- `just py-check` (sync, ruff, format, pyright, pytest, readme drift): exit 0, 3821 passed, 40 deselected. A first run failed on one ruff E501 in the IN-03 change, fixed in 7d808fe, then re-run to exit 0.
- `just dotnet-check`: exit 0, 2452 passed, 0 failed.

## Skipped Issues

None.

---

_Fixed: 2026-12-10_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 1_
