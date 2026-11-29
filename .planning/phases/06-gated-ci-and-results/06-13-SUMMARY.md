---
phase: 06-gated-ci-and-results
plan: 13
subsystem: evals
tags: [haiku-5-5, dev-run, spend-approval, fixtures, publish]
status: complete
plan_head_before: 350704005c3b04e79416f74321eae6bf0b99fe61
plan_head_after: 504dc20f7c4d0fd0355812ad345228481331ba7f
commits: 3
actuals:
  tokens: 4000
  tasks: 3
  commits: 3
requirements-completed: []
---

# Phase 6 Plan 13: the Haiku 5.5 dev run, recorded and published with its fixtures Summary

The human approved and ran one capped dev run of the 54 dev cases on claude-haiku-5-5 at medium effort (US$0.29505769 of the US$1.00 cap, complete, 0 harness errors); it is published as `evals/reports/claude-haiku-5-5-dev-20261129t032614z` with 75 replayable fixtures and 0 cases without a stored answer.

## Offline gate

- Command: `just check` at HEAD, exit 0 (about 4 min 14 s).
- Result: dotnet-check, py-check (3563 passed, 28 deselected), schema-check, datagen-check, dataset-check, decision-cases-check, e2e (28 passed), docs-check (`docs ok`) and secrets-check (`secrets ok`) all passed.
- CHECK_SHA: 350704005c3b04e79416f74321eae6bf0b99fe61
- Branch: gsd/phase-06-gated-ci-and-results
- Tree at the time of the check: clean; `git status --porcelain` printed nothing before and after the run.

## Upstream state

- The not-applicable exit does not apply: 06-12-SUMMARY.md records no `stop`, the probe verdict is PASS, and EFFORT_HAIKU is `medium`.
- Plan 06-21 is complete: `just eval-run` pins `--max-tokens 32000` (D-59).
- Phase 6 spend before this run: US$0.0378 of US$12 (D-50). Spend plus the US$1.00 cap was US$1.0378, at most US$12.

## Spend approval

- Reply (verbatim): `approve-spend`
- Recorded at: 2026-11-29T03:22:04Z
- Scope: one dev run of the 54 dev cases on claude-haiku-5-5 at effort medium, capped at US$1.00. The test split is not touched.
- Verify at resume: `git diff --quiet 350704005c3b04e79416f74321eae6bf0b99fe61 HEAD -- . ':(exclude).planning'` exit 0, and `git status --porcelain` outside `.planning` empty (both held again at the start of this continuation).

## Dev run

- DEV_RUN: `evals/runs/claude-haiku-5-5-20261129T032614Z` (git-ignored, not committed)
- Human reply to Task 2 (verbatim): `done`; the human reported `tree-unchanged` immediately before the paid command and that the run was run once.
- run.json: run_id 20261129T032615Z-77aab2, started 2026-11-29T03:26:15Z, finished 2026-11-29T03:38:58Z, completed 54, harness_errors 0, skipped 0, stopped_reason null, spent_usd 0.29505769, notional_usd 0.29505769, assumed_usd 0, unpriced_cases 0, max_cost_usd 1.00, concurrency 2.
- Task 2 verification, run by this agent against the files on disk: `dev run ok claude-haiku-5-5-20261129T032614Z 54 0.29505769`. Every record is a dev case; every completed case has model claude-haiku-5-5, effort medium, prompt extract-003, max_repairs 2, max_tokens 32000, cache_mode read_write; no attempt ended in refusal or max_tokens, so no `stored` check was triggered.
- Exit was complete (no cap stop), so there is no incomplete-run caveat and no second paid run is needed.

## Publication

- DEV_REPORT: `claude-haiku-5-5-dev-20261129t032614z`
  - `evals/reports/claude-haiku-5-5-dev-20261129t032614z/` holds exactly run.json, scores.csv, summary.json and summary.md (608K).
  - `evals/fixtures/claude-haiku-5-5-dev-20261129t032614z/` holds MANIFEST.json and 75 entries (2.5M); `verify_fixtures` printed `[]` (no problems).
  - MANIFEST `cases_without_answer`: `[]`. Plan 06-14 has no CI-subset case to declare as an exclusion from this run.
- Published with `carimbo-evals publish --run evals/runs/claude-haiku-5-5-20261129T032614Z --name claude-haiku-5-5-dev-20261129t032614z`; no published file was edited.
- Checks: `just secrets-check` printed `secrets ok`; `pytest python/tests/test_publish.py` 39 passed; `git ls-files` shows no `.jsonl` under evals/reports or evals/fixtures.
- Commit: 504dc20.

## Measured cost

- Run totals: spent_usd 0.29505769, notional_usd 0.29505769 (cache 0 of 75 answered attempts hit, so the replay cost equals what was spent); tokens in/out 206167/438442, cache read 125469, cache write (5m) 431721.
- Mean cost_usd per case: dev text (30 cases) US$0.004814 (sum 0.14441957); dev image (24 cases) US$0.006277 (sum 0.15063812); all 54 cases US$0.005464.
- Largest cost of one case: US$0.01649035 (nfe-0141, an image case, 3 attempts); next nfe-0145 US$0.01348535 (3 attempts), nfe-0038 US$0.01218445 (1 attempt). The per-case ceiling of about US$0.06 in the plan was not approached.
- Attempts: 75 answered attempts over 54 cases, mean 1.39 per case (text 1.03, image 1.83), maximum 3; 3 cases were repaired; attempt statuses 45 success and 30 validation_failed.
- Refused cases 0; truncated cases 0. nfe-0038 (80 items), which hit max_tokens 16000 in the plan 06-12 probe, succeeded in one attempt at max_tokens 32000 (D-59).
- Model latency p50 21363 ms, p95 63867 ms (max 102794 ms).
- Against the estimate: US$0.295 against the rough US$0.25 estimate and the US$0.54 worst-case; 29.5% of the cap.
- For comparison, the Haiku 4.5 dev run (51 cases, incomplete) cost US$2.30699480, about US$0.0452 per case, so Haiku 5.5 is about 8 times cheaper per case on this dataset at these settings.
- Quality, from summary.json (correct invoices): dev text 28 of 30 (0.9333, 95% [0.7868, 0.9815]); dev image 4 of 24 cases over 3 invoices (0.1667, [0.0177, 0.6900]); pooled 32 of 54 (0.5926, [0.4162, 0.7480]); counts success 45, validation_failed 9.

## Compare: Haiku 4.5 against Haiku 5.5 (exit 0)

`carimbo-evals compare --first evals/results/dev-split-20261106T001800Z --second evals/reports/claude-haiku-5-5-dev-20261129t032614z`

- First run 20261106T001800Z-9e906a: incomplete, stopped on cost_cap (51 of 54 cases); second run 20261129T032615Z-77aab2: complete. Same dataset-001, grader-003, tolerance 0.00. Shared cases 51 (3 excluded; only in the second run: nfe-0144, nfe-0145, nfe-0146).
- Configuration changes it lists: models_requested claude-haiku-4-5 to claude-haiku-5-5; models_returned claude-haiku-4-5-20251001 to claude-haiku-5-5; efforts [] to ['medium']; max_tokens [] to ['32000'] (the 4.5 run predates the field, D-59); pricing_versions anthropic-2026-10-04 to anthropic-2026-11-12.
- Verdict line: exact McNemar test on the correct-invoice flag, row dev text (30 cases): **significant**. b (first run only) 1, c (second run only) 17, n 18, exact p 19/131072 (about 0.0001), alpha 0.05. The compare prints a verdict for the text row only (the image row has 3 invoices); it covers case sampling only, not run-to-run model variation.
- Rows, Haiku 4.5 then Haiku 5.5: dev text 12 of 30 (0.4000, [0.2459, 0.5768]) then 28 of 30 (0.9333); dev image 0 of 21 cases then 4 of 24 (0.1667); dev pooled 12 of 51 (0.2353, [0.1193, 0.4114]) then 32 of 54 (0.5926). The pooled figures are over different case counts (the 4.5 run lacks the three image cases nfe-0144 to nfe-0146).
- Case movement: 38 improved, 1 regressed (nfe-0023, success to success, recipient.name became wrong, text_wrong), 0 worsened, 0 status changes, 0 not comparable.
- Largest field gains: access_key 21/51 to 51/51, issuer.cnpj 22/51 to 50/51, item.total 644/691 to 819/827, totals.products_total 29/51 to 51/51, totals.invoice_total 30/51 to 51/51, installment.amount 29/37 to 52/52. recipient.name is the weakest field at 38/51 (was 26/51).

## Phase 6 spend

US$0.3329 of US$12 so far (D-50): US$0.0378 (plan 06-12 probe) plus US$0.29505769 (this dev run; exact sum 0.33285769).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Report name stamp lowercased**
- **Found during:** Task 3 (publish)
- **Issue:** The plan names the report `claude-haiku-5-5-dev-<stamp>` with the stamp of the directory name (`20261129T032614Z`), but `publish` accepts only `[a-z0-9][a-z0-9.-]*`, so the uppercase `T` and `Z` were refused (nothing was written).
- **Fix:** Published as `claude-haiku-5-5-dev-20261129t032614z` (the same stamp, lowercased). Plan 06-14's pattern `claude-haiku-5-5-dev-` still matches; any later plan that rebuilds the name from the run directory must lowercase it.
- **Files modified:** none (a name choice)
- **Commit:** 504dc20

Otherwise the plan executed as written: the approval was recorded before the command was shown, the human ran the paid run once, and nothing was spent by an agent.

## Known Stubs

None.

## Threat Flags

None. Fixtures carry no headers; `just secrets-check` passed on the committed report and fixtures (T-06-30), and the configuration assertions held on every completed case (T-06-31).

## Self-Check: PASSED

- FOUND: evals/reports/claude-haiku-5-5-dev-20261129t032614z/{run.json,scores.csv,summary.json,summary.md}
- FOUND: evals/fixtures/claude-haiku-5-5-dev-20261129t032614z/MANIFEST.json
- FOUND: commits 1e47512, f67056c, 504dc20 are ancestors of HEAD.
- Requirements RES-01, EVAL-09 and CI-04 stay unchecked: `requirements.ready-ids` reports all three blocked because later plans in this phase declare them.
