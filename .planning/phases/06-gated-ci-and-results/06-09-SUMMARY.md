---
phase: 06-gated-ci-and-results
plan: 09
subsystem: testing
tags: [gate, baseline, replay, justfile, keyless, eval-runner, python, typer, e2e]
status: complete

requires:
  - phase: 06-gated-ci-and-results
    provides: "06-07 replay-only Api and GET /eval/mode; 06-08 publish, replay, score_projection and verify_fixtures; 06-10 eval-run Api skeleton"
provides:
  - "carimbo-evals gate init|check|update over gate-baseline-1: an integer baseline (identity, case set, declared exclusions with reasons, score projection) checked for equality"
  - "carimbo-evals replay --baseline: replays the baseline's cases minus its exclusions from the baseline's own fixtures and source report"
  - "just replay REPORT, just replay-all, just replay-gate [check|update] on one private _with-replay-api recipe, keyless and replay-only"
  - "layout test that keeps the replay recipes keyless; AGENTS.md and README.md rows"
affects: [06-13, 06-14, 06-19, 06-21, ci-gate, replay-recipes, results-table]

requirements-completed: [CI-02, CI-04]

actuals:
  tokens: 18000
  tasks: 2
  commits: 3
plan_head_before: d32ad539b4319514a6b549419b48eca0bb4785b1
plan_head_after: 4538cabb7f2583bd7b50f545e5796f9e2c3d4237

tech-stack:
  added: []
  patterns:
    - "A baseline is written only by two commands (init writes it with metrics null, update fills them from a complete replay summary); check is equality and has no option that loosens it"
    - "One private recipe owns the replay Api (build, key-free start, log proof, cleanup); the public recipes only pass it a command"
    - "replay_report and replay_baseline share one send-and-grade tail, so the host proof, the cost cap of 0 and the grader exist once"

key-files:
  created:
    - python/src/carimbo_evals/gate.py
    - python/tests/test_gate.py
  modified:
    - python/src/carimbo_evals/replay.py
    - python/src/carimbo_evals/cli.py
    - python/tests/test_e2e_replay.py
    - python/tests/test_repo_layout.py
    - justfile
    - AGENTS.md
    - README.md

key-decisions:
  - "gate init takes the identity from the published source summary, not from a replay; a subset case the source did not answer (not run, infrastructure_failure or harness_error) must be named with --exclude, and each exclusion's reason is 'source status X' or 'not run in the source run'"
  - "gate init may overwrite an existing baseline file (it is a git-tracked, reviewed diff and resets metrics to null); gate update refuses any summary that is incomplete, has a cache miss, or does not share the baseline's identity and case set"
  - "A summary with no 'incomplete' flag is treated as incomplete; a baseline's source and fixtures paths are stored relative to the working directory when inside it, absolute otherwise"
  - "Config keys cache_modes and pricing_versions are not part of the identity: a replay is read-only by construction and costs nothing"

patterns-established:
  - "Violation lines are the replay projection differences re-worded so the expected side reads 'baseline'; the first line of any gate run is 'gate: declared exclusions: N (ids)'"
  - "Recipe tests mutate nothing in the repo: the e2e module keeps its temporary roots and the recipes were exercised by hand against a kept --basetemp copy that was removed afterwards"

coverage:
  - id: D1
    description: "gate init writes gate-baseline-1 with source, fixtures, identity, the 20 CI-subset ids and exclusions with reasons from the source summary, metrics null; gate update fills the metrics; nothing else writes the file"
    requirement: CI-02
    verification:
      - kind: unit
        ref: "python/tests/test_gate.py#test_init_names_the_source_the_identity_the_subset_and_leaves_metrics_null"
        status: pass
      - kind: unit
        ref: "python/tests/test_gate.py#test_init_takes_the_exclusion_reasons_from_the_source_summary"
        status: pass
      - kind: e2e
        ref: "python/tests/test_e2e_replay.py#test_gate_init_names_the_source_and_the_subset_and_leaves_the_metrics_null"
        status: pass
    human_judgment: false
  - id: D2
    description: "gate check exits 0 only on equality; 1 on a cache miss (re-record path named), incomplete replay, identity or case-set difference, a metric difference with both values, a flipped case flag or an improvement; 2 on a missing, foreign or metric-less baseline"
    requirement: CI-02
    verification:
      - kind: unit
        ref: "python/tests/test_gate.py#test_a_cache_miss_fails_with_the_re_record_path"
        status: pass
      - kind: unit
        ref: "python/tests/test_gate.py#test_an_improvement_fails_until_the_baseline_is_updated"
        status: pass
      - kind: e2e
        ref: "python/tests/test_e2e_replay.py#test_gate_check_fails_naming_the_case_when_one_correct_flag_is_flipped"
        status: pass
      - kind: e2e
        ref: "python/tests/test_e2e_replay.py#test_gate_check_fails_printing_both_values_when_one_metric_differs_by_one"
        status: pass
    human_judgment: false
  - id: D3
    description: "every gate run prints the declared exclusions first; no float, rate, interval, cost or latency is compared; no option waives, skips or loosens a check"
    requirement: CI-02
    verification:
      - kind: unit
        ref: "python/tests/test_gate.py#test_gate_check_prints_the_exclusions_line_first_and_exits_0_on_equality"
        status: pass
      - kind: unit
        ref: "python/tests/test_gate.py#test_a_float_difference_that_the_projection_does_not_hold_is_not_compared"
        status: pass
      - kind: unit
        ref: "python/tests/test_gate.py#test_no_gate_command_has_an_option_that_waives_skips_or_loosens"
        status: pass
    human_judgment: false
  - id: D4
    description: "just replay, replay-all and replay-gate start the Api in replay mode with both provider-key variables unset for the Api and the client, refuse unless it logs model gateway: replay-only, never use the provider-key wrapper, secretspec or carimbo-evals run"
    requirement: CI-04
    verification:
      - kind: unit
        ref: "python/tests/test_repo_layout.py#test_replay_recipes_are_keyless_replay_only_and_never_run_a_paid_command"
        status: pass
      - kind: other
        ref: "just replay-gate / just replay-all by hand over the scripted recording, with a fake provider-key variable set: replay-only logged, 20 of 20 cases, OK; a moved metric exits 1; update then check passes"
        status: pass
    human_judgment: false
  - id: D5
    description: "over real HTTP a scripted recording of the CI subset, published, gets a baseline through init and update, passes gate check, and fails it after one case flag or one metric is changed"
    requirement: CI-02
    verification:
      - kind: e2e
        ref: "python/tests/test_e2e_replay.py#test_gate_update_fills_the_metrics_and_check_passes_on_a_fresh_replay"
        status: pass
    human_judgment: false

duration: about 30 min (start time was not recorded; estimated from commit times)
completed: 2026-11-29
---

# Phase 6 Plan 09: the exact-baseline gate and the keyless replay recipes Summary

**`carimbo-evals gate init|check|update` compares a replayed CI subset with a committed integer baseline for exact equality (cache miss, incomplete replay, identity, case set, any metric, any flipped case flag, an improvement included), and `just replay`, `just replay-all` and `just replay-gate [check|update]` run it keyless on a replay-only Api, proven end to end over real HTTP on a scripted recording.**

## Performance

- **Duration:** about 30 min (start time was not recorded)
- **Completed:** 2026-11-29
- **Tasks:** 2 (one tracer, one auto)
- **Files:** 9 (2 created, 7 modified); about 1,550 lines added

## Accomplishments

- Task 1 (tracer): `gate.py` (`init_baseline`, `update_baseline`, `check_baseline`, `render_lines`, `load_baseline`, `write_baseline`, `GateRefusal`), the `gate` Typer sub-app, and `replay --baseline` with `replay_baseline`. `replay_report` and `replay_baseline` share one `_send_and_grade` tail (host proof, cost cap and reserve 0, grading), so the replay barrier of plan 06-08 exists once. The 46 unit tests and the 11-test replay e2e module pass; the e2e init, replays `--baseline` through the real Api, updates, passes `gate check` on an independent second replay, and fails it with the case named when `nfe-0002`'s flag is flipped and with `counts.success: baseline N+1, actual N` when one count moves by one.
- Task 2: `_with-replay-api fixtures +cmd` (refuses a missing fixtures directory or an occupied port, builds the Api in Release into a temporary directory, starts it under `env -u CARIMBO_ANTHROPIC_API_KEY -u ANTHROPIC_API_KEY` with `Llm__Replay=true`, exits 2 unless the log holds `model gateway: replay-only`, runs the command with the same two variables unset, stops the Api on any exit and returns the command's code), `replay report`, `replay-all` and `replay-gate mode="check"`. Exercised by hand against a kept copy of the e2e recording: replay-only logged with a fake provider-key variable present, `replay-all` matched, a moved baseline metric exited 1 with the key and both values, `replay-gate update` then `replay-gate` passed, and with no baseline `just replay-gate` exits 2 naming `evals/gate/ci-subset.json`. The temporary `evals/gate`, `evals/reports`, `evals/fixtures` and the replay run directory were removed afterwards.
- Layout test `test_replay_recipes_are_keyless_replay_only_and_never_run_a_paid_command` (the D-11 layout update); `_test_split_leaks` and its test are unchanged on purpose, and a comment says why. AGENTS.md and README.md gain the four command rows, the `publish`, `replay`, `gate` and `results` paragraph, and the keyless note in "Secrets and live calls".

## Task Commits

1. Task 1 RED: `c9e0bd8` test(06-09): add failing tests for the exact-baseline gate and replay --baseline
2. Task 1 GREEN: `26ebeff` feat(06-09): add the exact-baseline gate and replay --baseline
3. Task 2: `4538cab` feat(06-09): add the keyless replay, replay-all and replay-gate recipes

## TDD Gate Compliance

- **Task 1 (tracer):** RED `c9e0bd8`. The e2e gate tests errored in their `gate_files` fixture on the planned reason: `carimbo-evals gate init` answered `No such command 'gate'` (exit 2, 6 errors, 5 deselected). The unit module `test_gate.py` failed at collection with `ImportError: cannot import name 'gate'` because the module did not exist; that is an ImportError, not an assertion, so only the e2e failure is a clean RED (the same shape as plan 06-08). The `gsd_run check tdd-red-evidence` classifier was not run: pytest's console output is not one of its report formats and no JUnit file was produced. GREEN `26ebeff`: 46 unit tests and 11 e2e tests passed. Tracer gate: `<verify>` re-run (`test_gate.py`, then `test_e2e_replay.py -m e2e`) passed, so expansion continued.
- **Task 2** is `type="auto"` without `tdd="true"`: the layout test and recipes were written together and verified by `pytest test_repo_layout.py test_readme_drift.py` and by running the recipes by hand.

## Decisions Made

See key-decisions above. They refine D-53 and D-55 (selection, exclusions, exact baseline) without contradicting them, so no new DECISIONS.md entry was needed.

## Deviations from Plan

None - plan executed exactly as written. The plan left a few behaviours open and the implementation chose them; they are listed under key-decisions (init overwrites an existing baseline; init refuses a subset case whose source status is infrastructure_failure or harness_error unless excluded, in addition to the plan's "not graded"; a summary without an `incomplete` flag counts as incomplete).

## Issues Encountered

- The plan-head ledger (protocol 0c) was written one commit late: the first commit (`c9e0bd8`) was made before the ledger file, so it was recreated from `HEAD~1` (`d32ad53`), which is the true pre-plan head. `commits: 3` is measured from it.
- Known limit, not fixed here: the identity comes from the published source summary, so a later grader or tags version bump makes `gate check` fail on the identity and `gate update` refuse it. The path is to publish or regrade a report with the new grader and run `gate init` again, which the cache-miss message already names. Plan 06-21 extends `gate.py` for the max_tokens override and can revisit this.
- `just replay-all` rebuilds the Api once per published run (a few seconds each); acceptable because it is not a CI step.

## Known Stubs

None.

## Threat Flags

None beyond the plan's register. T-06-23 (baseline edited to hide a regression): `gate update` writes only from a complete replay summary that shares the baseline's identity and case set, and a baseline change is a visible diff. T-06-24 (cache miss passing silently): a cache miss or an incomplete replay is the first violation with the re-record path, with no waiver option (unit and e2e tests). T-06-25 (provider key in replay recipes): `env -u` on the Api and on the command, no provider-key wrapper or secretspec, enforced by the layout test and confirmed by hand with a fake key variable present. No package was added (T-06-SC).

## Requirements

CI-02 and CI-04 are declared by later plans of this phase as well (`requirements.ready-ids` reports both blocked), so they stay unchecked in REQUIREMENTS.md until those plans finish.

## Next Phase Readiness

- Plan 06-14 can add the one `just replay-gate` step to the `contract` job once plan 06-13 commits real fixtures and `evals/gate/ci-subset.json` (`gate init`, then a replay, then `just replay-gate update`). Until then `just replay-gate` exits 2 naming the missing baseline.
- No live paid call was made and no provider key was set or printed (a fake string was exported to prove the recipes ignore it). `just py-check` (3548 passed, ruff and pyright clean), `just secrets-check` and the replay e2e module (11 passed) pass. The .NET side was not touched.

## Self-Check: PASSED

- Files found: gate.py, test_gate.py, replay.py, cli.py, test_e2e_replay.py, test_repo_layout.py, justfile, AGENTS.md, README.md.
- Commits `c9e0bd8`, `26ebeff`, `4538cab` are ancestors of HEAD.
- Acceptance criteria re-run: `gate-baseline-1` in gate.py with `init_baseline`, `update_baseline`, `check_baseline` and `GateRefusal`; cli.py has `gate init`, `gate check`, `gate update` (the unit test finds no waive, skip, ignore, allow, force, tolerance, override or label option) and `replay --baseline`; the justfile holds `_with-replay-api fixtures +cmd:`, `replay report:`, `replay-all:` and `replay-gate mode="check":`; the layout test passes and `_test_split_leaks` finds nothing; README.md and AGENTS.md mention `just replay-gate`, `just replay-gate update`, `just replay` and `just replay-all`; `just replay-gate` with no baseline exits 2 and names `ci-subset.json`.
