---
phase: 11-agent-findings-and-closeout
plan: 09
subsystem: testing
tags: [xunit, test-hygiene, shared-fixtures, scripted-model, in-process-host]
requires: [11-01, 11-05]
provides:
  - one copy of the scripted-model fixtures (dotnet/tests/Shared/Scripts.cs)
  - one in-process Tools host for the Agent and Api tests (dotnet/tests/Shared/InProcessToolsHost.cs)
affects: [11-10]
tech-stack:
  added: []
  patterns: ["partial class split: shared Scripts plus an Agent-only part for Never()", "linked shared test files with a global Using"]
key-files:
  created:
    - dotnet/tests/Shared/Scripts.cs
    - dotnet/tests/Shared/InProcessToolsHost.cs
    - dotnet/tests/Carimbo.Agent.Tests/AgentScripts.cs
  modified:
    - dotnet/tests/Carimbo.Agent.Tests/Carimbo.Agent.Tests.csproj
    - dotnet/tests/Carimbo.Agent.Tests/AgentTestSupport.cs
    - dotnet/tests/Carimbo.Api.Tests/Carimbo.Api.Tests.csproj
    - dotnet/tests/Carimbo.Api.Tests/DecisionEndpointTests.cs
    - dotnet/tests/Carimbo.Api.Tests/DecisionGoldenResponseTests.cs
    - dotnet/tests/Carimbo.Api.Tests/DecisionTracingTests.cs
    - dotnet/tests/Carimbo.Api.Tests/PricingVersionReplayTests.cs
    - dotnet/tests/Carimbo.Api.Tests/ReplayModeTests.cs
key-decisions:
  - "The shared host passes TestContext.Current.CancellationToken to StartAsync and StopAsync (the union of the two copies); values of every scripted fixture moved verbatim"
requirements-completed: [DEBT-15]
plan_head_before: c2a1c5005b7b24c84d58be0ba58d9bc1cafeb53d
plan_head_after: 29275eb50fd7d5415fff83a37069d645ac82aea7
commits: 2
actuals:
  tokens: 14000
  tasks: 2
  commits: 2
duration: 12 min
completed: 2026-12-16
status: complete
---

# Phase 11 Plan 09: the scripted fixtures and the in-process Tools host in the shared folder Summary

The scripted `Approve()` decision, the tool-call fixtures and the in-process Tools host now exist once in `dotnet/tests/Shared/`, linked into Carimbo.Agent.Tests and Carimbo.Api.Tests, with every golden response byte-identical.

## Accomplishments

- Task 1 (tracer, 44e075b): created `Shared/Scripts.cs` (partial `Scripts` with `Usage`, `Call`, `FourCalls`, `ToolUse`, two `Answer`, `Approve`, `Of`, `Json`) and `Shared/InProcessToolsHost.cs`; `Agent.Tests/AgentScripts.cs` holds the Agent-only `Scripts.Never()` part (returns the Agent-only `ScriptedGateway`). `AgentTestSupport.cs` keeps `ScriptedGateway`, `RecordingToolbox` and `FakeToolbox`. 133 Agent tests pass.
- Task 2 (29275eb): Api.Tests links `Repo.cs`, `Scripts.cs` and `InProcessToolsHost.cs` with the `Carimbo.Tests.Shared` global Using; the nested `InProcessTools` and the helper copies in `DecisionEndpointTests.cs` are gone, and every reference in five test files is repointed to `Scripts.<name>` / `InProcessToolsHost`. `DecisionHost`, `StepOf`, `Dc001Model`, `DecisionBody`, `Route`, `EvalEndpointTests.FindRepoRoot()` and `EvalEndpointTests.ScriptedGateway` stay. No project was added to `Carimbo.slnx`.

## Verification results

- `dotnet test --project tests/Carimbo.Agent.Tests`: 133 passed, 0 failed.
- `dotnet test --project tests/Carimbo.Api.Tests`: 389 passed, 0 failed (compare-mode golden classes included).
- `git diff --quiet -- data/contract`: exit 0 (golden responses unchanged).
- `pytest python/tests/test_e2e_decisions.py -q -m e2e`: 7 passed.
- `just dotnet-check`: exit 0, 2593 tests passed, 0 failed.
- Acceptance greps: Agent support file 0 leftover copies, csproj link counts 1 and 1, `ScriptedGateway` kept (1); Api copies 0, stale `DecisionEndpointTests.` qualifiers 0, `FindRepoRoot` in EvalEndpointTests 2, `Carimbo.Tests` in the slnx 0.

## Deviations from Plan

None - plan executed exactly as written. Beyond the plan's file list, the only extra edit was removing now-unused `using` lines from `AgentTestSupport.cs` and `DecisionEndpointTests.cs` (same files, no behavior change). No file outside the plan's list needed an edit.

## Known Stubs

None.

## Threat Flags

None.

## Self-Check: PASSED

- Shared/Scripts.cs, Shared/InProcessToolsHost.cs and Agent.Tests/AgentScripts.cs exist.
- Commits 44e075b and 29275eb are on the phase branch.
