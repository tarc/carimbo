---
phase: 07-deterministic-checks
fixed_at: 2026-12-03T00:00:00Z
review_path: /home/tarci/projects/carimbo/.planning/phases/07-deterministic-checks/07-REVIEW.md
iteration: 2
findings_in_scope: 8
fixed: 8
skipped: 0
status: all_fixed
---

# Phase 7: Code Review Fix Report

**Fixed at:** 2026-12-03
**Source review:** /home/tarci/projects/carimbo/.planning/phases/07-deterministic-checks/07-REVIEW.md
**Iteration:** 2

**Summary:**
- Findings in scope: 8
- Fixed: 8
- Skipped: 0

Verification ran in the main checkout (no worktree). After the last commit, `just check` exited 0 (2413 .NET tests, 3728 pytest tests, the 40 e2e tests, `docs ok`, `secrets ok`), `just replay-all` reported "8 run(s), 0 did not match", and `just replay-gate` reported "gate: OK: 20 cases equal gate-baseline-1". No paid recipe was run, and no committed `evals/` file changed.

## Fixed Issues

### WR-01: `model_access_key_correct` is false for cases where the model gave no key at all, which biases `key_source.model_key_correct`

**Files modified:** `python/src/carimbo_evals/grader.py`, `python/src/carimbo_evals/summary.py`, `python/tests/test_key_source.py`
**Commit:** 00858ad
**Applied fix:** `_key_evidence` now sets `model_access_key_correct` only when `key_source` is a string; a key object with a null source (refused, truncated, non-JSON, infrastructure failure) gives `None`. The `unassigned` wording in the `key_source_block` docstring now names those outcomes. A new test in `test_key_source.py` grades a refused record carrying `key: {key_source: null, model_access_key: null, barcode: {...}}` and asserts `None`, `unassigned == 1` and `model_key_correct == {correct: 2, n: 3}`. `just replay-all` (8 runs, 0 did not match) and `just replay-gate` still passed, and no committed `evals/reports/*/summary.json` was touched.

### WR-02: A recipient-guard tool failure drops the status guard's record, so the guard counts undercount

**Files modified:** `dotnet/src/Carimbo.Agent/AgentRunner.cs`, `dotnet/tests/Carimbo.Agent.Tests/RecipientGuardTests.cs`
**Commit:** c233254
**Applied fix:** `ToolFailed` takes an optional `AgentGuard? statusGuard = null` and puts it in the result. The four failure paths in `RecipientGuardAsync` (invoice call, policy call, unreadable recipient, unreadable buyer) pass `statusGuard`. The decision is still the fail-closed escalate with cause `tool_failed`; `RecipientGuard` stays null. The status-guard failures and the tool-listing failure keep a null guard because no status guard record exists there. `AssertToolFailed` in `RecipientGuardTests` now also asserts the status guard record survives (`success`, not overridden, `get_extraction_status` call), so all five recipient-failure tests pin it. `just golden` regenerated nothing (the goldens do not cover this path), and the full .NET suite passed (2411 tests).

### WR-03: The gate's replay identity does not include the barcode switch

**Files modified:** `python/src/carimbo_evals/gate.py`, `python/tests/test_gate.py`, `evals/gate/ci-subset.json`
**Commit:** aaf1561
**Applied fix:** `access_key_barcodes` was added to `IDENTITY_CONFIG_KEYS`. The committed baseline had no such key, so `just replay-gate` failed with `identity.config.access_key_barcodes: baseline absent, actual ["true"]`. The baseline was rebuilt with the gate verbs, not by hand: `carimbo-evals gate init` from `evals/reports/claude-haiku-5-5-dev-20261203t123038z` and its fixtures, then `just replay-gate update`. The only diff in `evals/gate/ci-subset.json` is the added `identity.config.access_key_barcodes: ["true"]`; the metrics are identical. A new parametrized test in `test_gate.py` checks that a mismatched switch (`["false"]` vs `["true"]`, in both directions, and `[]` vs `["true"]`) is reported naming the key, and that the matching summary still passes. `just replay-gate` then passed (20 cases equal gate-baseline-1).

### IN-01: README still names the decision contract `decision-1`

**Files modified:** `README.md`
**Commit:** d65d04f
**Applied fix:** The "Decision eval contract" bullet in the Agent slice section now reads `decision-2` and says the outcome carries a `recipient_guard` block since Phase 7 (confirmed against `OutcomeBlock.recipient_guard` in `decision_contract.py` and `DECISION_CONTRACT_VERSION = "decision-2"` in `runner.py`). `python/tests/test_readme_drift.py` still passes (30 tests). No test change: the drift test does not cover this bullet, and a string-pinning test for prose would only restate the sentence.

### IN-02: `count-misses` can print case ids on refusal, contrary to the "no case id" promise

**Files modified:** `python/src/carimbo_evals/replay.py`, `python/tests/test_count_misses.py`
**Commit:** 56e767c
**Applied fix:** The "no case files in DIR for: ids" refusal in `_send` (and the unreadable-case-set refusal beside it) is now a `CaseFilesRefusal`, a `ReplayRefusal` subclass carrying the number of missing cases. `replay` and `replay_report` still name the ids, since they are useful there. `count_misses` catches it and re-raises `ReplayRefusal("N graded case(s) have no case files in DIR")` with no ids (`from None`, so the chained message does not carry them either). The exit code stays 2. Two tests were added: one at the function level and one through the CLI (`exit_code == 2`, the count in the output, none of the graded or missing case ids in it, no request sent). Both fail on the previous code. The D-67 record was not changed: it states the command prints no case id, which now holds on refusals too.

### IN-03: `count_misses` refuses a mixed-switch report although it overwrites the switch

**Files modified:** `python/src/carimbo_evals/replay.py`, `python/tests/test_count_misses.py`
**Commit:** b98e759
**Applied fix:** `build_overrides` takes a keyword-only `rebuild_barcode: bool = True`; `count_misses` passes `False`, so the recorded `access_key_barcodes` list is never read there and `access_key_barcode` is then set to `True` as before. The default keeps every other caller, and so replay, refusing a mixed switch. Tests: a report with `config.access_key_barcodes == ["false", "true"]` is counted (3 cases, 1 miss, every request carries `access_key_barcode: true`), and `build_overrides` on the same report still raises "access_key_barcodes holds 2 values". The counted test fails on the previous code. This finding and IN-02 touch the same two files; the work was split into two commits by hunk.

### IN-04: `justfile` empty-array expansions under `set -u` fail on bash older than 4.4, and the model regex runs after interpolation

**Files modified:** `justfile`, `python/tests/test_repo_layout.py`
**Commit:** f48b1a9
**Applied fix:** `decisions` and `_decisions-run` are now `[positional-arguments]` recipes (the pattern `_with-provider-key` and `_with-replay-api` already use). They read MODEL and RESERVE as `$3` and `$4`, so the reserve and model-id checks run on the value before anything uses it, and `decisions` forwards `"$3" "$4"` quoted (an empty MODEL still keeps RESERVE in place). No `{{ model }}` or `{{ reserve }}` remains in either body. Empty-array expansions now use `${arr[@]+"${arr[@]}"}` for `model_args`, `replay_env` and `tools_env` (the last in `_with-replay-api`, which this phase touched). `max_cost` and `cache_mode` stay interpolated, as the review's earlier note left them, so the shared `KEYLESS_READ_ONLY_PAIRS` pin still holds for skeleton and dev-split. `just decisions 1.00 read_only` stays keyless and the paid modes stay on `_with-provider-key`.

Beyond the cited recipes, `replay_env` has the same expansion in `_skeleton-run` and `_dev-split-run` (recipes this phase did not touch); the same portable form was applied there, since it is one token each and every existing pin still matches. Tests added or changed in `test_repo_layout.py`: the forwarded form `"$3" "$4"`; the positional attribute on both recipes and the absence of `{{ model }}`/`{{ reserve }}`; the checks preceding first use; the portable array form with no bare expansion left; two new model-id refusals that also pin the argument order (the dry run can no longer show values); and a test that a hostile value (`x"; touch MARKER; "`, as MODEL or as RESERVE) exits 2 and never creates the marker. With the old `justfile`, five of these tests fail. `devenv shell -- uv run --project python pytest python/tests/test_e2e_recipe_replay.py -q -m e2e -k decisions` passed (1 test), `just --dry-run decisions ...` shows the forwarding for both the read_only and keyed paths, and no paid mode was run. The bash 3.2 behaviour itself was checked on the expansion form only (`set -u; a=(); ${a[@]+"${a[@]}"}` gives an empty result), not on a bash 3.2 binary.

### IN-05: `PdfiumZxingKeyReader.DecodeCode128` can dereference a null bitmap, which would escape the "never throws for document content" contract

**Files modified:** `dotnet/src/Carimbo.Extraction/Barcode/PdfiumZxingKeyReader.cs`, `dotnet/tests/Carimbo.Extraction.Tests/BarcodeKeyReaderTests.cs`
**Commit:** 8470c39
**Applied fix:** `DecodeCode128` returns an empty list when the gray copy is null (the ladder then reports `no_symbol`), and passes `gray.RowBytes` as the row stride to the `ImageView` constructor; ZXingCpp 0.5.3 accepts it (the project builds, and the real-decode tests over every dev case still pass). The gray conversion is now a parameter of an `internal static DecodeCode128(SKBitmap, Func<SKBitmap, SKBitmap?>)` (visible to `Carimbo.Extraction.Tests` only, as the existing test constructor is), with the public constructor passing `bitmap.Copy(Gray8)`. That seam allowed a test without a native hack: `A_failed_gray_conversion_decodes_nothing_instead_of_throwing` passes a conversion returning null and asserts an empty result; a second test decodes a blank gray page to no text through the real conversion. Because the failure is made by the injected conversion, the test does not prove that Skia's own `Copy` can return null, only that the reader is safe when it does.

---

_Fixed: 2026-12-03_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 2_
