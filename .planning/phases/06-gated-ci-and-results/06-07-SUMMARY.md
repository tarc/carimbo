---
phase: 06-gated-ci-and-results
plan: 07
subsystem: api
tags: [replay, response-cache, llm-gateway, aspnetcore, xunit]

requires:
  - phase: 06-gated-ci-and-results
    provides: "plan 06-02 effort override on the eval endpoint; plan 06-06 read_only serves stored refusals and truncations (D-54)"
provides:
  - "Llm:Replay mode on the Api composition root: ReplayOnlyLlmGateway, no provider key read"
  - "LlmCacheSettings.Locked and the 400 on any cache_mode other than the locked default"
  - "GET /eval/mode answering replay or live"
  - "ReplayModeTests: the D-12 proofs, including zero connections to a provider base URL with a key present"
affects: [06-08, 06-09, replay-client, ci-gate, results-table]

actuals:
  tokens: 4800
  tasks: 2
  commits: 2
plan_head_before: cdc47b926d250b01f6af50e7681f232029149fe3
plan_head_after: 7d802e265db893ac344924be7ed7829c7b85abcd

tech-stack:
  added: []
  patterns:
    - "A host mode that removes a capability by registering a gateway that cannot exercise it, instead of guarding the capability"
    - "Locked cache settings: the host default is the only mode a request may name"

key-files:
  created:
    - dotnet/src/Carimbo.Llm/ReplayOnlyLlmGateway.cs
    - dotnet/tests/Carimbo.Api.Tests/ReplayModeTests.cs
  modified:
    - dotnet/src/Carimbo.Llm/LlmContracts.cs
    - dotnet/src/Carimbo.Api/Program.cs
    - dotnet/src/Carimbo.Api/EvalEndpoint.cs

key-decisions:
  - "Replay checks run in a fixed order (host-registered gateway, environment, mode, directory set, directory exists) so each startup refusal names exactly one setting"
  - "Llm:Cache:Mode unset or read_only is accepted in replay; off, read_write and refresh are startup errors, not silently overridden"
  - "The locked check in CheckCacheMode compares against the settings' DefaultMode rather than hard-coding read_only, and sits before the 'needs a cache' check"

patterns-established:
  - "ResolveReplayCache never creates the fixtures directory: a missing path is a wrong path, not an empty fixture set"

requirements-completed: [CI-02, CI-04]

coverage:
  - id: D1
    description: "With Llm:Replay true the Api registers ReplayOnlyLlmGateway, logs the replay-only line, never resolves a provider key and serves recorded answers (refusals included) from Llm:Cache:Directory in read_only"
    requirement: CI-04
    verification:
      - kind: integration
        ref: "dotnet/tests/Carimbo.Api.Tests/ReplayModeTests.cs#A_recorded_answer_is_replayed_with_the_same_outcome_and_no_provider_attempt"
        status: pass
      - kind: integration
        ref: "dotnet/tests/Carimbo.Api.Tests/ReplayModeTests.cs#A_refusal_recorded_in_read_write_is_replayed_as_refused_with_the_same_stop_detail"
        status: pass
    human_judgment: false
  - id: D2
    description: "A request with no fixture is a cache_miss infrastructure_failure and a loopback listener set as the provider base URL accepts zero connections, with both provider key settings present"
    requirement: CI-04
    verification:
      - kind: integration
        ref: "dotnet/tests/Carimbo.Api.Tests/ReplayModeTests.cs#A_missing_fixture_is_a_cache_miss_and_no_connection_reaches_the_provider_with_a_key_present"
        status: pass
    human_judgment: false
  - id: D3
    description: "overrides.cache_mode read_write, refresh or off is a 400 keyed overrides.cache_mode on the extraction and decision routes; read_only and absent are accepted"
    requirement: CI-04
    verification:
      - kind: integration
        ref: "dotnet/tests/Carimbo.Api.Tests/ReplayModeTests.cs#A_cache_mode_other_than_read_only_is_a_400_on_the_extraction_route"
        status: pass
      - kind: integration
        ref: "dotnet/tests/Carimbo.Api.Tests/ReplayModeTests.cs#A_cache_mode_other_than_read_only_is_a_400_on_the_decision_route"
        status: pass
      - kind: integration
        ref: "dotnet/tests/Carimbo.Api.Tests/ReplayModeTests.cs#Read_only_and_an_absent_cache_mode_are_accepted_on_both_routes"
        status: pass
    human_judgment: false
  - id: D4
    description: "Replay refuses to start with a host-registered gateway, an unset or missing cache directory, a cache mode other than read_only, or outside Development and Eval, and creates no directory"
    requirement: CI-02
    verification:
      - kind: integration
        ref: "dotnet/tests/Carimbo.Api.Tests/ReplayModeTests.cs#Replay_with_a_host_registered_gateway_fails_startup"
        status: pass
      - kind: integration
        ref: "dotnet/tests/Carimbo.Api.Tests/ReplayModeTests.cs#Replay_with_no_cache_directory_fails_startup_and_creates_nothing"
        status: pass
      - kind: integration
        ref: "dotnet/tests/Carimbo.Api.Tests/ReplayModeTests.cs#Replay_with_a_cache_directory_that_does_not_exist_fails_startup_and_does_not_create_it"
        status: pass
      - kind: integration
        ref: "dotnet/tests/Carimbo.Api.Tests/ReplayModeTests.cs#Replay_with_a_cache_mode_other_than_read_only_fails_startup"
        status: pass
      - kind: integration
        ref: "dotnet/tests/Carimbo.Api.Tests/ReplayModeTests.cs#Replay_outside_development_and_eval_fails_startup"
        status: pass
    human_judgment: false
  - id: D5
    description: "GET /eval/mode answers {\"mode\":\"replay\"} on a replay host and {\"mode\":\"live\"} otherwise"
    requirement: CI-02
    verification:
      - kind: integration
        ref: "dotnet/tests/Carimbo.Api.Tests/ReplayModeTests.cs#The_mode_endpoint_says_replay_on_a_replay_host_and_live_otherwise"
        status: pass
    human_judgment: false

duration: 30min
completed: 2026-11-28
status: complete
---

# Phase 6 Plan 07: a replay-only Api that cannot call the provider Summary

**`Llm:Replay` turns the Api into a host with a gateway that throws cache_miss, a locked read_only cache over an existing fixtures directory, no provider key read, and a `GET /eval/mode` the client can check, proven by a zero-connection test with both key settings present.**

## Performance

- **Duration:** about 30 min (start time was not recorded; estimated from the session)
- **Completed:** 2026-11-28
- **Tasks:** 2
- **Files modified:** 5 (2 created, 3 modified)

## Accomplishments

- `ReplayOnlyLlmGateway` holds no client and no key. The cache decorator answers first, so reaching the gateway means a miss, which surfaces as the typed `cache_miss` infrastructure failure.
- `Program.cs` reads `Llm:Replay` once. The replay branch of `RegisterAnthropicGatewayWhenUnclaimed` returns before `ProviderKey.Resolve` and logs `model gateway: replay-only (no provider key is read)`; `ResolveCache` returns `LlmCacheSettings(path, ReadOnly, Locked: true)` and logs `response cache: read_only at <path> (replay)`. `DecorateGateway` is unchanged, so cost accounting, cache and tracing wrap the replay gateway like any other.
- `CheckCacheMode` rejects any mode other than the locked default with a 400 keyed `overrides.cache_mode`; both eval routes share it, so the decision route needed no edit.
- `GET /eval/mode` is mapped next to `/healthz` in every environment.
- A refusal recorded in read_write replays as `refused` with the same failure (kind and message `policy`), relying on plan 06-06's rule that read_only serves any stored answer.

## Task Commits

TDD cycle for the tracer (Task 1); Task 2's behaviours were written in the same RED commit (see Deviations).

1. **Task 1 RED: failing replay-mode tests** - `488a50a` (test)
2. **Task 1 GREEN: replay-only Api** - `7d802e2` (feat)
3. **Task 2: D-12 proofs** - covered by `488a50a` and `7d802e2`, verified with `just dotnet-check` (no separate commit)

**Plan metadata:** the docs commit that carries this file.

## TDD Gate Compliance

- **RED:** `dotnet test --project tests/Carimbo.Api.Tests -- --filter-class Carimbo.Api.Tests.ReplayModeTests` ran 20 tests: 18 failed, 2 passed. The failures were on the planned assertions: the 400 cases saw `OK` instead of `BadRequest`, the refusal replay saw `infrastructure_failure` instead of `refused`, the startup refusals saw "No exception was thrown", the mode endpoint saw `NotFound`, and the log assertions did not find the replay lines. The zero-connection test, with the dummy key present and no replay branch, registered the real Anthropic gateway, which dialled the listener and hung until the request was cancelled (3m23s run); that is the planned behaviour being violated, reported as an exception rather than an assertion. The two passing tests (explicit `read_only` accepted, and the accept-both-routes test) hold in both modes. Semantic assessment: every failure traces to the absence of `Llm:Replay`, none to a compile, fixture or discovery fault. `gsd_run check tdd-red-evidence` was not run: xUnit v3 on Microsoft.Testing.Platform output is not one of the supported report formats (TAP, JUnit XML, swift-testing, unittest, go test) and `workflow.tdd_mode` is not set in `.planning/config.json`.
- **GREEN:** the same filter ran 20 passed, 0 failed in 1.4s.
- **REFACTOR:** none needed.

## Files Created/Modified

- `dotnet/src/Carimbo.Llm/ReplayOnlyLlmGateway.cs` - the gateway that cannot reach a provider
- `dotnet/src/Carimbo.Llm/LlmContracts.cs` - `LlmCacheSettings` gains `bool Locked = false`
- `dotnet/src/Carimbo.Api/Program.cs` - `Llm:Replay` branch, `ResolveReplayCache`, `/eval/mode`
- `dotnet/src/Carimbo.Api/EvalEndpoint.cs` - `CheckCacheMode` honours a locked cache
- `dotnet/tests/Carimbo.Api.Tests/ReplayModeTests.cs` - 20 test cases (theories expanded) for D-11, D-12, D-13

## Decisions Made

- Startup refusals run in a fixed order so each names one setting: host-registered gateway, environment, mode, directory unset, directory missing. The mode check precedes the directory check so a test can prove no directory is created without first creating one.
- In replay, `Llm:Cache:Mode` `off` is a startup error rather than being treated as "no cache": replay with no cache would have no fixtures to serve.
- The lock compares against `DefaultMode`, so the rule stays correct if a future locked host used another mode.

## Deviations from Plan

### Process

**1. Task 2 has no commit of its own**
- **Found during:** Task 1 RED
- **Issue:** the plan splits the behaviours across two tasks, but Task 2's tests (zero connections, locked mode on both routes, five startup refusals) are specified fully up front and share one test file with Task 1. Writing them in Task 1's RED commit let the whole behaviour set drive the implementation.
- **Fix:** one RED commit holds both tasks' tests, one GREEN commit holds the implementation including every startup check, so Task 2 reduced to its verification step (`just dotnet-check`, passing). The plan allowed this ("otherwise this task changes tests only").
- **Impact:** 2 commits instead of 3 or 4; the TDD gate sequence is intact.

---

**Total deviations:** 0 auto-fixed code deviations, 1 process note above.
**Impact on plan:** none on behaviour or scope.

## Issues Encountered

- The first run of the RED tests took 3m23s because the zero-connection test dialled a listener nobody serviced; that is the expected pre-implementation behaviour, and the GREEN run takes 1.4s.

## Threat Surface

T-06-12 (key on the replay path), T-06-13 (cache-mode override) and T-06-14 (replay reported as live) are mitigated as planned: the replay branch registers its gateway before `ProviderKey.Resolve`, the 400 covers both routes, every replayed attempt reports cache `hit` with `http_attempts` 0, and `/eval/mode` is there for the client in plan 06-08. T-06-15 stays accepted. No new surface beyond `GET /eval/mode`, which reveals only whether the host replays. No stubs.

## User Setup Required

None - no external service configuration required. No live paid model call was made and no provider key was set or printed.

## Next Phase Readiness

- Plans 06-08 and later can start the real Api with `Llm:Replay=true` and `Llm:Cache:Directory` pointing at committed fixtures and check `GET /eval/mode` before trusting a replayed table.
- `just dotnet-check` passes (2252 tests). Python was not touched.

## Self-Check: PASSED

- Files found: ReplayOnlyLlmGateway.cs, ReplayModeTests.cs, Program.cs, EvalEndpoint.cs, LlmContracts.cs.
- Commits found as ancestors of HEAD: 488a50a, 7d802e2.

---
*Phase: 06-gated-ci-and-results*
*Completed: 2026-11-28*
