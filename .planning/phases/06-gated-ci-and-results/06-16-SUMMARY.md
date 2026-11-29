---
phase: 06-gated-ci-and-results
plan: 16
subsystem: evals
tags: [cost-checkpoint, test-split, haiku-5-5, spend-approval]
status: complete
plan_head_before: e4e161b9ee2e1939a490f40f514d3efe7c73692b
plan_head_after: e1a2884ade3e9c4116628a17a82ccbbadb3a00b8
commits: 4
actuals:
  tokens: 3500
  tasks: 3
  commits: 4
key-decisions:
  - "Test caps decided by the human at 2026-11-29T16:27:05Z: Haiku 0.70 reserve 0.03, Sonnet 7.90 reserve 0.18 (budget 9.57071659, within US$12, no change to D-50)"
  - "The first holdout look is the single Haiku 5.5 test run, completed and not capped; it is not rerun"
requirements-completed: [RES-01, EVAL-09]
---

# Phase 6 Plan 16: the cost checkpoint and the Haiku 5.5 test run Summary

The human set the test caps from the measured projection (Haiku US$0.70 / reserve 0.03, Sonnet US$7.90 / reserve 0.18), the holdout was proven unseen and the offline gate passed before the recorded `approve-test-run`, and the human then ran Haiku 5.5 once on the 100 test-split cases (completed, not capped, 0 harness errors, US$0.50004651 spent of the US$0.70 cap).

## Upstream state

- The not-applicable exit does not apply: 06-15-SUMMARY.md has `status: complete`, records no `stop` and no `## Not applicable`, and has a `## Cost projection` with both a FITS and a DOES NOT FIT line (the Task 1 verify, `grep -qE "FITS|DOES NOT FIT"`, exits 0).
- EFFORT_HAIKU: `medium`; EFFORT_SONNET: `medium` (06-12-SUMMARY.md). Prompt `extract-003`, repair budget 2, `max_tokens` 32000 (D-59).

## Cost projection (from 06-15-SUMMARY.md)

| model | projection (US$) | proposed cap (projection x 1.25, up to US$0.05) | largest case cost (US$) | proposed reserve (1.5 x largest, up to the cent) |
|---|---|---|---|---|
| Haiku 5.5 | 0.5399 | US$0.70 | 0.01649035 | US$0.03 |
| Sonnet 5.5 | 6.4466 (method b: ratio 11.94 x Haiku 0.5399; method a gives 6.3786) | US$8.10 | 0.11517400 | US$0.18 |

Phase 6 spend before this run: US$0.97071659 (probe 0.0378 + Haiku 5.5 dev 0.29505769 + Sonnet check 0.63785890). Headroom US$11.02928341.

- FITS: 0.97071659 + 0.70 + 8.10 = US$9.77071659, at most US$12.00 (margin US$2.2293).
- DOES NOT FIT (separate line, D-59): that total plus the Sonnet in-flight overshoot bound of US$2.304 is US$12.07471659, over US$12.00 by US$0.0747. With the Haiku overshoot bound US$0.1152 as well: US$12.18991659.
- Per-case ceilings at max_tokens 32000 (three full attempts): Haiku 5.5 US$0.0576, Sonnet 5.5 US$1.1520. Overshoot bound of a capped run (two ceilings in flight, concurrency 2): Haiku US$0.1152, Sonnet US$2.3040. This is a worst-case bound, not an expectation: the largest measured attempt was US$0.1152 and none came near the ceiling.
- Largest Sonnet cap keeping the Sonnet bound line within US$12 with the Haiku cap at US$0.70: US$8.02 (US$8.00 at US$0.05 rounding), 1.24 times the Sonnet projection. (If the Haiku overshoot bound is also counted, the largest Sonnet cap is US$7.91, 1.23 times the projection.)
- Sonnet check evidence: largest output 7930 output tokens, slowest attempt 37374 ms (about 212 tokens per second), no timeout (limit 300 s per attempt). The test split has cases up to 80 items; the linear extrapolation is about 12700 output tokens and about 60 s, an extrapolation and not a measurement.

## Cost decision

Decided at 2026-11-29T16:27:05Z (UTC), by the human, with their own caps and reserves.

Reply, verbatim: `Haiku 0.70 reserve 0.03, Sonnet 7.90 reserve 0.18`

| value | US$ |
|---|---|
| CAP_HAIKU_TEST | 0.70 |
| RESERVE_HAIKU_TEST | 0.03 |
| CAP_SONNET_TEST | 7.90 |
| RESERVE_SONNET_TEST | 0.18 |

- Budget check: 0.97071659 + 0.70 + 7.90 = US$9.57071659, at most US$12.00. No change to D-50.
- The human chose a Sonnet cap of 7.90, below the proposed 8.10 and at the largest cap that keeps both in-flight overshoot bounds inside US$12: 0.97071659 + 0.70 + 7.90 + 0.1152 + 2.3040 = US$11.98991659, at most US$12.00.
- EFFORT_HAIKU = EFFORT_SONNET = `medium`; both runs use `extract-003`, repair budget 2 and `max_tokens` 32000 (D-59).

## Holdout check (before the Haiku test approval)

Run on 2026-11-29, between 16:27Z and 16:33Z (UTC), with the second verify command of Task 2 (`devenv shell -- uv run --project python python -I`, the script is the plan's, run from the repo root). It printed `no test-split model answer 100`: no model answer for any of the 100 test cases in `evals/results`, `evals/runs`, `evals/reports`, `evals/fixtures` or `.cache/llm`. The holdout is unseen, and D-51 (supplementary image row) and D-52 (one more look in Phase 7) were committed before this check.

## Offline gate

`devenv shell -- just check` exited 0 at 2026-11-29T16:33Z (UTC): dotnet-check, py-check, the generated-file checks, `docs ok` and `secrets ok` all passed.

CHECK_SHA: `e31de7b1b6e80b6c2b511483ee077fde054c80a0` (HEAD when the check ran; the working tree was clean, and the commit that records this section changes only `.planning`).

## Spend approval (Haiku test)

Approved at 2026-11-29T16:34:27Z (UTC), by the human.

Reply, verbatim: `approve-test-run`

The first verify command of Task 2 was re-run against CHECK_SHA `e31de7b1b6e80b6c2b511483ee077fde054c80a0` and exited 0: nothing outside `.planning` differs from CHECK_SHA, and the working tree outside `.planning` is clean. Approved for the Haiku 5.5 test run with CAP_HAIKU_TEST US$0.70 and RESERVE_HAIKU_TEST US$0.03. The human ran it in Task 3; Claude did not.

## Haiku test run

HAIKU_TEST_RUN: `evals/runs/claude-haiku-5-5-20261129T163716Z` (run id `20261129T163716Z-413775`). State: **complete, not capped** (`stopped_reason` null, `incomplete` false, `cases_not_run` 0). The directory is git-ignored (`evals/runs/`); it is not published here, and publication is plan 06-20's job.

The human reported `done`, that `tree-unchanged` printed right before the paid command, and that the command was typed once with `--allow-test-split`. The reply was checked against the files on disk (`run.json`, `summary.json`), not trusted:

| check | result |
|---|---|
| cases in run.json `case_ids` | 100 distinct, every one `split: test` in `data/dataset/manifest.json` (the manifest holds 100 test cases) |
| cases in summary.json | 100, every one `split: test` |
| spent_usd | 0.50004651, at most CAP_HAIKU_TEST 0.70 (`max_cost_usd` "0.70" recorded in run.json) |
| notional_usd / totals.cost_usd | 0.50004651 / 0.50004651; `unpriced_cases` 0; `assumed_usd` 0 |
| completed / harness_errors / skipped | 100 / 0 / 0 |
| configuration | model `claude-haiku-5-5` (also the model returned), effort `medium`, prompt `extract-003`, `max_repairs` 2, `max_tokens` 32000, `cache_mode` read_write, concurrency 2, pricing `anthropic-2026-11-12` |
| dataset | `dataset-001`, manifest sha256 `8017c657a46a33743628955a1f5db9af68bf9ed2652d8e48967a7b86662cbd91` matches `sha256sum data/dataset/manifest.json` on disk |
| grader | `grader-003`, tolerance `0.00` |
| status counts | success 89, validation_failed 11, refused 0, truncated 0, schema_invalid 0, infrastructure_failure 0, harness_error 0 |
| attempts | 132 total, 9 repaired, max 3; cache hit rate 0 of 132 |
| tokens | input 299950, output 729697 |
| latency (ms) | p50 19816, p95 56231 (model latency p50 19798, p95 56220) |

All of this matches the human's pasted final lines (completed=100, harness_errors=0, spent=0.50004651, 89 success, 11 validation_failed, cache 0/132, tokens 299950/729697). No test-case content was read or printed beyond these aggregates.

This is the one holdout look for Haiku 5.5. It is not rerun, and plan 06-17 Task 1 has no capped Haiku run to resume. No second Haiku test run may start in this phase (RES-01 prohibition; D-01, D-06, D-50).

## Phase 6 spend

US$1.47076310 of US$12 so far (D-50): US$0.97071659 before this run + Haiku 5.5 test run US$0.50004651. Headroom US$10.52923690, which holds the Sonnet test cap US$7.90 (spent plus that cap: US$9.37076310, and with both in-flight overshoot bounds counted for Sonnet only, US$11.67476310, at most US$12.00).

## Deviations from Plan

None - plan executed exactly as written. The plan ledger file `.git/gsd-plan-head-before-06-16` was not present at close-out; `plan_head_before` is the value recorded in this file's frontmatter at the first pause, and `commits` is measured from it with `git rev-list --count`.

## Known Stubs

None.

## Self-Check: PASSED

- 06-16-SUMMARY.md exists; the four plan commits (7437d06, e31de7b, b5cc11b, e1a2884) are ancestors of HEAD.
- `evals/runs/claude-haiku-5-5-20261129T163716Z/{run.json,summary.json,summary.md,cases.jsonl}` exist.
- Task 3 verification passed: test-split cases only; spent_usd 0.50004651 at most 0.70; configuration as recorded.
