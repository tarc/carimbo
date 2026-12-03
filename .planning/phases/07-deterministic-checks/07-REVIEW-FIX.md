---
phase: 07-deterministic-checks
fixed_at: 2026-12-03T00:00:00Z
review_path: /home/tarci/projects/carimbo/.planning/phases/07-deterministic-checks/07-REVIEW.md
iteration: 1
findings_in_scope: 3
fixed: 3
skipped: 0
status: all_fixed
---

# Phase 7: Code Review Fix Report

**Fixed at:** 2026-12-03
**Source review:** /home/tarci/projects/carimbo/.planning/phases/07-deterministic-checks/07-REVIEW.md
**Iteration:** 1

**Summary:**
- Findings in scope: 3
- Fixed: 3
- Skipped: 0

Verification ran in the main checkout (no worktree). `just check` exited 0 after all three commits.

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

---

_Fixed: 2026-12-03_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 1_
