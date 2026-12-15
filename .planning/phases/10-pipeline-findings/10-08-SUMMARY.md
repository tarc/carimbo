---
phase: 10-pipeline-findings
plan: 08
subsystem: eval-runner
tags: [cli, base-url, paths, contract-version, pytest, security]

requires:
  - phase: 10-pipeline-findings
    provides: "10-04 the runner and cli.py changes (reserve bound) this plan builds on"
provides:
  - cli._require_local_or_https(base_url), called first in run, replay, count-misses and decisions
  - python/src/carimbo_evals/paths.py with REPO_ROOT, SCHEMA_PATH, SKELETON_DIR, DATASET_DIR, DECISION_DIR
  - grader.DEFAULT_SCHEMA_PATH as the single schema default
  - the contract-version tests in test_contract_golden.py
affects: [10-09 ledger entries for Phase 1 IN-04 and IN-07]

plan_head_before: 2274a341d21a254ec767392112a7de132c8c2954
plan_head_after: 7d99164fa19f22501f1bc1bda671d901c0fd4976

actuals:
  tokens: 6100
  tasks: 2
  commits: 3

tech-stack:
  added: []
  patterns:
    - "Committed inputs resolve from the repository root through carimbo_evals.paths; evals/ output roots stay cwd-relative"
    - "A refused option value is never echoed back"

key-files:
  created:
    - python/src/carimbo_evals/paths.py
    - python/tests/test_cli_inputs.py
  modified:
    - python/src/carimbo_evals/cli.py
    - python/src/carimbo_evals/grader.py
    - python/tests/test_replay.py
    - python/tests/test_count_misses.py
    - python/tests/test_contract_golden.py

key-decisions:
  - "A --base-url is accepted only as https to any host or http to 127.0.0.1, ::1 or localhost; there is no override flag (D-13)"
  - "The anchored defaults live in a new paths.py rather than in grader.py, so cli.py and grader.py import one definition (D-14)"
  - "The evals/... defaults (runs, reports, fixtures, gate baseline) stay relative to the working directory on purpose (D-14, recorded in D-71)"

requirements-completed: [DEBT-12]

coverage:
  - id: D1
    description: "run, replay, count-misses and decisions exit 2 for a remote plain-http, scheme-less, ftp or empty --base-url before the key is read, without repeating the value; loopback http and any https go on to the key check"
    requirement: DEBT-12
    verification:
      - kind: unit
        ref: "python/tests/test_cli_inputs.py#test_a_remote_plain_http_or_malformed_base_url_is_refused_before_the_key"
        status: pass
      - kind: unit
        ref: "python/tests/test_cli_inputs.py#test_a_loopback_http_or_any_https_base_url_goes_on_to_the_key_check"
        status: pass
    human_judgment: false
  - id: D2
    description: "No option lifts the refusal (the --allow-insecure-remote idea stays deferred)"
    requirement: DEBT-12
    verification:
      - kind: unit
        ref: "python/tests/test_cli_inputs.py#test_there_is_no_option_that_lifts_the_base_url_refusal"
        status: pass
    human_judgment: false
  - id: D3
    description: "The schema and case-directory defaults are absolute, exist from a temporary working directory, and are the CLI's defaults; grader.py has one schema default"
    requirement: DEBT-12
    verification:
      - kind: unit
        ref: "python/tests/test_cli_inputs.py#test_the_cli_defaults_come_from_paths_whatever_the_working_directory"
        status: pass
      - kind: unit
        ref: "python/tests/test_cli_inputs.py#test_the_grader_has_one_schema_default"
        status: pass
    human_judgment: false
  - id: D4
    description: "CONTRACT_VERSION equals eval-request.json and every eval-responses file; DECISION_CONTRACT_VERSION equals decision-request.json and every decision-responses file"
    requirement: DEBT-12
    verification:
      - kind: unit
        ref: "python/tests/test_contract_golden.py#test_the_eval_contract_version_matches_the_committed_request_and_responses"
        status: pass
      - kind: unit
        ref: "python/tests/test_contract_golden.py#test_the_decision_contract_version_matches_the_committed_request_and_responses"
        status: pass
    human_judgment: false

duration: 20min
completed: 2026-12-15
status: complete
---

# Phase 10 Plan 08: runner inputs that stay local, defaults that work anywhere, one contract version Summary

**The eval key can no longer travel over plain http to a remote host (refused with exit 2 before the key is read, no override), the schema and case defaults resolve from the repository root, the grader has one schema default, and the Python contract versions are tied to the committed contract files.**

## Commits

| Task | Commit | Message |
|------|--------|---------|
| 1 (tracer) | `42e0721` | feat(10-08): refuse a remote plain-http --base-url before the eval key is read |
| 2 RED | `b59fb4c` | test(10-08): defaults anchored to the repository, contract versions tied to the committed files |
| 2 GREEN | `7d99164` | feat(10-08): anchor committed-input defaults to the repository, one grader schema default |

`b59fb4c` is the IN-04 test commit the ledger cites next to `d3262e2`.

## What changed

- `cli._require_local_or_https` parses with `urlsplit`; it accepts `https` with a host, or `http` with host `127.0.0.1`, `::1` or `localhost` (case-insensitive). Everything else, including an empty value, a scheme-less `127.0.0.1:5080`, an ftp URL, or a value `urlsplit` rejects, prints `error: --base-url must be https, or http to 127.0.0.1, ::1 or localhost` (never the value) and exits 2. It is the first statement of `run`, `replay`, `count-misses` and `decisions`.
- `paths.py` holds the anchored constants; `cli.py` takes all seven case defaults from it (`replay` keeps its `None` default and resolves `DECISION_DIR` or `DATASET_DIR` in the body); `grader.py` sets `DEFAULT_SCHEMA_PATH = SCHEMA_PATH`, drops `_REPO_SCHEMA_PATH` and uses the one constant for its validator default. `results.py` keeps its own `REPO_ROOT`, as the plan did not touch it.
- Tests: `test_cli_inputs.py` (4 commands x 9 refused values, 4 x 5 accepted values, no override option, anchored defaults from a temporary working directory, one grader schema default); two contract-version tests in `test_contract_golden.py`; `test_replay.py` and `test_count_misses.py` now use `BASE_URL = "http://127.0.0.1:5080"`.

## TDD (Task 2)

- **RED:** `b59fb4c`: `test_cli_inputs.py` failed at collection with `ImportError: cannot import name 'paths'`. The contract-version tests already pass on the unchanged committed files (they are a drift guard, not a behaviour change), so the RED is the paths and grader half. No pytest-format adapter evidence beyond the console log was needed; the failure is the planned missing module, not a fixture fault.
- **GREEN:** `7d99164`.
- **REFACTOR:** none.

## Verification

- `pytest` on `test_cli_inputs.py`, `test_replay.py`, `test_count_misses.py`, `test_runner.py`, `test_decision_runner.py`: 361 passed (Task 1); `test_cli_inputs.py` alone 61 passed after Task 2.
- `just py-check` exits 0: 3990 passed, 1 skipped, 42 deselected; ruff, format and pyright clean.
- Acceptance greps: `_require_local_or_https(` in cli.py 5 (definition plus four calls), `replay.test` in the two test files 0, `_REPO_SCHEMA_PATH` in grader.py 0, relative `"data/(skeleton|dataset|decision)"` in cli.py 0, `CONTRACT_VERSION` in test_contract_golden.py at least 2.
- `git diff --quiet v1.0 -- data evals schema python/src/carimbo_models dotnet/src/Carimbo.Extraction/PromptCatalog.cs` exits 0.
- No live recipe, no provider key, no Api, Tools or ScriptedHost process was started.

## Deviations from Plan

None - plan executed exactly as written. Two small shape choices inside the plan's latitude: the contract tests use a shared `_versions` helper and the `typer.main.get_group` accessor (typer's group is not an instance of `click.Group`), and `replay`'s ternary default is parenthesised.

## Authentication Gates

None.

## Known Stubs

None.

## Threat Flags

None. T-10-26 and T-10-27 (key never sent in clear to a remote host; refused URL not echoed) are mitigated and tested for all four commands; T-10-28 (defaults anchored) is mitigated; no package was added.

## Issues Encountered

None.

## Next Phase Readiness

Plan 10-09 can cite `42e0721` for IN-07 (with D-13 and D-14) and `b59fb4c` next to `d3262e2` for IN-04.

## Self-Check: PASSED

- Created files `python/src/carimbo_evals/paths.py`, `python/tests/test_cli_inputs.py` and this summary exist; commits `42e0721`, `b59fb4c`, `7d99164` are ancestors of HEAD; `git rev-list --count` from the plan base gives 3.
- All task acceptance criteria and the plan-level verification re-run and pass (see Verification).
