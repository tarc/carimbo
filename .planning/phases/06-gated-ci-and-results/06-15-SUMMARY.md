---
phase: 06-gated-ci-and-results
plan: 15
subsystem: evals
tags: [sonnet-5-5, dev-check, spend-approval, cost-projection]
status: complete
plan_head_before: 732947d24389dfa72a10a614376ae8f65166f5d0
plan_head_after: 0340baaa4717b5b34810843d8519e9c8dd82e979
commits: 2
actuals:
  tokens: 3000
  tasks: 3
  commits: 2
requirements-completed: []
---

# Phase 6 Plan 15: the 10-case Sonnet 5.5 dev check and the cost projection Summary

The human approved and ran one capped check of ten dev cases on claude-sonnet-5-5 at medium effort (US$0.63785890 of the US$1.50 cap, complete, 0 harness errors); Sonnet costs about 11.9 times Haiku 5.5 per case, the Sonnet test run projects to US$6.45 with a proposed cap of US$8.10, and both proposed caps fit the US$12 phase cap, but the Sonnet in-flight overshoot bound at max_tokens 32000 does not (a separate line below, for the plan 06-16 checkpoint).

## Offline gate

- Command: `just check` at HEAD, exit 0 (about 4 min 20 s).
- Result: dotnet-check, py-check (3564 passed, 28 deselected), schema-check, datagen-check, dataset-check, decision-cases-check, e2e (28 passed), docs-check (`docs ok`) and secrets-check (`secrets ok`) all passed.
- CHECK_SHA: 732947d24389dfa72a10a614376ae8f65166f5d0
- Branch: gsd/phase-06-gated-ci-and-results
- Tree at the time of the check: clean; `git status --porcelain` printed nothing.

## Upstream state

- The not-applicable exit does not apply: 06-13-SUMMARY.md records no `stop` and no `## Not applicable`, names DEV_REPORT `claude-haiku-5-5-dev-20261129t032614z`, and 06-12-SUMMARY.md records EFFORT_SONNET `medium`.
- Plan 06-21 is complete: `just eval-run` pins `--max-tokens 32000` (D-59).

## Spend approval

- Reply (verbatim, typed by the human): `approve-spend`
- Recorded at: 2026-11-29T16:00:51Z
- Verify commands, both exit 0 against CHECK_SHA 732947d24389dfa72a10a614376ae8f65166f5d0: `git diff --quiet CHECK_SHA HEAD -- . ':(exclude).planning'` and `test -z "$(git status --porcelain -- . ':(exclude).planning')"`.
- Scope: ten dev cases on claude-sonnet-5-5 at effort medium, capped at US$1.50. The test split is not touched.

## Sonnet check run

- SONNET_CHECK_RUN: `evals/runs/claude-sonnet-5-5-20261129T160406Z` (git-ignored, not committed, not published).
- Human reply to Task 2 (verbatim): `done`; the human reported `tree-unchanged` immediately before the paid command and that the run was run once.
- run.json: run_id 20261129T160406Z-83e9e6, started 2026-11-29T16:04:06Z, finished 2026-11-29T16:05:58Z, completed 10, harness_errors 0, skipped 0, stopped_reason null, spent_usd 0.63785890, notional_usd 0.63785890, assumed_usd 0, unpriced_cases 0, max_cost_usd 1.50, concurrency 2.
- Task 2 verification, run by this agent against the files on disk (not the reply's numbers): `run.json` and `summary.json` hold 10 cases, the ids are exactly the ten listed (the plan's `<= ten` assertion held), every case has split `dev`, `spent_usd` 0.63785890 is at most 1.50, and the exit was complete (no cap stop, so no incomplete-run caveat and no rerun). Every case records model claude-sonnet-5-5, effort medium, prompt extract-003, max_repairs 2, max_tokens 32000, cache_mode read_write, pricing_version anthropic-2026-11-12; no test-split case was selected.

## Measured Sonnet cost

Verify command (the plan's, run with `uv run --project python python` instead of `devenv shell --`; arguments `claude-sonnet-5-5-20261129T160406Z claude-haiku-5-5-dev-20261129t032614z 0.97071659`), exit 0:

```
projection haiku 0.5399 sonnet 6.4466 ratio 11.94
caps {'haiku': Decimal('0.70'), 'sonnet': Decimal('8.10')} reserves {'haiku': Decimal('0.03'), 'sonnet': Decimal('0.18')}
FITS spent 0.97071659
```

Per case (dev; Haiku 5.5 from DEV_REPORT summary.json `cases[].cost_usd`):

| case | row | items | Sonnet attempts | Sonnet cost (US$) | Haiku 5.5 attempts | Haiku 5.5 cost (US$) | Sonnet / Haiku |
|---|---|---|---|---|---|---|---|
| nfe-0002 | text | 1 | 1 | 0.02634400 | 1 | 0.00175770 | 15.0 |
| nfe-0011 | text | 8 | 1 | 0.03845900 | 1 | 0.00287495 | 13.4 |
| nfe-0017 | text | 9 | 1 | 0.04078650 | 1 | 0.00338183 | 12.1 |
| nfe-0029 | text, many_items | 34 | 1 | 0.08343900 | 1 | 0.00598745 | 13.9 |
| nfe-0037 | text, many_items | 50 | 1 | 0.11517400 | 1 | 0.00833320 | 13.8 |
| nfe-0077 | text, many_items | 38 | 1 | 0.09003400 | 1 | 0.00668970 | 13.5 |
| nfe-0094 | image, blur mild | 3 | 2 | 0.04364860 | 1 | 0.00232133 | 18.8 |
| nfe-0097 | image, low_dpi severe | 3 | 3 | 0.05406870 | 3 | 0.00540235 | 10.0 |
| nfe-0125 | image, rotation severe | 7 | 1 | 0.03204650 | 1 | 0.00486483 | 6.6 |
| nfe-0140 | image, rotation mild | 24 | 2 | 0.11385860 | 3 | 0.01180755 | 9.6 |

Per model and row (the ten check cases for Sonnet; the Haiku 5.5 rows are its measured dev means over all 54 dev cases, plus the same ten cases for the ratio):

| model | row | cases | mean cost per case (US$) | largest case cost (US$) |
|---|---|---|---|---|
| Sonnet 5.5 (check, dev) | text | 6 | 0.06570608 | 0.11517400 (nfe-0037) |
| Sonnet 5.5 (check, dev) | image | 4 | 0.06090560 | 0.11385860 (nfe-0140) |
| Sonnet 5.5 (check, dev) | all | 10 | 0.06378589 | 0.11517400 (nfe-0037) |
| Haiku 5.5, same ten cases (dev) | text | 6 | 0.00483747 | 0.00833320 |
| Haiku 5.5, same ten cases (dev) | image | 4 | 0.00609902 | 0.01180755 |
| Haiku 5.5, same ten cases (dev) | all | 10 | 0.00534209 | 0.01180755 |
| Haiku 5.5, all dev cases (DEV_REPORT) | text | 30 | 0.00481399 | 0.01218445 |
| Haiku 5.5, all dev cases (DEV_REPORT) | image | 24 | 0.00627659 | 0.01649035 (nfe-0141) |
| Haiku 5.5, all dev cases (DEV_REPORT) | all | 54 | 0.00546403 | 0.01649035 |

- Totals on the ten cases: Sonnet US$0.63785890 (text 0.39423650, image 0.24362240); Haiku 5.5 US$0.05342089 (text 0.02902483, image 0.02439606). Sonnet-to-Haiku cost ratio on the ten cases: 11.94. The Haiku 5.5 cost of the same ten cases from DEV_REPORT is therefore US$0.0534.
- Largest cost of one Sonnet case: US$0.11517400, nfe-0037 (50 items, one attempt, 7930 output tokens).
- Against the estimate: US$0.638 against the CONTEXT estimate of about US$0.90 (70.9%) and the US$1.50 cap (42.5%); the unmeasured thinking cost at medium effort was inside the estimate.
- Attempts: 14 answered attempts over 10 cases (mean 1.4 per case, maximum 3), 3 cases repaired (nfe-0094, nfe-0097, nfe-0140); attempt statuses 10 success, 4 validation_failed; every attempt stopped with `end_turn`; cache 0 of 14 answered attempts from the cache, so the notional cost equals what was spent. Tokens in/out 28281/37685.
- Refused cases 0; truncated cases 0 (counts: success 10, validation_failed 0, refused 0, truncated 0, schema_invalid 0, harness_error 0).
- Quality, from summary.json, labelled dev: dev text 5 of 6 correct invoices (0.8333, 95% [0.4365, 0.9699]); dev image 0 of 4 cases over 3 invoices (0.0000, [0.0000, 0.5615]); dev pooled 5 of 10 cases over 9 invoices (0.5000, [0.2265, 0.7735]). These are ten hand-picked cases, not a split result, and are recorded for the cost context only.
- Latency: model latency p50 13009 ms, p95 41115 ms (max 41115 ms, nfe-0140, two attempts); per attempt, the slowest was 37374 ms (nfe-0037, 7930 output tokens, about 212 output tokens per second).
- Timeouts: no attempt carries a failure; none ended in a timeout (the per-attempt limit is 300 s, the slowest single attempt was 37.4 s).

## Cost projection

Methods (D-06 step 4): Haiku 5.5 projected as dev text mean times 60 plus dev image mean times 40 over all 54 dev cases; Sonnet 5.5 as the larger of (a) the check's per-row means times 60 and 40 and (b) the ratio times Haiku's projection.

| model | method | projected test-run cost (US$) |
|---|---|---|
| Haiku 5.5 | 0.00481399 x 60 + 0.00627659 x 40 | 0.5399 |
| Sonnet 5.5 | (a) check per-row means: 0.06570608 x 60 + 0.06090560 x 40 | 6.3786 |
| Sonnet 5.5 | (b) ratio 11.94 x Haiku 0.5399 | 6.4466 |
| Sonnet 5.5 | larger of (a) and (b) | **6.4466** (method b) |

| model | projection (US$) | proposed cap (projection x 1.25, up to US$0.05) | largest case cost (US$) | proposed reserve (1.5 x largest, up to the cent) |
|---|---|---|---|---|
| Haiku 5.5 | 0.5399 | **US$0.70** | 0.01649035 | **US$0.03** |
| Sonnet 5.5 | 6.4466 | **US$8.10** | 0.11517400 | **US$0.18** |

These are proposals only; the human sets and approves each test-run cap at plan 06-16 Task 1 (nothing is approved here).

Fit against the US$12 phase cap (D-50):

- **FITS**: Phase 6 spend so far US$0.97071659 plus the proposed caps US$0.70 and US$8.10 is US$9.77071659, at most US$12.00 (margin US$2.2293).
- **DOES NOT FIT** (separate line, per D-59): that total plus the Sonnet in-flight overshoot bound of US$2.304 (below) is US$12.07471659, over US$12.00 by US$0.0747. Adding the Haiku overshoot bound US$0.1152 as well gives US$12.18991659. This is a worst-case bound, not an expectation: the largest attempt measured was US$0.1152 and no attempt came near the ceiling. For plan 06-16: the largest Sonnet cap that keeps this bound at or below US$12 with the Haiku cap at US$0.70 is US$8.02 (US$8.00 at US$0.05 rounding), which is still 1.24 times the Sonnet projection.

Per-case ceilings and the overshoot bound at max_tokens 32000 (D-59; three full attempts, 3 x 32000 x (output price + input price) from `dotnet/src/Carimbo.Llm/pricing.json`, pricing_version anthropic-2026-11-12, before the document input):

| model | output + input price (US$ per MTok) | per-case ceiling (US$) | overshoot bound of a capped test run, two ceilings (concurrency 2) (US$) |
|---|---|---|---|
| Haiku 5.5 | 0.50 + 0.10 | 0.0576 | 0.1152 |
| Sonnet 5.5 | 10.00 + 2.00 | 1.1520 | 2.3040 |

Test-run make-up and what the check does and does not cover (from data/dataset/manifest.json counts only):

- The test split holds 60 text and 40 image cases; 24 of the 60 text cases carry the many_items tag and none of the 40 image cases do. The check's text row holds 3 many_items cases of 6 (50%), the dev text row 10 of 30 (33%), so the check's text mean leans slightly heavier than the test text row by tag share, which keeps the projection on the conservative side.
- The check's heaviest cases have 50 and 38 items (nfe-0037, nfe-0077) and answers of 7930 and 6148 tokens, well under max_tokens 32000. The test split has cases with up to 80 items. Extrapolating nfe-0037 linearly (159 output tokens per item) gives about 12700 output tokens and, at the measured 212 tokens per second, about 60 s, far below the 300 s per-attempt timeout; this is an extrapolation, not a measurement.
- Largest output of one attempt: 7930 output tokens, latency 37374 ms, nfe-0037 (initial attempt, success, `end_turn`). No attempt failed with a timeout.
- The image row of the check (0 of 4 correct) is cost evidence only; image cases cost about as much per case as text cases on Sonnet (0.0609 against 0.0657) (on four cases; the repairs, which resend the document, are a likely part of that, not isolated here), so the image projection depends on the repair rate (3 of 4 check image cases needed a repair; Haiku 5.5 repaired 2 of the same 4).

## Phase 6 spend

US$0.97071659 of US$12 so far (D-50): US$0.0378 (plan 06-12 probe) plus US$0.29505769 (plan 06-13 Haiku 5.5 dev run) plus US$0.63785890 (this plan's Sonnet check); exact sum 0.97071659. Remaining headroom US$11.02928341. No test run has been spent.

## Deviations from Plan

None. The plan executed as written: the approval was recorded before the command was shown, the human ran the paid check once, and nothing was spent by an agent. The only variation is the harness: the verify command ran through `uv run --project python python` rather than `devenv shell -- uv run ...`, with identical code.

## Known Stubs

None.

## Threat Flags

None. No file outside `.planning` changed; the run directory stays git-ignored (T-06-35, T-06-36 held: the approval, cap and tree check were in place and the check selected only the ten listed dev ids).

## Self-Check: PASSED

- FOUND: evals/runs/claude-sonnet-5-5-20261129T160406Z/{run.json,summary.json,cases.jsonl,summary.md} (git-ignored).
- FOUND: commits 182d974 and 0340baa are ancestors of HEAD.
- Requirement RES-01 stays unchecked: later plans in this phase declare it.
