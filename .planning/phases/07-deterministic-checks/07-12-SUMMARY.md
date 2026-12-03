---
phase: 07-deterministic-checks
plan: 12
subsystem: eval-test-look
tags: [test-look, haiku-5-5, approval-gate, freeze, count-misses, paid-step]
status: in-progress
requires:
  - phase: 07-deterministic-checks
    provides: the barcode design of D-64, the count-misses and replay recipes, the dev evidence (07-10), the decision run (07-11)
provides: []
affects: [07-13, 07-15]
key-files:
  created: []
  modified: []
key-decisions: []
requirements-completed: []
metrics:
  completed: n/a (blocked at Task 1, awaiting the human's approve-look or stop)
---

# Phase 7 Plan 12: the one pre-declared test look, Haiku 5.5 (blocked at Task 1)

Task 1 pre-pause work is done: D-67 confirmed, the design frozen at FREEZE_SHA after a passing `just check`, the cache seeded, the misses counted keyless (counts only). The plan now waits for the human's `approve-look CAP RESERVE` or `stop`. Nothing has been spent and no test result has been read.

## Freeze

- `grep -c '^## D-67 ' docs/DECISIONS.md`: 1 (D-67 is committed).
- Deviation exit not taken: 07-10-SUMMARY.md has no `## Deviation` entry (its "Deviations from Plan" is "None") and records the human's `approve-spend 0.10 0.03`, so the human did not stop at 07-10 Task 1.
- `devenv shell -- just check` at HEAD: passed (rc 0; schema, datagen, dataset and decision-case staleness checks, py-check, dotnet-check, 40 e2e passed, `docs ok`, `secrets ok`).
- FREEZE_SHA: `1fa2eafcee7f407cfbfbd4dc05f51646a872f298`. `git status --porcelain` was empty after the check and after the count.
- The barcode design of D-64 (ladder, reasons, pixel budget, substitution and key block) is frozen at that commit. The extraction pipeline at FREEZE_SHA is the one the look measures. Any later change outside `.planning` voids this approval and needs a fresh `just check`, a new FREEZE_SHA and a new `approve-look`.
- Recorded at (UTC): 2026-12-03T15:04Z (approximate, from the shell clock when the count finished).
- No provider key is set in the agent's shell (checked by presence only).

## Cache seed

`.cache/llm` was seeded from `evals/fixtures/claude-haiku-5-5-test-20261129t163716z` with `find ... -maxdepth 1 -name '[0-9a-f]*.json' -exec cp -n {} .cache/llm/ \;` (never MANIFEST.json). The directory held 535 entries before and 535 after, so `cp -n` copied nothing new (the entries were already present from the earlier replay and count work). No fixture file was opened. `.cache/llm` is git-ignored.

## Test misses (TEST_MISSES_HAIKU)

Only the counts line is recorded; no case id, status or grade was read.

```
count-misses claude-haiku-5-5-test-20261129t163716z: cases=100 with_miss=1 first_miss_at=0:0,1:1,2:0 new_attempts_at_most=2
```

## Proposed cap (D-67, CONTEXT D-10)

- Formula: new_attempts_at_most times 3 times US$0.0038 plus reserve US$0.03 = 2 x 3 x 0.0038 + 0.03 = US$0.0528, rounded up to the cent US$0.06, never below US$0.10: **CAP US$0.10, RESERVE US$0.03**.
- The reserve is below the cap, and the recipe passes it: `just eval-run model effort max_cost reserve *flags` forwards `--reserve-usd {{ reserve }}` to `carimbo-evals run` (justfile, `_eval-run`), so the 07-11 reserve defect does not recur here.
- Budget check: Phase 7 spend so far US$0.00822860 (07-11-SUMMARY.md `## Phase 7 spend`) plus this cap US$0.10 plus the provisional Sonnet cap US$2.00 (planning figure, its count is not taken yet) is US$2.10822860, at most the Phase 7 cap of US$5.
- Workspace monthly limit and month-to-date spend (D-61): not stated by the human at any approval so far; asked again at this checkpoint.

## Look approval

- Human reply (verbatim): `approve-look 0.10 0.03`
- Decision: approve-look
- CAP: US$0.10
- RESERVE: US$0.03
- Recorded at (UTC): 2026-12-03T15:07:12Z
- Verify commands against FREEZE_SHA `1fa2eafcee7f407cfbfbd4dc05f51646a872f298`, both passed: `git diff --quiet FREEZE_SHA HEAD -- . ':(exclude).planning'` exit 0; `test -z "$(git status --porcelain -- . ':(exclude).planning')"` exit 0.
- Phase 7 spend so far: US$0.00822860; spend plus this cap: US$0.10822860 (with the provisional Sonnet planning figure of US$2.00: US$2.10822860, at most the Phase 7 cap of US$5).
- Workspace limit and month-to-date spend (D-61): not stated in the approval reply (not stated at 07-10 or 07-11 either).
- The look runs and is published whatever the dev evidence showed (D-09); the human types the D-49 flag.

## Look run (Task 2, human-run)

- Tree check (human, immediately before): printed `tree-unchanged` against FREEZE_SHA `1fa2eafcee7f407cfbfbd4dc05f51646a872f298`. Re-checked by the agent on resume: `git diff --quiet FREEZE_SHA HEAD -- . ':(exclude).planning'` exit 0, and no untracked or modified file outside `.planning`.
- Note: an earlier attempt typed through Claude's `!` prefix was refused by secretspec (`require_reason` policy) before anything ran. Nothing was spent.
- Command run by the human, who typed the D-49 flag: `secretspec run -- just eval-run claude-haiku-5-5 medium 0.10 0.03 --split test --allow-test-split` (dataset-check ok).
- Final line: `run 20261203T151033Z-981b2f: completed=100 harness_errors=0 skipped=0 spent=0.01543561 notional=0.49751533 assumed=0 unpriced=0 stopped_reason=None  -> evals/runs/claude-haiku-5-5-20261203T151033Z`
- HT7_RUN: `claude-haiku-5-5-20261203T151033Z`.
- Verified by the agent on disk: the directory holds cases.jsonl, run.json, summary.json and summary.md; run.json `spent_usd` 0.01543561 is at most CAP 0.10; 100 records, all `completed`, all case ids in the manifest's test split; every completed record has model claude-haiku-5-5, effort medium, prompt extract-003, max_repairs 2, max_tokens 32000, cache_mode read_write, access_key_barcode true (T-07-33) and contract_version 4; run.json `stopped_reason` null, `harness_errors` 0.
- The cache served 128 of 130 answered attempts. The only case that incurred cost was nfe-0081 (incurred US$0.01543561, 1 of 3 attempts hit), which matches TEST_MISSES_HAIKU (with_miss=1, new_attempts_at_most=2).
- D-61 workspace limit and month-to-date spend: not stated by the human at this step either.

## Phase 7 spend

- Before this plan: US$0.00822860 (07-10 carried US$0, 07-11 spent US$0.00822860).
- This plan (Haiku 5.5 test look, HT7_RUN): US$0.01543561 incurred (notional US$0.49751533).
- Running Phase 7 total: US$0.02366421 of the US$5 cap.

## Deviations from Plan

None so far.

## Self-Check: PASSED (pre-pause)

- FREEZE_SHA `1fa2eafcee7f407cfbfbd4dc05f51646a872f298` is HEAD at the time of the check and an ancestor of any later commit.
- `git diff --quiet FREEZE_SHA HEAD -- . ':(exclude).planning'` and `test -z "$(git status --porcelain -- . ':(exclude).planning')"` both hold after this commit (only `.planning` changes).
