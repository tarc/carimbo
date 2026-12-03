---
phase: 07-deterministic-checks
plan: 14
subsystem: eval-dev-run
tags: [repair-0, optional-run, approval-gate, paid-step, meas-01]
status: blocked
requires:
  - phase: 07-deterministic-checks
    provides: the Phase 7 Haiku 5.5 dev report (07-10) and the repair-0 flag precedence (07-09)
provides:
  - the recorded offline gate (CHECK_SHA) and the approve-or-skip presentation for the optional repair-0 dev run
affects: [07-15]
requirements-completed: []
metrics:
  completed: pending (blocked at Task 1, awaiting the human decision)
---

# Phase 7 Plan 14: the optional literal repair-0 dev run

Status: **blocked at Task 1**, a `blocking-human` decision. Nothing has been spent and nothing has been decided. This file holds the pre-pause work; the decision, and Tasks 2 and 3 if approved, are recorded by the continuation.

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

## Phase 7 spend

This step: US$0.21909890 (run cap US$0.40). Phase 7 spend so far: US$0.47476431 + US$0.21909890 = **US$0.69386321** of the US$5 cap (remainder US$4.30613679).

## Self-Check

Not yet run; the plan is incomplete.
