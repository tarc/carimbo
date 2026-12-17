---
phase: 11-agent-findings-and-closeout
plan: 03
subsystem: domain
tags: [wire, enum, span-tags, golden, xunit]

requires:
  - phase: 03.1
    provides: the finding IN-04 (three spellings of one enum vocabulary)
provides:
  - Wire.EnumName<T>, the one public enum wire-name function, next to Wire.EnumNames
  - an agreement test over every public enum of five assemblies against Wire.Options
affects: [11-closeout (DEBT-15 ledger row IN-04)]

actuals:
  tokens: 6000
  tasks: 2
  commits: 3
plan_head_before: 02a3c2f7015c8988571c41b477270eaf441af942
plan_head_after: 091f110c537de681b69aab0176d511629758e2f2

tech-stack:
  added: []
  patterns:
    - "Enum wire names come from Wire.EnumName; the per-type name table is a ConcurrentDictionary filled on first use, never a static initializer that can throw"

key-files:
  created:
    - dotnet/tests/Carimbo.Domain.Tests/WireEnumNameTests.cs
    - dotnet/tests/Carimbo.Agent.Tests/WireEnumNameAgreementTests.cs
  modified:
    - dotnet/src/Carimbo.Domain/Wire.cs
    - dotnet/src/Carimbo.Api/DecisionEndpoint.cs
    - dotnet/src/Carimbo.Api/EvalEndpoint.cs
    - dotnet/src/Carimbo.Agent/AgentContract.cs
    - dotnet/src/Carimbo.Agent/AgentTelemetry.cs
    - dotnet/src/Carimbo.Agent/AgentRunner.cs
    - dotnet/tools/DecisionCases/Program.cs

key-decisions:
  - "Wire.EnumName reads a per-type Dictionary<T,string> built from Enum.GetValues<T>() zipped with EnumNames, cached in a ConcurrentDictionary<Type, object> so a flags or aliased enum raises EnumNames' InvalidOperationException and not a TypeInitializationException"
  - "The agreement test discovers the public enums by reflection over Domain, Agent, Extraction, Validation and Llm and asserts at least 16, so a new enum is covered without a test edit"

requirements-completed: [DEBT-15]

duration: 20min
completed: 2026-12-16
status: complete
---

# Phase 11 Plan 03: one enum wire-name function, `Wire.EnumName<T>` Summary

**`Wire.EnumName<T>` now spells every Domain-reachable enum value as the strict converter does, and eleven production sites use it, with the golden responses and generated decision cases byte-identical.**

## Performance

- **Duration:** about 20 min
- **Tasks:** 2 of 2 (tracer plus one auto task)
- **Files:** 2 created, 7 modified

## Accomplishments

- IN-04: `Wire.EnumName<T>(T value) where T : struct, Enum` is public next to `EnumNames`. It returns the entry of the same table the converter and the schema use, throws `ArgumentOutOfRangeException` for an undefined value and `InvalidOperationException` for a `[Flags]` or aliased enum.
- Tests: four unit tests in `WireEnumNameTests` (defined value, undefined value, aliased enum, flags enum) and the reflection-driven `WireEnumNameAgreementTests` (at least 16 public enums, `EnumName` equals the `Wire.Options` serialization for every defined value).
- Sites moved to `Wire.EnumName` (11 in production, 3 in the generator):
  - `DecisionEndpoint.cs`: status, decided_by (the private `Snake<T>` helper deleted) and cache status.
  - `AgentContract.cs`: outcome and cause in the violation message (private `WireName` deleted).
  - `AgentTelemetry.cs`: status, outcome, cause, decided_by and error-type tags (internal `WireName` deleted).
  - `AgentRunner.cs`: the `LlmFailureKind` of a gateway failure (hand-rolled `SnakeCase` deleted, and the unused `System.Text` using).
  - `EvalEndpoint.cs`: barcode status, finding severity, attempt kind, cache status, stop reason and failure kind.
  - `tools/DecisionCases/Program.cs`: finding severity, outcome and cause.
- Sites left, for the IN-04 ledger row:
  - `Carimbo.Llm/Cache/LlmCacheStore.cs` and `Carimbo.Llm/Telemetry/TracingLlmGateway.cs`: `Carimbo.Llm` has no Domain reference, and the cache-entry field must not move. Both still spell the value through the same naming policy, and the agreement test covers `LlmCacheStatus`, `LlmStopReason` and `LlmFailureKind` against `Wire.Options`.
  - `LlmEfforts.ToWire` and `LlmCacheModes.ToWire`: hand-written vocabularies feeding cache keys and `cache_mode` (effort `XHigh` is `xhigh` there, `x_high` under `Wire.Options`), not enum wire names in the D-02 sense.
  - Test helpers that serialize through `Wire.Options` (`AgentTerminalStateTests`, `DecisionDatasetTests`, `DecisionCaseTests`): kept as the independent oracle.

## TDD Gate Compliance

- **RED** (`fbcd6ef`): the tests plus a compile-only `EnumName` stub returning `value.ToString()`. All four `WireEnumNameTests` and the agreement test failed on their planned assertions (`approve` vs `Approve`, no exception thrown for undefined, aliased and flags enums, strings differ); the count test passed, as it asserts only the enum census. Semantic assessment: the target tests executed and failed on the planned behaviour, not on build, load or fixture faults. MTP console output is not a format `check tdd-red-evidence` supports, so the classifier was not run and the assessment is by inspection.
- **GREEN** (`a85979a`): the real implementation and the decision endpoint move; 4/4, 2/2 and 73/73 target tests pass.
- **REFACTOR** (`091f110`): the remaining sites, committed as `refactor` because behaviour does not change and the golden bytes prove it.

## Task Commits

1. Task 1 RED: `fbcd6ef` test(11-03): add failing tests for Wire.EnumName
2. Task 1 GREEN: `a85979a` feat(11-03): implement Wire.EnumName and use it in the decision endpoint
3. Task 2: `091f110` refactor(11-03): move the remaining enum-to-string sites onto Wire.EnumName

## Verification

- `just golden` ran in update mode: 27 tests passed, and `git diff --quiet -- data/contract` exits 0.
- `just decision-cases-check`: "decision cases are up to date"; `git diff --quiet -- data/contract data/decision` exits 0.
- `just dotnet-check`: build with `-warnaserror`, format check and 2579 tests, 0 failed.
- Acceptance greps: `EnumName<T>(T value)` count 1; `SnakeCaseLower.ConvertName` in DecisionEndpoint, EvalEndpoint and DecisionCases 0; `WireName` in AgentContract and AgentTelemetry 0; `SnakeCase(` in AgentRunner 0; Llm-layer sites still 1 each.

## Deviations from Plan

None - plan executed exactly as written. The RED commit carries a compile-only stub in `Wire.cs`, which the plan implies (tests must compile against `Wire.EnumName`) and which GREEN replaces.

## Known Stubs

None.

## Threat Flags

None. No endpoint, auth path or schema changed; `data/contract` and `data/decision` are byte-identical.

## Self-Check: PASSED

- Created files exist: `WireEnumNameTests.cs`, `WireEnumNameAgreementTests.cs`.
- Commits `fbcd6ef`, `a85979a` and `091f110` are ancestors of HEAD.
