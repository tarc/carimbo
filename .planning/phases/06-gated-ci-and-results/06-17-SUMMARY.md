---
phase: 06-gated-ci-and-results
plan: 17
subsystem: evals
tags: [sonnet-5-5, test-split, spend-approval, haiku-resume]
status: complete
plan_head_before: cdb0da86137b42d08810b13e4859a521c6be2fce
plan_head_after: 914fd091ebc224a38d0866fd3c9600b4bdce5527
commits: 4
actuals:
  tokens: 3300
  tasks: 3
  commits: 4
requirements-completed: []
---

# Phase 6 Plan 17: the Haiku resume decision and the Sonnet 5.5 test run

The Haiku test run completed, so no resume was needed. The Sonnet 5.5 test run was approved, failed once for an infrastructure reason (a US$5 workspace spend limit), and was re-run once in a new directory after a second recorded approval. SONNET_TEST_RUN is `evals/runs/claude-sonnet-5-5-20261129T181259Z` (run id `20261129T181300Z-4d9cfd`): all 100 test-split cases graded, state **complete, not capped**, US$5.12896090 spent.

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
- CHECK_SHA: `cdb0da86137b42d08810b13e4859a521c6be2fce` (HEAD when the check ran; the commits that record this plan change only `.planning`).
- Both verify commands of Task 1 then passed against the new CHECK_SHA: `git diff --quiet CHECK_SHA HEAD -- . ':(exclude).planning'` exit 0 and `git status --porcelain -- . ':(exclude).planning'` empty.

## Resume approval (Haiku test)

Recorded at 2026-11-29T17:53:12Z (UTC): `not needed`.

HAIKU_TEST_RUN completed and was not capped (06-16-SUMMARY.md, checked against `run.json`), so no resume exists to decide, no question was put to the human, and no HAIKU_RESUME_CAP applies. Step 2 of Task 3 does not apply. The Haiku run's state stays **complete, not capped**, spent US$0.50004651.

## Spend approval (Sonnet test)

Recorded at 2026-11-29T17:55:06Z (UTC): `approve-test-run` (the human's reply, typed verbatim, not inferred).

Approved: one run of claude-sonnet-5-5 on the 100 test-split cases at EFFORT_SONNET `medium`, capped at CAP_SONNET_TEST US$7.90 with RESERVE_SONNET_TEST US$0.18. The human types the D-49 flag `--allow-test-split` in Task 3; Claude does not run it. The running Phase 6 spend including the Haiku test run was US$1.47076310; with CAP_SONNET_TEST it is US$9.37076310, at most US$12.00.

## Sonnet test run attempt 1 (infrastructure failure)

Run directory `evals/runs/claude-sonnet-5-5-20261129T175727Z` (run id `20261129T175728Z-a95296`), started 2026-11-29T17:57:28Z, finished 18:01:02Z. The human ran `secretspec run -- just eval-run claude-sonnet-5-5 medium 7.90 0.18 --split test --allow-test-split` after a `tree-unchanged` check; it exited 3.

Re-verified from `run.json` and `cases.jsonl` on disk (2026-11-29T18:09Z):

- `spent_usd` 1.36724910, `notional_usd` 1.50587560, `assumed_usd` 6.66, `unpriced_cases` 37, `stopped_reason` `cost_cap`, `completed` 61 of 100 selected, `harness_errors` 0. `cases.jsonl` has 61 lines: 24 success and 37 `infrastructure_failure`. 39 selected cases were never run.
- First failure: nfe-0036's repair attempt, HTTP 400 `bad_request` (request `req_011ChXf2hWwtxMsdA9cJjpJ2`). Its initial attempt reached the model (end_turn, validation_failed, cost 0.13862650, stored in the cache).
- Every later case failed at its first attempt within about 260 ms with HTTP 400 and zero tokens (for example nfe-0040, `req_011ChXf2iroUUHYh7xBmNN55`).
- The cost-cap stop came from the runner charging each unpriced failure the US$0.18 reserve as assumed spend (37 x 0.18 = 6.66), not from actual spend.
- 27 stored attempts of the run are in `.cache/llm` (the orchestrator matched the 27 cache keys to cache files).

Root cause, confirmed by the human in the Anthropic Console: the local key belongs to workspace `carimbo`, whose monthly spend limit was US$5. It showed US$5.28 spent, 100% used, so the API refused all further calls. The organization limit (US$30) and the credit balance (US$9.06) were not the cause.

The failed run directory is kept in `evals/runs` (git-ignored) and is not published. It is not SONNET_TEST_RUN.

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

## Sonnet test run (re-run, SONNET_TEST_RUN)

The human raised the `carimbo` workspace monthly limit to US$30 first (the organization limit is also US$30; both showed US$5.28 spent before the run). The tree check printed `tree-unchanged` immediately before the paid command, which the human typed once with the D-49 flag:

`secretspec run -- just eval-run claude-sonnet-5-5 medium 6.53 0.18 --split test --allow-test-split`

The human replied `done`. Final lines of the run: `completed=100 harness_errors=0 skipped=0 spent=5.12896090 notional=6.63483650 assumed=0 unpriced=0 stopped_reason=None`; 100 cases (success 97, validation_failed 3); cache 27 of 150 answered attempts from the cache; tokens in/out 323043/385993; latency p50 15441 ms, p95 43171 ms.

SONNET_TEST_RUN = `evals/runs/claude-sonnet-5-5-20261129T181259Z`, run id `20261129T181300Z-4d9cfd`, started 2026-11-29T18:13:00Z, finished 18:25:55Z, graded 18:26:00Z (grader-003, summary_version 4). State **complete, not capped**. The directory is git-ignored and unpublished; plan 06-20 verifies and publishes it.

### Task 3 verification (checked against the files on disk, 2026-11-29)

- `run.json`: `completed` 100, `harness_errors` 0, `skipped` 0, `unpriced_cases` 0, `assumed_usd` 0, `stopped_reason` null, `max_cost_usd` 6.53, `spent_usd` 5.12896090 (at most 6.53, so the cap held with US$1.40103910 to spare), `notional_usd` 6.63483650.
- Configuration: model `claude-sonnet-5-5`, `effort` `medium`, `prompt_version` `extract-003`, `max_repairs` 2, `max_tokens` 32000, `cache_mode` `read_write`; `summary.json` config lists the same single model returned, pricing and effort.
- Test split only: the 100 `case_ids` in `run.json` are all `split: test` in `data/dataset/manifest.json` (the manifest holds exactly 100 test cases), and `cases.jsonl` has 100 lines with the same 100 ids, each HTTP 200. Every slice and headline key in `summary.json` is `test`.
- `summary.json`: `incomplete` false, `incomplete_detail` all zero with `stopped_reason` null; counts success 97, validation_failed 3, and zero infrastructure_failure, harness_error, refused, schema_invalid or truncated; pooled correct-invoice rate 83 of 100 cases.
- No second look at the holdout (checked from the cache keys of `cases.jsonl`): the 27 attempts served from the cache (`cache.status` `hit`, incurred cost 0) have exactly the 27 cache keys of the model-answered attempts of attempt 1 (`claude-sonnet-5-5-20261129T175727Z/cases.jsonl`: 24 success cases with their attempts, plus nfe-0036's first attempt; the 37 infrastructure failures have no key). The two key sets are equal (27 and 27), and none of the 123 attempts that were cache misses has a key that attempt 1 stored. The hits cover 25 cases: the 24 earlier successes and nfe-0036. nfe-0036 has attempt 0 as a hit and attempt 1 (its repair) as a miss, the only request of that case the model had not answered.

### Accounting finding (for plan 06-18, D-61)

Attempt 1's `run.json` `spent_usd` (1.36724910) is below the sum of its attempts' own costs (1.50587560 = its `notional_usd`). The gap, 0.13862650, is exactly nfe-0036's first attempt: it reached the model and was billed, but the case ended as `infrastructure_failure` (its repair was refused), and the case-level record carries no incurred cost, so the runner did not count it. The re-run then served that attempt from the cache at US$0. The re-run's `notional_usd` (6.63483650) equals attempt 1's notional plus the re-run's spent (1.50587560 + 5.12896090), which is consistent with the real total. The Anthropic Console figure for the `carimbo` workspace would settle it; this summary does not read it. Both totals are shown below and both are within every cap.

## Phase 6 spend

By the recorded `spent_usd` convention of each run (the one the earlier sections use): US$7.96697310 of US$12 (D-50) = probe 0.0378 + Haiku 5.5 dev 0.29505769 + Sonnet check 0.63785890 + Haiku 5.5 test run 0.50004651 + Sonnet test attempt 1 (failed, infrastructure) 1.36724910 + Sonnet test re-run 5.12896090. Headroom US$4.03302690.

Corrected for the nfe-0036 first attempt that attempt 1 billed but did not count (0.13862650): US$8.10559960. Headroom US$3.89440040. Both are at most US$12.00.

Total Sonnet 5.5 test spend across both attempts: 1.36724910 + 5.12896090 = US$6.49621000 by the recorded convention, US$6.63483650 corrected (= the re-run's notional). Both are at most the approved CAP_SONNET_TEST US$7.90.

## Decisions pending

- D-61 (the Sonnet test re-run after an infrastructure failure, a new run directory instead of a resume, its cap derivation and the attempt-1 accounting gap above) is pending for plan 06-18 together with D-60. This plan did not edit `docs/DECISIONS.md` or any file outside `.planning`.
- The failed attempt-1 directory `evals/runs/claude-sonnet-5-5-20261129T175727Z` is kept and not published.

## Deviations from Plan

### Auto-fixed Issues

None.

### Process deviations (human-decided, recorded above)

**1. Stale CHECK_SHA replaced.** 06-16's CHECK_SHA no longer matched the tree outside `.planning` after plan 06-11; `just check` was rerun and a new CHECK_SHA recorded, as the plan's `fails_when` directs.

**2. A second Sonnet test run in a new directory.** The plan's prohibition and the "a capped run is not rerun" rule are about re-asking cases that already have an answer. Attempt 1 stopped on a misbooked infrastructure failure, not on real spend, and the human approved a re-run (`approve-rerun`) under a derived cap. The cache check above shows no case that had an answer was asked again. D-61 (pending, plan 06-18) records the departure.

## Authentication gates

The provider key's workspace spend limit (US$5) acted as a gate on attempt 1: the human raised it in the Anthropic Console before the re-run. Documented as flow, not a defect in the code.

## Known Stubs

None. No source files were created or modified by this plan (`files_modified: []`).

## Threat Flags

None.

## Self-Check: PASSED

- Commits found as ancestors of HEAD: 61a95b5, f3cea08, 5ff2041 (and the plan base cdb0da8).
- Run directories found with `run.json`: SONNET_TEST_RUN `claude-sonnet-5-5-20261129T181259Z`, the kept failed attempt 1 `claude-sonnet-5-5-20261129T175727Z`, and HAIKU_TEST_RUN `claude-haiku-5-5-20261129T163716Z`.
- No file outside `.planning` changed (`git status --short -- . ':(exclude).planning'` empty).
