---
phase: 11-agent-findings-and-closeout
plan: 05
subsystem: testing
tags: [xunit, test-hygiene, agent, tracing, prompt-pins]
requires: []
provides:
  - race-free unreachable-host test (bound, non-listening reserved port)
  - per-shape message fragments for the malformed tool conversation theory
  - asserted ASP.NET Core server span in the tracing no-content test
  - two renamed tests (IN-07, IN-12) and two pinned prompt rule phrases (IN-08)
affects: [11-09]
tech-stack:
  added: []
  patterns: ["reserve a port with a bound, never-listening socket", "theory rows carry the expected message fragment"]
key-files:
  created: []
  modified:
    - dotnet/tests/Carimbo.Agent.Tests/AgentTerminalStateTests.cs
    - dotnet/tests/Carimbo.Llm.Tests/AnthropicGatewayTests.cs
    - dotnet/tests/Carimbo.Api.Tests/DecisionTracingTests.cs
    - dotnet/tests/Carimbo.Domain.Tests/DecisionSchemaTests.cs
    - dotnet/tests/Carimbo.Decisions.Tests/AgentPromptTests.cs
    - dotnet/src/Carimbo.Api/Program.cs
key-decisions:
  - "Tracing item kept the assertion branch: the server span is asserted after a bounded 2 s wait, and passed five consecutive runs, so the comment's claim stays"
requirements-completed: [DEBT-15]
plan_head_before: a170cc55563ac7cda011f38185400f881c8b7a27
plan_head_after: 6a20a3870d7a7b9160c7e9cb6dcdd8d6914b5642
commits: 2
actuals:
  tokens: 4000
  tasks: 2
  commits: 2
duration: 20 min
completed: 2026-12-16
status: complete
---

# Phase 11 Plan 05: tests that check what their names and comments say Summary

Three fragile test structures of Phase 3.1 IN-11 are settled, two test names (IN-07, IN-12) now match what they check, two prompt-test words (IN-08) became rule phrases, and the IN-01 comment sits on the code it describes. No production behaviour changed and the agent prompt and its pins are untouched.

## Accomplishments

- **Port (IN-11):** `ReservePort(out int port)` binds a `Socket` to `127.0.0.1:0` and never listens; the unreachable-host test holds it for its whole body and still sees `transport_error` (connection refused, not a 30 s timeout). `TcpListener` is gone from the file.
- **Switch (IN-11):** `A_malformed_tool_conversation_is_refused_before_any_request(string shape, string expectedFragment)` has an explicit `"tool-use-input-not-json"` arm, a `_ => throw new ArgumentOutOfRangeException(nameof(shape), ...)` default and asserts the fragment in the `ArgumentException` message.
- **Tracing (IN-11):** the test waits up to 2 s (50 ms steps, `TestContext.Current.CancellationToken`) for a `Microsoft.AspNetCore*` activity of the trace and asserts it before the content loop. Branch taken: **assertion kept** (not the fallback of dropping the claim). Five consecutive runs of `DecisionTracingTests` all passed (5/5 tests each).
- **Renames:** `The_decision_agent_exposes_only_DecideAsync_and_only_the_four_read_only_tools_are_offered` (IN-12) and `Every_property_of_the_root_and_EvidenceItem_has_a_description` (IN-07); bodies unchanged.
- **Prompt phrases (IN-08):** `AgentPromptTests` now requires `any finding with severity warning, escalate with cause policy_warning` and `approve and reject use cause none`, both verbatim in the committed agent-001 text.
- **Comment (IN-01):** the repair-budget ceiling comment moved from above `DefaultTimeoutSeconds` to directly above the `Extraction:MaxRepairs` validation in `Carimbo.Api/Program.cs`.

### Fragment chosen per shape

| Shape | Fragment |
|-------|----------|
| schema-additional-properties | `tool 'bad_tool' has the member 'additionalProperties'` |
| schema-dollar-schema | `tool 'bad_tool' has the member '$schema'` |
| schema-description | `tool 'bad_tool' has the member 'description'` |
| schema-not-an-object | `tool 'bad_tool' is not a JSON object` |
| schema-not-json | `tool 'bad_tool' is not valid JSON` |
| schema-type-array, schema-without-type | `tool 'bad_tool' must have type` |
| duplicate-tool-names | `Tool 'get_policy' is listed more than once` |
| assistant-only-empty-text-block | `FollowUps turn 0 has blocks but none can be sent` |
| results-after-turn-without-tool-use | `FollowUps turn 1 must answer exactly the 0 tool_use` |
| tool-use-without-results, results-with-different-id, results-extra | `FollowUps turn 1 must answer exactly the 1 tool_use` |
| results-missing-one, results-reordered | `FollowUps turn 1 must answer exactly the 2 tool_use` |
| tool-results-on-assistant-turn | `FollowUps turn 0 is an assistant turn and cannot carry tool results` |
| blocks-on-user-turn | `FollowUps turn 1 is a user turn and cannot carry assistant blocks` |
| tool-use-input-not-an-object | `FollowUps turn 0 tool call 1 input is not a JSON object` |
| tool-use-input-not-json | `FollowUps turn 0 tool call 1 input is not valid JSON` |

## Task Commits

1. Task 1 (tracer): `2e110b8` test(11-05): settle the three fragile structures of IN-11 and rename the IN-12 test
2. Task 2: `6a20a38` test(11-05): rename the IN-07 test, pin the IN-08 rule phrases and move the IN-01 comment

## Verification

- `AgentTerminalStateTests` 62/62, `AnthropicGatewayTests` (Llm.Tests) 132/132, `DecisionTracingTests` 5 runs x 5/5, `AgentPromptTests` via `just dotnet-check`.
- `devenv shell -- just dotnet-check` exit 0 (2593 tests, 0 failed, warnings as errors, format verified).
- All acceptance criteria of both tasks re-checked: `TcpListener` outside comments 0, old names 0, new names present, `"tool-use-input-not-json" =>` and `nameof(shape)` present, `Microsoft.AspNetCore` present in the tracing test, `AgentPromptCatalog.cs` identical to `25e28ef`, pin `6264c308...` still in the test, IN-01 comment above the `MaxRepairs` check and gone from `DefaultTimeoutSeconds`.

## Deviations from Plan

None - plan executed exactly as written.

## Known Stubs

None.

## Threat Flags

None.

## Self-Check: PASSED

- Modified files exist; commits `2e110b8` and `6a20a38` are ancestors of HEAD; `commits: 2` measured from the plan ledger.
