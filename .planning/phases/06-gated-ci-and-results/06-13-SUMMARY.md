---
phase: 06-gated-ci-and-results
plan: 13
subsystem: evals
tags: [haiku-5-5, dev-run, spend-approval, fixtures]
status: blocked
plan_head_before: 350704005c3b04e79416f74321eae6bf0b99fe61
---

# Phase 6 Plan 13: the Haiku 5.5 dev run, recorded and published with its fixtures Summary

Blocked at Task 1: the offline gate passed at CHECK_SHA and the plan waits for the human's `approve-spend` or `stop` before anything is spent.

## Offline gate

- Command: `just check` at HEAD, exit 0 (about 4 min 14 s).
- Result: dotnet-check, py-check (3563 passed, 28 deselected), schema-check, datagen-check, dataset-check, decision-cases-check, e2e (28 passed), docs-check (`docs ok`) and secrets-check (`secrets ok`) all passed.
- CHECK_SHA: 350704005c3b04e79416f74321eae6bf0b99fe61
- Branch: gsd/phase-06-gated-ci-and-results
- Tree at the time of the check: clean; `git status --porcelain` printed nothing before and after the run.

## Upstream state

- The not-applicable exit does not apply: 06-12-SUMMARY.md records no `stop`, the probe verdict is PASS, and EFFORT_HAIKU is `medium`.
- Plan 06-21 is complete: `just eval-run` pins `--max-tokens 32000` (D-59).
- Phase 6 spend so far: US$0.0378 of US$12 (D-50). Spend plus the US$1.00 cap is US$1.0378, at most US$12.

## Spend approval

- Reply (verbatim): `approve-spend`
- Recorded at: 2026-11-29T03:22:04Z
- Scope: one dev run of the 54 dev cases on claude-haiku-5-5 at effort medium, capped at US$1.00. The test split is not touched.
- Verify at resume: `git diff --quiet 350704005c3b04e79416f74321eae6bf0b99fe61 HEAD -- . ':(exclude).planning'` exit 0, and `git status --porcelain` outside `.planning` empty.
- Next: Task 2 (`checkpoint:human-action`, `gate="blocking-human"`), run by the human.
