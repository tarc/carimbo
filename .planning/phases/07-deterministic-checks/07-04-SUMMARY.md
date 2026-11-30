---
phase: 07-deterministic-checks
plan: 04
subsystem: eval-grading
tags: [key-source, summary-block, results-table, compare, full-dataset-e2e, test-split-hygiene]

requires:
  - phase: 07-deterministic-checks
    provides: eval contract 4 (effective.access_key_barcode, outcome.key) and run --test-split-barcode-off (plan 07-03)
provides:
  - Per-case grade keys access_key_barcode, key_source, barcode_status, model_access_key_correct
  - Summary config key access_key_barcodes and a per-scope key_source block (rows, unassigned, model_key_correct, by_barcode_readable)
  - compare lists access_key_barcodes under what changed
  - Results table kind key_source
  - A full-dataset e2e that proves correction on readable dev PDFs and fallback on unreadable ones, with every test-split case sent barcode-off
affects: [07-05, 07-09, 07-10, 07-12, 07-13, 07-14]

actuals:
  tokens: 12900
  tasks: 3
  commits: 4

plan_head_before: 24c36df63d670985ce0908d8848db648a77d532b
plan_head_after: 7c150a5eb714c683be2e4bbbf74d005ce51b0c60

tech-stack:
  added: []
  patterns:
    - "An additive summary block next to silent_errors, with no summary_version bump (D-51 precedent) and no grader_version bump"
    - "A results kind copies counts from the summary and refuses a summary without the block instead of rendering zeros"
    - "A module constant carries the only spelling of the flags that select test-split cases, so a grep gate can prove no run omits the barcode-off flag"

key-files:
  created:
    - python/tests/test_key_source.py
  modified:
    - python/src/carimbo_evals/grader.py
    - python/src/carimbo_evals/summary.py
    - python/src/carimbo_evals/compare.py
    - python/src/carimbo_evals/results.py
    - python/tests/test_results.py
    - python/tests/test_summary_v4.py
    - python/tests/test_grader.py
    - python/tests/test_e2e_full_dataset.py

key-decisions:
  - "model_access_key_correct compares with the grader's own id normalisation (_same_id), so it agrees with how the access_key field is graded; a missing model key is False"
  - "access_key_barcode is the JSON spelling \"true\"/\"false\" of the echoed switch (None for a record that does not echo it), so config.access_key_barcodes reads [\"false\", \"true\"] for the ground-truth full run"
  - "The dev digit_transposition expectation in the e2e is derived from the run's own key_source and then cross-checked against the manifest barcode_readable flag (corrected only on readable, fallback only on unreadable)"

requirements-completed: [DGEN-01]

coverage:
  - id: D1
    description: "Every graded case records access_key_barcode, key_source, barcode_status and model_access_key_correct from the stored response; records without outcome.key get null and grade exactly as before"
    requirement: "DGEN-01"
    verification:
      - kind: unit
        ref: "python/tests/test_key_source.py#test_tracer_each_case_records_its_key_source_and_the_model_key_verdict"
        status: pass
      - kind: unit
        ref: "python/tests/test_key_source.py#test_a_contract_3_record_grades_as_before_with_the_four_fields_null"
        status: pass
      - kind: unit
        ref: "python/tests/test_key_source.py#test_the_grades_do_not_depend_on_the_key_evidence"
        status: pass
    human_judgment: false
  - id: D2
    description: "The summary has config.access_key_barcodes and a per-scope key_source block with a row per source present (Wilson interval over distinct invoices), unassigned, model-key correctness and the cross-tab with barcode_readable; model-fallback is its own row; the rows plus unassigned reconcile with the switch-on cases"
    requirement: "DGEN-01"
    verification:
      - kind: unit
        ref: "python/tests/test_key_source.py#test_tracer_the_block_has_a_row_per_source_and_reconciles"
        status: pass
      - kind: unit
        ref: "python/tests/test_key_source.py#test_a_scope_without_key_evidence_has_empty_rows_and_zero_counts"
        status: pass
    human_judgment: false
  - id: D3
    description: "summary_version stays 4 and grader_version grader-003; regrading the committed dev run changes only the declared keys; compare accepts a Phase 7-shaped summary beside the committed Phase 6 dev summary and lists access_key_barcodes under what changed"
    requirement: "DGEN-01"
    verification:
      - kind: unit
        ref: "python/tests/test_summary_v4.py#test_regrading_the_committed_dev_run_changes_only_the_declared_keys"
        status: pass
      - kind: unit
        ref: "python/tests/test_key_source.py#test_compare_accepts_a_phase_7_summary_beside_the_phase_6_dev_summary"
        status: pass
    human_judgment: false
  - id: D4
    description: "carimbo-evals results renders a key_source table from a committed summary, refuses a summary without the block and bad arguments, and round-trips through rewrite"
    requirement: "DGEN-01"
    verification:
      - kind: unit
        ref: "python/tests/test_results.py (8 key_source test cases)"
        status: pass
    human_judgment: false
  - id: D5
    description: "In the scripted full-dataset e2e every dev digit_transposition case whose barcode decodes ends success and correct with key_source barcode_corrected, every unreadable one stays validation_failed with model_fallback, the ground-truth run has no barcode_corrected dev case, and every test-split case was sent barcode-off (override, echo, null key, empty test scope)"
    requirement: "DGEN-01"
    verification:
      - kind: e2e
        ref: "python/tests/test_e2e_full_dataset.py (4 tests under -m e2e) and just e2e (35 passed)"
        status: pass
    human_judgment: false

duration: 13min
completed: 2026-11-30
status: complete
---

# Phase 7 Plan 04: the summary reports each key source as its own row

**Contract 4 key evidence is graded per case and summarised per scope as an additive `key_source` block, with model-fallback as its own row; compare still accepts the Phase 6 summaries, a results table renders the block, and the full-dataset e2e shows the barcode correcting readable dev DANFEs while every test-split case runs barcode-off.**

## Performance

- **Duration:** 13 min
- **Started:** 2026-11-30T18:05:49Z
- **Completed:** 2026-11-30T18:19:00Z
- **Tasks:** 3
- **Files modified:** 9 (1 created, 8 modified)

## Accomplishments

- `grader.grade_case` adds `access_key_barcode` ("true"/"false" or null), `key_source`, `barcode_status` and `model_access_key_correct` to every case before any early return, from `effective.access_key_barcode` and `outcome.key`. Nothing else in grading changed; a contract 3 record gets four nulls and identical grades (tested, and the committed dev run regrades with only those keys different).
- `summary.key_source_block` and `build_summary`: `config.access_key_barcodes` and, per scope, `key_source` with `rows` (barcode_agreed, barcode_corrected, model_fallback, each a `correct_row` with a Wilson interval over distinct invoices), `unassigned`, `model_key_correct` and `by_barcode_readable`. `render_markdown` gains a `## Key source` section. No version bump.
- `compare.CONFIG_KEYS` lists `access_key_barcodes`; a Phase 7-shaped copy of the committed Phase 6 dev summary loads, passes `check_comparable` and shows `access_key_barcodes` as the only change.
- `results` kind `key_source` (args `source`, `scope`): table in declared source order, counts copied from the summary, then the unassigned and model-key lines. A summary with no block is refused ("has no key_source for scope ...").
- Full-dataset e2e: `FULL_RUN_FLAGS` replaces the bare `--allow-test-split` in all three whole-dataset runs; `_assert_test_split_barcode_off` runs after each. Dev digit_transposition cases are settled from the run's own `key_source` (corrected on readable, fallback on unreadable, at least one of each); the ground-truth run has `access_key_barcodes ["false", "true"]`, no corrected dev case, and a reconciling dev block. The manifest's readable/unreadable flags matched the real decoder on every dev digit_transposition case.
- Verification: `test_key_source`, `test_results`, `test_summary_v4`, `test_compare`, `pyright` (0 errors), the full-dataset e2e (4 passed), `just e2e` (35 passed) and `just py-check` (3640 passed).

## Task Commits

1. **Task 1 (tracer): contract 4 records grade into a key_source block that compare accepts beside Phase 6** - `7d1b315` (feat)
2. **Task 2 (TDD) RED: the key_source results table** - `e674efb` (test)
3. **Task 2 (TDD) GREEN: a key_source results table kind** - `32ba7e2` (feat)
4. **Task 3: the scripted full-dataset e2e with every test-split case barcode-off** - `7c150a5` (test)

**Plan metadata:** the docs commit that follows this SUMMARY (STATE.md, ROADMAP.md).

## Tracer feedback gate

Task 1 is `type="tracer"` with the default gate. `HUMAN_VERIFY_MODE` is `end-of-phase` and the tracer `<verify>` is automated-only, so it was re-run before expanding: `test_key_source.py` (9 passed), plus `test_grader`, `test_summary_v4`, `test_compare` and `test_silent_errors` after the config fix. Logged: tracer verified end-to-end, expanding.

## Files Created/Modified

- `python/src/carimbo_evals/grader.py`, `summary.py`, `compare.py`, `results.py` - the four changes above.
- `python/tests/test_key_source.py` (new, 9 tests), `test_results.py` (8 key_source test cases), `test_summary_v4.py` (declared keys), `test_grader.py` (one config key), `test_e2e_full_dataset.py` (hygiene and barcode outcomes).

## Decisions Made

See `key-decisions`. The design is D-64 (plan 07-01) and CONTEXT D-03, D-11.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] test_grader and test_summary_v4 moved with the new config and case keys in Task 1, not Task 2**
- **Found during:** Task 1
- **Issue:** `test_grader.py::test_summary_carries_config_totals_latency_and_dataset` pins the exact `config` dict and `test_summary_v4`'s declared-keys regrade test pins the exact differing keys; both failed as soon as the grader and summary gained the new keys, which would have left commit 1 red.
- **Fix:** Added `access_key_barcodes: []` to the pinned config in test_grader; updated the declared-keys test to the full list (key_source, config gains efforts, max_tokens and access_key_barcodes empty, six null case keys, and an empty key_source block in every scope). Task 2 then needed no further change to `test_summary_v4.py`.
- **Files modified:** `python/tests/test_grader.py`, `python/tests/test_summary_v4.py`
- **Verification:** both pass; `just py-check` green.
- **Committed in:** `7d1b315`

**2. [Rule 1 - Hygiene] A test fixture first used a test-split case id**
- **Found during:** Task 1
- **Issue:** `test_key_source.py` first used `nfe-0005` (a test-split case) as its infrastructure-failure example. It read only ground-truth XML, never a decode result, but the plan's test-split hygiene says to stay on dev cases.
- **Fix:** Replaced it with the dev case `nfe-0007` before the first commit.
- **Committed in:** `7d1b315`

---

**Total deviations:** 2 auto-fixed (1 blocking, 1 hygiene).
**Impact on plan:** No scope change. No test-split check failed, so no D-64 deviation applies.

## TDD Gate Compliance

Task 2 is `tdd="true"`. RED `e674efb` (`test(07-04)`): 7 of the 8 new test cases failed with "unknown block kind 'key_source'" (the eighth, the Phase 6 refusal, passed vacuously on the same unknown-kind error until the kind existed). GREEN `32ba7e2` (`feat(07-04)`): all 8 pass with `test_summary_v4`, `test_compare`, `test_results_drift` and `test_key_source`. No REFACTOR commit was needed. Task 1 is a tracer and Task 3 is a plain auto task (its assertions live in the e2e file it changes).

## Issues Encountered

- `python/tests/test_dataset_manifest.py` emits its usual size-budget warning (19.5 MB of the 20 MB hard limit); pre-existing, not touched.
- A planned sanity mutation (dropping `--test-split-barcode-off` from `FULL_RUN_FLAGS` to see the helper fail) was applied and reverted without a run, because running it would have sent test-split PDFs to the real decoder, which D-64 forbids. The non-vacuity of the dev assertions rests on `assert corrected and fallback` instead.

## Known Stubs

None.

## Threat Flags

None beyond the plan's register. T-07-11 is mitigated (the block is additive; the declared-keys regrade test and the unchanged grader version pin every other number), T-07-12 (reconciliation asserted in `test_key_source.py` and the e2e), T-07-43 (every whole-dataset e2e run passes `--test-split-barcode-off`; `_assert_test_split_barcode_off` follows each; no test-split key content was read). T-07-SC: no package added.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

Plan 07-05 onward can read `key_source` from any Phase 7 summary and render it with `<!--results:begin key_source source=... scope=...-->`. Plans that publish a run should still assert `effective.access_key_barcode` true on every completed dev case (T-07-45). `REQUIREMENTS.md` was not touched: DGEN-01 is ticked by verification.

## Self-Check: PASSED

- FOUND: `python/tests/test_key_source.py`, `python/src/carimbo_evals/summary.py` (`"key_source"`), `python/src/carimbo_evals/results.py` (`"key_source": Kind`)
- FOUND: commits 7d1b315, e674efb, 32ba7e2, 7c150a5 on gsd/phase-07-deterministic-checks
- PASSED: acceptance greps (`"access_key_barcodes"` 1 in summary.py and 1 in compare.py, `SUMMARY_VERSION = 4` 1, `"key_source": Kind` 1, `barcode_corrected` in the e2e file 2, the flag appears once as `"--allow-test-split"`, `_assert_test_split_barcode_off(` 4), all three task verifies, `just e2e` and `just py-check`
