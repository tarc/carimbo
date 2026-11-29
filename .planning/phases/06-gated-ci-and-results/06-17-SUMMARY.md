---
phase: 06-gated-ci-and-results
plan: 17
subsystem: evals
tags: [sonnet-5-5, test-split, spend-approval, haiku-resume]
status: blocked
plan_head_before: cdb0da86137b42d08810b13e4859a521c6be2fce
requirements-completed: []
---

# Phase 6 Plan 17: the Haiku resume decision and the Sonnet 5.5 test run (in progress)

Paused at Task 2: the Haiku test run completed, so the resume decision is recorded as `not needed`; the offline gate passed at the current HEAD, and the Sonnet 5.5 test run awaits its own recorded human approval. This file is completed when the plan finishes.

## Upstream state

- 06-16-SUMMARY.md has `status: complete`, records no `stop` and no `## Not applicable`, and names HAIKU_TEST_RUN `evals/runs/claude-haiku-5-5-20261129T163716Z` (run id `20261129T163716Z-413775`), state **complete, not capped**. The not-applicable exit of Task 1 does not apply; the "completed" branch of Task 1 does.
- Re-read from `run.json` on disk at 2026-11-29T17:53Z: `stopped_reason` null, `spent_usd` 0.50004651.
- EFFORT_HAIKU = EFFORT_SONNET = `medium` (06-12-SUMMARY.md). Prompt `extract-003`, repair budget 2, `max_tokens` 32000 (D-59).
- CAP_SONNET_TEST = US$7.90, RESERVE_SONNET_TEST = US$0.18 (06-16-SUMMARY.md, human reply at 2026-11-29T16:27:05Z).

## Offline gate

The first verify command of Task 1 (`git diff --quiet e31de7b1b6e80b6c2b511483ee077fde054c80a0 HEAD -- . ':(exclude).planning'`) did not hold: plan 06-16's CHECK_SHA is stale, because plan 06-11 (live eval tier, `.github/workflows/live-eval.yml`, `justfile`, `README.md`, `AGENTS.md`, two test files) and later commits changed files outside `.planning` after it. Per the plan's `fails_when`, `just check` was rerun at the current HEAD and a new CHECK_SHA recorded; the old one is replaced and must not be used.

- Command: `just check` at HEAD, exit 0, 2026-11-29T17:42Z to 17:53Z (UTC), about 5 min 39 s.
- Result: dotnet-check, py-check, schema-check, datagen-check, dataset-check, decision-cases-check, e2e (35 passed), docs-check (`docs ok`) and secrets-check (`secrets ok`) all passed.
- Branch: gsd/phase-06-gated-ci-and-results
- Tree at the time of the check: clean (`git status --porcelain` empty).
- CHECK_SHA: `cdb0da86137b42d08810b13e4859a521c6be2fce` (HEAD when the check ran; the commit that records this section changes only `.planning`).
- Both verify commands of Task 1 then passed against the new CHECK_SHA: `git diff --quiet CHECK_SHA HEAD -- . ':(exclude).planning'` exit 0 and `git status --porcelain -- . ':(exclude).planning'` empty.

## Resume approval (Haiku test)

Recorded at 2026-11-29T17:53:12Z (UTC): `not needed`.

HAIKU_TEST_RUN completed and was not capped (06-16-SUMMARY.md, checked against `run.json`), so no resume exists to decide, no question was put to the human, and no HAIKU_RESUME_CAP applies. Step 2 of Task 3 does not apply.

## Spend approval (Sonnet test)

Recorded at 2026-11-29T17:55:06Z (UTC): `approve-test-run` (the human's reply, typed verbatim, not inferred).

Approved: one run of claude-sonnet-5-5 on the 100 test-split cases at EFFORT_SONNET `medium`, capped at CAP_SONNET_TEST US$7.90 with RESERVE_SONNET_TEST US$0.18. The human types the D-49 flag `--allow-test-split` in Task 3; Claude does not run it. The running Phase 6 spend including the Haiku test run is US$1.47076310; with CAP_SONNET_TEST it is US$9.37076310, at most US$12.00.

## Phase 6 spend

US$1.47076310 of US$12 so far (D-50): probe 0.0378 + Haiku 5.5 dev 0.29505769 + Sonnet check 0.63785890 + Haiku 5.5 test run 0.50004651. Headroom US$10.52923690. Spent plus CAP_SONNET_TEST US$7.90 is US$9.37076310, at most US$12.00; with the Sonnet in-flight overshoot bound US$2.304 counted as well, US$11.67476310, still at most US$12.00.
