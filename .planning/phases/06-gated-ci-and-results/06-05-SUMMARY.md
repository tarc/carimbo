---
phase: 06-gated-ci-and-results
plan: 05
subsystem: testing
tags: [eval-runner, effort, supplementary-row, ci-subset, python, typer]
status: complete

requires:
  - phase: 06-gated-ci-and-results
    provides: "06-01 results plumbing and 06-04 results renderer that reads config.efforts and the supplementary row; D-51 written by 06-03; 06-02 contract Effective.effort"
provides:
  - "carimbo-evals run --effort LEVEL (low, medium, high, xhigh, max) sent as overrides.effort"
  - "per-case `effort` in every graded case and `config.efforts` in summary.json; compare lists efforts under what changed"
  - "summary.json `supplementary_rows` (supplementary-rows-1) with image_without_recipient_name per headline scope, and one supplementary line per scope in summary.md"
  - "carimbo-evals run --ci-subset and runner.read_ci_subset"
affects: [06-08, 06-10, results-document, readme-results]

requirements-completed: [RES-01, CI-02]

actuals:
  tokens: 7500
  tasks: 3
  commits: 6
plan_head_before: b17923a09d061da1c9af77212028be9661d320c8
plan_head_after: 9f7734f111d4a5d0956e88244ba1fd9228cfc14c

tech-stack:
  added: []
  patterns:
    - "A new override flag is an allow-listed validator in the style of _cache_mode plus one overrides key; resume protection comes free from _require_same_overrides"
    - "Additive summary keys leave SUMMARY_VERSION, GRADER_VERSION and TAGS_VERSION alone and are proven by a regrade-equality test against a committed run"
    - "The supplementary row reuses correct_row on copies whose `correct` is recomputed, so its counting rules cannot drift from the headline rows"

key-files:
  created: []
  modified:
    - python/src/carimbo_evals/cli.py
    - python/src/carimbo_evals/runner.py
    - python/src/carimbo_evals/grader.py
    - python/src/carimbo_evals/summary.py
    - python/src/carimbo_evals/compare.py
    - python/tests/test_runner.py
    - python/tests/test_grader.py
    - python/tests/test_summary_v4.py
    - python/tests/test_compare.py

key-decisions:
  - "compare.py needed no code change for the supplementary block: _validate never reads it and compare_summaries ignores unknown keys, so a test pins that instead"
  - "--ci-subset intersects with the discovered cases (a subset id with no files in the directory is ignored, not an error); the empty-subset error names the manifest path"
  - "The summary.md supplementary line reads `supplementary, not a primary metric: <scope> image_without_recipient_name c/n correct (...)`, one per headline scope, placed under the correct-invoices table"

patterns-established:
  - "Regrade-equality test: grade a committed run read-only into tmp_path and assert only the declared keys differ"

coverage:
  - id: D1
    description: "run --effort sends overrides.effort, rejects unknown values before any request, and refuses a resume with another effort"
    requirement: RES-01
    verification:
      - kind: unit
        ref: "python/tests/test_runner.py#test_cli_sends_the_effort_as_an_override"
        status: pass
      - kind: unit
        ref: "python/tests/test_runner.py#test_cli_rejects_an_unknown_effort_before_any_request"
        status: pass
      - kind: unit
        ref: "python/tests/test_runner.py#test_cli_refuses_to_resume_a_run_with_a_different_effort"
        status: pass
    human_judgment: false
  - id: D2
    description: "effort recorded per case from effective.effort, config.efforts in the summary (empty for older records), efforts shown by compare"
    requirement: RES-01
    verification:
      - kind: unit
        ref: "python/tests/test_grader.py#test_effort_from_the_effective_block_is_recorded_per_case_and_in_the_config"
        status: pass
      - kind: unit
        ref: "python/tests/test_grader.py#test_a_record_without_an_effective_effort_grades_with_effort_none"
        status: pass
      - kind: unit
        ref: "python/tests/test_compare.py#test_efforts_show_as_changed_when_they_differ"
        status: pass
    human_judgment: false
  - id: D3
    description: "D-51 supplementary image row computed in every summary with the declared counting rules, rendered as a supplementary line, every existing grade unchanged"
    requirement: RES-01
    verification:
      - kind: unit
        ref: "python/tests/test_summary_v4.py#test_regrading_the_committed_dev_run_changes_only_the_declared_keys"
        status: pass
      - kind: unit
        ref: "python/tests/test_summary_v4.py#test_an_image_success_case_wrong_on_the_name_and_another_field_is_not_correct"
        status: pass
      - kind: unit
        ref: "python/tests/test_summary_v4.py#test_summary_md_shows_the_supplementary_row_as_not_a_primary_metric"
        status: pass
      - kind: unit
        ref: "python/tests/test_compare.py#test_compare_loads_a_summary_with_supplementary_rows_and_ignores_the_block"
        status: pass
    human_judgment: false
  - id: D4
    description: "run --ci-subset selects the manifest's 20 ci_subset ids after --split and before --case, refuses a manifest without one, and leaves the D-49 test-split refusal in force"
    requirement: CI-02
    verification:
      - kind: unit
        ref: "python/tests/test_runner.py#test_cli_ci_subset_over_the_dataset_selects_its_20_ids"
        status: pass
      - kind: unit
        ref: "python/tests/test_runner.py#test_cli_ci_subset_does_not_lift_the_test_split_refusal"
        status: pass
      - kind: command
        ref: "just py-check"
        status: pass
    human_judgment: false
---

# Phase 6 Plan 05: effort recorded per case, the supplementary image row and CI-subset selection Summary

**`run --effort` and `--ci-subset`, per-case effort with `config.efforts`, and the D-51 `supplementary_rows` block, all additive: regrading the committed live dev run changes only `meta`, `primary_metric`, `config.efforts`, the per-case `effort` and the new block.**

## Performance

- **Duration:** about 9 min of execution (start 2026-11-28T22:51Z)
- **Tasks:** 3 (one tracer, two auto, all TDD)
- **Files modified:** 9 (5 source, 4 test); 489 insertions, 1 deletion

## Accomplishments

- Task 1 (tracer): `carimbo-evals run --effort {low,medium,high,xhigh,max}` puts `effort` in `overrides`; the grader copies `effective.effort` into every graded case (typed failures and harness errors share the one case dict, so they get `effort: None`); `CONFIG_KEYS` in summary.py and compare.py gained `efforts`. A record without `effective.effort` grades with `effort` None and `config.efforts` `[]`. Resuming with another effort is refused through the existing `_require_same_overrides`, with no new code.
- Task 2: `summary.image_without_recipient_name(cases)` builds the D-51 row by recomputing `correct` on copies of the image-only cases (success and every wrong path is `recipient.name`) and passing them to `correct_row`, so cases, invoices, excluded, rate and ci95 follow the headline rules by construction. `build_summary` adds `supplementary_rows: {version: "supplementary-rows-1", definition, rows: {scope: {image_without_recipient_name: row}}}` for the same scopes as `headline`; `render_markdown` prints one `supplementary, not a primary metric: ...` line per scope under the correct-invoices table. On the committed dev run (`dev-split-20261106T001800Z`) the row is 0/21 over 3 invoices, equal to the headline dev image row, as D-51's rationale says it should be.
- Task 3: `runner.read_ci_subset` (tolerant like `read_case_splits`) and `run --ci-subset`, applied after `--split` and before `--case`. An empty or missing subset exits 2 naming `<cases>/manifest.json`; `--case` outside the subset is an unknown-case exit 2; the D-49 refusal still runs last on the final selection, and a test proves a subset holding a test-split case is refused without `--allow-test-split`.

## Task Commits

1. Task 1 RED: `0c3cebc` test(06-05): add failing tests for run --effort, per-case effort and config.efforts
2. Task 1 GREEN: `425eff4` feat(06-05): record effort from run --effort through the grader, summary and compare
3. Task 2 RED: `48727c6` test(06-05): add failing tests for the D-51 supplementary image row
4. Task 2 GREEN: `7983376` feat(06-05): add the D-51 supplementary image row to summary.json and summary.md
5. Task 3 RED: `245d39a` test(06-05): add failing tests for run --ci-subset and read_ci_subset
6. Task 3 GREEN: `9f7734f` feat(06-05): select the manifest's CI subset with run --ci-subset

## TDD Gate Compliance

All three tasks have a `test(06-05)` commit followed by a `feat(06-05)` commit. RED evidence in each case was pytest output on the target tests: for Task 1, 11 failures on the planned assertions (missing `--effort` option, missing `efforts` key); for Task 2, 10 failures on the missing `supplementary_rows` key and summary.md line; for Task 3, 12 failures on the missing `read_ci_subset` and `--ci-subset`. One Task 2 test, `test_compare_loads_a_summary_with_supplementary_rows_and_ignores_the_block`, passed at RED because `compare` already ignores unknown keys; it stays as a pin of that behaviour (RESEARCH open question 4), not as proof of new code. Tracer gate: `<verify>` re-run after Task 1 passed (305 tests), so expansion continued.

## Decisions Made

See key-decisions above. None of them needed a new DECISIONS.md entry; D-07, D-01 and D-51 already cover the behaviour.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Ruff E501 in a RED-commit comment**
- **Found during:** Task 2
- **Issue:** a section-divider comment in test_summary_v4.py was 101 columns; `ruff check` flagged it after the RED commit `48727c6`.
- **Fix:** shortened the comment in the Task 2 GREEN commit.
- **Files modified:** python/tests/test_summary_v4.py
- **Commit:** `7983376`

**2. [Rule 1 - Bug] Test fixtures lacked `scope` on wrong values**
- **Found during:** Task 2 GREEN
- **Issue:** hand-built wrong entries `{path, tag}` made `_value_label` raise KeyError in `wrong_on_success`; real grader entries carry `scope: "header"`.
- **Fix:** the test helper now builds entries the way the grader does. No source change.
- **Files modified:** python/tests/test_summary_v4.py
- **Commit:** `7983376`

**Total deviations:** 2 auto-fixed (1 blocking lint, 1 test-fixture bug). **Impact:** none on source behaviour.

## Issues Encountered

- Not caused by this plan: a regrade of the committed dev run already differs from the committed `summary.md` in one wording line (`0 unpriced (notional)` versus `, 0 unpriced (notional)`), because the markdown renderer was reworded after that run was committed. summary.json is unaffected; the regrade-equality test compares JSON only, and the committed run directory was not rewritten.

## Known Stubs

None.

## Threat Flags

None. No new endpoint, auth path or file access: `--effort` is allow-listed (T-06-11) and re-validated by the endpoint, and `--ci-subset` only narrows a selection before the unchanged D-49 refusal (T-06-10); the regrade-equality test covers T-06-09.

## Requirements

RES-01 and CI-02 are also declared by later plans of this phase (`requirements.ready-ids` reports both blocked), so they stay unchecked in REQUIREMENTS.md until those plans finish.

## Next Phase Readiness

Plans 06-08 (e2e recording with `--effort medium`) and 06-10 (the paid recipe) can pass `--effort` and `--ci-subset`; the results renderer reads `config.efforts` and `supplementary_rows.rows.<scope>.image_without_recipient_name` as built here. The wave order leaves 06-06 and later plans pending.

## Self-Check: PASSED

- Files modified all exist; commits `0c3cebc`, `425eff4`, `48727c6`, `7983376`, `245d39a`, `9f7734f` are ancestors of HEAD.
- Acceptance criteria re-run: `EFFORTS` and `--effort`, `--ci-subset` present in cli.py; `efforts` in both `CONFIG_KEYS`; `supplementary-rows-1` and `image_without_recipient_name` in summary.py; `SUMMARY_VERSION` 4 and `GRADER_VERSION` `grader-003` unchanged; `read_ci_subset` in runner.py.
- Plan verification: `devenv shell -- just py-check` passed (3420 passed, 17 deselected) with ruff, ruff format and pyright clean.
