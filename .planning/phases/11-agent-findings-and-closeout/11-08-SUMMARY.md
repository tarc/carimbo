---
phase: 11-agent-findings-and-closeout
plan: 08
subsystem: tooling
tags: [justfile, bash, exit-status, pytest, tdd]

requires:
  - phase: 03.1
    provides: IN-17, the finding that a failing grade step hides the run status
provides:
  - grade status captured in the four private grading recipes
  - a behavioural tail test of the four recipes
affects: [11-12 closeout]

actuals:
  tokens: 4200
  tasks: 2
  commits: 3
plan_head_before: d941d177714ffdf2ea79e7810a6e710b5f731263
plan_head_after: f4f72076cb9ea37a1c1587b70d43a10912059ca2

tech-stack:
  added: []
  patterns:
    - "A recipe tail is tested by cutting it from the recipe body and running it under bash with preset statuses, never by running the recipe"

key-files:
  created: []
  modified:
    - justfile
    - python/tests/test_repo_layout.py

key-decisions:
  - "D-21: the four recipes that grade a run exit with run_rc when it is non-zero and with grade_rc otherwise, and always print the summary line (the shape _live-ci-run already had)"

requirements-completed: [DEBT-15]

duration: 15 min
completed: 2026-12-16
status: complete
---

# Phase 11 Plan 08: a failed grading step no longer hides the run's exit status Summary

`_skeleton-run`, `_dev-split-run`, `_eval-run` and `_decisions-run` now capture the grade status in `grade_rc`, always print `summary: <run_dir>/summary.md`, and exit with the run's status first (3 for the cost cap, 4 for harness errors), the grade status otherwise.

## Accomplishments

- Each of the four recipes sets `grade_rc=0` before the grade block, ends the grade line with `|| grade_rc=$?`, and ends with `if [ "${run_rc}" -ne 0 ]; then exit "${run_rc}"; fi` then `exit "${grade_rc}"`. Under `set -e` the grade failure no longer skips the summary line or replaces the run status.
- `test_a_grading_recipe_keeps_the_run_status_and_prints_the_summary_when_grading_fails` (parametrized over `GRADING_RECIPES` and four status pairs) checks the `grade_rc=0` placement and the `|| grade_rc=$?` suffix, then runs each recipe's tail under bash with only `PATH` in the environment. Run 3 and grade 2 exits 3, run 0 and grade 2 exits 2, run 4 and grade 0 exits 4, both 0 exits 0, and `summary: x/summary.md` is printed every time.
- `_live-ci-run` is untouched (`grade_rc` count still 4); `_dev-split-run` still holds `grade --run "${run_dir}" --cases data/dataset` once; `test_justfile_args.py` still passes.

## Commits

- `4ebf3cf` test(11-08): RED, the tail test fails on the unchanged `_decisions-run` (4 failed)
- `22e4721` fix(11-08): Task 1 (tracer), `_decisions-run`
- `f4f7207` fix(11-08): Task 2, the other three recipes and the full `GRADING_RECIPES`

## Verification

- `devenv shell -- uv run --project python pytest python/tests/test_repo_layout.py python/tests/test_justfile_args.py -q` after Task 1: `95 passed in 0.32s`.
- `devenv shell -- just py-check`: `4024 passed, 1 skipped, 42 deselected, 1 warning in 111.48s`, exit 0.
- Acceptance: test name count 1; `_decisions-run` `grade_rc` count 3; `exit "${grade_rc}"` appears once in each of the four recipes (checked with `grep -cF`); `GRADING_RECIPES` count 2; `_live-ci-run` `grade_rc` count 4.
- No paid recipe or live call was run (D-22).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Line too long in the new test**
- **Found during:** Task 2, `just py-check` (ruff E501 on the grade-line regex comprehension)
- **Fix:** hoisted the regex into `grade_command`.
- **Files modified:** python/tests/test_repo_layout.py
- **Commit:** f4f7207

**2. Acceptance command note (not a code deviation):** the plan's `grep -c 'exit "${grade_rc}"'` prints 0 here because of a grep regex quirk with `${`; the same check with `grep -cF` prints 1 for each of the four recipes, which is what the criterion intends.

**Total deviations:** 1 auto-fixed (lint). **Impact:** none on behaviour.

## Known Stubs

None.

## Threat Flags

None. T-11-17 (a grading failure hiding the run status) is mitigated by the change and the tail test; no package was added (T-11-SC).

## Self-Check: PASSED

- justfile and python/tests/test_repo_layout.py exist and carry the changes.
- Commits 4ebf3cf, 22e4721, f4f7207 are on `gsd/phase-11-agent-findings-and-closeout`.
