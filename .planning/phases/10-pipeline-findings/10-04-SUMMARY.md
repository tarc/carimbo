---
phase: 10-pipeline-findings
plan: 04
subsystem: eval-runner
tags: [runner, cost-cap, assumed-spend, resume, python, pytest]

requires:
  - phase: 03-replayable-runs
    provides: incurred_cost_usd on every response, the basis of spent versus notional cost
provides:
  - tally_records and RecordTally, the order-independent two-pass total of spend and assumed money
  - RunReport.assumed_harness_errors and RunReport.assumed_unknown_calls
  - run.json keys assumed_harness_errors and assumed_unknown_calls (new runs only)
  - the run and decisions lines printing assumed=<usd> (assumed_harness_errors=<n> assumed_unknown_calls=<m>)
  - the --resume help of run and decisions saying how assumed_usd is rebuilt
affects: [10-07 over-HTTP outage tests, 10-09 documentation of D-04]

plan_head_before: 3b83e31045ebdcf783c7272980bd741d70bab8b5
plan_head_after: bacd97bc0d83c079af14921d3a9de76f64ca0a5a

actuals:
  tokens: 12000
  tasks: 2
  commits: 3

tech-stack:
  added: []
  patterns:
    - "One pure tally function is the single reader of a record: the close-time report and the resume seed both call it, while dispatch keeps a running total fed by the same per-record reader"

key-files:
  created: []
  modified:
    - python/src/carimbo_evals/runner.py
    - python/src/carimbo_evals/cli.py
    - python/tests/test_runner.py
    - python/tests/test_decision_runner.py
    - python/tests/test_grader.py
    - python/tests/test_decision_grader.py

key-decisions:
  - "The reported assumed_usd and its two breakdown counts are the close-time tally_records over every record the run charges; dispatch and the cost-cap stop read the running total over the records seen so far, so the reported amount can exceed what dispatch counted when it decided (D-04 as the user read it on 2026-12-14)"
  - "Each unknown call and each possibly-paid harness error is charged max(reserve_usd, largest); an unbilled outage (incurred 0.00000000) is a known cost of zero and charges nothing"
  - "A run with nothing to charge reports a plain zero (Decimal 0), not a scaled 0.00, so the existing run.json and run-line text for such runs is unchanged"

requirements-completed: [DEBT-08, DEBT-12]

coverage:
  - id: D1
    description: "A possibly-paid harness error recorded before a costly completed case is reported at the final bound (0.40, not the 0.25 reserve), with assumed_harness_errors 1"
    requirement: DEBT-12
    verification:
      - kind: unit
        ref: "python/tests/test_runner.py#test_a_harness_error_recorded_before_a_costly_case_is_charged_the_final_bound"
        status: pass
    human_judgment: false
  - id: D2
    description: "tally_records is order independent and charges the bound for unknown calls and possibly-paid errors only"
    requirement: DEBT-12
    verification:
      - kind: unit
        ref: "python/tests/test_runner.py#test_tally_records_does_not_depend_on_record_order"
        status: pass
    human_judgment: false
  - id: D3
    description: "A fresh run and its resume of the same cases.jsonl report equal assumed_usd, assumed_harness_errors and assumed_unknown_calls, in run.json and on the run line; a resume rebuilds the same amount whatever the record order"
    requirement: DEBT-12
    verification:
      - kind: unit
        ref: "python/tests/test_runner.py#test_a_fresh_run_and_its_resume_report_the_same_assumed_money; test_a_resume_rebuilds_the_same_assumed_money_whatever_the_record_order"
        status: pass
    human_judgment: false
  - id: D4
    description: "Both outage branches, extraction and decision runners: an unbilled outage spends 0, is not unpriced, assumes nothing and never stops the cap; a may-be-billed one charges the bound and stops on cost_cap"
    requirement: DEBT-08
    verification:
      - kind: unit
        ref: "python/tests/test_runner.py and python/tests/test_decision_runner.py (test_an_unbilled_*_outage_*, test_a_may_be_billed_*_outage_*)"
        status: pass
    human_judgment: false
  - id: D5
    description: "The extraction and decision summaries count an unbilled infrastructure failure at incurred 0 outside unpriced_incurred_cases, and a may-be-billed one inside it, while both stay infrastructure failures"
    requirement: DEBT-08
    verification:
      - kind: unit
        ref: "python/tests/test_grader.py and python/tests/test_decision_grader.py (test_an_unbilled_infrastructure_failure_*, test_a_may_be_billed_infrastructure_failure_*)"
        status: pass
    human_judgment: false
  - id: D6
    description: "The breakdown is in RunReport, new run.json files and both run lines; a run.json without the keys still resumes and grades; the --resume help of both commands explains the rebuild"
    requirement: DEBT-12
    verification:
      - kind: unit
        ref: "python/tests/test_runner.py (test_run_json_of_a_new_run_holds_both_breakdown_keys, test_a_run_json_without_the_breakdown_keys_still_resumes, test_the_resume_help_says_how_assumed_money_is_rebuilt), test_grader.py (test_a_run_json_without_the_assumed_breakdown_keys_grades_as_a_clean_run), test_decision_runner.py (the two decisions CLI tests)"
        status: pass
    human_judgment: false

duration: 40min
completed: 2026-12-15
status: complete
---

# Phase 10 Plan 04: the reserve bound and its breakdown in the runner Summary

**Unknown calls and possibly-paid harness errors are charged `max(reserve_usd, largest)`; the reported `assumed_usd` and its two counts come from `tally_records`, an order-independent two-pass function computed when dispatch ends and also used to seed `--resume`, while every dispatch decision keeps reading the running total.**

## Performance

- **Duration:** about 40 min
- **Completed:** 2026-12-15
- **Tasks:** 2 (one tracer, one TDD)
- **Files modified:** 6

## Commits

| Task | Commit | Message |
|------|--------|---------|
| 1 (tracer) | `6871465` | feat(10-04): charge unknown calls and possibly-paid errors the bound, tallied at close |
| 2 RED | `bc1c72d` | test(10-04): pin both outage branches, resume parity and the resume help |
| 2 GREEN | `bacd97b` | feat(10-04): say in the --resume help how assumed_usd is rebuilt |

## Names as committed

- `runner.py`: `RecordTally` (frozen dataclass: `spent`, `notional`, `assumed`, `largest`, `unpriced`, `assumed_harness_errors`, `assumed_unknown_calls`), `tally_records(records, reserve_usd) -> RecordTally`, and the private `_RecordReading` / `_read_completed`, the one per-record reader that both the running `charge` and `tally_records` call.
- `RunReport.assumed_harness_errors`, `RunReport.assumed_unknown_calls` (int, default 0).
- run.json keys, written right after `assumed_usd`: `assumed_harness_errors`, `assumed_unknown_calls`. The in-progress run.json carries the running values; the closing one carries the tally.
- Run line: `assumed=<usd> (assumed_harness_errors=<n> assumed_unknown_calls=<m>)`, in both `run` and `decisions`.

## D-04 reading for plan 10-09

The reported `assumed_usd` is the close-time `tally_records` over every record the run charges (and a resume is seeded by the same function), so it never depends on record order; dispatch and the cost-cap stop read the running total over the records seen so far, which can be lower than the reported amount, and the close-time total never feeds a dispatch decision.

ROADMAP criterion 1 says a may-be-billed failure "charges the reserve"; CONTEXT D-04 refines that to `max(reserve_usd, largest)`, of which the reserve is the floor. This plan implements the D-04 bound and leaves the ROADMAP text as it is; verification should read the criterion through D-04.

## Verification

- `devenv shell -- just py-check`: ruff, format, pyright clean; 3882 passed, 40 deselected.
- The Task 2 verify set (`test_runner`, `test_decision_runner`, `test_grader`, `test_decision_grader`, `test_replay`, `test_results`): 554 passed.
- Acceptance greps: `def tally_records` 1, `tally_records(` in runner.py 3 (definition, resume seed, close-time call) and 4 in test_runner.py, `assumed_unknown_calls` in runner.py 7, `assumed_harness_errors` in cli.py 2, `assumed += reserve_usd` 0, `rebuilt from every earlier record` in cli.py 2, `unbilled` at least once in each of the four test files.
- `git diff --quiet a637094 -- evals data` and `git diff --quiet v1.0 -- data evals schema python/src/carimbo_models dotnet/src/Carimbo.Extraction/PromptCatalog.cs` both exit 0: no published run.json, summary, fixture or generated file moved.

## TDD (Task 2)

- **RED:** commit `bc1c72d`. `test_the_resume_help_says_how_assumed_money_is_rebuilt` (test_runner.py) and `test_the_decisions_resume_help_says_how_assumed_money_is_rebuilt` (test_decision_runner.py) failed on `assert "rebuilt from every earlier record in cases.jsonl" in flat`, the planned assertion; 1 failed in each file, the rest passed. The report is pytest console text, so `gsd_run check tdd-red-evidence` was not run and the evidence is the console output read by hand. The other new tests passed on arrival: Task 1 (tracer) had already put the seeding by `tally_records`, the bound and the breakdown in `run_cases`, because the close-time report and the resume seed cannot be separated from them; those tests pin that behaviour rather than drive it.
- **GREEN:** commit `bacd97b`, the help text of both `--resume` options.
- **REFACTOR:** none.

## Deviations from Plan

None in behaviour. Two small notes:

- **Existing tests:** no existing test needed a changed `assumed_usd`. Values held because no known cost exceeded the reserve in the same test (Research R8). The run-line assertions `assumed=0 ` and `assumed=0.10` still hold with the breakdown appended after a space.
- **Zero formatting:** `tally_records` reports `Decimal(0)` when nothing is charged rather than `bound * 0` (which would print `0.00`), so a run with no assumed money keeps writing `"assumed_usd": "0"` exactly as before. Without this, `test_run_json_describes_the_run` and the CLI line test failed on the first run.
- **Help text duplicated:** the `--resume` help is written out in each command rather than shared as a constant, so the plan's `grep -c "rebuilt from every earlier record" cli.py -ge 2` acceptance line holds literally.

## Known Stubs

None.

## Threat Flags

None. No new endpoint, auth path or file access; the runner reads and writes the same `cases.jsonl` and `run.json`.

## Self-Check: PASSED

- FOUND: python/src/carimbo_evals/runner.py (`def tally_records`), python/src/carimbo_evals/cli.py (`assumed_harness_errors`)
- FOUND commits: 6871465, bc1c72d, bacd97b
