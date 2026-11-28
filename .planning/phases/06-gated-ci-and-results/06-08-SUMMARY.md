---
phase: 06-gated-ci-and-results
plan: 08
subsystem: testing
tags: [publish, replay, fixtures, scores-csv, eval-runner, python, typer, e2e]
status: complete

requires:
  - phase: 06-gated-ci-and-results
    provides: "06-05 effort, supplementary row and --ci-subset; 06-06 stored refusals and truncations; 06-07 replay-only Api and GET /eval/mode"
provides:
  - "carimbo-evals publish: evals/reports/NAME (summary.json, summary.md, run.json byte for byte, scores.csv) and evals/fixtures/NAME (cache entries and MANIFEST.json, fixtures-manifest-1)"
  - "carimbo-evals replay: fixtures verified, host proved in replay mode, overrides rebuilt from the record, cost cap and reserve 0, graded, score projection compared"
  - "publish.verify_fixtures, the SHA-256 check that plan 06-09 recipes and the repo test reuse"
  - "grade --out refuses a directory under evals/reports that holds a summary.json"
  - "test_e2e_replay: the CI-04 path proven over real HTTP against the real Api, refusal and truncation included"
affects: [06-09, 06-13, 06-19, replay-recipes, ci-gate, results-table]

requirements-completed: [EVAL-09, CI-04]

actuals:
  tokens: 22300
  tasks: 3
  commits: 4
plan_head_before: 36e1865fb0ec44f820d44f07300676a29541f1c7
plan_head_after: c949b6c84aaecf304368e40848fc8ff2bcb5bdcc

tech-stack:
  added: []
  patterns:
    - "Build two sibling directories under temporary names and rename both into place; any exception removes whatever was created"
    - "A replay client refuses before it sends: fixtures verified, then GET /eval/mode, then run_cases with cost cap and reserve 0; the exemption from the test-split flag is the host's proof, never an option"
    - "Score projection of integers and strings only, so equality never depends on a float, an interval or a bootstrap draw"

key-files:
  created:
    - python/src/carimbo_evals/publish.py
    - python/src/carimbo_evals/replay.py
    - python/tests/test_publish.py
    - python/tests/test_replay.py
    - python/tests/test_e2e_replay.py
  modified:
    - python/src/carimbo_evals/cli.py

key-decisions:
  - "A narrowed replay (--ci-subset or --exclude) compares only the per-case part of the projection for the selected cases and says 'N of M published cases'; a full replay compares the whole projection"
  - "The supplementary projection section is compared only when the published summary has it, so a replay of a run graded before plan 06-05 does not differ on a block that did not exist"
  - "replay verifies the fixtures before it asks the host for its mode, and an unknown --exclude id is a refusal, not a silent no-op"
  - "A replay stopped at its cost cap of 0 or with harness errors exits 4"

patterns-established:
  - "Mock replay host for unit tests: a sync httpx2.MockTransport that serves GET /eval/mode and POST /eval/extractions, injected through functools.partial on cli.replay_report"

coverage:
  - id: D1
    description: "publish writes the report and fixtures with byte-for-byte copies, scores.csv and the manifest, and never cases.jsonl"
    requirement: EVAL-09
    verification:
      - kind: e2e
        ref: "python/tests/test_e2e_replay.py#test_publish_writes_the_report_and_the_fixtures_but_never_the_raw_jsonl"
        status: pass
      - kind: unit
        ref: "python/tests/test_publish.py#test_publish_exports_every_referenced_entry_byte_for_byte_with_a_manifest"
        status: pass
    human_judgment: false
  - id: D2
    description: "scores.csv header, one row per case in summary order, decimal cost strings unchanged, null cells empty"
    requirement: EVAL-09
    verification:
      - kind: unit
        ref: "python/tests/test_publish.py#test_cost_stays_the_summarys_decimal_string_and_a_null_latency_is_an_empty_cell"
        status: pass
    human_judgment: false
  - id: D3
    description: "publish refuses before writing and is atomic: existing target, missing run file, bad name, missing entry; an interrupted publish leaves nothing"
    requirement: EVAL-09
    verification:
      - kind: unit
        ref: "python/tests/test_publish.py#test_an_exception_during_the_copy_leaves_neither_target_nor_a_temporary_directory"
        status: pass
      - kind: unit
        ref: "python/tests/test_publish.py#test_publish_refuses_a_missing_cache_entry_naming_its_key_and_writes_nothing"
        status: pass
      - kind: unit
        ref: "python/tests/test_publish.py#test_grade_out_refuses_a_directory_under_evals_reports_that_holds_a_summary"
        status: pass
    human_judgment: false
  - id: D4
    description: "replay over real HTTP on the real Api in replay mode reproduces the published projection, with every attempt a cache hit and spent 0"
    requirement: CI-04
    verification:
      - kind: e2e
        ref: "python/tests/test_e2e_replay.py#test_replay_reproduces_the_published_projection_refusal_and_truncation_included"
        status: pass
    human_judgment: false
  - id: D5
    description: "replay refuses a live host and a changed fixture byte with exit 2, before any case is sent and without creating --out"
    requirement: CI-04
    verification:
      - kind: e2e
        ref: "python/tests/test_e2e_replay.py#test_replay_against_a_live_host_exits_2_naming_the_mode_before_any_case_is_sent"
        status: pass
      - kind: e2e
        ref: "python/tests/test_e2e_replay.py#test_replay_after_one_fixture_byte_changed_exits_2_naming_the_key"
        status: pass
    human_judgment: false
  - id: D6
    description: "D-11 exemption: test-split cases replay on a replay-mode host with no flag; a live or mode-less host is refused with zero requests; run keeps D-49 and replay has no allow option"
    requirement: CI-04
    verification:
      - kind: unit
        ref: "python/tests/test_replay.py#test_test_split_cases_replay_on_a_replay_mode_host_without_any_allow_flag"
        status: pass
      - kind: unit
        ref: "python/tests/test_replay.py#test_test_split_cases_are_refused_on_a_live_or_mode_less_host_with_no_request_and_no_out"
        status: pass
      - kind: unit
        ref: "python/tests/test_replay.py#test_run_still_refuses_a_test_split_case_without_the_flag_and_replay_has_no_such_option"
        status: pass
    human_judgment: false
  - id: D7
    description: "replay sends a cost cap and reserve of 0, never writes to the fixtures directory, and names each projection difference with both values"
    requirement: CI-04
    verification:
      - kind: unit
        ref: "python/tests/test_replay.py#test_replay_calls_run_cases_with_a_cost_cap_and_reserve_of_zero_and_the_recorded_date"
        status: pass
      - kind: unit
        ref: "python/tests/test_replay.py#test_replay_never_writes_to_the_fixtures_directory"
        status: pass
      - kind: unit
        ref: "python/tests/test_replay.py#test_differences_name_each_differing_case_and_key_with_both_values"
        status: pass
    human_judgment: false

duration: about 60 min (start time was not recorded; estimated from the session)
completed: 2026-11-28
---

# Phase 6 Plan 08: publish a run with its fixtures, and replay it keyless to the same scores Summary

**`carimbo-evals publish` writes a verified report and fixtures set, and `carimbo-evals replay` re-sends the published cases to the real Api in replay mode (provider-key variable set to a non-key string) and reproduces the published score projection exactly, refusal, truncation and a wrong total included, with every attempt a cache hit and spent 0.**

## Performance

- **Duration:** about 60 min (start time was not recorded)
- **Completed:** 2026-11-28
- **Tasks:** 3 (one tracer, two auto, all TDD)
- **Files:** 6 (5 created, 1 modified); 2442 insertions, 6 deletions across source and tests

## Accomplishments

- Task 1 (tracer): the e2e records the 20 CI-subset cases on the scripted host (`--split dev --ci-subset --model claude-haiku-5-5 --effort medium --prompt-version extract-003 --max-repairs 2 --cache-mode read_write`; nfe-0011 refused, nfe-0017 truncated, nfe-0029 total off by 1.00, the rest ground truth), grades them, publishes into temporary roots, starts the real `Carimbo.Api` with `Llm__Replay=true` over the published fixtures and `CARIMBO_ANTHROPIC_API_KEY` set to a non-key string, and replays. The five e2e tests pass in about 9 s: `replay matches scripted-ci: 20 cases`, 1 refused, 1 truncated, every answered attempt `cache.status == hit` with `http_attempts` 0, `run.json` `spent_usd` 0, `config.efforts` `["medium"]`, and a fixtures tree whose hashes are unchanged after the replay.
- Task 2: `publish_run` validates the name (`[a-z0-9][a-z0-9.-]*`), the four run files, both targets and every referenced cache key (64 lowercase hex before it is ever used as a file name), reads all entries, then builds `.tmp-<name>-<hex>` siblings and renames them into place; any exception removes the temporaries and a first placed directory. `scores.csv` copies `cost_usd` as the summary's decimal string and refuses a float. `verify_fixtures` reports one problem per fault. `_is_published_summary` now covers `evals/reports` as well as `evals/results`.
- Task 3: `build_overrides`, `select_case_ids` (the summary's graded cases, `--ci-subset`, `--exclude`), `check_replay_host`, `score_projection` (integers and strings only) and `projection_differences` (one line per case or key with expected and actual). The D-11 exemption has no code of its own: `replay` checks the host before sending and has no flag; `run_cases` has no new parameter and the `run` refusal block in cli.py is byte-identical to its state before this plan.
- Repo test: every directory under `evals/reports` must hold exactly the four files and no `.jsonl`, every directory under `evals/fixtures` must pass `verify_fixtures` and have a report of the same name. It is vacuous until plan 06-13 publishes the first run.

## Task Commits

1. Task 1 RED: `ba76c43` test(06-08): add failing e2e for publish and keyless replay on the real Api
2. Task 1 GREEN: `506df39` feat(06-08): publish a run with its fixtures and replay it keyless on the real Api
3. Task 2 tests: `e91368c` test(06-08): pin publish: scores.csv, fixtures manifest, refusals, atomic placement
4. Task 3 tests: `c949b6c` test(06-08): pin replay: overrides, host check, D-11 test-split exemption, projection

## TDD Gate Compliance

- **Task 1 (tracer):** RED `ba76c43`. The recording (run and grade on the scripted host) worked; the target test `test_publish_writes_the_report_and_the_fixtures_but_never_the_raw_jsonl` failed on its planned assertion, `carimbo-evals publish` exiting 2 with `No such command 'publish'`. The module's other tests error in the `replay_api` fixture for the same reason (no fixtures exist to serve). GREEN `506df39`: 5 passed. Tracer gate: `<verify>` re-run (`pytest python/tests/test_e2e_replay.py -q -m e2e`) passed, so expansion continued.
- **Tasks 2 and 3:** the tracer commit already holds the whole of `publish.py` and `replay.py`, not only "enough for the e2e": writing the atomic placement, the refusals and the projection once was less work than a deliberately thin first version, and the plan allows tests-only tasks. So these tasks have a `test(06-08)` commit and no `feat(06-08)` commit after it, and the first run of both test files was green (39 and 40 passed), which is not a RED. Instead each test file was mutation-checked against `publish.py` and `replay.py`: unsorted tags, no temporary-directory cleanup, no existing-target check, an extra `cases.jsonl`, no host check, a cost cap of 5, no fixtures verification, `read_write` instead of `read_only` and an unchecked mode each made the targeted tests fail, and the sources were restored byte for byte. This is a deviation from the RED-then-GREEN order, recorded here; there is no `## TDD Gate` blocker, because the behaviours did exist before their tests and the tests were shown to fail when the behaviour is broken.

## Decisions Made

See key-decisions above. They refine D-53 (selection and the host check) and D-18 and D-19 (atomic publish, never rewriting) without contradicting them, so no new DECISIONS.md entry was needed.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] replay's own help text named the option it must not have**
- **Found during:** Task 3
- **Issue:** the first docstring of `replay` said "There is no --allow-test-split here", which `carimbo-evals replay --help` would print, so the plan's check "`replay --help` lists no `--allow-test-split`" would have failed.
- **Fix:** reworded to "The replay barrier is the host's proof of replay mode, not a flag (D-11, D-53)".
- **Files modified:** python/src/carimbo_evals/cli.py
- **Commit:** `c949b6c`

### Process

**2. Tasks 2 and 3 have no RED commit** (see TDD Gate Compliance above).

**Total deviations:** 1 auto-fixed (help text), 1 process note. **Impact on plan:** none on behaviour or scope.

## Issues Encountered

- `just py-check` and the e2e module passed on the first full run after each task; no fix attempts were needed. A piped `git diff` printed nothing in this environment, so the "cli.py's D-49 block is untouched" check was done with `git diff --numstat` and an exact comparison of the refusal block against `git show` of the pre-plan file.

## Known Stubs

None.

## Threat Flags

None beyond the plan's register. T-06-19 (tampered fixture): `verify_fixtures` runs before the host is asked anything, and the e2e proves a one-byte change is refused naming the key. T-06-20 (test split through replay): the host proof, a cost cap and reserve of 0, and the zero-request unit tests. T-06-21 (published directories): publish refuses an existing name, builds under temporary names and `grade --out` refuses `evals/reports`. T-06-22 (secrets in entries): `just secrets-check` passes; the first real export is checked again in plan 06-13. No package was added (T-06-SC).

## Requirements

EVAL-09 and CI-04 are declared by later plans of this phase as well (`requirements.ready-ids` reports both blocked), so they stay unchecked in REQUIREMENTS.md until those plans finish.

## Next Phase Readiness

- Plan 06-09 can build `replay`, `replay-all` and `replay-gate` on `carimbo-evals replay` and `verify_fixtures`; `--ci-subset` and `--exclude` are in place for the gate baseline's declared exclusions (D-55).
- Plan 06-13 can run `carimbo-evals publish` on the first real run; the repo test then starts guarding what is committed.
- No live paid call was made and no provider key was set or printed. `just py-check` (3501 passed, ruff and pyright clean), the replay e2e module (5 passed) and `just secrets-check` pass. The .NET side was not touched.

## Self-Check: PASSED

- Files found: publish.py, replay.py, test_publish.py, test_replay.py, test_e2e_replay.py.
- Commits `ba76c43`, `506df39`, `e91368c`, `c949b6c` are ancestors of HEAD.
- Acceptance criteria re-run: `fixtures-manifest-1` in publish.py; `PublishRefusal`, `write_scores_csv`, `verify_fixtures`, `ReplayRefusal`, `build_overrides`, `score_projection`, `projection_differences`, `check_replay_host` and `replay_report` defined; `_is_published_summary` checks `results` and `reports`; the `-k test_split` selection runs 4 tests; the `run` refusal block is identical to its pre-plan text.
