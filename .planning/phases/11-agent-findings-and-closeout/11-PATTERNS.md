# Phase 11: Agent findings and closeout - Pattern Map

**Mapped:** 2026-12-16
**Files analyzed:** 27 new/modified groups
**Analogs found:** 25 / 27 (all analog paths are git-tracked)

11-RESEARCH.md already carries the per-finding file:line table (IN-01 to IN-18), the D-01 to D-08 designs, the pitfalls and code sketches. This map adds the analog excerpts those designs copy from. Read both.

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match |
|---|---|---|---|---|
| `dotnet/tests/Shared/Repo.cs` | test utility | file-I/O | `dotnet/tests/Carimbo.Agent.Tests/Repo.cs` (moved) | exact |
| `dotnet/tests/Shared/Leaks.cs` | test utility | transform | `ToolsHostTests.cs:285-320`, `CaseToolCatalogTests.cs:227-255` (merged) | exact |
| `dotnet/tests/Shared/Scripts.cs`, `InProcessToolsHost.cs` | test fixture | request-response | `AgentTestSupport.cs:13-135`, `DecisionEndpointTests.cs:~690-775` | exact |
| Test `.csproj` files (Agent, Api, Decisions, Tools) | config | n/a | `Carimbo.Llm.Tests.csproj:18` (ProbeBudget link) | exact |
| `Carimbo.Domain/Wire.cs` (`EnumName<T>`) | utility | transform | `Wire.EnumNames` (Wire.cs ~320-342) | exact |
| `AgentContract.cs`, `AgentTelemetry.cs`, `DecisionEndpoint.cs`, `EvalEndpoint.cs`, `AgentRunner.cs`, `tools/DecisionCases/Program.cs` | service | transform | `Wire.EnumNames` callers | role-match |
| `Carimbo.Agent/AgentToolbox.cs` (gate, Truncate) | service | request-response | itself, `ConnectAsync` lines 64-105 | exact |
| `AgentToolboxFaultTests.cs` (new gate and surrogate tests) | test | request-response | same file, `FaultServer` lines 139-153 | exact |
| `Carimbo.Decisions/DecisionCase.cs` (delete `Exists`) | model | CRUD | itself | exact |
| `tools/DecisionCases/DecisionDirectory.cs` (new) | utility | file-I/O | `tools/DecisionCases/Program.cs:68-88` (moved) | exact |
| `tools/LlmSpike/ProbeInterruption.cs` (new) | utility | file-I/O | `tools/LlmSpike/ProbeBudget.cs` (BCL-only linked file) | role-match |
| `AgentProbe.cs`, `SchemaProbe.cs`, `ModelProbe.cs`, `LlmSpike/Program.cs` | probe CLI | request-response | `AgentProbe.cs:104-129` | exact |
| Probe tests in `Carimbo.Llm.Tests` | test | event-driven | `Carimbo.Llm.Tests` ProbeBudget tests | role-match |
| `AgentPromptTests.cs`, `DecisionSchemaTests.cs`, `AgentTerminalStateTests.cs`, `AnthropicGatewayTests.cs`, `DecisionTracingTests.cs` | test | n/a | themselves | exact |
| `Carimbo.Api/Program.cs` (IN-01) | config | n/a | itself, lines 19-23, 73-75 | exact |
| `python/src/carimbo_evals/runner.py` (timeout, id check) | service | batch | itself, `:189-216`, `:335-337` | exact |
| `python/tests/test_decision_runner.py` (pin test) | test | transform | `test_repo_layout.py:662` (parses .cs) | role-match |
| `decision_grader.py`, `decision_summary.py` | service | transform | themselves, `grade_run`, `render_markdown` | exact |
| `test_decision_grader.py:623-640` | test | transform | itself | exact |
| `contract.py`, `decision_contract.py` | model | transform | themselves | exact |
| `justfile` (4 private recipes, docs-check range) | config | batch | `_live-ci-run` lines 603-646 | exact |
| `python/tests/test_repo_layout.py` (recipe tail test) | test | transform | its `_recipes()` parser | exact |
| `docs/DECISIONS.md` (D-72) | docs | n/a | `## D-71` at line 1666 | exact |
| `03.1-REVIEW-DISPOSITION.md` (body table, open 0) | docs | n/a | `10-REVIEW-DISPOSITION.md` | exact |
| `11-VERIFICATION.md` | docs | n/a | `10-VERIFICATION.md` (truth 4, spot-check table) | exact |
| `README.md`, `AGENTS.md` | docs | n/a | `README.md:126` section, `:380-407`, `:475` | exact |
| Todo move | planning | n/a | commit `0960bcb` form | exact |

## Pattern Assignments

### `dotnet/tests/Shared/*` and the test csproj links (D-01, D-03)

**Analog:** `dotnet/tests/Carimbo.Llm.Tests/Carimbo.Llm.Tests.csproj:18`

```xml
<Compile Include="../../tools/LlmSpike/ProbeBudget.cs" Link="ProbeBudget.cs" />
```

Apply as (per 11-RESEARCH Pattern 1, verified by build and `dotnet format` experiment):

```xml
<Compile Include="../Shared/Repo.cs" Link="Shared/Repo.cs" />
<Using Include="Carimbo.Tests.Shared" />
```

**`Repo.cs` body** (move verbatim from `Carimbo.Agent.Tests/Repo.cs`, change only the namespace to `Carimbo.Tests.Shared`):

```csharp
namespace Carimbo.Agent.Tests;   // -> namespace Carimbo.Tests.Shared;
internal static class Repo
{
    private static readonly string Root = FindRoot();
    public static string PathOf(params string[] segments) => Path.Combine([Root, .. segments]);
    private static string FindRoot() { var directory = new DirectoryInfo(AppContext.BaseDirectory); ... }
}
```

Constraints: types stay `internal`; split the folder by dependency set (`Carimbo.Tools.Tests` references Tools only, so it links only `Repo.cs` and `Leaks.cs`); Tools.Tests keeps `ToolsTestHost.cs`; Api.Tests keeps `EvalEndpointTests.FindRepoRoot()`; do not move Agent-only `ScriptedGateway` (Api.Tests has a nested class of the same name).

**`Leaks.cs`:** merge the strictest behaviour of the three walks. Members compared OrdinalIgnoreCase against `["label","intent","decision","cause","labelling_version"]`. Text list `["decision-labels","approve-","escalate-","reject-"]`, also over the raw payload text as `ToolsHostTests` does today. Assertion message includes `context`. Keep the two walk self-tests.

### `Wire.EnumName<T>` (D-02)

**Analog:** `dotnet/src/Carimbo.Domain/Wire.cs` `EnumNames` (around lines 320-342)

```csharp
return Enum.GetValues(enumType)
    .Cast<object>()
    .Select(value => JsonNamingPolicy.SnakeCaseLower.ConvertName(Enum.GetName(enumType, value)!))
    .ToArray();
```

Add `public static string EnumName<T>(T value) where T : struct, Enum` backed by a per-`T` generic static cache. Throw `ArgumentOutOfRangeException` for an undefined value; the rejection of `[Flags]` and aliased members matches `EnumNames`. Unit tests next to `DomainTests.cs:651-693`; the agreement test over all 15 wire enums lives in Agent.Tests or Api.Tests. Call sites to convert are listed in 11-RESEARCH IN-04 (includes `EvalEndpoint.cs:704`, `AgentRunner.SnakeCase` and the DecisionCases tool). Leave `LlmEfforts.ToWire`, `LlmCacheModes.ToWire`, `LlmCacheStore.cs:423` and `TracingLlmGateway.cs:124` alone (Llm has no Domain reference).

### `AgentToolbox.cs` gate (IN-06) and Truncate (IN-02)

**Analog:** `dotnet/src/Carimbo.Agent/AgentToolbox.cs:64-105`

```csharp
var listed = await client.ListToolsAsync(cancellationToken: linked.Token).ConfigureAwait(false);
var definitions = new List<LlmToolDefinition>(listed.Count);
foreach (var tool in listed)
{
    if (tool.ProtocolTool.Annotations?.ReadOnlyHint != true)
    {
        throw new AgentToolException("not_read_only", $"The tool {tool.Name} is not declared read-only.");
    }
    definitions.Add(new LlmToolDefinition(tool.Name, tool.Description ?? string.Empty, AdapterSchema(tool.JsonSchema)));
}
return new Session(client, definitions, _callTimeout);   // gate goes just before this, inside the try
```

Add the gate after the loop (so `not_read_only` wins) using the 11-RESEARCH code sketch: optional `expectedTools` ctor parameter defaulting to `CaseToolCatalog.Names`, clip each name to 64 chars and the message to `MaxErrorLength`, throw `AgentToolException("protocol_error", ...)`. `FaultServer.Toolbox(...)` passes `["slow_tool","long_error", ...]`. Truncate: copy the review code (11-RESEARCH "Code Examples").

### `DecisionDirectory.cs` (D-06)

**Analog:** `dotnet/tools/DecisionCases/Program.cs:68-88` (write-mode block: `ExistingFiles(...).Where(not in outputs)` then `File.Delete`). Move into a BCL-only static class, link into `Carimbo.Decisions.Tests` as `ProbeBudget.cs` is linked. Delete only `cases/*.json` strays and the three known top-level files; print `kept (not generated): ...` for the rest. `--check` stays unchanged.

### `ProbeInterruption.cs` and four probe wirings (D-07)

**Analog:** `AgentProbe.cs:104-129` (`try { text = await ExecuteAsync(); WriteAtomic(out); "PROBE DONE"; return 0 } catch (OperationCanceledException) { "INTERRUPTED ... nothing was written"; return 130 }`) and `tools/LlmSpike/ProbeBudget.cs` (BCL-only, linked-file shape, Spent plus Assumed). The shape is repeated at `SchemaProbe.cs:80-100`, `ModelProbe.cs:110-131` and `Program.cs:693-710`. Design, paths (`evals/runs/probes/<probe>-<utc>.md`, git-ignored via `.gitignore:11`), exit codes (130 cancel, 70 crash), the refusal when sidecar equals `--out`, and the rule to log only the exception type name are in 11-RESEARCH "D-07 design". Pass `--out <scratch>` for any offline dry run (Pitfall 7).

### `justfile` private recipes (D-21)

**Analog:** `_live-ci-run`, justfile lines 603-646

```bash
grade_rc=0
if [ -f "${run_dir}/cases.jsonl" ]; then
  uv run --project python carimbo-evals grade --run "${run_dir}" --cases data/dataset || grade_rc=$?
fi
...
echo "summary: ${run_dir}/summary.md"
if [ "${run_rc}" -ne 0 ]; then
  exit "${run_rc}"
fi
```

Targets: `_decisions-run` (grade-decisions line is un-guarded at about line 1024, tail `exit "${run_rc}"` at 1033), `_skeleton-run` (~250), `_dev-split-run` (~372), `_eval-run` (~477). Replace the tail with: print `summary:`, `if run_rc != 0 exit run_rc`, `exit grade_rc`. Keep `grade --run "${run_dir}" --cases data/dataset` once in `_dev-split-run` and `grade-decisions` in `_decisions-run` (`test_repo_layout.py:678-691`, `:371`). Add the behavioural tail test in `test_repo_layout.py` using `_recipes()`. Do not touch `_live-ci-run`.

### Python (IN-13 to IN-16, IN-18)

- `runner.py:335-337`: `timeout_s=9000.0`, comment must name the 10 x (2+1) x 300 product and the `MaxRetriesLimit` 5 / unbounded `TimeoutSeconds` limit. Update `test_decision_runner.py:294`, add the pin test from 11-RESEARCH "D-05 pin" (regex `\bconst int NAME = (\d+);`, fails loudly if absent; constants in `AgentSettings.cs:28`, `Program.cs:23,27`).
- `runner.py:189-216` `discover_decision_cases`: validate id against `^[a-z0-9][a-z0-9-]{0,63}$` (mirrors `CaseIds` in `DecisionCase.cs:45`) before it enters a path; `ValueError` on duplicate; tests beside `test_decision_runner.py:261-268`.
- `contract.py:35` / `decision_contract.py:16`: rename `_Strict` to `StrictModel` (24 occurrences; leave `grader.py:148 _StrictValidator`).
- IN-18: compute `len(set(labels) - set(records))` in `grade_run` (`decision_grader.py:253-266`), pass through `run_meta`, write `counts.labelled_not_run` in `decision_summary.py:160`; `render_markdown` `count_text` (`:220`, `:227`) appends unknown status keys and a `.get`-based header note. `test_decision_grader.py:623-640` must drop the new key before the `counts` equality and assert it is 0.

### Docs and ledgers (D-09, D-12, D-13)

- **D-72:** model on `docs/DECISIONS.md:1666` `## D-71 Pipeline findings (refines D-29, D-31 and D-62)`: per-item commit list, the HEAD sha at which the frozen check ran. Stamp D-35 (`:770`) and D-36 (`:805`) with `**Refined by:** D-72 (2026-12-16)` under the heading (model: D-37 at `:832-833`). Move "D-18 to D-71" to D-72 in `justfile:76` comment, the loop at `:79`, `AGENTS.md:64`, `README.md:475` together (`test_readme_drift.py` `docs_range_drift`).
- **03.1 ledger:** copy the frontmatter-plus-table form of `10-REVIEW-DISPOSITION.md` (frontmatter `findings:` with `id/severity/disposition/title`, `open: 0`, `total: 29`, `recorded:`). The 3.1 file has no body table today; write the full 29-row table with `Source` cells `plan 11-MM (sha)`, `commit <sha>` for WR rows, `won't fix: <reason>` with `skipped` where applicable. Add the standing `Dispositions:` footer copied from the Phase 10 ledger. IN-10 row must say the other inline repo-root finders and Tools.Tests `ToolsTestHost.cs` stay, and Api keeps `FindRepoRoot()`. IN-03 row says all four probes. IN-04 row names the two Llm-layer sites left.
- **11-VERIFICATION.md:** copy the truth table and Behavioral Spot-Checks of `10-VERIFICATION.md` (line 74 truth 4; line 128 `| Frozen evidence | git diff --quiet v1.0 -- data evals schema ... | exit 0 | PASS |`). Prove the extract-003 pin by value (hash in `ExtractorTests.cs` at `v1.0` and now) plus empty `PromptCatalog.cs` diff, not by an empty `ExtractorTests.cs` diff (Pitfall 9).
- **README:** template `### Pipeline findings (Phase 10)` at `:126`; Status row `:24`; milestone sentence `:7`; Spend `:380-394`; Verification bullets `:396-407` (Phase 3.1 bullet at `:403`); totals counted by id against the 57 carried findings.

## Shared Patterns

### One plan owns a file at a time
**Source:** 11-RESEARCH Pitfall 10. Order: shared folder (IN-10, IN-09) first; then serial .NET edits (IN-02, IN-04, IN-06, IN-01, IN-05, IN-07, IN-08, IN-11, IN-12 touch shared test files); probes (IN-03); Python and justfile in parallel, but IN-17 and the docs-check range both edit `justfile`, so serial there; ledger, D-72, todo move, README last (ledger rows need fix commit shas).

### Gates that must keep passing
`just check`, `just e2e`, `just replay-all`, `just replay-gate`, `just dataset-check`, `just decision-cases-check`, `just golden` byte-identical, `PinnedAgent001Sha256`, `PinnedUserTurnSha256`, `PinnedToolListSha256`, `test_justfile_args.py`, `test_readme_drift.py`.

### Error handling in the agent
`AgentToolException(kind, message)` maps to itself in `Map`; messages are fixed kinds, never bodies. `AgentRunner` converts a connect failure to `ToolFailed` with no model call.

### Never run
No paid or live recipe (`just agent-probe`, `schema-probe`, `model-probe`, `spike-live`, `skeleton`, `decisions` without `read_only`, `dev-split`, `eval-run`, `live-ci`).

## No Analog Found

| File | Role | Reason |
|---|---|---|
| `Leaks.cs` as a single helper | test utility | Three similar walks exist; the merged helper is new (strictest behaviour of the three). |
| Sidecar path convention `evals/runs/probes/` | output | No existing probe writes a sidecar; follow `.gitignore:11` `evals/runs/` and the `FindCommittedSchema` repo-root walk. |

## Metadata

**Analog search scope:** `dotnet/src`, `dotnet/tests`, `dotnet/tools`, `python/src/carimbo_evals`, `python/tests`, `justfile`, `docs/DECISIONS.md`, `.planning/phases/10-*`, README.md, AGENTS.md. Tracked-source check run on the key analogs (`git ls-files` non-empty).
**Pattern extraction date:** 2026-12-16
