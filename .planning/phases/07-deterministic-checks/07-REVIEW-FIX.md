---
phase: 07-deterministic-checks
fixed_at: 2026-12-03T00:00:00Z
review_path: .planning/phases/07-deterministic-checks/07-REVIEW.md
iteration: 1
findings_in_scope: 4
fixed: 4
skipped: 0
status: all_fixed
---

# Phase 7: Code Review Fix Report

**Fixed at:** 2026-12-03
**Source review:** .planning/phases/07-deterministic-checks/07-REVIEW.md
**Iteration:** 1

**Summary:**
- Findings in scope: 4
- Fixed: 4
- Skipped: 0

Fixes were made in the main checkout on `gsd/phase-07-deterministic-checks` (no worktree), and verified there. Nothing was pushed.

## Fixed Issues

### WR-01: README still says Phase 7 "is in progress" in two places, contradicting the Status row set to Complete in the same commit

**Files modified:** `README.md`
**Commit:** 019e82d
**Applied fix:** Line 5 now reads "Phase 7, Deterministic checks, is complete (2026-12-03)." and the last sentence of the "Deterministic checks (Phase 7)" section reads "The phase is complete (2026-12-03)."

### IN-01: IN-04 closed the injection for MODEL and RESERVE only; `max_cost` and `cache_mode` are still pasted into the same scripts before any check

**Files modified:** `justfile`
**Commit:** d734ce5
**Applied fix:** Took the smaller option. The comment above the `decisions` recipe now says MODEL and RESERVE, the free-text arguments, reach the script as positional arguments, and that MAX_COST and CACHE_MODE are still interpolated. The interpolation is unchanged, so `KEYLESS_READ_ONLY_PAIRS` needed no change.

### IN-02: `_key_evidence` docstring still says the three outcome-derived members are `None` only without `outcome.key`

**Files modified:** `python/src/carimbo_evals/grader.py`
**Commit:** f6e58d3
**Applied fix:** The docstring now states that `model_access_key_correct` is also `None` when the key object has no source, because the model's reading was never parsed. Docstring only, no behaviour change.

### IN-03: The portable-array test pins three arrays but not the two other `replay_env` sites IN-04 changed

**Files modified:** `python/tests/test_repo_layout.py`
**Commit:** 2fab74e
**Applied fix:** Added `("_skeleton-run", "replay_env")` and `("_dev-split-run", "replay_env")` to the parametrization of `test_empty_array_expansions_in_the_decision_and_replay_recipes_are_set_u_safe`. Both recipes already use the portable form, so the test passes.

## Verification

Run in the main checkout (not a worktree), after the last commit:

- `uv run --project python pytest python/tests/test_repo_layout.py python/tests/test_readme_drift.py -q`: 71 passed
- `uv run --project python ruff check python`: All checks passed
- `uv run --project python ruff format --check python`: 81 files already formatted
- `uv run --project python pyright -p python`: 0 errors, 0 warnings, 0 informations

The working tree is clean.

---

_Fixed: 2026-12-03_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 1_
