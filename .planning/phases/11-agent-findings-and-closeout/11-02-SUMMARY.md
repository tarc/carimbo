---
phase: 11-agent-findings-and-closeout
plan: 02
subsystem: agent
tags: [mcp, tool-set-gate, surrogate-clip, protocol-error, xunit]

requires:
  - phase: 03.1
    provides: the findings IN-06 (no check of the served tool set) and IN-02 (error clip can end on a lone high surrogate)
provides:
  - McpAgentToolbox.ConnectAsync refuses a host whose tool set differs from CaseToolCatalog.Names, as a tools/list protocol_error tool failure with no model call
  - a surrogate-safe McpAgentToolbox.Truncate shared by the gate message and the session error clip
affects: [11-closeout (DEBT-15 ledger of IN-01 to IN-18)]

actuals:
  tokens: 14000
  tasks: 2
  commits: 3
plan_head_before: 07b85a390d52869c80551f2d6cc0493c8d503d6f
plan_head_after: f24887305160d13e2315e978469494713c80e2b8

tech-stack:
  added: []
  patterns:
    - "The expected tool set is an optional last constructor parameter defaulting to CaseToolCatalog.Names; production passes nothing, test fault servers pass their own tool names"

key-files:
  created: []
  modified:
    - dotnet/src/Carimbo.Agent/AgentToolbox.cs
    - dotnet/tests/Carimbo.Agent.Tests/AgentToolboxFaultTests.cs

key-decisions:
  - "The gate lives after the read-only loop, so not_read_only still fires first; the message lists missing and unexpected names in ordinal order, each clipped to 64 characters, the whole message clipped to MaxErrorLength"
  - "Truncate stays private (no InternalsVisibleTo): the surrogate boundary is tested over a real in-process MCP session"

requirements-completed: [DEBT-15]

duration: 25min
completed: 2026-12-16
status: complete
---

# Phase 11 Plan 02: the exact tool-set gate and the surrogate-safe clip Summary

**`McpAgentToolbox` now refuses a Tools host that does not serve exactly the four catalog tools, before the first paid call, and its error clip no longer ends on a lone high surrogate.**

## Performance

- **Duration:** about 25 min
- **Tasks:** 2 of 2 (tracer plus one TDD task)
- **Files:** 2 modified

## Accomplishments

- IN-06: `ConnectAsync` compares the listed tool names with `CaseToolCatalog.Names` (ordinal, none missing, none extra) after the read-only loop. A mismatch throws `AgentToolException("protocol_error", "The Tools host served a tool set other than the expected one; missing: ...; unexpected: ....")`. The runner's existing path turns it into a `tools/list` tool failure with no model call. `Carimbo.Api/Program.cs`, the Tools host, the served tool list and its pin, and the agent prompt pins are untouched (`git diff 25e28ef` over Carimbo.Tools, CaseToolCatalog.cs and Carimbo.Api is empty).
- IN-02: `Truncate` cuts at 299 when the character at index 299 is a high surrogate. It moved from the nested `Session` to `McpAgentToolbox` so the gate and the session share it.
- Tests (all on real in-process MCP servers): subset host refused end to end through `AgentRunner` with `model.Calls == 0`; extra tool (`list_cases`); empty host (`WithListToolsHandler` returning nothing) naming the four tools in ordinal order; the real Tools host connects and lists the four tools in served order; a 100-character tool name is clipped to 64 in a message of at most 300 characters; a write tool plus an extra tool gives `not_read_only`; an error of exactly 300 characters is kept whole; an error with a high surrogate at index 299 is clipped to 299.

## Task Commits

1. Task 1 (tracer): `584bb99` feat(11-02): refuse a Tools host that serves a tool set other than the catalog
2. Task 2 RED: `16496f3` test(11-02): gate and surrogate-boundary tests for the toolbox
3. Task 2 GREEN: `f248873` fix(11-02): clip tool error text before a trailing high surrogate

## TDD evidence (Task 2)

- **RED:** `dotnet test --project tests/Carimbo.Agent.Tests -- --filter-class Carimbo.Agent.Tests.AgentToolboxFaultTests` ran 19 tests, 1 failed: `A_tool_error_whose_last_kept_character_is_a_high_surrogate_is_clipped_before_it`, `Assert.Equal() Failure: Expected: 299, Actual: 300`. The target test executed and failed on the planned assertion for the planned reason (the old clip kept the lone high surrogate); the other 18 passed because the gate from Task 1 already covered them. The xUnit v3 / Microsoft.Testing.Platform console report is not one of the formats `gsd_run check tdd-red-evidence` reads, so the classifier was not run; this semantic assessment stands in its place.
- **GREEN:** the same command and the full Carimbo.Agent.Tests (131 tests) and Carimbo.Tools.Tests (21 tests) pass.
- No REFACTOR commit.

## Measured MCP error prefix

The MCP error path frames a thrown `McpException` text as `An error occurred invoking '<tool>': <text>`, so the prefix depends on the tool name: 42 characters for `ascii_error`, 46 for `surrogate_error`. The plan expected 0 (Research assumption A2). The tests measure the prefix per tool with a probe call instead of assuming a value, so the boundary lands exactly on index 299 and index 300 whatever the framing is. The existing `long_error` test is unaffected.

## InternalsVisibleTo

Not needed (Research assumption A3 held): the public route over a real MCP session reaches the surrogate boundary.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] The first draft of the 300-character test assumed one prefix for both fault tools**
- **Found during:** Task 2 RED run
- **Issue:** `A_tool_error_of_exactly_the_limit_is_kept_whole` measured the prefix with `surrogate_error` and applied it to `ascii_error`; the framing includes the tool name, so the result was 296, not 300.
- **Fix:** `MeasuredPrefixAsync` takes the tool and argument and measures per tool.
- **Files modified:** dotnet/tests/Carimbo.Agent.Tests/AgentToolboxFaultTests.cs (before the RED commit)
- **Commit:** 16496f3

**Total deviations:** 1 auto-fixed (test bug before its commit). **Impact:** none on the production code.

## Test counts

Carimbo.Agent.Tests 131 passed (was 124 after Task 1; Task 1 added 1 to the 123 before it), Carimbo.Tools.Tests 21 passed. `dotnet build dotnet/Carimbo.slnx -warnaserror` and `dotnet format dotnet/Carimbo.slnx --verify-no-changes` are clean.

## Known Stubs

None.

## Threat Flags

None. T-11-03, T-11-04 and T-11-05 are mitigated as planned.

## Issues Encountered

None.

## Next Phase Readiness

Ready for the next plan of the phase.

## Self-Check: PASSED

- dotnet/src/Carimbo.Agent/AgentToolbox.cs and dotnet/tests/Carimbo.Agent.Tests/AgentToolboxFaultTests.cs exist.
- Commits 584bb99, 16496f3 and f248873 are on the branch.
