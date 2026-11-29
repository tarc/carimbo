---
phase: 06-gated-ci-and-results
plan: 16
subsystem: evals
tags: [cost-checkpoint, test-split, haiku-5-5, spend-approval]
status: blocked
plan_head_before: e4e161b9ee2e1939a490f40f514d3efe7c73692b
requirements-completed: []
---

# Phase 6 Plan 16: the cost checkpoint and the Haiku 5.5 test run Summary

Blocked at Task 1 (the D-06 step 4 cost checkpoint, `gate="blocking-human"`): the measured projection is presented below and no cap has been chosen. Nothing was spent and the test split has not been touched.

## Upstream state

- The not-applicable exit does not apply: 06-15-SUMMARY.md has `status: complete`, records no `stop` and no `## Not applicable`, and has a `## Cost projection` with both a FITS and a DOES NOT FIT line (the Task 1 verify, `grep -qE "FITS|DOES NOT FIT"`, exits 0).
- EFFORT_HAIKU: `medium`; EFFORT_SONNET: `medium` (06-12-SUMMARY.md). Prompt `extract-003`, repair budget 2, `max_tokens` 32000 (D-59).
- No `just check` was run for this pause: Task 1 asks for none. The `## Offline gate` and CHECK_SHA are recorded at Task 2, after the cost decision.

## Cost projection (from 06-15-SUMMARY.md)

| model | projection (US$) | proposed cap (projection x 1.25, up to US$0.05) | largest case cost (US$) | proposed reserve (1.5 x largest, up to the cent) |
|---|---|---|---|---|
| Haiku 5.5 | 0.5399 | US$0.70 | 0.01649035 | US$0.03 |
| Sonnet 5.5 | 6.4466 (method b: ratio 11.94 x Haiku 0.5399; method a gives 6.3786) | US$8.10 | 0.11517400 | US$0.18 |

Phase 6 spend so far: US$0.97071659 (probe 0.0378 + Haiku 5.5 dev 0.29505769 + Sonnet check 0.63785890). Headroom US$11.02928341.

- FITS: 0.97071659 + 0.70 + 8.10 = US$9.77071659, at most US$12.00 (margin US$2.2293).
- DOES NOT FIT (separate line, D-59): that total plus the Sonnet in-flight overshoot bound of US$2.304 is US$12.07471659, over US$12.00 by US$0.0747. With the Haiku overshoot bound US$0.1152 as well: US$12.18991659.
- Per-case ceilings at max_tokens 32000 (three full attempts): Haiku 5.5 US$0.0576, Sonnet 5.5 US$1.1520. Overshoot bound of a capped run (two ceilings in flight, concurrency 2): Haiku US$0.1152, Sonnet US$2.3040. This is a worst-case bound, not an expectation: the largest measured attempt was US$0.1152 and none came near the ceiling.
- Largest Sonnet cap keeping the Sonnet bound line within US$12 with the Haiku cap at US$0.70: US$8.02 (US$8.00 at US$0.05 rounding), 1.24 times the Sonnet projection. (Computed here from the same numbers: if the Haiku overshoot bound is also counted, the largest Sonnet cap is US$7.91, 1.23 times the projection.)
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

The first verify command of Task 2 was re-run against CHECK_SHA `e31de7b1b6e80b6c2b511483ee077fde054c80a0` and exited 0: nothing outside `.planning` differs from CHECK_SHA, and the working tree outside `.planning` is clean. Approved for the Haiku 5.5 test run with CAP_HAIKU_TEST US$0.70 and RESERVE_HAIKU_TEST US$0.03. The human runs it in Task 3; Claude does not.

## Phase 6 spend

US$0.97071659 of US$12 so far (D-50). No test run has been spent.

## Deviations from Plan

None.

## Known Stubs

None.
