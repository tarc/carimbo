---
phase: 07-deterministic-checks
plan: 10
subsystem: eval-dev-run
tags: [dev-rerun, barcode-on, paid-step, approval-gate, publish, gate-rebuild]
status: complete
requires:
  - phase: 07-deterministic-checks
    provides: the barcode path (07-01), the dev miss count (07-05), the decision publish and replay recipes (07-08)
provides:
  - the published Phase 7 Haiku 5.5 dev run with the barcode on, replayable keyless
  - the PR gate baseline rebuilt from it (D-64)
  - the dev key_source and repair_effect evidence (D-11, D-12)
affects: [07-11, 07-12, 07-15]
key-files:
  created:
    - evals/reports/claude-haiku-5-5-dev-20261203t123038z/
    - evals/fixtures/claude-haiku-5-5-dev-20261203t123038z/
  modified:
    - evals/gate/ci-subset.json
    - README.md
key-decisions:
  - "The run was complete, so the gate baseline was rebuilt from the new report (D-64); metrics are unchanged because no CI-subset case moved"
requirements-completed: []
metrics:
  duration: n/a (spans a human-run paid step)
  completed: 2026-12-03
actuals:
  tokens: 3500
  tasks: 3
  commits: 4
plan_head_before: 9de8ff1040bed9e9d8c0cd8c34b8bf367622d7dc
plan_head_after: 82d2c9485af410d62d5cbadbbb3946ca55d1c969
commits: 4
---

# Phase 7 Plan 10: the dev evidence, re-run with the barcode on and published

One human-run dev re-run of the 54 dev cases on Haiku 5.5 with the barcode on, served entirely from the Phase 6 cache (75 of 75 answered attempts, US$0 spent), published as `claude-haiku-5-5-dev-20261203t123038z`, with the gate baseline rebuilt from it.

DEV7_RUN: `claude-haiku-5-5-20261203T123038Z`. DEV7_REPORT: `claude-haiku-5-5-dev-20261203t123038z`. Run id `20261203T123038Z-bbd1cb`.

## Offline gate

- Cache seed: `find evals/fixtures/claude-haiku-5-5-dev-20261129t032614z -maxdepth 1 -name '[0-9a-f]*.json' -exec cp -n {} .cache/llm/ \;`. The fixtures hold 75 entries; `.cache/llm` held 519 entries before and after (every fixture entry was already present, `cp -n` copied none). `.cache/llm` is git-ignored.
- DEV_MISSES (verbatim, from `just count-misses claude-haiku-5-5-dev-20261129t032614z`, rc 0, replay-only gateway, no provider key read):
  `count-misses claude-haiku-5-5-dev-20261129t032614z: cases=54 with_miss=0 first_miss_at=0:0,1:0,2:0 new_attempts_at_most=0`
- `just check` at HEAD: passed (rc 0; schema and datagen and dataset and decision-case staleness checks, py-check, dotnet-check, 40 e2e, docs ok, secrets ok).
- CHECK_SHA: `9de8ff1040bed9e9d8c0cd8c34b8bf367622d7dc`. The tree was clean (`git status --porcelain` empty) after the check.

## Spend approval

- Reply (verbatim, typed by the human): `approve-spend 0.10 0.03`
- Decision: approve-spend
- CAP: US$0.10
- RESERVE: US$0.03
- Approved at (UTC): 2026-12-03T12:16:10Z (time of recording)
- Cap rule: with_miss 0, so cap US$0.10 and reserve US$0.03. Phase 7 spend plus CAP is US$0.10, at most the Phase 7 cap of US$5.
- CHECK_SHA: `9de8ff1040bed9e9d8c0cd8c34b8bf367622d7dc`. Both Task 1 verify commands passed against it at recording time.

## Task 2: the dev re-run (run by the human)

- Reply: the human pasted the full terminal output, equivalent to `done claude-haiku-5-5-20261203T123038Z`.
- Step 1 printed `tree-unchanged` immediately before the paid command. Command: `secretspec run -- just eval-run claude-haiku-5-5 medium 0.10 0.03 --split dev`; dataset-check printed `ok: data/dataset matches a regeneration from seed 20261022`.
- Gateway line: `model gateway: anthropic (key from CARIMBO_ANTHROPIC_API_KEY), timeout 300s per attempt, max retries 2`.
- Final line: `run 20261203T123038Z-bbd1cb: completed=54 harness_errors=0 skipped=0 spent=0.00000000 notional=0.29505769 assumed=0 unpriced=0 stopped_reason=None`.
- Checked by Claude on disk, not from the paste alone: the directory holds cases.jsonl, run.json, summary.json and summary.md; run.json `spent_usd` 0.00000000 (at most CAP 0.10), `notional_usd` 0.29505769, `stopped_reason` null; summary.json `incomplete` false, cases_not_run 0, harness_error 0, infrastructure_failure 0.
- T-07-45 and T-07-27: all 54 records are `completed` and every one carries `effective` model claude-haiku-5-5, effort medium, prompt extract-003, max_repairs 2, max_tokens 32000, cache_mode read_write, access_key_barcode true, and contract_version 4; every case id is a dev-split case.
- Workspace limit and month-to-date spend (D-61): not stated by the human at Task 1 or Task 2; this step incurred US$0.00000000.

## Task 3: publish, compare, gate

- Publish: `carimbo-evals publish --run evals/runs/claude-haiku-5-5-20261203T123038Z --name claude-haiku-5-5-dev-20261203t123038z` printed `published claude-haiku-5-5-dev-20261203t123038z: 54 cases, 75 fixtures, 0 case(s) without a stored answer`. The report directory holds exactly run.json, scores.csv, summary.json and summary.md; `verify_fixtures` on the fixtures directory printed `[]` (no problem); no `.jsonl` file is tracked under `evals/reports` or `evals/fixtures`; `just secrets-check` printed `secrets ok`.
- Compare (Phase 6 dev report `claude-haiku-5-5-dev-20261129t032614z` against DEV7_REPORT), exit 0. Verdict: exact McNemar test on the correct-invoice flag, row dev text (30 cases): **no change** (b 0, c 0, n 0, exact p 1, alpha 0.05, reason: no case is correct in one run only; it covers case sampling only, not run-to-run model variation). Same dataset (dataset-001, manifest sha 8017c657...), grader-003, tolerance 0.00; 54 shared cases, none exclusive to either run. What changed: `access_key_barcodes: [] to ['true']`. Field deltas: none. regressed 0, worsened 0, improved 0, status changed 0, not comparable 0.
- Gate (run complete, so rebuilt, D-64): `gate init` (0 declared exclusions; MANIFEST `cases_without_answer` is empty) then `just replay-gate update` wrote the metrics of 20 cases. Baseline diff against the previous file: `fixtures` and `source` now name `claude-haiku-5-5-dev-20261203t123038z`; `baseline_version`, `cases`, `declared_exclusions`, `identity` and `metrics` are identical, as expected because no CI-subset case moved. Gate final line: `gate: OK: 20 cases equal gate-baseline-1`. `just replay claude-haiku-5-5-dev-20261203t123038z`: `replay matches claude-haiku-5-5-dev-20261203t123038z: 54 cases`. `just replay-all`: `replay-all: 4 run(s), 0 did not match`. The gate-source completeness check printed `gate source complete evals/reports/claude-haiku-5-5-dev-20261203t123038z`.
- Verification: `pytest python/tests/test_publish.py python/tests/test_gate.py python/tests/test_readme_drift.py` 135 passed.
- README: `### Phase 7 published runs` added before `### Not measured yet`, linking the report's summary.md; no other figure (plan 07-15 writes the narrative).

## Dev evidence

Copied from the published `summary.json` of DEV7_REPORT (dev split, before any test look). The barcode moved no case: the compare shows no field changed and no case flipped, a null dev result, which is the expected outcome stated in D-64 (CONTEXT specifics), because the Phase 6 answers already carried the correct key wherever the barcode was readable.

Cache: 75 of 75 answered attempts from the cache (hit rate 1.0), 0 misses. `run.json`: `spent_usd` 0.00000000, `notional_usd` 0.29505769, assumed 0, unpriced 0. Counts: 54 cases, 45 success, 9 validation_failed, 0 refused, 0 truncated, 0 schema_invalid.

Headline (correct invoices, rate, ci95): pooled 32 of 54 cases, 0.5926 [0.4162, 0.748]; text 28 of 30, 0.9333 [0.7868, 0.9815]; image 4 of 24, 0.1667 [0.0177, 0.69] (3 invoices).

`key_source` (dev):

| key source | cases | invoices | correct | rate | ci95 |
|---|---|---|---|---|---|
| barcode_agreed | 38 | 30 | 29 | 0.7632 | [0.587, 0.8796] |
| model_fallback | 16 | 3 | 3 | 0.1875 | [0.0219, 0.704] |

- unassigned: 0. model_key_correct: 54 of 54 (the model's own access key was correct in every case).
- by_barcode_readable: readable true: barcode_agreed 37; readable false: barcode_agreed 1, model_fallback 16.

`repair_effect` (dev; first pass is attempt 0 graded like the final candidate, not an independent run, D-66):

- first pass: 30 of 54 correct, 0.5556 [0.3817, 0.7168]; final: 32 of 54, 0.5926 [0.4162, 0.748].
- repaired_cases 12; repair_fixed 2 (cases fixed from wrong to correct); repair_damaged_cases 1 (a case correct on the first pass and wrong after repair).
- repair_fixed_values 9, by path: access_key 2, issuer.cnpj 1, items[].code 1, items[].cst_csosn 1, items[].quantity 1, items[].total 1, items[].unit_price 1, number 1.
- repair_damaged_values 6, all `items[].total` 6. left_out 0.

## Phase 7 spend

This step: US$0.00000000 spent (US$0.29505769 notional, all served from the cache). Phase 7 spend so far: US$0 (cap US$5; the US$0.10 cap of this step was not drawn on). Workspace limit and month-to-date spend (D-61): not stated by the human at Task 1 or Task 2.

## Deviations from Plan

None. The plan executed as written: the run was complete, so the gate was rebuilt and no `## Deviation` entry was needed; the human approved the spend, so the stop path was not taken.

## Known Stubs

None.

## Threat Flags

None.

## Self-Check: PASSED

- FOUND: evals/reports/claude-haiku-5-5-dev-20261203t123038z (run.json, scores.csv, summary.json, summary.md)
- FOUND: evals/fixtures/claude-haiku-5-5-dev-20261203t123038z (75 entries and MANIFEST.json, verify_fixtures clean)
- FOUND: evals/gate/ci-subset.json naming the new report (grep count 2)
- FOUND commits: e7caf91, d920d33, fe880b1, 82d2c94 (ancestors of HEAD)
