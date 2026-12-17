---
phase: 11-agent-findings-and-closeout
plan: 07
subsystem: evals
tags: [python, decision-grader, decision-summary, partial-runs, replay]
requires: []
provides:
  - counts.labelled_not_run in new decision summary.json files (labels minus records)
  - "summary.md line `- labelled cases with no record: M`, only when M is non-zero"
  - unknown endpoint statuses listed in the `cases:` breakdown after the known ones
affects: [11-09]
tech-stack:
  added: []
  patterns: ["additive summary key read with .get, so published summaries without it keep rendering and replaying; versions stay put"]
key-files:
  created: []
  modified:
    - python/src/carimbo_evals/decision_grader.py
    - python/src/carimbo_evals/decision_summary.py
    - python/tests/test_decision_grader.py
key-decisions:
  - "counts.labelled_not_run is additive: SUMMARY_VERSION stays decision-summary-1 and GRADER_VERSION stays decision-grader-002, and no committed summary under evals/reports or evals/results was rewritten (D-08)"
  - "A run restricted with --case also shows a non-zero labelled_not_run; it is a count of what the run did not cover, not a failure (D-08)"
requirements-completed: [DEBT-15]
plan_head_before: 8906ea8cf462a7cef34041f98751409dc7878761
plan_head_after: 67e431542553c2e548d8db070e745eb40003b6ac
commits: 4
actuals:
  tokens: 4500
  tasks: 2
  commits: 4
duration: 20 min
completed: 2026-12-16
status: complete
---

# Phase 11 Plan 07: decision summaries say when labelled cases were not run Summary

A decision run stopped early now says how many labelled cases it never recorded (`counts.labelled_not_run`, plus a header line in `summary.md`), and a status the summary does not know shows in the `cases:` breakdown instead of only in the total. The published decision run still renders, projects and replays exactly as before.

## Accomplishments

- **Partial runs (IN-18, D-08):** `grade_run` computes `len(set(labels) - set(records))` and passes it in `run_meta["labelled_not_run"]`; `build_summary` writes it into `counts` (default 0 when `run_meta` lacks it) and documents it in the docstring. `render_markdown` adds `- labelled cases with no record: M` under the `- cases:` line only when `counts.get("labelled_not_run", 0) > 0`.
- **Unknown statuses (IN-18, D-08):** `render_markdown` builds the breakdown from `STATUSES` first and then from every other `counts` key except `total` and `labelled_not_run` (new `NOT_STATUSES` constant), sorted ordinally, non-zero only.
- **Tolerance of absence:** tests load the published `evals/reports/decisions-claude-haiku-5-5-20261203t144003z/summary.json` read-only: it renders `- cases: 8 (decided 8)` with no header line, and `decision_projection` is the same with `labelled_not_run` absent, 0 or 5 (the projection does not read `counts`).
- **Committed Phase 3.1 runs:** the regrade test now removes the new key from the regraded `counts`, asserts it is 0 there and asserts it is absent from the stored summary, then compares the rest of `counts` exactly; the other compared members are unchanged.

## Task Commits

1. Task 1 RED: `5bd0cc9` test(11-07): pin counts.labelled_not_run for partial decision runs (5 failed, 56 passed)
2. Task 1 GREEN: `c52d24e` feat(11-07): count labelled decision cases with no record in the summary (61 passed)
3. Task 2 RED: `79e626e` test(11-07): pin unknown statuses in the breakdown and tolerance of the absent key (1 failed, 64 passed; the tolerance tests already held)
4. Task 2 GREEN: `67e4315` feat(11-07): list unknown statuses in the decision summary breakdown (132 passed with test_replay.py)

## Verification

- `pytest python/tests/test_decision_grader.py python/tests/test_replay.py -q`: `132 passed in 1.23s`.
- `just py-check` (ruff, format check, pyright, pytest): `4008 passed, 1 skipped, 42 deselected, 1 warning in 112.23s`; the warning is the existing dataset size-budget warning.
- `just replay decisions-claude-haiku-5-5-20261203t144003z` (keyless): `replay matches decisions-claude-haiku-5-5-20261203t144003z: 8 cases`, exit 0, `spent=0.00000000`.
- Acceptance criteria re-run: `labelled_not_run` in `decision_grader.py` 1 and in `decision_summary.py` 5; `labelled cases with no record` 2; `SUMMARY_VERSION = "decision-summary-1"` 1 and `GRADER_VERSION = "decision-grader-002"` 1; `alpha_status` in the test file 2 and `decision_projection` 4; `git diff --quiet -- evals` exit 0 before and after the replay (the replay wrote only under the git-ignored `evals/runs/`).

## Deviations from Plan

None - plan executed exactly as written.

## Known Stubs

None.

## Threat Flags

None. No endpoint, auth path, file access pattern or schema at a trust boundary was added; T-11-15 and T-11-16 are mitigated as planned.

## Self-Check: PASSED

- Files: `decision_grader.py`, `decision_summary.py` and `test_decision_grader.py` exist.
- Commits `5bd0cc9`, `c52d24e`, `79e626e` and `67e4315` are ancestors of HEAD.
