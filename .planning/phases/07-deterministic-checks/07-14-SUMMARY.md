---
phase: 07-deterministic-checks
plan: 14
subsystem: eval-dev-run
tags: [repair-0, optional-run, approval-gate, paid-step, meas-01, publish, compare]
status: complete
requires:
  - phase: 07-deterministic-checks
    provides: the Phase 7 Haiku 5.5 dev report (07-10) and the repair-0 flag precedence (07-09)
provides:
  - the published optional repair-0 Haiku 5.5 dev run, replayable keyless, an independent sample (D-66)
  - its compare against the Phase 7 repair-2 dev report, verdict inconclusive
affects: [07-15]
key-files:
  created:
    - evals/reports/claude-haiku-5-5-dev-repair0-20261203t174116z/
    - evals/fixtures/claude-haiku-5-5-dev-repair0-20261203t174116z/
  modified:
    - README.md
key-decisions:
  - "The literal repair-0 run is labelled an independent sample everywhere (summary, README bullet): its difference from the repair-2 run includes run-to-run drift (D-66)"
requirements-completed: []
metrics:
  duration: n/a (spans a human approval and a human-run paid step)
  completed: 2026-12-03
actuals:
  tokens: 6000
  tasks: 3
  commits: 4
plan_head_before: 1b47e72ff24dd33d5d2dc1926373dd69f2df481a
plan_head_after: bd15c9c0db863c0bd92074044472312f5f38a4cf
commits: 4
---

# Phase 7 Plan 14: the optional literal repair-0 dev run

Status: **complete**. The human approved the optional run (`approve-spend 0.40 0.03`), ran it (US$0.21909890), and Claude published, replayed and compared it. The repair-0 dev run is an independent sample, not paired with the repair-2 run (D-66); MEAS-01's paired result stays the first-pass view of plan 07-10. The Phase 7 plan commits are the four listed below plus the final metadata commit (SUMMARY, STATE, ROADMAP).

Commits: `4ad4b69` (offline gate and decision context), `05341c5` (spend approval), `0c75799` (Task 2 record), `bd15c9c` (publication and README link).

## Deviation exit check

Not taken. 07-10-SUMMARY.md records that the human approved its spend (`approve-spend 0.10 0.03`) and that DEV7_REPORT exists, so the deviation exit (no DEV7_REPORT) does not apply.

- DEV7_REPORT: `claude-haiku-5-5-dev-20261203t123038z` (Phase 7 Haiku 5.5 dev report with the barcode on, repair budget 2).
- No provider key is set in the agent's shell (checked by presence only: `CARIMBO_ANTHROPIC_API_KEY` and `ANTHROPIC_API_KEY` both unset).

## Offline gate

- `devenv shell -- just check` at HEAD: passed (exit 0). Schema, datagen, dataset and decision-case staleness checks ok, py-check, dotnet-check, 40 e2e passed in 183.90 s, `docs ok`, `secrets ok`. Started 2026-12-03T15:51:43Z.
- **CHECK_SHA:** `1b47e72ff24dd33d5d2dc1926373dd69f2df481a`. `git status --porcelain` was empty before and after the check.

## Phase 7 spend and budget (D-66, CONTEXT D-10)

- Phase 7 spend so far (07-13-SUMMARY.md `## Phase 7 spend`): **US$0.47476431** (07-10 US$0, 07-11 US$0.00822860, 07-12 US$0.01543561, 07-13 US$0.45110010).
- Remainder of the US$5 Phase 7 cap: US$4.52523569.
- Proposed cap US$0.25, reserve US$0.02 (below the cap; the recipe forwards it as `--reserve-usd`). Spend so far plus cap: US$0.72476431, at most US$5, so the approve option is offered.
- Cost basis: a repair-0 request has `cache_document` false, so it never hits a repair-2 cache entry and every one of the 54 cases is a paid first attempt, about US$0.23 on Haiku 5.5 in Phase 6 (the 54 initial entries of the dev fixtures); thinking may vary the figure (D-66).
- Workspace monthly limit and month-to-date spend (D-61): not stated by the human at any Phase 7 approval so far; asked again at this checkpoint.

## What the run would and would not measure

- A fresh sample. Its difference from the repair-2 dev run mixes the repair effect with run-to-run drift (the live tier showed 4 of 20 cases changing between runs), so it is not paired with the repair-2 run and is not served from the cache (D-66).
- The first-pass view in 07-10-SUMMARY.md `## Dev evidence` is the paired, free MEAS-01 result: first pass 30 of 54 correct (0.5556), final 32 of 54 (0.5926); repaired cases 12, repair_fixed 2, repair_damaged_cases 1.

## Spend approval

- Human reply, verbatim: `approve-spend 0.40 0.03`
- **CAP:** US$0.40. **RESERVE:** US$0.03 (below the cap; the recipe forwards it as `--reserve-usd`). The cap is above the executor's proposed US$0.25, which was only about 9% over the roughly US$0.23 estimate, because a cap stop cannot be rerun.
- Approved at: 2026-12-03T17:38:14Z
- Verify commands, both against CHECK_SHA `1b47e72ff24dd33d5d2dc1926373dd69f2df481a`: `git diff --quiet CHECK_SHA HEAD -- . ':(exclude).planning'` exit 0; `test -z "$(git status --porcelain -- . ':(exclude).planning')"` exit 0.
- Phase 7 spend so far US$0.47476431; spend plus cap US$0.87476431, within the US$5 Phase 7 cap.
- Workspace limit and month-to-date spend (D-61): not stated in the approval reply; not stated at any earlier Phase 7 approval either.
- Next: Task 2 (done, recorded below), then Task 3.

## Task 2: the repair-0 dev run (run by the human)

- Step 1 printed `tree-unchanged`. Command run by the human through Claude's `!` prefix: `secretspec run --reason "Phase 7 plan 07-14 optional repair-0 dev run, approved cap 0.40" -- just eval-run claude-haiku-5-5 medium 0.40 0.03 --split dev --max-repairs 0`; exit 0.
- Final line: `run 20261203T174117Z-59f686: completed=54 harness_errors=0 skipped=0 spent=0.21909890 notional=0.21909890 assumed=0 unpriced=0 stopped_reason=None  -> evals/runs/claude-haiku-5-5-20261203T174116Z`.
- R0_RUN: `claude-haiku-5-5-20261203T174116Z`. Run id `20261203T174117Z-59f686`.
- Checked by Claude on disk: the directory holds cases.jsonl, run.json, summary.json and summary.md; run.json `spent_usd` 0.21909890 (at most CAP 0.40), `notional_usd` 0.21909890, `stopped_reason` null; all 54 records `completed`, each with `effective` model claude-haiku-5-5, effort medium, prompt extract-003, max_repairs 0, max_tokens 32000, cache_mode read_write, access_key_barcode true, contract_version 4 (the plan's run check printed `repair-0 run ok claude-haiku-5-5-20261203T174116Z 54 0.21909890`). summary.json config lists max_repairs `["0"]`; counts: 54 cases, 40 success, 14 validation_failed, 0 refused, 0 truncated, 0 schema_invalid; cache 0 hits of 54 answered attempts (a fresh sample, as D-66 states).
- Workspace limit and month-to-date spend (D-61): not stated by the human.

## Repair-0 result

R0_RUN: `claude-haiku-5-5-20261203T174116Z`. R0_REPORT: `claude-haiku-5-5-dev-repair0-20261203t174116z`.

**Label (D-66): the literal repair-0 run is an independent sample, not paired with the repair-2 run and not served from the cache (0 hits of 54). Its difference from the Phase 7 repair-2 dev report mixes the effect of the repair budget with run-to-run model drift, which the compare cannot separate.**

- Publish: `carimbo-evals publish --run evals/runs/claude-haiku-5-5-20261203T174116Z --name claude-haiku-5-5-dev-repair0-20261203t174116z` printed `published claude-haiku-5-5-dev-repair0-20261203t174116z: 54 cases, 54 fixtures, 0 case(s) without a stored answer`. The report directory holds exactly run.json, scores.csv, summary.json and summary.md; the fixtures directory holds 54 entries and MANIFEST.json.
- Replay (keyless): `just replay claude-haiku-5-5-dev-repair0-20261203t174116z` last line `replay matches claude-haiku-5-5-dev-repair0-20261203t174116z: 54 cases`.
- Compare: `carimbo-evals compare --first evals/reports/claude-haiku-5-5-dev-20261203t123038z --second evals/reports/claude-haiku-5-5-dev-repair0-20261203t174116z --out evals/runs/compare-dev-repair2-repair0`, exit 0 (the output directory is git-ignored). Same dataset-001 (manifest sha 8017c657...), grader-003, tolerance 0.00; 54 shared cases, none exclusive to either run.
- Verdict object (exact McNemar on the correct-invoice flag, row dev text, 30 cases): `{"alpha": "0.05", "b": 2, "c": 1, "n": 3, "p": "1", "reason": "p is not below alpha", "row": "dev text", "scope": "case sampling only, not run-to-run model variation", "test": "exact_mcnemar", "verdict": "inconclusive"}`. b is the cases correct only in the repair-2 run, c only in the repair-0 run.
- What changed: `max_repairs: ['2'] to ['0']` only.
- Changed lists: regressed 4, worsened 6, improved 7, status changed 0, not comparable 0. The 4 regressed cases include nfe-0024 (success to validation_failed, number became wrong) and nfe-0067 (success to validation_failed, items[15].icms_amount became wrong). Field deltas include access_key 54/54 to 50/54, item.quantity 883/899 to 866/897, item.unit_price 880/899 to 868/897, item.total 882/899 to 867/897.

Headline (correct invoices, dev), both runs:

| row | repair-2 run (`claude-haiku-5-5-dev-20261203t123038z`) | repair-0 run (`claude-haiku-5-5-dev-repair0-20261203t174116z`, independent sample) |
|---|---|---|
| pooled | 32 of 54, 0.5926 [0.4162, 0.748] | 30 of 54, 0.5556 [0.3817, 0.7168] |
| text | 28 of 30, 0.9333 [0.7868, 0.9815] | 27 of 30, 0.9 [0.7438, 0.9654] |
| image | 4 of 24, 0.1667 [0.0177, 0.69] | 3 of 24, 0.125 [0.0104, 0.6608] |

Counts: repair-2 run 45 success, 9 validation_failed; repair-0 run 40 success, 14 validation_failed (with repair budget 0 a first answer that fails validation is final).

Beside them, the first-pass view from 07-10-SUMMARY.md `## Dev evidence` (the paired, free MEAS-01 result: attempt 0 of the same repair-2 run graded like the final candidate, D-66): first pass 30 of 54, 0.5556 [0.3817, 0.7168]; final 32 of 54, 0.5926 [0.4162, 0.748]; repaired cases 12, repair_fixed 2, repair_damaged_cases 1.

Reading: the literal repair-0 run's pooled figure (30 of 54) equals the first-pass view's figure (30 of 54), but the two are not the same cases: the literal run is a fresh sample and its per-case outcomes differ (b 2, c 1, field deltas above). The equal totals are consistent with the first-pass view and do not confirm it case by case. The dev text compare is inconclusive (p 1), and covers case sampling only, not run-to-run model variation (no replicates, MEAS-02).

Also from the repair-0 summary.json: key_source dev rows barcode_agreed 35 cases (27 correct), barcode_corrected 3 (2 correct), model_fallback 16 (1 correct); the model's own access key was correct in 47 of 54 cases.

## Phase 7 spend (final for this plan)

This step: US$0.21909890 (cap US$0.40, reserve US$0.03, run `claude-haiku-5-5-20261203T174116Z`); publication, replay and compare cost US$0. Phase 7 spend so far: US$0.47476431 + US$0.21909890 = **US$0.69386321** of the US$5 cap (remainder US$4.30613679). Workspace limit and month-to-date spend (D-61): not stated by the human.

## Final verification

- Task 3 run check: `repair-0 run ok claude-haiku-5-5-20261203T174116Z 54 0.21909890` (spent at most CAP 0.40; every completed record has the effective model, effort, prompt, max_repairs 0, max_tokens 32000, read_write and barcode true).
- `just secrets-check`: `secrets ok`. `pytest python/tests/test_publish.py python/tests/test_readme_drift.py`: 73 passed. `just replay-all`: `replay-all: 8 run(s), 0 did not match`.
- `just check` at `bd15c9c` (after the publication commit): passed, exit 0 (staleness checks, py-check, dotnet-check, 40 e2e passed in 182.73 s, `docs ok`, `secrets ok`).
- README: `### Phase 7 published runs` links `evals/reports/claude-haiku-5-5-dev-repair0-20261203t174116z/summary.md`; the readme-drift test passes.

## Deviations from Plan

- The approved cap was US$0.40 and reserve US$0.03, above the executor's proposed US$0.25 and US$0.02; the human chose them at Task 1 and the run spent US$0.21909890, inside both. Not a deviation in execution.
- The `devenv shell -- ... just replay` and compare commands ran exactly as the plan writes them. Otherwise the plan executed as written.

## Known Stubs

None.

## Threat Flags

None.

## Self-Check: PASSED

- FOUND: evals/reports/claude-haiku-5-5-dev-repair0-20261203t174116z (run.json, scores.csv, summary.json, summary.md)
- FOUND: evals/fixtures/claude-haiku-5-5-dev-repair0-20261203t174116z (54 entries and MANIFEST.json)
- FOUND: README.md bullet for claude-haiku-5-5-dev-repair0-20261203t174116z
- FOUND commits: 4ad4b69, 05341c5, 0c75799, bd15c9c (ancestors of HEAD)
