---
phase: 07-deterministic-checks
reviewed: 2026-12-03T00:00:00Z
depth: standard
files_reviewed: 15
files_reviewed_list:
  - README.md
  - dotnet/src/Carimbo.Agent/AgentRunner.cs
  - dotnet/src/Carimbo.Extraction/Barcode/PdfiumZxingKeyReader.cs
  - dotnet/tests/Carimbo.Agent.Tests/RecipientGuardTests.cs
  - dotnet/tests/Carimbo.Extraction.Tests/BarcodeKeyReaderTests.cs
  - evals/gate/ci-subset.json
  - justfile
  - python/src/carimbo_evals/gate.py
  - python/src/carimbo_evals/grader.py
  - python/src/carimbo_evals/replay.py
  - python/src/carimbo_evals/summary.py
  - python/tests/test_count_misses.py
  - python/tests/test_gate.py
  - python/tests/test_key_source.py
  - python/tests/test_repo_layout.py
findings:
  critical: 0
  warning: 1
  info: 3
  total: 4
  necessity: 0
status: issues_found
---

# Phase 7: Code Review Report (re-review after the eight review fixes)

**Reviewed:** 2026-12-03
**Depth:** standard
**Files Reviewed:** 15

## Summary

This is an incremental re-review of the changes made by the eight review fixes (WR-01 to WR-03, IN-01 to IN-05), taken from `git diff-tree -p 2b6d368 HEAD`. I read the changed hunks and their surroundings. Nothing was re-run, since `just check` and `just replay-gate` were reported green.

All eight fixes do what their commit messages say. I found no regression in the fixed code:

- **WR-01** (`grader.py`): `model_access_key_correct` is `None` only when `key_source` is not a string. The `summary.py` consumer (line 350) already filters on `is not None`, so the denominator is correct.
- **WR-02** (`AgentRunner.cs`): `statusGuard` is always in scope and non-null at the four `ToolFailed` call sites in `RecipientGuardAsync`. The status-guard and listing failures, which come before any guard record exists, correctly keep the null default. `DecisionEndpoint.cs` and `decision_contract.py` accept a guard together with `tool_failure`, and the grader's `guard_tool_calls` simply counts the now-present status call.
- **WR-03** (`gate.py`, baseline): The key is added to `IDENTITY_CONFIG_KEYS`. `compare.py` already lists it, so the two identity lists agree. The baseline diff is the single added key.
- **IN-02 and IN-03** (`replay.py`): `from None` keeps the ids out of the chained message. `select_case_ids` and the other refusals in the `count_misses` path name no case id. `rebuild_barcode=False` only skips the barcode rebuild, and the switch is forced to `True` right after.
- **IN-04** (`justfile`): `$3` and `$4` are read from positional arguments, so they are no longer interpolated into the script text. The `${arr[@]+"${arr[@]}"}` idiom is correct. `key_env` always holds `env`, so it needs no guard.
- **IN-05** (`PdfiumZxingKeyReader.cs`): A null gray copy returns an empty list. `using var` on a null value is legal. The `ImageView` is consumed inside the `using` scope, because the result is materialized by the collection expression.

What remains is documentation drift the README edit left behind, plus two small leftovers around IN-04 and WR-01. No necessity findings.

Note for the orchestrator: `README.md` line 349 cites the previous review as "0 critical issues, 3 warnings and 5 info findings". This report replaces that file, so the cited counts will no longer describe it unless the README or the disposition record is updated.

## Warnings

### WR-01: README still says Phase 7 "is in progress" in two places, contradicting the Status row set to Complete in the same commit

**File:** `README.md:5` and `README.md:86`
**Issue:** The fix commit changed the Status table row to `Complete (2026-12-03)` (line 18). Line 5 still reads "Phase 7, Deterministic checks, is in progress until its verification." Line 86, at the end of the "Deterministic checks (Phase 7)" section, still reads "The phase is in progress until verification." `python/tests/test_readme_drift.py` checks the Status rows against the ROADMAP but not these sentences, so the gate passes. The README is the document reviewers read first, and the project rules require it to reflect the completed phase before `/gsd-ship`. The same file now says both Complete and in progress.
**Fix:** Rewrite both sentences in the past tense and state the Phase 7 completion date, as the Phase 6 sentence in line 5 does ("Phase 7, Deterministic checks, is complete (2026-12-03)"). In line 86, drop the last sentence or replace it with "The phase is complete (2026-12-03)."

## Info

### IN-01: IN-04 closed the injection for MODEL and RESERVE only; `max_cost` and `cache_mode` are still pasted into the same scripts before any check

**File:** `justfile:829-832, 853-854, 875`
**Issue:** In `decisions` and `_decisions-run`, `{{ max_cost }}` and `{{ cache_mode }}` are still interpolated into the script text, unquoted in `exec ... _decisions-run {{ max_cost }} ...` and inside `awk -v cap="{{ max_cost }}"`. They are validated nowhere. `just decisions '1.00; touch x'` therefore still executes a command, the very behaviour the new test `test_just_decisions_never_executes_a_model_or_reserve_value` pins as fixed for the other two parameters. The new comment above the recipe, "never interpolated into its text", is accurate only for MODEL and RESERVE. This is the user's own local CLI and not a trust boundary, and the fix report states that `max_cost` and `cache_mode` were left interpolated on purpose, so this is documentation and consistency, not exploitability.
**Fix:** Either word the comment as "MODEL and RESERVE (the free-text arguments)", or read all four as `$1` to `$4`. If you switch to `$1` and `$2`, keep `KEYLESS_READ_ONLY_PAIRS` in sync, because the keyless pin on the shared `{{ cache_mode }}` text would change.

### IN-02: `_key_evidence` docstring still says the three outcome-derived members are `None` only without `outcome.key`

**File:** `python/src/carimbo_evals/grader.py:215-220`
**Issue:** After WR-01 the fourth member, `model_access_key_correct`, is also `None` when `outcome.key` exists but carries no source (refused, truncated, non-JSON, schema invalid). The comment at lines 236-237 says so, but the function docstring, which is what readers of the contract consult, still describes the old rule ("None without it").
**Fix:** Add to the docstring: "`model_access_key_correct` is also `None` when the key object has no source, because the model's reading was never parsed."

### IN-03: The portable-array test pins three arrays but not the two other `replay_env` sites IN-04 changed

**File:** `python/tests/test_repo_layout.py:638-651`
**Issue:** `test_empty_array_expansions_in_the_decision_and_replay_recipes_are_set_u_safe` checks `_decisions-run` (`model_args`, `replay_env`) and `_with-replay-api` (`tools_env`). IN-04 also changed `replay_env` in `_skeleton-run` and `_dev-split-run`, and the fix report says so, but the test does not cover them. A later edit that puts a bare `"${replay_env[@]}"` back into either recipe would pass the suite and fail only on bash older than 4.4 (macOS system bash 3.2).
**Fix:** Add `("_skeleton-run", "replay_env")` and `("_dev-split-run", "replay_env")` to the parametrization tuple.

---

_Reviewed: 2026-12-03_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
