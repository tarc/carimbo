---
phase: 07-deterministic-checks
plan: 13
subsystem: eval-test-look
tags: [test-look, sonnet-5-5, approval-gate, freeze, count-misses, paid-step]
status: blocked
requires:
  - phase: 07-deterministic-checks
    provides: the barcode design of D-64, the count-misses and replay recipes, the Haiku 5.5 test look (07-12)
provides:
  - the pre-pause record for the Sonnet 5.5 test look (freeze check, offline gate, keyless miss count, proposed cap)
affects: [07-15]
requirements-completed: []
blocked_at: "Task 3 (in progress): publish, replay and compare the Sonnet 5.5 look"
---

# Phase 7 Plan 13: the one pre-declared test look, Sonnet 5.5 (in progress, at Task 3)

This file is completed after Task 3 (or after a stop). Task 1 is approved (see `## Look approval`) and the human ran the look (Task 2, see `## Look run`).

## Freeze

- Deviation exit not taken: 07-10-SUMMARY.md has no `## Deviation` entry (its "Deviations from Plan" is "None"), and 07-12-SUMMARY.md holds a FREEZE_SHA and records the Haiku look as taken. The human did not stop at 07-10 Task 1.
- FREEZE_SHA (from 07-12-SUMMARY.md): `1fa2eafcee7f407cfbfbd4dc05f51646a872f298`.
- `git diff --quiet FREEZE_SHA HEAD -- dotnet python justfile`: exit 0 (no code or recipe changed since the freeze). Files changed since the freeze outside `.planning` are only the 07-12 publication (`README.md`, `evals/reports/claude-haiku-5-5-test-20261203t151033z/`, `evals/fixtures/claude-haiku-5-5-test-20261203t151033z/`).
- The Haiku look's result (07-12) was not used to alter anything (CONTEXT D-08, D-52).
- No provider key is set in the agent's shell (checked by presence only).

## Offline gate

- `devenv shell -- just check` at HEAD: passed (exit 0; schema, datagen, dataset and decision-case staleness checks, py-check, dotnet-check, 40 e2e passed in 185 s, `docs ok`, `secrets ok`). Started 2026-12-03T15:25:38Z.
- **CHECK_SHA:** `613d82ed7f51f1fe658d0e9f08c575e22326bae5`. `git status --porcelain` was empty before and after the check, the seed and the count.

## Cache seed

`.cache/llm` was seeded from `evals/fixtures/claude-sonnet-5-5-test-20261129t181259z` with `find ... -maxdepth 1 -name '[0-9a-f]*.json' -exec cp -n {} .cache/llm/ \;` (never MANIFEST.json). The directory held 537 entries before and 537 after, so `cp -n` copied nothing new (the entries were already present from earlier replay work). The fixture source holds 150 entries plus MANIFEST.json. No fixture file was opened.

## Test misses (TEST_MISSES_SONNET)

Only the counts line was recorded; no case id, status, grade or report content was read (D-48, D-49, D-67).

```
count-misses claude-sonnet-5-5-test-20261129t181259z: cases=100 with_miss=7 first_miss_at=0:0,1:7,2:0 new_attempts_at_most=14
```

## Proposed cap (D-67, CONTEXT D-10)

- Formula: new_attempts_at_most times 3 times US$0.0442 plus reserve US$0.18 = 14 x 3 x 0.0442 + 0.18 = 1.8564 + 0.18 = US$2.0364, rounded up to the cent: **CAP US$2.04, RESERVE US$0.18** (the Phase 6 Sonnet 5.5 reserve, D-63; below the cap; the recipe forwards it as `--reserve-usd`). The floor of US$0.30 does not bind.
- Phase 7 spend so far (07-12-SUMMARY.md): US$0.02366421.
- Budget check: US$0.02366421 + cap US$2.04 + optional repair-0 cap US$0.25 = US$2.31366421, at most the Phase 7 cap of US$5. Nothing needs dropping.
- Workspace monthly limit and month-to-date spend (D-61): not stated by the human at any approval so far. The Phase 6 Sonnet run hit the US$5 workspace limit (D-61); the human is asked to state both before the run.

## Look approval

- Reply (verbatim, typed by the human): `approve-look 2.04 0.18`
- CAP: US$2.04. RESERVE: US$0.18.
- Recorded at: 2026-12-03T15:34:28Z (`date -u`).
- Verify commands, both exit 0: `git diff --quiet 613d82ed7f51f1fe658d0e9f08c575e22326bae5 HEAD -- . ':(exclude).planning'` and `git diff --quiet 1fa2eafcee7f407cfbfbd4dc05f51646a872f298 HEAD -- dotnet python justfile`. `git status --porcelain` was empty.
- Phase 7 spend so far: US$0.02366421. Spend plus cap: US$2.06366421, within the Phase 7 cap of US$5.
- Workspace limit and month-to-date spend (D-61): not stated in the approval reply, though the orchestrator asked for them and advised confirming at least the cap's headroom before running (the Phase 6 Sonnet run spent US$5.12896090 and reached the US$5 workspace limit); not stated at any earlier Phase 7 approval either.

## Look run (Task 2, human-run)

- Tree check (human, immediately before): printed `tree-unchanged` against CHECK_SHA. Re-checked by the agent on resume: `git diff --quiet 613d82ed7f51f1fe658d0e9f08c575e22326bae5 HEAD -- . ':(exclude).planning'` exit 0.
- Command run by the human through Claude's `!` prefix, who typed the D-49 flag: `secretspec run --reason "Phase 7 Sonnet 5.5 test look, 07-13" -- just eval-run claude-sonnet-5-5 medium 2.04 0.18 --split test --allow-test-split`; exit 0.
- Final line: `run 20261203T153815Z-a718f1: completed=100 harness_errors=0 skipped=0 spent=0.45110010 notional=6.49530400 assumed=0 unpriced=0 stopped_reason=None  -> evals/runs/claude-sonnet-5-5-20261203T153815Z`
- **ST7_RUN:** `claude-sonnet-5-5-20261203T153815Z`.
- Verified by the agent on disk (the plan's first verify command printed `sonnet look ok claude-sonnet-5-5-20261203T153815Z 100 0.45110010`): the directory holds cases.jsonl, run.json, summary.json and summary.md; `spent_usd` 0.45110010 is at most CAP 2.04; 100 records, all `completed`, all case ids in the manifest's test split; every completed record has model claude-sonnet-5-5, effort medium, prompt extract-003, max_repairs 2, max_tokens 32000, cache_mode read_write, access_key_barcode true (T-07-37) and contract_version 4 (100 of 100); `stopped_reason` null, `harness_errors` 0.
- The cache served 133 of 141 answered attempts. The cases that incurred cost were nfe-0082, nfe-0086, nfe-0099, nfe-0116, nfe-0117, nfe-0133 and nfe-0147 (7 cases), matching TEST_MISSES_SONNET (with_miss=7, new_attempts_at_most=14).
- D-61 workspace limit and month-to-date spend: not stated by the human; the run hit no workspace limit (harness_errors 0).

## Phase 7 spend (so far)

- Before this plan: US$0.02366421.
- This plan (Sonnet 5.5 test look, ST7_RUN): US$0.45110010 incurred (notional US$6.49530400).
- Running Phase 7 total: US$0.47476431 of the US$5 cap.

## Task 3 status

Task 3 (publish, replay, compare, README, spend) is next. `status` stays `blocked` until Task 3 completes.
