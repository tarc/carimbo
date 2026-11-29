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

## Sonnet test run attempt 1 (infrastructure failure)

Run directory `evals/runs/claude-sonnet-5-5-20261129T175727Z` (run id `20261129T175728Z-a95296`), started 2026-11-29T17:57:28Z, finished 18:01:02Z. The human ran `secretspec run -- just eval-run claude-sonnet-5-5 medium 7.90 0.18 --split test --allow-test-split` after a `tree-unchanged` check; it exited 3.

Re-verified from `run.json` and `cases.jsonl` on disk (2026-11-29T18:09Z):

- `spent_usd` 1.36724910, `notional_usd` 1.50587560, `assumed_usd` 6.66, `unpriced_cases` 37, `stopped_reason` `cost_cap`, `completed` 61 of 100 selected, `harness_errors` 0. `cases.jsonl` has 61 lines: 24 success and 37 `infrastructure_failure`. 39 selected cases were never run.
- First failure: nfe-0036's repair attempt, HTTP 400 `bad_request` (request `req_011ChXf2hWwtxMsdA9cJjpJ2`). Its initial attempt reached the model (end_turn, validation_failed, cost 0.13862650, stored in the cache).
- Every later case failed at its first attempt within about 260 ms with HTTP 400 and zero tokens (for example nfe-0040, `req_011ChXf2iroUUHYh7xBmNN55`).
- The cost-cap stop came from the runner charging each unpriced failure the US$0.18 reserve as assumed spend (37 x 0.18 = 6.66), not from actual spend.
- 27 stored attempts of the run are in `.cache/llm` (the orchestrator matched the 27 cache keys to cache files).

Root cause, confirmed by the human in the Anthropic Console: the local key belongs to workspace `carimbo`, whose monthly spend limit was US$5. It showed US$5.28 spent, 100% used, so the API refused all further calls. The organization limit (US$30) and the credit balance (US$9.06) were not the cause.

The failed run stays in `evals/runs` (git-ignored) and is not published. It is not SONNET_TEST_RUN.

## Re-run approval (Sonnet test)

Reply (typed verbatim by the human, not inferred): `approve-rerun`. Recorded at 2026-11-29T18:09:58Z (UTC).

Approved: a fresh Sonnet 5.5 test run in a NEW run directory (not a resume), at EFFORT_SONNET `medium`.

- The 24 successful cases and nfe-0036's first attempt are served from the `read_write` cache with identical answers and US$0 incurred cost, so the model does not see those cases again (no additional holdout look).
- Only requests the model never answered are sent: nfe-0036's repair, the 36 cases refused at the workspace limit, and the 39 never started.
- A resume was rejected: the runner skips completed records (infrastructure failures count as completed) and keeps charging their assumed 6.66, so it would stop again immediately.
- New cap US$6.53 (= 7.90 - 1.37, so total Sonnet test spend stays within the approved 7.90), reserve US$0.18.
- Phase 6 spend after the failed run: 1.47076310 + 1.36724910 = US$2.83801220. Plus 6.53 gives US$9.36801220; with the US$2.304 overshoot bound, US$11.67201220; both at most US$12.
- The human raises the `carimbo` workspace monthly limit to at least US$15 before running.
- This departs from the plan's "a capped run is not rerun" rule, because the stop was a misbooked infrastructure failure, not real spend. D-61 records it; it is pending for plan 06-18 together with D-60. `docs/DECISIONS.md` and every file outside `.planning` stay untouched until then, so the CHECK_SHA tree check keeps holding.
- The new run is SONNET_TEST_RUN for plan 06-20.

## Phase 6 spend

US$2.83801220 of US$12 so far (D-50): probe 0.0378 + Haiku 5.5 dev 0.29505769 + Sonnet check 0.63785890 + Haiku 5.5 test run 0.50004651 + Sonnet test run attempt 1 (failed, infrastructure) 1.36724910. Headroom US$9.16198780. With the re-run cap US$6.53, spent plus cap is US$9.36801220, at most US$12.00; with the Sonnet in-flight overshoot bound US$2.304 counted as well, US$11.67201220, still at most US$12.00.
