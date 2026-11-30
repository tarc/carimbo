---
phase: 07-deterministic-checks
plan: 09
subsystem: eval-grading
tags: [repair-effect, first-pass, grader, summary, results]

requires:
  - phase: 07-deterministic-checks
    provides: summary key_source block, results kinds and the declared-keys regrade test (plan 07-04)
provides:
  - repair_effect.first_pass_grade, field_key and repair_effect_block (D-12, D-66)
  - Per-case grade key first_pass (status, correct, wrong paths) from attempts[0]
  - Summary block repair_effect per scope, and a Repair effect section in summary.md
  - Results kind repair_effect (args source, scope)
  - A pinned CLI behaviour: the last --max-repairs flag wins, so `just eval-run ... --max-repairs 0` runs the optional repair-0 step
affects: [07-10, 07-12, 07-13, 07-14]

actuals:
  tokens: 21000
  tasks: 2
  commits: 3

plan_head_before: dc93b53fa983f39310dfc30f42080a5e0f1512a9
plan_head_after: 86cb1cef5cae81f13f97470a9bc068425c4235f1

tech-stack:
  added: []
  patterns:
    - "A derived metric carries its own definition text in the summary block and in its results table, so it cannot be read as an independent run (D-66)"
    - "A module that both grader and summary import takes its dependencies on them with function-level imports, to avoid an import cycle"

key-files:
  created:
    - python/src/carimbo_evals/repair_effect.py
    - python/tests/test_repair_effect.py
  modified:
    - python/src/carimbo_evals/grader.py
    - python/src/carimbo_evals/summary.py
    - python/src/carimbo_evals/results.py
    - python/tests/test_summary_v4.py
    - python/tests/test_results.py
    - python/tests/test_runner.py

key-decisions:
  - "The first-pass and final rows are taken over the same cases: a case with a first pass but no verdict in one of the two views (an infrastructure failure) is left out of both and counted in left_out"
  - "fixed and damaged values are counted over repaired cases whose first answer and final answer were both graded field by field; a refused or truncated first answer has no wrong paths and is not read as a fix"
  - "The final row label in the table takes the repair budget from config.max_repairs when it has one value, and drops the budget when it has several"
  - "No summary_version bump: repair_effect and first_pass are additive, and grader-003 grades are unchanged"

requirements-completed: [MEAS-01]

coverage:
  - id: D1
    description: "grade_case records first_pass from attempts[0] graded by the same diff as the final candidate; null without attempts; excluded for infrastructure failures; refused and truncated are not correct with no wrong paths"
    requirement: "MEAS-01"
    verification:
      - kind: unit
        ref: "python/tests/test_repair_effect.py#test_first_pass_grades_attempt_zero_like_the_final_candidate"
        status: pass
      - kind: unit
        ref: "python/tests/test_repair_effect.py#test_a_refused_or_truncated_first_answer_is_not_correct_and_has_no_wrong_value"
        status: pass
    human_judgment: false
  - id: D2
    description: "The summary repair_effect block per scope: first pass and final rows with Wilson n over distinct invoices, repaired, fixed, damaged cases and values, and field maps with row indexes collapsed"
    requirement: "MEAS-01"
    verification:
      - kind: unit
        ref: "python/tests/test_repair_effect.py (8 tests)"
        status: pass
    human_judgment: false
  - id: D3
    description: "Regrading the committed dev run changes only the declared keys; summary_version stays 4 and grader-003"
    requirement: "MEAS-01"
    verification:
      - kind: unit
        ref: "python/tests/test_summary_v4.py#test_regrading_the_committed_dev_run_changes_only_the_declared_keys"
        status: pass
    human_judgment: false
  - id: D4
    description: "carimbo-evals results renders a repair_effect table whose first-pass row says it is repair budget 0 on the same answers, and refuses a summary without the block"
    requirement: "MEAS-01"
    verification:
      - kind: unit
        ref: "python/tests/test_results.py (3 repair_effect tests)"
        status: pass
    human_judgment: false
  - id: D5
    description: "--max-repairs 2 --max-repairs 0 sends max_repairs 0 and records it in run.json"
    requirement: "MEAS-01"
    verification:
      - kind: unit
        ref: "python/tests/test_runner.py#test_the_last_max_repairs_flag_wins_so_a_trailing_zero_runs_repair_budget_0"
        status: pass
    human_judgment: false
  - id: D6
    description: "The first-pass view is not read as an independent repair-0 run (T-07-24)"
    requirement: "MEAS-01"
    verification: []
    human_judgment: true
    rationale: "Whether the wording in the block definition, the summary.md section and the table rows is clear enough to a reviewer is a judgment; the tests assert the wording is present"

status: complete
---

# Phase 7 Plan 09: first pass against final, from the attempts already recorded

**Every graded case now records how attempt 0 would have scored, and the summary reports first pass against final with fixed and damaged counts, at no extra spend.**

## What was built

- `repair_effect.py`: `first_pass_grade(response, truth, tolerance)` grades `attempts[0]` with the grader's own `diff_invoice`, so a first pass is graded exactly like a final candidate. `repair_effect_block(cases)` returns the first-pass and final `correct_row`s over the same cases (Wilson n is distinct invoices), `repaired_cases`, `repair_fixed`, `repair_damaged_cases`, the fixed and damaged value counts and the per-field maps with `[n]` and `[+n]` collapsed to `[]`.
- `grader.grade_case` adds `first_pass` to every case. `summary.build_summary` adds `repair_effect` per scope and `render_markdown` a "Repair effect" section that says the first pass is not an independent repair-0 run.
- `results.py`: the `repair_effect` kind renders the two rows ("first pass (repair budget 0 on the same answers)" and "final (repair budget N)") and the repaired, fixed and damaged lines, with the D-66 caveat below the table.
- `test_runner.py` pins that `--max-repairs 2 --max-repairs 0` sends 0 (click keeps the last value of a single-valued option), so the optional repair-0 run needs no recipe change.

## Commits

| Task | Commit | What |
|------|--------|------|
| 1 (tracer) | a7466a2 | first_pass grading, repair_effect block, summary hooks, tests |
| 2 RED | baf6374 | results table and flag precedence tests |
| 2 GREEN | 86cb1ce | `repair_effect` results kind |

## TDD notes (task 2)

- RED: `test_repair_effect_block_labels_the_first_pass_...` failed with `unknown block kind 'repair_effect'`, the intended assertion for the missing kind (pytest: 1 failed, 202 passed). The two refusal tests match on "repair_effect" and so also passed against the unknown-kind message; they become specific once the kind exists. The flag-precedence test passed at RED because the CLI already behaves that way; it is a pin, not new behavior (the plan says "pin the CLI behaviour").
- GREEN: all 203 tests in test_results.py and test_runner.py pass; `just py-check` passes (3690 tests).
- No refactor commit. `ruff format` re-wrapped one test in test_runner.py, committed with GREEN.

## Verification

- `pytest test_repair_effect.py test_summary_v4.py` pass; `just py-check` exits clean (ruff, format, pyright 0 errors, 3690 passed).
- `just replay-gate`: OK, 20 cases equal gate-baseline-1 (no grade changed).
- Regrading the committed dev run (51 records, 39 with more than one attempt) changes only the declared keys; its `repair_effect.dev.final` equals the committed overall row.
- Acceptance greps: `def repair_effect_block` 1, `"repair_effect"` in summary.py 2, `SUMMARY_VERSION = 4` 1.

## Deviations from Plan

None - plan executed exactly as written.

Notes on choices the plan left open (not deviations): the `left_out` count and the "same cases" rule are an interpretation of "over the same cases"; `repair_effect.py` imports `grader` and `summary` inside its functions because both import it.

## Known Stubs

None.

## Threat Flags

None. T-07-24 is mitigated: the block carries `definition`, summary.md and the table both say "same first answers" and "not an independent repair-0 run".

## Next

Ready for the remaining Phase 7 plans. No paid run happened here; the optional repair-0 run can use `just eval-run ... --max-repairs 0` and must be reported as a separate, labelled run.

## Self-Check: PASSED

- FOUND: python/src/carimbo_evals/repair_effect.py, python/tests/test_repair_effect.py
- FOUND commits: a7466a2, baf6374, 86cb1ce
