---
phase: 07-deterministic-checks
plan: 11
subsystem: eval-decision-run
tags: [decision-run, recipient-guard, paid-step, approval-gate]
status: blocked
requires:
  - phase: 07-deterministic-checks
    provides: the recipient guard (07-06, 07-07), the decision publish and replay recipes (07-08), the dev evidence (07-10)
provides: []
affects: [07-12, 07-15]
key-files:
  created: []
  modified: []
key-decisions: []
requirements-completed: []
metrics:
  completed: pending
---

# Phase 7 Plan 11: the recipient guard measured on a live Haiku 5.5 decision run

Status: blocked at Task 2 (blocking-human human-action: the human runs the paid decision run). Task 1 approval is recorded. Nothing is spent. Task 3 (verify, publish, replay) has not started.

## Offline gate

- 07-10-SUMMARY.md records no stop: its `## Deviation` entry does not exist ("Deviations from Plan: None"), the human approved the spend there (`approve-spend 0.10 0.03`), and its dev run completed. The deviation exit of this plan does not apply.
- `devenv shell -- just check` at HEAD: passed (rc 0; schema, datagen, dataset and decision-case staleness checks, py-check, dotnet-check, 40 e2e passed, `docs ok`, `secrets ok`).
- CHECK_SHA: `eed77e437c8c4081f5e8aa5224096efa554a970e`. `git status --porcelain` was empty after the check.
- No provider key is set in the agent's shell (checked by presence only).

## Spend approval

- Reply (verbatim, typed by the human): `approve-spend 0.20 0.03`
- Decision: `approve-spend`
- CAP: US$0.20
- RESERVE: US$0.03
- Approved at (UTC): 2026-12-03T13:17:15Z
- The executor proposed CAP US$0.10 / RESERVE US$0.02; the orchestrator recommended US$0.20 / US$0.03 (a cap stop cannot be rerun, and 0.10 left only about 60% headroom over the Phase 3.1 Haiku 4.5 cost of US$0.062), and the human approved that.
- Verify commands against CHECK_SHA `eed77e437c8c4081f5e8aa5224096efa554a970e`: `git diff --quiet CHECK_SHA HEAD -- . ':(exclude).planning'` exit 0; `test -z "$(git status --porcelain -- . ':(exclude).planning')"` exit 0.
- Workspace limit and month-to-date spend (D-61): not stated in the approval reply (also not stated at 07-10).

## Phase 7 spend

Phase 7 spend so far: US$0 (from 07-10-SUMMARY.md `## Phase 7 spend`; the 07-10 dev run was served entirely from the cache, US$0.29505769 notional). Spend so far plus the approved cap is US$0.20, at most the Phase 7 cap of US$5. Workspace limit and month-to-date spend (D-61): not stated in the approval reply (also not stated at 07-10).
