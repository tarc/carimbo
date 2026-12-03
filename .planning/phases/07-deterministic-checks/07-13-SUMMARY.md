---
phase: 07-deterministic-checks
plan: 13
subsystem: eval-test-look
tags: [test-look, sonnet-5-5, approval-gate, freeze, count-misses, paid-step, publish, replay, compare, mcnemar]
status: complete
requires:
  - phase: 07-deterministic-checks
    provides: the barcode design of D-64, the count-misses and replay recipes, the Haiku 5.5 test look (07-12)
provides:
  - the published Phase 7 Sonnet 5.5 test report (barcode on), replayable keyless
  - the recorded compare and exact McNemar verdict against the Phase 6 Sonnet 5.5 test report
affects: [07-15]
key-files:
  created:
    - evals/reports/claude-sonnet-5-5-test-20261203t153815z/
    - evals/fixtures/claude-sonnet-5-5-test-20261203t153815z/
  modified:
    - README.md
key-decisions:
  - "Result recorded as measured: no change on Sonnet 5.5 test (exact McNemar b=0, c=0, n=0, p=1). D-09: the look is taken and published whatever it shows."
requirements-completed: []
metrics:
  duration: n/a (spans a human approval gate and a human-run paid step)
  completed: 2026-12-03
actuals:
  tokens: 50000
  tasks: 3
  commits: 4
plan_head_before: 613d82ed7f51f1fe658d0e9f08c575e22326bae5
plan_head_after: 1e9142438f6c6500d1b7f15b0f6808a9e83ab9e7
commits: 4
---

# Phase 7 Plan 13: the one pre-declared test look, Sonnet 5.5

The Sonnet 5.5 test look was taken once, by the human, at a cost of US$0.45110010. It is published at `evals/reports/claude-sonnet-5-5-test-20261203t153815z`, replays keyless to the same scores, and compares with the Phase 6 Sonnet 5.5 test report as **no change**: not one case differs in correctness or status, and the exact McNemar verdict on the test text row has no discordant case (b 0, c 0, p 1). (`commits: 4` and `plan_head_after` are measured before this SUMMARY and the STATE and ROADMAP commits.)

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

## Publication and replay (Task 3)

- `carimbo-evals publish --run evals/runs/claude-sonnet-5-5-20261203T153815Z --name claude-sonnet-5-5-test-20261203t153815z`: `published claude-sonnet-5-5-test-20261203t153815z: 100 cases, 141 fixtures, 0 case(s) without a stored answer`.
- **ST7_REPORT:** `claude-sonnet-5-5-test-20261203t153815z`. `evals/reports/ST7_REPORT` holds exactly run.json, scores.csv, summary.json and summary.md; `evals/fixtures/ST7_REPORT` holds 141 entries and MANIFEST.json. No published file was edited.
- `just replay claude-sonnet-5-5-test-20261203t153815z` (keyless), last line: `replay matches claude-sonnet-5-5-test-20261203t153815z: 100 cases` (completed=100 harness_errors=0 spent=0.00000000).
- `just replay-all`: `replay-all: 7 run(s), 0 did not match` (Phase 6 and Phase 7 reports).
- Final `just check` at the end of the plan: passed (exit 0; 40 e2e passed in 191.62 s, `docs ok`, `secrets ok`).
- `just secrets-check`: `secrets ok`. `pytest python/tests/test_publish.py python/tests/test_readme_drift.py -q`: 73 passed.
- README.md `### Phase 7 published runs` links the new report's summary.md.

## Look result

In one plain sentence: **no change.** On the 60 test text cases the Phase 7 run has 60 correct against 60 in Phase 6 (b 0, c 0, n 0, exact McNemar p 1), the image row is 23 of 40 in both runs, and no case changed correctness or status; the barcode shows in attempts used (150 to 141 answered attempts, 34 to 26 repaired), not in correct invoices.

### Compare

`carimbo-evals compare --first evals/reports/claude-sonnet-5-5-test-20261129t181259z --second evals/reports/claude-sonnet-5-5-test-20261203t153815z --out evals/runs/compare-sonnet-test-p6-p7` exited 0 (its output is under git-ignored `evals/runs`, so it is recorded here).

- Same in both runs: dataset-001 (`8017c657a46a33743628955a1f5db9af68bf9ed2652d8e48967a7b86662cbd91`), grader-003, tolerance 0.00. Both runs complete (first 20261129T181300Z-4d9cfd, second 20261203T153815Z-a718f1). Shared cases 100, excluded 0, only in the first 0, only in the second 0.
- Verdict object (compare.json `verdict`, verbatim):

```json
{
  "alpha": "0.05",
  "b": 0,
  "c": 0,
  "cases": 60,
  "n": 0,
  "p": "1",
  "p_value": 1,
  "reason": "no case is correct in one run only",
  "row": "test text",
  "scope": "case sampling only, not run-to-run model variation",
  "test": "exact_mcnemar",
  "verdict": "no change"
}
```

- Configuration changes (compare `changed`): `access_key_barcodes: [] to ['true']`. Nothing else differs.
- improved (0). regressed (0). worsened (0). status changed (0). not comparable (0).
- Field deltas: none; all 44 fields have delta 0, including `access_key` 100/100 in both runs ("No field changed.").

### From the new report's summary.json

- Headline test rows (Phase 7, identical to Phase 6): text 60/60, rate 1.0, ci95 0.9398 to 1; image 23/40, rate 0.575, ci95 0.2149 to 0.8699; pooled 83/100, rate 0.83, ci95 0.7159 to 0.9044.
- Test `key_source` rows: `barcode_agreed` 67 cases, 63 correct (rate 0.9403, ci95 0.8445 to 0.9786); `barcode_corrected` 8 cases, 7 correct (rate 0.875, ci95 0.5046 to 0.9796); `model_fallback` 25 cases, 13 correct (rate 0.52, ci95 0.1819 to 0.8407). Unassigned: 0.
- `barcode_readable` cross-tab: readable true: barcode_agreed 65, barcode_corrected 8; readable false: barcode_agreed 2, model_fallback 25. `model_key_correct`: 92 of 100.
- run.json: `spent_usd` 0.45110010, `notional_usd` 6.49530400.
- Cache: 141 answered attempts, 133 hits, 8 misses (hit rate 0.9433). Attempts: total 141, repaired 26, max 3 (Phase 6: 150 attempts, 34 repaired, max 3).

### What the cases show (descriptive, no design input)

- The barcode corrected the model's access key in eight cases (nfe-0009, nfe-0030, nfe-0052, nfe-0054, nfe-0078, nfe-0100, nfe-0131, nfe-0132). Phase 6 reached the correct key in those cases too (`access_key` 100/100 before and after), so the final grades are the same and Phase 7 used fewer answered attempts (141 against 150).
- The 25 `model_fallback` cases are those where the barcode was unreadable (or absent), so the model's key is used as before.
- The held-out score did not move on Sonnet 5.5: the access-key misses the barcode targets were already absent from the Phase 6 Sonnet run, so there was no headroom on this field, and the other fields are unchanged. Nothing here is a tuning input (D-52).

## Phase 7 spend

- Before this plan: US$0.02366421 (07-10 carried US$0, 07-11 spent US$0.00822860, 07-12 spent US$0.01543561).
- This plan (Sonnet 5.5 test look, ST7_RUN): US$0.45110010 incurred (notional US$6.49530400).
- Running Phase 7 total: US$0.47476431 of the US$5 cap.

## Deviations from Plan

None. The look was taken, so no `## Deviation` for a non-taking applies. Procedural notes: the human ran the paid step through Claude's `!` prefix with `--reason` for secretspec; the D-61 workspace limit and month-to-date spend were not stated, and the run hit no workspace limit.

## Self-Check: PASSED

- FREEZE_SHA `1fa2eafcee7f407cfbfbd4dc05f51646a872f298` and CHECK_SHA `613d82ed7f51f1fe658d0e9f08c575e22326bae5` are ancestors of HEAD; no file under dotnet, python or the justfile changed since the freeze.
- Commits present: 59ff0b3, 700ab0f, f314091, 1e91424.
- Published report and fixtures exist; `just replay` and `just replay-all` matched; `secrets ok`; readme drift and publish tests passed.
