---
phase: 06-gated-ci-and-results
plan: 19
subsystem: testing
tags: [justfile, keyless, replay, read_only, skeleton, dev-split, decisions, e2e, layout-test]
status: complete

requires:
  - phase: 06-gated-ci-and-results
    provides: "06-07 replay-only Api (Llm:Replay, model gateway: replay-only); 06-09 _with-replay-api keyless pattern; 06-14 replay gate in CI"
provides:
  - "`just skeleton ... read_only`, `just dev-split ... read_only` and `just decisions ... read_only` run with no provider key: no _with-provider-key, no key check, the Api (and the Tools host) under env -u of both key variables with Llm__Replay=true, refusal unless the Api logs model gateway: replay-only, the client under env -u too"
  - "CARIMBO_REPLAY_CACHE_DIR names the directory a read_only run replays (default .cache/llm); read_only only"
  - "recipe-level e2e proof with both key variables set to non-key strings and the provider base URL on a test-owned listener that accepts zero connections"
  - "Api-level proof that a decision whose first model step has no fixture is a cache_miss with no decision and no provider connection"
affects: [06-16, 06-20, ci-gate, replay-recipes, readme]

requirements-completed: [CI-04]

actuals:
  tokens: 21000
  tasks: 3
  commits: 3
plan_head_before: 1dde5ccea351b668bc0168c7cb5ce315509b7b0c
plan_head_after: 903ac86c06cbd3f0cc588652ac5af09e6072be8d

tech-stack:
  added: []
  patterns:
    - "A public paid recipe is a script that execs the run recipe directly for read_only and through _with-provider-key for every other mode"
    - "The run recipe picks key_env (env, or env -u of both key variables), replay_env (empty, or Llm__Replay=true) and cache_dir once, then uses them for the Api, the Tools host and every client command"
    - "Recipe e2e tests assert a zero-connection listener and delete the evals/runs directories they cause, and compare a snapshot of the repository's .cache before and after"

key-files:
  created:
    - python/tests/test_e2e_recipe_replay.py
  modified:
    - justfile
    - python/tests/test_repo_layout.py
    - dotnet/tests/Carimbo.Api.Tests/ReplayModeTests.cs
    - AGENTS.md
    - README.md

key-decisions:
  - "read_only decides the key boundary inside the run recipe through three variables (key_env, replay_env, cache_dir), so the paid modes keep the same Api and client command lines and only the prefix differs"
  - "The dev-split and decisions recipe-level proofs replay an empty cache (every request misses), as the plan chose; only skeleton replays a scripted recording"
  - "A _eval-run comment that said the provider key must be present was reworded so the plan's docs grep is clean; the recipe itself is unchanged"

patterns-established:
  - "Keyless branch is visible to the layout test as three literals in the read_only branch: env -u CARIMBO_ANTHROPIC_API_KEY -u ANTHROPIC_API_KEY, Llm__Replay=true and the CARIMBO_REPLAY_CACHE_DIR default"

coverage:
  - id: D1
    description: "just skeleton 1.00 2 read_only replays a scripted recording of the three skeleton cases as five cache hits with http_attempts 0 and spent_usd 0, with both key variables set and the provider URL on a listener that accepts no connection"
    requirement: CI-04
    verification:
      - kind: e2e
        ref: "python/tests/test_e2e_recipe_replay.py#test_skeleton_read_only_replays_a_scripted_recording_with_a_key_present_and_no_connection"
        status: pass
    human_judgment: false
  - id: D2
    description: "just skeleton read_only over an empty replay cache records every case as cache_miss; a missing replay directory stops the Api naming Llm:Cache:Directory; no listener connection in either"
    requirement: CI-04
    verification:
      - kind: e2e
        ref: "python/tests/test_e2e_recipe_replay.py#test_skeleton_read_only_over_an_empty_cache_misses_every_case_and_reaches_no_provider"
        status: pass
      - kind: e2e
        ref: "python/tests/test_e2e_recipe_replay.py#test_skeleton_read_only_with_a_missing_replay_directory_stops_the_api_naming_the_setting"
        status: pass
    human_judgment: false
  - id: D3
    description: "just dev-split 2.50 read_only and just decisions 1.00 read_only over an empty replay cache log model gateway: replay-only, record all 54 dev cases and all 8 decision cases as cache_miss at zero spend, and reach no provider"
    requirement: CI-04
    verification:
      - kind: e2e
        ref: "python/tests/test_e2e_recipe_replay.py#test_dev_split_read_only_over_an_empty_cache_misses_all_54_cases_and_reaches_no_provider"
        status: pass
      - kind: e2e
        ref: "python/tests/test_e2e_recipe_replay.py#test_decisions_read_only_over_an_empty_cache_misses_every_case_and_reaches_no_provider"
        status: pass
    human_judgment: false
  - id: D4
    description: "On the decision route a replay host with both key settings present answers a request with no fixture as cache_miss with no decision, and a provider listener accepts zero connections"
    requirement: CI-04
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Api.Tests/ReplayModeTests.cs#A_decision_whose_first_model_step_has_no_fixture_is_a_cache_miss_with_no_decision_and_no_connection_with_a_key_present"
        status: pass
    human_judgment: false
  - id: D5
    description: "The paid modes (read_write, refresh, off) keep _with-provider-key, the key check and their caps; the docs and justfile comments no longer say the key must be present for read_only"
    requirement: CI-04
    verification:
      - kind: unit
        ref: "python/tests/test_repo_layout.py#test_read_only_needs_no_key_and_every_other_mode_keeps_the_key_check_and_the_cap"
        status: pass
      - kind: unit
        ref: "python/tests/test_repo_layout.py#test_docs_say_read_only_needs_no_provider_key"
        status: pass
      - kind: other
        ref: "just check (exit 0)"
        status: pass
    human_judgment: false

duration: about 15 min (start time was not recorded; estimated from commit times)
completed: 2026-11-29
---

# Phase 6 Plan 19: the read_only modes of skeleton, dev-split and decisions need no key Summary

**`just skeleton`, `just dev-split` and `just decisions` in read_only now skip the key wrapper and the key check and run the Api (and Tools host) in replay-only mode with both key variables unset, proven end to end with a key present and a provider listener that accepts zero connections; every other mode keeps its key check and cap.**

## Performance

- **Duration:** about 15 min (start time was not recorded)
- **Completed:** 2026-11-29
- **Tasks:** 3 (one tracer, two auto)
- **Files:** 6 (1 created, 5 modified); about 670 lines added, 52 removed

## Accomplishments

- Task 1 (tracer): `skeleton` is a script recipe that execs `_skeleton-run` directly for read_only and through `_with-provider-key` for every other mode. In `_skeleton-run` the key check runs only outside read_only; read_only sets `key_env` to `env -u CARIMBO_ANTHROPIC_API_KEY -u ANTHROPIC_API_KEY`, `replay_env` to `Llm__Replay=true` and `cache_dir` to `${CARIMBO_REPLAY_CACHE_DIR:-${PWD}/.cache/llm}`, and exits 2 unless the Api logs `model gateway: replay-only`. `test_e2e_recipe_replay.py` records the three skeleton cases on the scripted host into a temporary cache, then runs `just skeleton 1.00 2 read_only` over it with both key variables set to a non-key string and `Llm__Anthropic__BaseUrl` on a test-owned listener: five answered attempts, all cache hits with http_attempts 0, spent_usd 0, zero listener connections. An empty cache gives cache_miss for every case; a missing directory stops the Api naming `Llm:Cache:Directory`.
- Task 2: the same shape for `dev-split` and `decisions` (the Tools host also starts under `key_env`). `ReplayModeTests` gains the decision-route test (no fixture for the first model step: `infrastructure_failure`, kind `cache_miss`, no decision, one step, listener not pending, replay-only logged). The recipe-level tests run both recipes over an empty replay cache: 54 dev cases and 8 decision cases all `cache_miss`, spent_usd 0, no provider connection.
- Task 3: `test_repo_layout.py` pins the new directory shape (`cache_dir="${PWD}/.cache/llm"` once, `Llm__Cache__Directory="${cache_dir}"` once, the CARIMBO_REPLAY_CACHE_DIR override) and adds a test that the read_only branch of each public recipe never names `_with-provider-key`, that the wrapper call follows the branch, and that each run recipe's read_only branch holds `env -u ...`, `Llm__Replay=true` and the override while the key check, the replay-only refusal and `--max-cost-usd {{ max_cost }}` stay. AGENTS.md, README.md and the justfile comments say read_only needs no key and document CARIMBO_REPLAY_CACHE_DIR.

## Task Commits

1. **Task 1 (tracer): skeleton read_only keyless, proven with a key present** - `02d584c` (feat)
2. **Task 2: dev-split and decisions read_only keyless, and the decision-route proof** - `db7a615` (feat)
3. **Task 3: layout tests and docs follow the recipes** - `903ac86` (test)

**Plan metadata:** the docs commit that carries this SUMMARY, STATE.md and ROADMAP.md.

## Files Created/Modified

- `justfile` - the three public recipes branch on read_only; the three run recipes pick key_env, replay_env and cache_dir and require the replay-only log line in read_only
- `python/tests/test_e2e_recipe_replay.py` - recipe-level D-12 proofs (skeleton replay, empty-cache misses for skeleton, dev-split and decisions, missing directory), listener with zero connections, runs cleanup, `.cache` snapshot
- `dotnet/tests/Carimbo.Api.Tests/ReplayModeTests.cs` - decision-route cache_miss and zero-connection test
- `python/tests/test_repo_layout.py` - the pinned-directory tests, the new read_only/paid-mode test and a docs test
- `AGENTS.md`, `README.md` - read_only needs no provider key; CARIMBO_REPLAY_CACHE_DIR

## Decisions Made

See key-decisions above. They implement CONTEXT D-12 as the user decided on 2026-11-13; no new DECISIONS.md entry (D-53 records the implemented behaviour, per plan 06-03).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Reworded a `_eval-run` comment so the docs grep is clean**
- **Found during:** Task 3
- **Issue:** the plan's third check greps AGENTS.md, README.md and the justfile for `key must (still )?be present`; the untouched `_eval-run` recipe has a comment `# 1. The provider key must be present` (the paid recipe's key check), which matched.
- **Fix:** the comment now reads `A provider key is required here`. The recipe's behaviour is unchanged.
- **Files modified:** justfile
- **Verification:** the grep finds nothing; `test_docs_say_read_only_needs_no_provider_key` passes
- **Committed in:** `903ac86`

---

**Total deviations:** 1 auto-fixed (1 blocking)
**Impact on plan:** a comment only. The test names `test_read_only_needs_no_key_and_every_other_mode_keeps_the_key_check_and_the_cap` and `test_docs_say_read_only_needs_no_provider_key`, the missing-directory e2e and the `.cache` snapshot guard are additions beyond the listed behaviours, in the plan's spirit (T-06-54, T-06-55).

## Issues Encountered

- A paid mode with the key unset was not exercised by hand: the `_with-provider-key` fallback runs `secretspec run`, which could fetch a real key and start a live paid run. Those modes are covered by the layout test only (the wrapper call, the key check and the cap are still in the recipes) and were not changed in behaviour.
- The Task 1 commit holds a justfile with only the skeleton change (and Task 2 the rest), so `test_repo_layout.py` was red between `02d584c` and `903ac86`; the branch is green at `903ac86` and `just check` passed there.
- The recipe e2e tests bind the fixed ports 5080 and 5090 the recipes use, so they must not run while another Api is up; they run serially, as pytest does here.

## Known Stubs

None.

## Threat Flags

None beyond the plan's register. T-06-53 (key on the read_only path): `env -u` on the Api, the Tools host and the client, `Llm__Replay=true` with the replay-only log check, recipe e2e with both key variables set and zero listener connections, decision-route Api test. T-06-54 (a paid mode losing its key check or cap): the layout test asserts the wrapper after the read_only branch, the `elif` key check and `--max-cost-usd {{ max_cost }}`. T-06-55 (tests polluting `.cache/llm`): tests use CARIMBO_REPLAY_CACHE_DIR temporary directories and compare a snapshot of `.cache` before and after. No package was added (T-06-SC).

## Requirements

CI-04 is declared by other plans of this phase as well (`requirements.ready-ids` reports it blocked), so it stays unchecked in REQUIREMENTS.md until those plans finish.

## Next Phase Readiness

- No paid call was made and no key was read or printed: tests used the string `not-a-provider-key`. `just check` passed (exit 0): dotnet build, format and tests, py-check, schema, datagen, dataset and decision-case identity, the 33 e2e tests, docs and secrets.
- Plan 06-16's unseen-holdout check reads `.cache/llm`; these tests do not write it.

## Self-Check: PASSED

- Files found: `python/tests/test_e2e_recipe_replay.py`, `justfile`, `python/tests/test_repo_layout.py`, `dotnet/tests/Carimbo.Api.Tests/ReplayModeTests.cs`, `AGENTS.md`, `README.md`.
- Commits `02d584c`, `db7a615`, `903ac86` are ancestors of HEAD; `commits: 3` is measured from the ledger.
- Acceptance criteria re-run: `skeleton`, `dev-split` and `decisions` call `_with-provider-key` only after the read_only branch; each run recipe starts the Api under `env -u` with `Llm__Replay=true` in read_only and checks `model gateway: replay-only`; ReplayModeTests (21 tests) pass; the e2e module (5 tests) passes and `.cache` is unchanged; the layout and drift tests pass (50); the docs grep is clean; `just check` exits 0.
