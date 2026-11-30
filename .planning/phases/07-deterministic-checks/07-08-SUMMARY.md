---
phase: 07-deterministic-checks
plan: 08
subsystem: eval-replay
tags: [publish, replay, decision-run, keyless, tools-host, justfile]

requires:
  - phase: 07-deterministic-checks
    provides: plan 07-05 (replay overrides and the barcode rule), plan 07-07 (decision-2 contract, recipient_guard in the decision grader and summary), D-65
provides:
  - publish.DECISION_SCORES_COLUMNS and decision-run support in publish_run (step cache keys, decision scores.csv)
  - replay.decision_projection, build_decision_overrides, is_decision_report and replay_decision_report
  - carimbo-evals replay --report dispatching on decision-summary-1 (data/decision by default, --ci-subset and --exclude refused)
  - just decisions MAX_COST CACHE_MODE MODEL (--model only when given)
  - just replay and just replay-all covering decision reports (Tools host on 127.0.0.1:5090 via REPLAY_WITH_TOOLS)
  - e2e that records a scripted decision run, publishes it and replays it on the real Api in replay mode
affects: [07-10, 07-11, 07-12, 07-13, 07-14]

actuals:
  tokens: 33000
  tasks: 3
  commits: 3

plan_head_before: aba3e8bcdbe4b70d66156d97594016d6b7ddbd5c
plan_head_after: a5ad0cf96dc7160a1b5b37b1ad8c2481bc0e1a95

tech-stack:
  added: []
  patterns:
    - "One publish path and one replay path for both run kinds: the summary version picks the columns, the step or attempt keys and the projection"
    - "A replay host that needs a second process (the Tools host) gets it from the same wrapper, selected by one environment variable, stopped in the same trap"

key-files:
  created:
    - python/tests/test_e2e_decision_replay.py
  modified:
    - python/src/carimbo_evals/publish.py
    - python/src/carimbo_evals/replay.py
    - python/src/carimbo_evals/cli.py
    - justfile
    - AGENTS.md
    - README.md
    - python/tests/test_publish.py
    - python/tests/test_replay.py
    - python/tests/test_repo_layout.py

key-decisions:
  - "A decision run is told apart by the summary's summary_version decision-summary-1, never by a flag; publish reads response.steps[].cache.key for it and response.attempts[].cache.key for an extraction run, so a published extraction run is byte-identical to before"
  - "The decision projection keeps per case status (infrastructure_failure and harness_error as one excluded status, as for extraction), decision, cause, correct, model_decision_correct, decided_by, guard_overridden and recipient_guard_overridden, and the n/correct counts of accuracy and model_accuracy and the checked/overridden counts of both guards; nothing that moves between a run and its replay"
  - "replay --cases has no fixed default: data/dataset for an extraction report, data/decision for a decision report, so `replay --report` works on either without the caller naming the kind"
  - "The decision replay has no narrowing option: --ci-subset and --exclude exit 2 for a decision report, and the cost cap and reserve stay 0 (D-11, D-53)"
  - "_with-replay-api starts the Tools host only when REPLAY_WITH_TOOLS=1 and refuses if port 5090 already answers, so an extraction replay is exactly what it was"

requirements-completed: [AGT-07]

coverage:
  - id: D1
    description: "A scripted decision run recorded on the two-process host is published (decision scores.csv, one fixture per model step, MANIFEST) and replays on the real Api in replay-only mode with the Tools host behind it and a non-key string in a provider-key variable, matching its published projection"
    requirement: "AGT-07"
    verification:
      - kind: e2e
        ref: "python/tests/test_e2e_decision_replay.py#test_replay_reproduces_the_published_decision_projection_keyless"
        status: pass
      - kind: e2e
        ref: "python/tests/test_e2e_decision_replay.py#test_publish_writes_the_decision_report_and_the_fixtures_of_every_model_step"
        status: pass
    human_judgment: false
  - id: D2
    description: "Decision publication copies exactly the step keys, refuses a missing entry with nothing written, lists an unkeyed step's case without an answer, and leaves extraction scores.csv unchanged; the decision replay refuses a non-replay host and failing fixtures before any case, names a changed decided_by, and refuses --ci-subset and --exclude"
    requirement: "AGT-07"
    verification:
      - kind: unit
        ref: "python/tests/test_publish.py (decision tests, 4) and python/tests/test_replay.py (decision tests, 12)"
        status: pass
    human_judgment: false
  - id: D3
    description: "just decisions takes an optional model, just replay dispatches a decision report to the Tools-host replay, and just replay-all still matches every published report"
    requirement: "AGT-07"
    verification:
      - kind: command
        ref: "just replay-all (3 run(s), 0 did not match); just e2e (40 passed); just py-check (3708 passed)"
        status: pass
      - kind: unit
        ref: "python/tests/test_repo_layout.py#test_replay_dispatches_a_decision_report_to_a_replay_api_with_the_tools_host_behind_it"
        status: pass
    human_judgment: false

duration: 21min
completed: 2026-11-30
status: complete
---

# Phase 7 Plan 08: a decision run can be published and replayed keyless like an extraction run

**`publish` and `replay` now handle decision runs: a graded decision run publishes with its model-step fixtures and a decision `scores.csv`, replays keyless on the real Api in replay mode with the Tools host behind it, and `just replay` and `just replay-all` pick the right host by the report's summary version, so the Haiku 5.5 decision run of plan 07-12 can be checked by a reviewer without a key.**

## Performance

- **Duration:** 21 min
- **Started:** 2026-11-30T18:51:00Z
- **Completed:** 2026-11-30T19:12:00Z
- **Tasks:** 3
- **Files modified:** 10 (1 created, 9 modified)

## Accomplishments

- `publish_run` treats a summary of version `decision-summary-1` as a decision run: `collect_keys(..., decision=True)` reads `response.steps[].cache.key` (a step with no key, or a record that is not completed, leaves its case in `cases_without_answer`), `scores.csv` gets `DECISION_SCORES_COLUMNS` (case_id, expected, decision, correct, model_decision_correct, decided_by, guard_overridden, recipient_guard_overridden, steps, cost_usd, latency_ms), and the four report files, the MANIFEST, the refusal of an existing name and the atomic rename are shared with extraction.
- `replay_decision_report(...)` verifies the fixtures, rebuilds the overrides (the recorded model and replicate salt, plus `read_only`; a missing model comes from a single-valued `config.models`, otherwise refused), sends the published case ids through `run_cases` with `DECISION_SPEC`, cost cap 0 and reserve 0 after the host proved replay mode, grades with the decision grader and compares `decision_projection` of both summaries. `_send` gained a `spec` argument and turns a missing or unreadable case directory into a `ReplayRefusal`; `_case_differences` now compares whatever members the projection holds, so a difference reads `case dc-004 decided_by: expected "recipient_guard", actual "model"`.
- `carimbo-evals replay --report` dispatches on the published summary version, defaults `--cases` to `data/decision` for a decision report, uses the decision line printer, and exits 2 for `--ci-subset` or `--exclude` with a decision report. Exit codes and the `replay matches NAME: N cases` line are unchanged.
- `just decisions MAX_COST CACHE_MODE MODEL`: the third argument reaches `_decisions-run` (default `""` because an empty interpolated argument disappears), is checked against `[A-Za-z0-9._-]+`, and becomes `--model` only when given. Paid modes keep `_with-provider-key`; read_only stays keyless.
- `_with-replay-api` starts the Tools host (build, port 5090 refusal, `Tools__CasesDirectory`, `Agent__ToolsUrl` on the Api, stop in the same trap) when `REPLAY_WITH_TOOLS=1`. `just replay REPORT` is now a shebang recipe that reads `summary_version` and, for `decision-summary-1`, runs `REPLAY_WITH_TOOLS=1 ... replay --report ... --cases data/decision`; otherwise the old command. `replay-all` needed no change.
- AGENTS.md and README.md: the `just decisions` row names the optional model, a new row shows `CARIMBO_REPLAY_CACHE_DIR=evals/fixtures/NAME just decisions 1.00 read_only MODEL`, and the `just replay` row says a decision report also starts the Tools host.

## Measured results (keyless, nothing paid)

- Decision e2e: `pytest python/tests/test_e2e_decision_replay.py -m e2e`: 4 passed. It records the eight cases on the scripted host (dc-004 answers approve), publishes 16 fixtures (one per model step) and replays: `replay matches scripted-decisions: 8 cases`, every step a cache hit with `http_attempts` 0, `spent_usd` 0, summary `model_accuracy` 7 of 8 and `recipient_guard {checked 3, overridden 1}`; the Api log says `model gateway: replay-only` with `CARIMBO_ANTHROPIC_API_KEY=not-a-provider-key` set.
- Recipe check by hand (the scripted run copied into `evals/reports` and `evals/fixtures` for the check, then removed; `git status` shows nothing under `evals/`): `just replay scripted-decisions` ended `replay matches scripted-decisions: 8 cases` (rc 0), and `CARIMBO_REPLAY_CACHE_DIR=evals/fixtures/scripted-decisions just decisions 1.00 read_only claude-haiku-5-5` replayed all eight cases with 16/16 answered steps from the cache, US$0.00 incurred (rc 0).
- `just replay-all`: `replay-all: 3 run(s), 0 did not match` (dev 54 cases, both test reports 100 cases; processed only by the recipe).
- `just e2e`: 40 passed. `just py-check`: 3708 passed, 40 deselected (ruff, pyright and the README drift test included).

## Task Commits

1. **Task 1 (tracer): a scripted decision run is published and replays keyless on the real Api with the Tools host** - `abb341c` (feat)
2. **Task 2 (TDD): decision publication and replay refuse what they cannot prove** - `288d23b` (test)
3. **Task 3: a model for `just decisions`, decision reports in `just replay` and `just replay-all`** - `a5ad0cf` (feat)

**Plan metadata:** the docs commit that follows this SUMMARY (STATE.md, ROADMAP.md).

## Tracer feedback gate

Task 1 is `type="tracer"` with the default gate. `HUMAN_VERIFY_MODE` is `end-of-phase` and its `<verify>` is automated-only, so it was re-run before expansion: `test_e2e_decision_replay.py` 4 passed, with `replay matches scripted-decisions: 8 cases`. Logged: tracer verified end-to-end, expanding.

## TDD Gate Compliance

Task 2 is `tdd="true"`, but the tracer in Task 1 already implemented every behaviour the task lists (the plan placed publication, the replay refusals and the CLI refusal in Task 1's action), so the Task 2 tests passed on their first run: there was no failing RED to record, and a `fix` or `feat` commit after the `test(07-08)` commit (`288d23b`) would have been empty. The tests were checked for sensitivity instead: removing `decided_by` from `_decision_case_projection` made `test_the_decision_projection_keeps_the_integer_scores_and_nothing_that_moves` fail with the missing member named; the change was reverted before any commit. `gsd_run check tdd-red-evidence` was not run (no RED). This is a plan-structure gap, not a skipped gate.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] `test_repo_layout.py` pinned the old recipe signatures**
- **Found during:** Task 3
- **Issue:** two tests matched `decisions max_cost="1.00" cache_mode="read_write":` and `_decisions-run max_cost cache_mode:` exactly, so the new `model=""` parameter failed `just py-check`. The file is not in the plan's `files_modified`.
- **Fix:** the patterns follow the new signatures; the file also gained `test_replay_dispatches_a_decision_report_to_a_replay_api_with_the_tools_host_behind_it` (the `decision-summary-1` dispatch, `REPLAY_WITH_TOOLS`, port 5090 on loopback, `Tools__CasesDirectory`, `Agent__ToolsUrl`, both provider-key variables unset) and assertions that `--model` is added only through `model_args`.
- **Files modified:** `python/tests/test_repo_layout.py`
- **Commit:** `a5ad0cf`

**2. [Rule 2 - Missing critical] Case-directory problems of a decision replay become a refusal**
- **Found during:** Task 1
- **Issue:** `discover_decision_cases` raises a bare `ValueError` for a missing manifest or case file, which `replay` did not catch, so a wrong `--cases` would have ended in a traceback instead of exit 2.
- **Fix:** `_send` turns that `ValueError` (and the same for the extraction discovery) into `ReplayRefusal`, a subclass of `ValueError`, so existing callers are unaffected. The grading step does the same.
- **Files modified:** `python/src/carimbo_evals/replay.py`
- **Commit:** `abb341c`

**3. [Plan note] `replay --cases` default**
- The plan kept `--cases data/dataset` as the only default; a decision report needs `data/decision`, so the option now has no fixed default and the kind of report picks it. The justfile still passes `--cases` explicitly.

**Total deviations:** 2 auto-fixed (1 blocking, 1 missing critical), 1 plan note. **Impact:** none on scope.

## Issues Encountered

- `python/tests/test_dataset_manifest.py` still warns the dataset is 19.5 MB of its 20 MB hard limit; pre-existing, untouched.

## Known Stubs

None.

## Threat Flags

None beyond the plan's register. T-07-21 (entries are copied byte for byte from the cache, no headers; `just secrets-check` runs on publication in plan 07-11), T-07-22 (the decision replay runs `check_replay_host` first, cost cap 0 and reserve 0, `_with-replay-api` unsets both provider-key variables for the Api, the Tools host and the command, and the decision replay has no option that waives, skips or narrows), T-07-23 (`verify_fixtures` before any case, tested). T-07-SC: no package added.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

Plan 07-12 can publish the Haiku 5.5 decision run with `carimbo-evals publish --run RUN --name NAME` and check it with `just replay NAME`; `just replay-all` then covers it. `REQUIREMENTS.md` was not touched: AGT-07 is ticked by verification. Remember that a decision replay needs the Tools host on 127.0.0.1:5090 and the Api on 127.0.0.1:5080 free.

## Self-Check: PASSED

- FOUND: `python/tests/test_e2e_decision_replay.py`, `DECISION_SCORES_COLUMNS` in `python/src/carimbo_evals/publish.py`, `def replay_decision_report` in `python/src/carimbo_evals/replay.py`
- FOUND: commits abb341c, 288d23b, a5ad0cf on gsd/phase-07-deterministic-checks (`git rev-list --count aba3e8b..HEAD` = 3 at the last task commit)
- PASSED: acceptance greps (`REPLAY_WITH_TOOLS` 3, `decision-summary-1` in justfile 2, `^decisions max_cost="1.00" cache_mode="read_write" model="":` 1, the D-49 flag named 0 times in justfile), the decision e2e, `test_publish`, `test_replay`, `test_repo_layout`, `test_readme_drift`, `just replay-all`, `just e2e`, `just py-check`
