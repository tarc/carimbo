---
phase: 10-pipeline-findings
plan: 01
subsystem: llm-gateway
tags: [anthropic, billing-evidence, cost-cap, dotnet, xunit]

requires:
  - phase: 02-extraction
    provides: AttemptCountingHandler and the WR-04 / WR-06 cost rule this plan refines
provides:
  - per-attempt billing evidence (LlmHttpAttemptEnd, LlmHttpAttempt) recorded by AttemptCountingHandler
  - LlmGatewayException.AttemptEvidence, ProvablyUnbilled and ProvablyUnbilledByStatus
  - 408 mapped to Timeout, 409 to ServerError; unused LlmFailureKind.NotConfigured deleted
  - order-free, sleep-free TracingGatewayTests
affects: [10-07 (carries ProvablyUnbilled to the wire), LlmSpike probes (still read HttpStatus and HttpAttempts)]

plan_head_before: 84cf8f4fbf0d5ee62631c0a3b6b9bf2fa194bdeb
plan_head_after: cb6ed2e2b8d0dd4bc9dc6b57282b47f93381ded2

actuals:
  tokens: 9400
  tasks: 2
  commits: 3

tech-stack:
  added: []
  patterns:
    - "Evidence over inference: classify a failed call from how each HTTP attempt ended, never from the last status alone"
    - "A scripted transport failure is a ScriptStep with Throw set; no sockets needed"

key-files:
  created: []
  modified:
    - dotnet/src/Carimbo.Llm/LlmContracts.cs
    - dotnet/src/Carimbo.Llm/AnthropicLlmGateway.cs
    - dotnet/tests/Carimbo.Llm.Tests/AnthropicGatewayTests.cs
    - dotnet/tests/Carimbo.Llm.Tests/TracingGatewayTests.cs

key-decisions:
  - "NotSent only for HttpRequestError NameResolutionError, ConnectionError, SecureConnectionError and ProxyTunnelError; every other exception stays MaybeSent, and socket error codes are never inspected (D-01, Research R3)"
  - "No status of 500 or above is ever provably unbilled, 529 included: the provider documentation is silent (D-02)"
  - "An empty evidence list is never proof; an exception built without evidence keeps the old rule through ProvablyUnbilledByStatus (D-03)"
  - "Failure kinds stay labels: the cost rule keys on the evidence alone, and 408 stays unknown (D-16, D-62)"

requirements-completed: [DEBT-08, DEBT-12, DEBT-14]

coverage:
  - id: D1
    description: "AttemptCountingHandler records how every HTTP attempt ended and LlmGatewayException exposes AttemptEvidence and ProvablyUnbilled"
    requirement: DEBT-08
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Llm.Tests/AnthropicGatewayTests.cs#A_connection_refused_on_every_attempt_is_recorded_per_attempt_and_provably_unbilled"
        status: pass
    human_judgment: false
  - id: D2
    description: "The attempt-sequence matrix: refused then 400, lone 4xx boundary, 429 then 500s, response ended early, timeout, no-evidence and empty-evidence rows"
    requirement: DEBT-08
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Llm.Tests/AnthropicGatewayTests.cs (Two_refused_connections_then_a_400, A_lone_status_is_provably_unbilled_only_for_a_4xx_other_than_408_and_499, A_429_followed_by_two_500s, A_response_that_ends_early, A_timeout, An_exception_built_without_evidence, An_empty_evidence_list)"
        status: pass
    human_judgment: false
  - id: D3
    description: "408 classifies as Timeout and 409 as ServerError; the unused failure kind is deleted"
    requirement: DEBT-12
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Llm.Tests/AnthropicGatewayTests.cs#The_sdk_retries_transient_statuses_up_to_max_retries_and_never_retries_the_others"
        status: pass
    human_judgment: false
  - id: D4
    description: "TracingGatewayTests holds no sleep and finds each span by tag"
    requirement: DEBT-14
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Llm.Tests/TracingGatewayTests.cs"
        status: pass
    human_judgment: false

duration: 30min
completed: 2026-12-15
status: complete
---

# Phase 10 Plan 01: per-attempt billing evidence in Carimbo.Llm Summary

**The gateway now records how every HTTP attempt of a call ended (Responded, NotSent, MaybeSent) and `LlmGatewayException.ProvablyUnbilled` is true only when every attempt was never sent or got a 4xx other than 408 and 499.**

## Performance

- **Duration:** about 30 min
- **Completed:** 2026-12-15
- **Tasks:** 2 (one tracer, one TDD)
- **Files modified:** 4

## Commits

| Task | Commit | Message |
|------|--------|---------|
| 1 (tracer) | `6b74210` | feat(10-01): record per-attempt billing evidence in the Anthropic gateway |
| 2 RED | `e76923d` | test(10-01): attempt-sequence matrix, 408 and 409 kinds, order-free span tests |
| 2 GREEN | `cb6ed2e` | feat(10-01): map 408 to Timeout and 409 to ServerError, drop unused NotConfigured kind |

## Final names

- `LlmHttpAttemptEnd { Responded, NotSent, MaybeSent }` and `readonly record struct LlmHttpAttempt(LlmHttpAttemptEnd End, int? Status)` with `ProvablyUnbilled`, in `LlmContracts.cs`.
- `LlmGatewayException`: constructor parameter `attemptEvidence`, properties `AttemptEvidence` and `ProvablyUnbilled`, static `ProvablyUnbilledByStatus(int? httpStatus, int httpAttempts)`. `HttpStatus` and `HttpAttempts` are unchanged.
- `CallState.BeginAttempt()`, `EndAttempt(index, end, status)` and `Evidence` in `AnthropicLlmGateway.cs`; `Classify` passes `attemptEvidence: state.Evidence` at all four sites.
- Test harness: `ScriptStep` gained `Exception? Throw`; `RecordingHandler` throws it instead of answering.
- The AnthropicGatewayTests class runs 120 tests (theory rows counted) and all pass; the full `just dotnet-check` ran 2482 tests, none failing.

## TDD (Task 2)

- **RED:** `The_sdk_retries_transient_statuses_...` rows for 408 (expected Timeout, got BadRequest) and 409 (expected ServerError, got BadRequest) failed on the planned assertion; the rest of the matrix already passed because Task 1 implemented the evidence rule. Semantic assessment: the target tests ran and failed on the kind assertion for the intended reason, not a compile or fixture fault. The runner output is Microsoft.Testing.Platform console text, which `gsd_run check tdd-red-evidence` has no adapter for, so the machine classifier was not run and the evidence is the console log read by hand (kept untracked under `.gsd/tdd-evidence/10-01/`).
- **GREEN:** `KindOf` gained the 408 and 409 arms and `NotConfigured` was removed; all tests pass.
- **REFACTOR:** none.

## Deviations from Plan

None - plan executed exactly as written. Two small shape choices inside the plan's latitude: the throwing step is an optional `Throw` member on `ScriptStep` (the plan allowed either form), and the 408 and 409 theory-row change was committed in the RED test commit together with the matrix.

## Authentication Gates

None.

## Known Stubs

None.

## Threat Flags

None. No new endpoint, auth path or schema; T-10-01 and T-10-02 are mitigated by the matrix tests.

## Issues Encountered

None. `.gsd/tdd-evidence/` is self-ignoring and was left untracked-ignored. The frozen-evidence check (`git diff --quiet v1.0 -- data evals schema python/src/carimbo_models dotnet/src/Carimbo.Extraction/PromptCatalog.cs`) exits 0. The plan's `git diff --name-only a637094..HEAD` check lists the planning files other plan commits touched since that base; the code files this plan changed are exactly the four in `files_modified`.

## Next Phase Readiness

Plan 10-07 can read `LlmGatewayException.ProvablyUnbilled` to charge US$0 for provably unbilled failures. The paid probes in `dotnet/tools/LlmSpike` still read `HttpStatus` and `HttpAttempts` with the same meaning.

## Self-Check: PASSED

- Files modified exist; commits `6b74210`, `e76923d`, `cb6ed2e` are ancestors of HEAD.
- All task acceptance criteria re-run: NotConfigured count 0, 408 and 409 arms 1 each, Task.Delay 0, ResponseEnded 1, ProvablyUnbilled 9, ConnectionError 2, `attemptEvidence: state` 4, ConnectionRefused 1; `just dotnet-check` exits 0.
