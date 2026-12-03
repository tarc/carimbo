---
phase: 07-deterministic-checks
plan: 12
subsystem: eval-test-look
tags: [test-look, haiku-5-5, approval-gate, freeze, count-misses, paid-step, publish, replay, compare, mcnemar]
status: complete
requires:
  - phase: 07-deterministic-checks
    provides: the barcode design of D-64, the count-misses and replay recipes, the dev evidence (07-10), the decision run (07-11)
provides:
  - the published Phase 7 Haiku 5.5 test report (barcode on), replayable keyless
  - the recorded compare and exact McNemar verdict against the Phase 6 Haiku 5.5 test report
affects: [07-13, 07-15]
key-files:
  created:
    - evals/reports/claude-haiku-5-5-test-20261203t151033z/
    - evals/fixtures/claude-haiku-5-5-test-20261203t151033z/
  modified:
    - README.md
key-decisions:
  - "Result recorded as measured: no significant change on Haiku 5.5 test (exact McNemar b=0, c=1, p=1, inconclusive). D-09: the look is taken and published whatever it shows."
requirements-completed: []
metrics:
  duration: n/a (spans a human approval gate and a human-run paid step)
  completed: 2026-12-03
actuals:
  tokens: 50000
  tasks: 3
  commits: 4
plan_head_before: 1fa2eafcee7f407cfbfbd4dc05f51646a872f298
plan_head_after: 7f47384a202051af91a4ce0ed7d034ba901e9ccc
commits: 4
---

# Phase 7 Plan 12: the one pre-declared test look, Haiku 5.5

The Haiku 5.5 test look was taken once, by the human, at a cost of US$0.01543561. It is published at `evals/reports/claude-haiku-5-5-test-20261203t151033z`, replays keyless to the same scores, and compares with the Phase 6 Haiku 5.5 test report as **no significant change**: the exact McNemar verdict on the test text row is inconclusive (b 0, c 1, p 1). (`commits: 4` and `plan_head_after` are measured before this SUMMARY and the STATE and ROADMAP commits.)

## Freeze

- `grep -c '^## D-67 ' docs/DECISIONS.md`: 1 (D-67 is committed).
- Deviation exit not taken: 07-10-SUMMARY.md has no `## Deviation` entry (its "Deviations from Plan" is "None") and records the human's `approve-spend 0.10 0.03`, so the human did not stop at 07-10 Task 1.
- `devenv shell -- just check` at HEAD: passed (rc 0; schema, datagen, dataset and decision-case staleness checks, py-check, dotnet-check, 40 e2e passed, `docs ok`, `secrets ok`).
- FREEZE_SHA: `1fa2eafcee7f407cfbfbd4dc05f51646a872f298`. `git status --porcelain` was empty after the check and after the count.
- The barcode design of D-64 (ladder, reasons, pixel budget, substitution and key block) is frozen at that commit. The extraction pipeline at FREEZE_SHA is the one the look measures.
- Recorded at (UTC): 2026-12-03T15:04Z (approximate, from the shell clock when the count finished).
- No provider key is set in the agent's shell (checked by presence only).

## Cache seed

`.cache/llm` was seeded from `evals/fixtures/claude-haiku-5-5-test-20261129t163716z` with `find ... -maxdepth 1 -name '[0-9a-f]*.json' -exec cp -n {} .cache/llm/ \;` (never MANIFEST.json). The directory held 535 entries before and 535 after, so `cp -n` copied nothing new (the entries were already present from the earlier replay and count work). No fixture file was opened.

## Test misses (TEST_MISSES_HAIKU)

Only the counts line was recorded before the look; no case id, status or grade was read.

```
count-misses claude-haiku-5-5-test-20261129t163716z: cases=100 with_miss=1 first_miss_at=0:0,1:1,2:0 new_attempts_at_most=2
```

## Proposed cap (D-67, CONTEXT D-10)

- Formula: new_attempts_at_most times 3 times US$0.0038 plus reserve US$0.03 = 2 x 3 x 0.0038 + 0.03 = US$0.0528, rounded up to the cent US$0.06, never below US$0.10: **CAP US$0.10, RESERVE US$0.03**.
- The reserve is below the cap, and the recipe passes it (`just eval-run model effort max_cost reserve *flags` forwards `--reserve-usd {{ reserve }}`), so the 07-11 reserve defect did not recur.
- Budget check: Phase 7 spend before this plan US$0.00822860 plus this cap US$0.10 plus the provisional Sonnet cap US$2.00 (planning figure) is US$2.10822860, at most the Phase 7 cap of US$5.
- Workspace monthly limit and month-to-date spend (D-61): not stated by the human at any approval so far.

## Look approval

- Human reply (verbatim): `approve-look 0.10 0.03`
- Decision: approve-look
- CAP: US$0.10
- RESERVE: US$0.03
- Recorded at (UTC): 2026-12-03T15:07:12Z
- Verify commands against FREEZE_SHA, both passed: `git diff --quiet FREEZE_SHA HEAD -- . ':(exclude).planning'` exit 0; `test -z "$(git status --porcelain -- . ':(exclude).planning')"` exit 0.
- The look runs and is published whatever the dev evidence showed (D-09); the human typed the D-49 flag.

## Look run (Task 2, human-run)

- Tree check (human, immediately before): printed `tree-unchanged` against FREEZE_SHA. Re-checked by the agent on resume: `git diff --quiet FREEZE_SHA HEAD -- . ':(exclude).planning'` exit 0, and no changed or untracked file outside `.planning`.
- Note: an earlier attempt typed through Claude's `!` prefix was refused by secretspec (`require_reason` policy) before anything ran. Nothing was spent.
- Command run by the human, who typed the D-49 flag: `secretspec run -- just eval-run claude-haiku-5-5 medium 0.10 0.03 --split test --allow-test-split` (dataset-check ok).
- Final line: `run 20261203T151033Z-981b2f: completed=100 harness_errors=0 skipped=0 spent=0.01543561 notional=0.49751533 assumed=0 unpriced=0 stopped_reason=None  -> evals/runs/claude-haiku-5-5-20261203T151033Z`
- **HT7_RUN:** `claude-haiku-5-5-20261203T151033Z`.
- Verified by the agent on disk (the plan's first verify command printed `haiku look ok claude-haiku-5-5-20261203T151033Z 100 0.01543561`): the directory holds cases.jsonl, run.json, summary.json and summary.md; `spent_usd` 0.01543561 is at most CAP 0.10; 100 records, all `completed`, all case ids in the manifest's test split; every completed record has model claude-haiku-5-5, effort medium, prompt extract-003, max_repairs 2, max_tokens 32000, cache_mode read_write, access_key_barcode true (T-07-33) and contract_version 4; `stopped_reason` null, `harness_errors` 0.
- The cache served 128 of 130 answered attempts. The only case that incurred cost was nfe-0081 (incurred US$0.01543561), matching TEST_MISSES_HAIKU (with_miss=1, new_attempts_at_most=2).
- D-61 workspace limit and month-to-date spend: not stated by the human at this step either.

## Publication and replay (Task 3)

- `carimbo-evals publish --run evals/runs/claude-haiku-5-5-20261203T151033Z --name claude-haiku-5-5-test-20261203t151033z`: `published claude-haiku-5-5-test-20261203t151033z: 100 cases, 130 fixtures, 0 case(s) without a stored answer`.
- **HT7_REPORT:** `claude-haiku-5-5-test-20261203t151033z`. `evals/reports/HT7_REPORT` holds exactly run.json, scores.csv, summary.json and summary.md; `evals/fixtures/HT7_REPORT` holds 130 entries and MANIFEST.json. No published file was edited.
- `just replay claude-haiku-5-5-test-20261203t151033z` (keyless), last line: `replay matches claude-haiku-5-5-test-20261203t151033z: 100 cases` (completed=100 harness_errors=0 spent=0.00000000).
- `just secrets-check`: `secrets ok`. `pytest python/tests/test_publish.py python/tests/test_readme_drift.py -q`: 73 passed.
- README.md `### Phase 7 published runs` links the new report's summary.md.

## Look result

In one plain sentence: **no significant change.** On the 60 test text cases the Phase 7 run has 57 correct against 56 in Phase 6 (b 0, c 1, exact McNemar p 1, inconclusive), the one flipped case is nfe-0081, and the image row is unchanged at 6 of 40.

### Compare

`carimbo-evals compare --first evals/reports/claude-haiku-5-5-test-20261129t163716z --second evals/reports/claude-haiku-5-5-test-20261203t151033z --out evals/runs/compare-haiku-test-p6-p7` exited 0 (its output is under git-ignored `evals/runs`, so it is recorded here).

- Same in both runs: dataset-001 (`8017c657a46a33743628955a1f5db9af68bf9ed2652d8e48967a7b86662cbd91`), grader-003, tolerance 0.00. Both runs complete. Shared cases 100, excluded 0, only in the first 0, only in the second 0.
- Verdict object (compare.json `verdict`, verbatim):

```json
{
  "alpha": "0.05",
  "b": 0,
  "c": 1,
  "cases": 60,
  "n": 1,
  "p": "1",
  "p_value": 1.0,
  "reason": "p is not below alpha",
  "row": "test text",
  "scope": "case sampling only, not run-to-run model variation",
  "test": "exact_mcnemar",
  "verdict": "inconclusive"
}
```

- Configuration changes (compare `changed`): `access_key_barcodes: [] to ['true']`. Nothing else differs.
- improved (1): `nfe-0081: validation_failed to success, wrong values 1 to 0`, flipped `items[5].unit_price became_right (digit_substitution)`.
- regressed (0). worsened (0). status changed (0). not comparable (0).
- Field deltas: `item.unit_price: 1544/1560 to 1545/1560 (+1)`. Every other field has delta 0, including `access_key` 97/100 in both runs.
- Image row evidence is the descriptive lists only (D-67): the improved list holds no image case, the regressed and worsened lists are empty, and the only field delta is unit_price on a text case.

### From the new report's summary.json

- Headline test rows (Phase 7, Phase 6 in brackets): text 57/60, rate 0.95, ci95 0.863 to 0.9829 (56/60, 0.9333); image 6/40, rate 0.15, ci95 0.0219 to 0.5823 (6/40, 0.15); pooled 63/100, rate 0.63, ci95 0.5035 to 0.7409 (62/100, 0.62).
- Test `key_source` rows: `barcode_agreed` 73 cases, 59 correct (rate 0.8082, ci95 0.6902 to 0.8885); `barcode_corrected` 2 cases, 2 correct (rate 1.0, ci95 0.3424 to 1.0); `model_fallback` 25 cases, 2 correct (rate 0.08, ci95 0.007 to 0.518). Unassigned: 0.
- `barcode_readable` cross-tab: readable true: barcode_agreed 71, barcode_corrected 2; readable false: barcode_agreed 2, model_fallback 25. `model_key_correct`: 95 of 100.
- run.json: `spent_usd` 0.01543561, `notional_usd` 0.49751533.
- Cache: 130 answered attempts, 128 hits, 2 misses (hit rate 0.9846). Attempts: total 130, repaired 8, max 3.

### What the cases show (descriptive, no design input)

- The barcode corrected the model's access key in two cases, nfe-0005 and nfe-0115, on one attempt each. Phase 6 reached the correct key in those two cases through a second (repair) attempt, so the final grade is the same and Phase 7 used one answered attempt where Phase 6 used two.
- The three access-key misses of the Phase 6 run, nfe-0105, nfe-0113 and nfe-0153 (`low_dpi`, digit_substitution), remain wrong: the barcode was unreadable on all three (`barcode_status` unreadable, `model_fallback`).
- nfe-0081 flipped to correct on a new third attempt (the two new attempts are the only cache misses). The flipped field is `items[5].unit_price`, which the barcode does not touch, so this flip is not attributed to the barcode; it is model variation on a re-asked attempt, which the McNemar scope statement excludes from the verdict.
- So the barcode change did not move the held-out score measurably on Haiku 5.5: `access_key` is 97/100 before and after, and the barcode's effect shows in attempts used (two repairs avoided), not in correct invoices. Nothing here is a tuning input (D-52).

## Phase 7 spend

- Before this plan: US$0.00822860 (07-10 carried US$0, 07-11 spent US$0.00822860).
- This plan (Haiku 5.5 test look, HT7_RUN): US$0.01543561 incurred (notional US$0.49751533).
- Running Phase 7 total: US$0.02366421 of the US$5 cap.

## Deviations from Plan

None. The look was taken, so no `## Deviation` for a non-taking applies. Procedural note: an attempt typed through Claude's `!` prefix was refused by secretspec before anything ran; the human then ran the recipe from their own shell.

## Self-Check: PASSED

- FREEZE_SHA `1fa2eafcee7f407cfbfbd4dc05f51646a872f298` is an ancestor of HEAD; `git diff --stat FREEZE_SHA HEAD` outside `.planning`, `evals/reports`, `evals/fixtures` and `README.md` is empty (no pipeline file changed).
- Commits present: f61d5ff, bfbba29, 3f8eb3c, 7f47384.
- Published report and fixtures exist; `just replay` matched; `secrets ok`; readme drift tests passed.
