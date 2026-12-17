---
phase: 11-agent-findings-and-closeout
fixed_at: 2026-12-17T00:00:00Z
review_path: /home/tarci/projects/carimbo/.planning/phases/11-agent-findings-and-closeout/11-REVIEW.md
iteration: 1
findings_in_scope: 4
fixed: 4
skipped: 0
status: all_fixed
---

# Phase 11: Code Review Fix Report

**Fixed at:** 2026-12-17
**Source review:** /home/tarci/projects/carimbo/.planning/phases/11-agent-findings-and-closeout/11-REVIEW.md
**Iteration:** 1

**Summary:**
- Findings in scope: 4
- Fixed: 4
- Skipped: 0

Out of scope for this run (fix_scope critical_warning): IN-01 and IN-02 stay open in 11-REVIEW.md.

Verification ran in the main checkout on branch `gsd/phase-11-agent-findings-and-closeout` (no worktree: the caller asked to stay on the checked-out branch). `just dotnet-check` passed (build with warnings as errors, format check, 2605 tests, 0 failed) and `just decision-cases-check` printed "decision cases are up to date". The frozen paths (`data/`, `evals/`, `schema/`, `python/src/carimbo_models/`) show no diff against `v1.0`.

## Fixed Issues

### WR-01: Tool-name clip can split a surrogate pair, the same defect IN-02 fixed for the message tail

**Files modified:** `dotnet/src/Carimbo.Agent/AgentToolbox.cs`, `dotnet/src/Carimbo.Agent/AgentRunner.cs`, `dotnet/tests/Carimbo.Agent.Tests/AgentToolboxFaultTests.cs`, `dotnet/tests/Carimbo.Agent.Tests/AgentTerminalStateTests.cs`
**Commit:** 1c71464
**Applied fix:** one shared `McpAgentToolbox.ClipSafe` that backs off a high surrogate at the cut now serves `NameList`, `Truncate` and `AgentRunner.Clip`. Covered by `A_host_tool_name_cut_inside_a_surrogate_pair_is_clipped_before_the_pair_and_the_message_stays_valid_text` (AgentToolboxFaultTests, hostile host via a raw tools/list) and `A_model_chosen_tool_name_cut_inside_a_surrogate_pair_is_clipped_before_the_pair` (AgentTerminalStateTests); both fail without the source change.

### WR-02: The `not_read_only` message copies the host's tool name with no clip

**Files modified:** `dotnet/src/Carimbo.Agent/AgentToolbox.cs`, `dotnet/tests/Carimbo.Agent.Tests/AgentToolboxFaultTests.cs`
**Commit:** 5ce1c3f
**Applied fix:** the message now goes through `NameList` (64-character clip) and `Truncate`. Covered by `A_long_write_tool_name_is_clipped_to_64_characters_in_the_not_read_only_message` (100-character write tool).

### WR-03: The exact-set gate accepts a host that lists the same tool name twice

**Files modified:** `dotnet/src/Carimbo.Agent/AgentToolbox.cs`, `dotnet/tests/Carimbo.Agent.Tests/AgentToolboxFaultTests.cs`
**Commit:** f5051c1
**Applied fix:** `RequireExpectedToolSet` also groups the listing by name and throws `protocol_error` with a clipped `; duplicated: ...` part when any name occurs twice. The message is unchanged when there is no duplicate, so the earlier assertions still hold. Covered by `A_host_that_lists_a_catalog_tool_twice_is_refused_naming_the_duplicate`.

### WR-04: `DecisionCases --check` and write mode disagree about extra files, so the printed remedy cannot fix a kept file

**Files modified:** `dotnet/tools/DecisionCases/DecisionDirectory.cs`, `dotnet/tools/DecisionCases/Program.cs`, `dotnet/tests/Carimbo.Decisions.Tests/DecisionDirectoryTests.cs`
**Commit:** d271c70
**Applied fix:** new `DecisionDirectory.Check` shares `IsOwned` with write mode. Check mode still exits 1 on any extra file, but prints `extra (not generated, remove by hand): data/decision/<path>` for a file write mode keeps, and prints the generator `Run:` hint only when a `stale:` file exists. `data/decision` is unchanged. Covered by `Check_of_a_matching_directory_finds_nothing`, `Check_calls_a_missing_or_different_output_and_an_owned_leftover_stale_and_a_kept_file_extra` and `A_file_Check_calls_extra_is_still_there_after_write_mode_and_is_still_extra`; also exercised by hand with a scratch `data/decision/README.md` (removed afterwards).

---

_Fixed: 2026-12-17_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 1_
