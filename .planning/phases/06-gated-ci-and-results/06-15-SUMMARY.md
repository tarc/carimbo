---
phase: 06-gated-ci-and-results
plan: 15
subsystem: evals
tags: [sonnet-5-5, dev-check, spend-approval, cost-projection]
status: blocked
plan_head_before: 732947d24389dfa72a10a614376ae8f65166f5d0
requirements-completed: []
---

# Phase 6 Plan 15: the 10-case Sonnet 5.5 dev check and the cost projection Summary

Blocked at Task 2 (`checkpoint:human-action`, `gate="blocking-human"`): the offline gate passed, CHECK_SHA is recorded and the human replied `approve-spend`; the paid run is the human's to run. Nothing has been spent in this plan yet.

## Offline gate

- Command: `just check` at HEAD, exit 0 (about 4 min 20 s).
- Result: dotnet-check, py-check (3564 passed, 28 deselected), schema-check, datagen-check, dataset-check, decision-cases-check, e2e (28 passed), docs-check (`docs ok`) and secrets-check (`secrets ok`) all passed.
- CHECK_SHA: 732947d24389dfa72a10a614376ae8f65166f5d0
- Branch: gsd/phase-06-gated-ci-and-results
- Tree at the time of the check: clean; `git status --porcelain` printed nothing.

## Upstream state

- The not-applicable exit does not apply: 06-13-SUMMARY.md records no `stop` and no `## Not applicable`, names DEV_REPORT `claude-haiku-5-5-dev-20261129t032614z`, and 06-12-SUMMARY.md records EFFORT_SONNET `medium`.
- Plan 06-21 is complete: `just eval-run` pins `--max-tokens 32000` (D-59).

## Phase 6 spend

US$0.33285769 of US$12 so far (D-50): US$0.0378 (plan 06-12 probe) plus US$0.29505769 (plan 06-13 Haiku 5.5 dev run). Spend plus this plan's US$1.50 cap is US$1.83285769, at most US$12.

## Spend approval

- Reply (verbatim, typed by the human): `approve-spend`
- Recorded at: 2026-11-29T16:00:51Z
- Verify commands, both exit 0 against CHECK_SHA 732947d24389dfa72a10a614376ae8f65166f5d0: `git diff --quiet CHECK_SHA HEAD -- . ':(exclude).planning'` and `test -z "$(git status --porcelain -- . ':(exclude).planning')"`.
- Task 2 (the paid run) is human-run; nothing has been spent in this plan yet.

## Deviations from Plan

None so far.
