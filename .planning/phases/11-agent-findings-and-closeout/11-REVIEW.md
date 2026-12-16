---
phase: 11-agent-findings-and-closeout
reviewed: 2026-12-16T00:00:00Z
depth: standard
files_reviewed: 57
files_reviewed_list:
  - AGENTS.md
  - README.md
  - docs/DECISIONS.md
  - dotnet/src/Carimbo.Agent/AgentContract.cs
  - dotnet/src/Carimbo.Agent/AgentRunner.cs
  - dotnet/src/Carimbo.Agent/AgentTelemetry.cs
  - dotnet/src/Carimbo.Agent/AgentToolbox.cs
  - dotnet/src/Carimbo.Api/DecisionEndpoint.cs
  - dotnet/src/Carimbo.Api/EvalEndpoint.cs
  - dotnet/src/Carimbo.Api/Program.cs
  - dotnet/src/Carimbo.Decisions/DecisionCase.cs
  - dotnet/src/Carimbo.Domain/Wire.cs
  - dotnet/tests/Carimbo.Agent.Tests/AgentScripts.cs
  - dotnet/tests/Carimbo.Agent.Tests/AgentTerminalStateTests.cs
  - dotnet/tests/Carimbo.Agent.Tests/AgentTestSupport.cs
  - dotnet/tests/Carimbo.Agent.Tests/AgentToolboxFaultTests.cs
  - dotnet/tests/Carimbo.Agent.Tests/Carimbo.Agent.Tests.csproj
  - dotnet/tests/Carimbo.Agent.Tests/WireEnumNameAgreementTests.cs
  - dotnet/tests/Carimbo.Api.Tests/Carimbo.Api.Tests.csproj
  - dotnet/tests/Carimbo.Api.Tests/DecisionEndpointTests.cs
  - dotnet/tests/Carimbo.Api.Tests/DecisionGoldenResponseTests.cs
  - dotnet/tests/Carimbo.Api.Tests/DecisionTracingTests.cs
  - dotnet/tests/Carimbo.Api.Tests/PricingVersionReplayTests.cs
  - dotnet/tests/Carimbo.Api.Tests/ReplayModeTests.cs
  - dotnet/tests/Carimbo.Decisions.Tests/AgentPromptTests.cs
  - dotnet/tests/Carimbo.Decisions.Tests/Carimbo.Decisions.Tests.csproj
  - dotnet/tests/Carimbo.Decisions.Tests/CaseToolCatalogTests.cs
  - dotnet/tests/Carimbo.Decisions.Tests/DecisionCaseTests.cs
  - dotnet/tests/Carimbo.Decisions.Tests/DecisionDatasetTests.cs
  - dotnet/tests/Carimbo.Decisions.Tests/DecisionDirectoryTests.cs
  - dotnet/tests/Carimbo.Domain.Tests/DecisionSchemaTests.cs
  - dotnet/tests/Carimbo.Domain.Tests/WireEnumNameTests.cs
  - dotnet/tests/Carimbo.Llm.Tests/AnthropicGatewayTests.cs
  - dotnet/tests/Carimbo.Llm.Tests/Carimbo.Llm.Tests.csproj
  - dotnet/tests/Carimbo.Llm.Tests/ProbeInterruptionTests.cs
  - dotnet/tests/Carimbo.Tools.Tests/Carimbo.Tools.Tests.csproj
  - dotnet/tests/Carimbo.Tools.Tests/ToolsHostTests.cs
  - dotnet/tests/Shared/InProcessToolsHost.cs
  - dotnet/tests/Shared/Leaks.cs
  - dotnet/tests/Shared/Repo.cs
  - dotnet/tests/Shared/Scripts.cs
  - dotnet/tools/DecisionCases/DecisionDirectory.cs
  - dotnet/tools/DecisionCases/Program.cs
  - dotnet/tools/LlmSpike/AgentProbe.cs
  - dotnet/tools/LlmSpike/ModelProbe.cs
  - dotnet/tools/LlmSpike/ProbeInterruption.cs
  - dotnet/tools/LlmSpike/Program.cs
  - dotnet/tools/LlmSpike/SchemaProbe.cs
  - justfile
  - python/src/carimbo_evals/contract.py
  - python/src/carimbo_evals/decision_contract.py
  - python/src/carimbo_evals/decision_grader.py
  - python/src/carimbo_evals/decision_summary.py
  - python/src/carimbo_evals/runner.py
  - python/tests/test_decision_grader.py
  - python/tests/test_decision_runner.py
  - python/tests/test_repo_layout.py
findings:
  critical: 0
  warning: 4
  info: 2
  total: 6
  necessity: 0
status: issues_found
---

# Phase 11: Code Review Report

**Reviewed:** 2026-12-16
**Depth:** standard
**Files Reviewed:** 57
**Status:** issues_found

## Summary

Reviewed the Phase 11 diff (`fb5e70d..HEAD`) at standard depth: the `Wire.EnumName` consolidation, the exact tool-set gate in `McpAgentToolbox`, the probe interruption wrapper, the narrowed generator deletion, the Python summary, runner and contract changes, the four grading recipes, and the shared test folder. I also checked the frozen paths (`data`, `evals`, `schema`, `carimbo_models`, `PromptCatalog.cs`) against `v1.0`. They are byte-identical, which matches what D-72 claims.

The enum consolidation is correct. `Wire.EnumName` yields the same names as the earlier `SnakeCaseLower` calls, and the reflective agreement test covers every public enum. The Python changes and the justfile tail logic are sound.

The concerns are four gaps in the new tool-set gate and the generator:
- The gate does not catch duplicate tool names.
- Host-chosen names are still clipped in a way that can split a surrogate pair.
- The `not_read_only` message copies a host name without clipping it.
- `DecisionCases --check` and write mode now disagree about extra files.

None of these can move a published score. All four weaken guarantees that D-72 states.

## Warnings

### WR-01: Tool-name clip can split a surrogate pair, the same defect IN-02 fixed for the message tail

**File:** `dotnet/src/Carimbo.Agent/AgentToolbox.cs:138`
**Issue:** `NameList` clips each host-chosen tool name with `name[..MaxToolNameLength]`. If the name has an astral character whose high surrogate sits at index 63, the clip leaves a lone high surrogate in the middle of the message. `Truncate` only guards the end of the whole message. Its own comment says System.Text.Json refuses a lone surrogate when the response is written. A hostile or buggy host can therefore turn the new gate's `protocol_error` into a serialization failure. That is the outcome T-11-05 and IN-02 set out to prevent. `AgentRunner.Clip` (`AgentRunner.cs:501`) uses the same unguarded slice for `AgentToolFailure.Tool`. The new test uses only `'n'` characters, so it cannot catch this.
**Fix:** Share one surrogate-safe clip and use it in both places.
```csharp
internal static string ClipSafe(string text, int max) =>
    text.Length <= max
        ? text
        : text[..(char.IsHighSurrogate(text[max - 1]) ? max - 1 : max)];

private static string NameList(List<string> names) =>
    names.Count == 0 ? "none" : string.Join(", ", names.Select(n => ClipSafe(n, MaxToolNameLength)));

private static string Truncate(string text) => ClipSafe(text, MaxErrorLength);
```
Add a test whose host tool name is 63 `'n'` characters followed by an emoji. Apply the same helper to `AgentRunner.Clip`.

### WR-02: The `not_read_only` message copies the host's tool name with no clip

**File:** `dotnet/src/Carimbo.Agent/AgentToolbox.cs:95`
**Issue:** The comment on `RequireExpectedToolSet` says "Names only, each clipped, so nothing else the host says reaches the record (T-11-04)". The `not_read_only` branch runs first and interpolates `tool.Name` with no clip at all. `ConnectAsync` passes `AgentToolException.Message` through to `AgentToolFailure.ErrorMessage` (`AgentRunner.cs:69`), so a host-chosen name of any length reaches the response and the record. A long name makes the message unbounded, and a name cut by a surrogate pair is also possible. The test `A_tool_that_is_not_read_only_is_refused...` uses the short name `delete_case`, so it never exercises the limit.
**Fix:**
```csharp
throw new AgentToolException(
    "not_read_only",
    Truncate($"The tool {NameList([tool.Name])} is not declared read-only."));
```
Add a test with a 100-character write tool name and assert both the clip and `Message.Length <= MaxErrorLength`.

### WR-03: The exact-set gate accepts a host that lists the same tool name twice

**File:** `dotnet/src/Carimbo.Agent/AgentToolbox.cs:124`
**Issue:** `RequireExpectedToolSet` builds `served` as a `HashSet`, so duplicate names collapse. A host that lists `get_policy` twice passes the gate with all four names present. `definitions` still holds the duplicate. The first model call then hits `AnthropicLlmGateway.cs:389`, which throws `ArgumentException("Tool ... is listed more than once")`. `AgentRunner` catches only `LlmGatewayException` at the model call (line 112), so the failure escapes the typed result path. D-72 claims "a wrong or partial host is a tool failure before the first paid call", and a duplicate list breaks that claim. No spend happens, but the run crashes instead of ending in a typed `tools/list` failure.
**Fix:** Compare counts as well as sets, and throw `protocol_error` when `listed.Count != served.Count`, naming the duplicates (clipped). For example:
```csharp
var duplicates = listed.GroupBy(t => t.Name, StringComparer.Ordinal)
    .Where(g => g.Count() > 1).Select(g => g.Key).Order(StringComparer.Ordinal).ToList();
```
Fold `duplicates` into the mismatch condition and the message. Add a fault test with a host that lists a duplicate.

### WR-04: `DecisionCases --check` and write mode disagree about extra files, so the printed remedy cannot fix a kept file

**File:** `dotnet/tools/DecisionCases/Program.cs:56`
**Issue:** Write mode now keeps every file it does not own (D-06). In check mode, every extra file that is not an output is still reported as `stale:`, and the tool prints "Run: dotnet run --project dotnet/tools/DecisionCases". After a person adds, say, `data/decision/README.md` or `cases/old/x.json`, write mode logs `kept (not generated)` and exits 0. `just decision-cases-check` keeps failing with `stale:` on that file, and rerunning the generator never clears it. D-72 documents "`--check` is unchanged", so this is known. It still leaves a gate that fails with a remedy that cannot work. The `kept` list returned by `DecisionDirectory.Write` is also discarded in `Program.cs`.
**Fix:** Either make check mode list a file it will not delete as a different message (for example `extra (not generated, remove by hand)`) and print the generator hint only for owned stale files, or share `IsOwned` so check reports only what write would remove. Keep failing on extras, since byte-identity of the directory is the intent, but say that the file must be removed by hand. Add a check-mode test for a kept file.

## Info

### IN-01: Any `OperationCanceledException` is reported as `interrupted` (exit 130), including HTTP timeouts

**File:** `dotnet/tools/LlmSpike/ProbeInterruption.cs:52`
**Issue:** `RunAsync` treats every `OperationCanceledException` as a Ctrl-C. `HttpClient` timeouts surface as `TaskCanceledException`, which derives from it, and `AgentProbe` builds its gateway with a 120 second timeout. A request that timed out is therefore recorded as `INTERRUPTED` with exit 130, which misleads whoever reads the sidecar. The previous code had the same flaw, so this is not a regression.
**Fix:** Take the cancellation token the Ctrl-C handler cancels (or a `Func<bool> userCancelled`). Report `interrupted` only when that token is cancelled, and report any other `OperationCanceledException` as `crashed (TaskCanceledException)` with exit 70.

### IN-02: A test swaps `Console.Out` process-wide

**File:** `dotnet/tests/Carimbo.Llm.Tests/ProbeInterruptionTests.cs:112`
**Issue:** `The_console_line_of_a_crash_does_not_carry_the_message_either` calls `Console.SetOut`. xUnit v3 runs test classes in parallel, so another class that writes to the console during that window could end up in `captured` or lose its output. Within this class the tests run sequentially, so the risk is limited to other classes and is low today.
**Fix:** Pass a `TextWriter` into `ProbeInterruption.Abort` (default `Console.Out`) and assert against that writer. Alternatively, put the test in a non-parallel collection with `[Collection]`.

---

_Reviewed: 2026-12-16_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
