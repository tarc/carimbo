# Phase 11: Agent findings and closeout - Research

**Researched:** 2026-12-16
**Domain:** Codebase verification and hardening of a .NET 10 + Python repo (test-support refactor, small production guards, probe interruption handling, recipe status handling, milestone closeout proof). No new library, no network research, no paid call.
**Confidence:** HIGH (every claim below was read from the tree this session, or run offline; the few `[ASSUMED]` items are listed in the Assumptions Log)

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

- **D-01:** **IN-10:** one `Repo.cs` and one scripted-fixture file live under `dotnet/tests/Shared/` and are linked into each test project that needs them with `<Compile Include="…" Link="…" />`. This follows the existing precedent in `Carimbo.Llm.Tests.csproj`, which links `tools/LlmSpike/ProbeBudget.cs`. The fixture file holds `Approve()` with the `CARIMBO0000177` evidence and the `ToolUse`/`Answer`/`Call`/`FourCalls` helpers. It also holds the in-process Tools host if it can be shared cleanly. The three `Repo.cs` copies (Agent, Decisions, Tools tests) and the fixture copies in `AgentTestSupport.cs` and `DecisionEndpointTests.cs` are removed. No new project is added to `Carimbo.slnx`. The inline repo-root finders in the other test projects (Domain, Extraction, Api, Llm, Validation) are left as they are, and the ledger row says so.
- **D-02:** **IN-04:** add a public `Wire.EnumName<T>(T value)` next to `Wire.EnumNames` in `Carimbo.Domain/Wire.cs`. **Every** site that converts an enum to its wire name uses it: the four the review names (`AgentContract.cs`, `AgentTelemetry.cs`, two in `DecisionEndpoint.cs`), the second `DecisionEndpoint.cs` cache-status site, and the five inline `JsonNamingPolicy.SnakeCaseLower.ConvertName(x.ToString())` calls in `EvalEndpoint.cs` (barcode status, severity, attempt kind, cache status, stop reason). Property-path naming in `Invoice.cs` and `DomainReflection.cs` converts property names, not enums, and is out of scope. A test asserts that `EnumName` agrees with `Wire.Options` serialization for every value of every enum on the wire. `just golden` must leave the golden responses byte-identical.
- **D-03:** **IN-09:** one `Leaks` helper lives in the shared folder of D-01. Every leak walk uses it: `ToolsHostTests`, `DecisionDatasetTests.Committed_case_files_carry_no_label` and `CaseToolCatalogTests`. It checks `decision-labels` and the intent words `approve-`, `escalate-` and `reject-` everywhere, and its assertion message includes `context` (tool and case). A pre-discussion grep found no intent word in the 8 committed `data/decision/cases/*.json` files, so the stricter check is expected to pass. Planning re-checks this rather than citing the grep.
- **D-04:** **IN-06:** `ConnectAsync` in `AgentToolbox.cs` requires, after listing and before returning the session, that the listed tool names equal `CaseToolCatalog.Names` exactly: none missing and none extra. On a mismatch it throws `AgentToolException("protocol_error", …)` naming the missing and unexpected names, so the run ends before any model call. The existing `not_read_only` check stays. Tests cover a missing tool, an extra read-only tool, and the exact set. The served tool list and its pins do not change.
- **D-05:** **IN-16:** `DECISION_SPEC.timeout_s` in `python/src/carimbo_evals/runner.py` becomes 9000 s, which covers the host's step ceiling: `AgentSettings.MaxStepsLimit` 10 × (`DefaultMaxRetries` 2 + 1) × `DefaultTimeoutSeconds` 300 s per call. A test pins the product against the three .NET constants, so a change to one of them fails the check. Planning picks how the test reads them, for example by parsing the C# constants or through a cross-stack fixture. The trade-off, accepted, is that a hung request now waits longer before it is recorded as a harness error.
  - **Limit found after the discussion:** `Llm:Anthropic:MaxRetries` is configurable up to `MaxRetriesLimit` 5, and `Llm:Anthropic:TimeoutSeconds` has no upper bound (`Program.cs:299-308`). 9000 s therefore covers every `Agent:MaxSteps` value only at the default retries and per-call timeout. The runner comment and D-72 say exactly that: raising `MaxRetries` or `TimeoutSeconds` above their defaults still needs a larger `timeout_s`. The finding closes as fixed for the step setting it names.
- **D-06:** **IN-05:** delete `CaseStore.Exists` (`Carimbo.Decisions/DecisionCase.cs`) and its tests. The Api already returns 404 through `CaseNotFoundException` from `Load`. In write mode, the `DecisionCases` generator (`dotnet/tools/DecisionCases/Program.cs`) removes only stale `cases/*.json` files and the three known top-level files (`manifest.json`, `policy.json`, `expected.json`). Any other file under `data/decision` is listed on output and left in place. `just decision-cases-check` still passes, and a test shows a stray file surviving a write.
- **D-07:** **IN-03** applies to **all four** live probes, which share the shape: `AgentProbe.cs`, `SchemaProbe.cs`, `ModelProbe.cs` and the gateway spike in `dotnet/tools/LlmSpike/Program.cs`. On cancellation or on any unexpected exception, each probe writes the partial record to a git-ignored sidecar file: the calls so far, the spend so far (plus the assumed amount where the probe tracks one), and an "interrupted" or "crashed" note with the exception type. It **never** writes over the committed `docs/spikes/0N-*.md`. It prints the spend and the sidecar path either way, and exits non-zero. One shared helper serves the four probes. Offline tests drive the interrupt and crash paths with a fake gateway, with no paid call. They may link the probe source into `Carimbo.Llm.Tests` as `ProbeBudget.cs` is linked. The probe prompts, budgets and normal output paths are unchanged.
- **D-08:** **IN-18:** new decision summaries carry `counts.labelled_not_run`, the number of labelled cases with no record in the run (labels minus records). The `summary.md` header shows it when it is non-zero. `render_markdown` includes any unrecognised status key in the "cases: N (…)" breakdown. Every reader (grader, summary, `compare`, `results`, replay) tolerates the key's absence from the published decision `summary.json`. `decision_projection` in `replay.py` does not read `counts`, so `just replay-all` cannot move.
- **D-09:** One new decision record, **D-72 "Agent findings (refines D-35 and D-36)"**, in `docs/DECISIONS.md` in the style of D-69 to D-71. It records the exact tool-set gate (D-04), the 9000 s decision timeout ceiling (D-05), `labelled_not_run` (D-08), the probe sidecars (D-07) and the narrowed generator deletion (D-06), each with its commit. It states that the frozen evidence is byte-identical to `v1.0`. D-35 and D-36 gain a `**Refined by:** D-72` line. The `just docs-check` range moves to "D-18 to D-72" in the justfile, AGENTS.md and README.md together, which `python/tests/test_readme_drift.py` enforces. AGENTS.md text describing changed behaviour is updated in the same plan, if it describes it.
- **D-10:** The proof that no live recipe ran is recorded with its output in `11-VERIFICATION.md`:
  1. `gh run list --workflow live-eval.yml` shows no run created after the `v1.0` tag (2026-12-03 21:01 -0300). Use `GH_TOKEN=$GITHUB_TOKEN`.
  2. `git diff v1.0 -- docs/spikes` is empty, because every live probe rewrites its spike doc.
  3. The summaries of Phases 8 to 11 name no paid step.
  4. README reports US$0 for Phases 8 to 11.
- **D-11:** The frozen-evidence proof (DEBT-17) runs on the final tree: `git diff v1.0 --stat` over `data/dataset`, `evals/reports`, `evals/results`, `evals/fixtures` and `evals/gate/ci-subset.json` is empty; the `extract-003` prompt file and its SHA-256 pin are unchanged; and `just dataset-check`, `just replay-all` and `just replay-gate` pass.
- **D-12:** Closing the ledgers (DEBT-18): each 3.1 row closes with `plan 11-MM (sha)` or a won't-fix reason, in the form Phases 8 to 10 used, and `03.1-REVIEW-DISPOSITION.md` ends at `open: 0` of 29. Verification re-reads all five carried-over ledgers (01, 02, 03, 03.1, 04) for `open: 0`, and checks that every closed row carries a commit or a reason. The folded todo moves to `.planning/todos/completed/`, which makes 16 of 16 there.
- **D-13:** README, in the last plan: the Phase 11 Status row reads `Complete (YYYY-MM-DD)`; an "Agent findings (Phase 11)" narrative section is added; the spend list gains `Phase 11: US$0`; a `- Phase 11:` Verification bullet links `11-VERIFICATION.md`; the Phase 3.1 bullet no longer says "the 18 info findings stay open" and instead says the ledger reads open 0 after Phase 11; a **short v1.1 close**: the milestone sentence at the top says v1.1 is complete, and one paragraph gives the totals, measured from the five ledgers rather than written from memory (fixed and won't-fix of the 57 carried findings), the 16 todos completed, US$0 spent and the frozen paths equal to `v1.0`.
- **D-14:** **IN-01:** delete the orphan comment above `DefaultTimeoutSeconds` in `dotnet/src/Carimbo.Api/Program.cs`, or move it to the `MaxRepairs` validation.
- **D-15:** **IN-02:** `Truncate` in `AgentToolbox.cs` does not end on a lone high surrogate, as the review's code shows. A test covers a high surrogate at index 299.
- **D-16:** **IN-07:** rename the test to `Every_property_of_the_root_and_EvidenceItem_has_a_description`. **IN-12:** rename it to `The_decision_agent_exposes_only_DecideAsync_and_only_the_four_read_only_tools_are_offered`.
- **D-17:** **IN-08:** in `AgentPromptTests.cs`, replace the weak required words `"none"` and `"warning"` with the phrases that carry each rule, taken from the committed prompt. The prompt and its SHA-256 pin are unchanged.
- **D-18:** **IN-11:** `FreePort()` keeps the listener bound without accepting, or uses a reserved port, so there is no window between choosing the port and connecting. The malformed-tool-conversation switch gets an explicit `"tool-use-input-not-json"` case and `_ => throw`, and each shape asserts the message names the expected turn or tool. The tracing test asserts that an ASP.NET Core server span was exported, with a short wait. If that cannot be made reliable, the claim is dropped from the comment instead.
- **D-19:** **IN-13:** replace the stale sentence in `decision_contract.py` with the review's wording about `data/contract/decision-responses` and `test_decision_models.py`. **IN-14:** rename `_Strict` in `contract.py` to the public `StrictModel` and update both modules.
- **D-20:** **IN-15:** `discover_decision_cases` validates each `case_id` against the D-36 pattern `^[a-z0-9][a-z0-9-]{0,63}$` and raises `ValueError` on a duplicate.
- **D-21:** **IN-17:** four private recipes grade without capturing the status: `_decisions-run`, `_skeleton-run`, the dev-split run and the eval-run (checked during the discussion). In each, capture the grade status (`grade_rc`). Always print the `summary:` line, then exit with `run_rc` if it is non-zero, else with `grade_rc`. This is the shape `_live-ci` already uses. The `test_justfile_args.py` guard (D-71) must still pass.
- **D-22 [informational]:** No paid call and no live recipe in this phase. The probe changes (D-07) are tested offline only. Verification runs `just check`, `just e2e`, `just replay-all`, `just replay-gate` and `just dataset-check`, plus the D-10 and D-11 proofs.

### Claude's Discretion

- The sidecar's exact path and format (D-07), as long as it is git-ignored (for example `evals/runs/probes/<probe>-<utc>.md`) and never over a committed spike doc.
- How the D-05 pin test reads the .NET constants.
- Whether the in-process Tools host also moves into the shared folder (D-01), or only `Repo.cs` and the scripted-model fixtures.
- How `labelled_not_run` reads in the markdown header (D-08).
- Plan split and wave order, within one PR, with the README task (D-13) in the last plan and the ledger and D-72 work before it.

### Deferred Ideas (OUT OF SCOPE)

- A permanent `just frozen-check` recipe (git diff against a tag over the frozen paths). The freeze is scoped to v1.1, so this belongs to whichever milestone next freezes evidence.
- Moving the remaining inline repo-root finders (Domain, Extraction, Api, Llm, Validation tests) onto the shared `Repo.cs`: test-only tidying beyond IN-10's named copies.
- Running `/gsd-audit-milestone` and `/gsd-complete-milestone` for v1.1: after Phase 11 ships, not part of the phase.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| DEBT-15 | Phase 3.1 info findings IN-01 to IN-18 each end fixed or closed with a reason | Section "Finding-by-finding re-check" gives current file:line, status and the concrete change per finding; "Pitfalls" lists the traps found (exact tool-set gate breaks 3 existing tests, `Exists` test lines, counts-equality test, hidden extra enum sites) |
| DEBT-17 | Frozen evidence byte-identical to `v1.0`; `just dataset-check`, `just replay-all`, `just replay-gate` pass; no live recipe ran | "Closeout proof" gives the exact commands, their current output and the form of the extract-003 pin proof; the v1.0 tag exists and the frozen diff is empty today |
| DEBT-18 | Every ledger of Phases 1, 2, 3, 3.1, 4 reads `open: 0`, each closed row carries commit or reason, all 16 carried-over todos in `completed/` | "Closeout proof" gives current ledger counts (01, 02, 03, 04 at `open: 0`; 3.1 at `open: 18` of 29), the todo counts (15 completed + 1 pending) and the 3.1 ledger's missing body table |
</phase_requirements>

## Summary

This phase is a codebase-verification job, not a technology choice. All 22 decisions are locked, no new package is installed, and nothing needs the network. I re-read every finding of `03.1-REVIEW.md` against the current tree. All 18 still hold and none was fixed incidentally. Line numbers moved for most of them (the review was written 2026-10-22; Phases 7, 8 and 10 edited the same files), so the table below gives the current ones. The review text is accurate about substance in every case.

The decisions are sound but five things in the tree would have made a literal reading of them fail or leave the finding half-closed. They are the highest-value content for the planner. (1) D-04's exact tool-set gate breaks four existing tests in `AgentToolboxFaultTests.cs`, because `FaultServer` serves `slow_tool` and `long_error`, not the four catalog tools; the toolbox needs an optional expected-tools parameter that defaults to `CaseToolCatalog.Names`. (2) D-02's list of enum sites is short of the real set: `EvalEndpoint.cs:704` (`LlmFailureKind`) and a hand-rolled `AgentRunner.SnakeCase` (`AgentRunner.cs:592`) are two more production sites, and three tests carry a copy of the `WireName` helper. (3) D-08 adds a key to `counts`, but `test_decision_grader.py:637` asserts `summary["counts"] == stored["counts"]` for two committed Phase 3.1 runs, so that test must drop the new key before comparing. (4) The scripted-fixture file of D-01 cannot be one file linked everywhere: `Carimbo.Tools.Tests` references neither `Carimbo.Agent` nor `Carimbo.Llm`, so the shared folder must be split by dependency set (`Repo.cs` and `Leaks.cs` have none; the scripted fixtures need Llm and Domain; the in-process host needs Agent and Tools). (5) The 3.1 ledger file today has frontmatter only and no body table, so the "Source" cells that carry `plan 11-MM (sha)` in the other ledgers do not exist there yet and must be written.

**Primary recommendation:** order the work so the shared test-support folder (D-01, D-03) lands first and alone, then the production guards and their tests (IN-02, IN-04, IN-06, IN-01, IN-05), then probes (D-07), Python and recipe fixes (independent, can run beside them), and last the ledger, D-72, todo move, docs-check range and README. Close ledger rows only after the fix commits exist, because each row cites `plan 11-MM (sha)`.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Exact tool-set gate (IN-06) | Agent library (`McpAgentToolbox`) | Tools host (serves the set) | The gate is the client refusing a wrong server before any paid call; the host's list stays pinned |
| Enum wire name (IN-04) | Domain (`Wire`) | Agent, Api (callers) | One vocabulary; Domain is the one assembly all callers already reference |
| Decision timeout ceiling (IN-16) | Python runner (`DECISION_SPEC`) | .NET constants (read by a test) | The client read timeout is a runner setting; the .NET side owns the inputs |
| `labelled_not_run` (IN-18) | Python grader/summary | none | Pure post-run aggregation; no endpoint change, no contract bump |
| Probe interruption record (IN-03) | `tools/LlmSpike` (shared helper) | git-ignored `evals/runs/probes/` | Evidence of paid spend is local run output, never a committed doc |
| Recipe exit status (IN-17) | `justfile` private recipes | `test_repo_layout.py` / `test_justfile_args.py` guards | Shell status handling, guarded by Python tests that parse the justfile |
| Closeout proof (DEBT-17/18) | Planning artifacts (`11-VERIFICATION.md`, ledgers, todos, README) | git, `gh` | Proof is recorded output, not code |

## Standard Stack

No package is added, removed or upgraded in this phase.

### Core (already in the tree, used as is)
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| xunit.v3 | 4.0.1 (pinned by the repo, `Directory.Packages.props`) | .NET tests, Microsoft.Testing.Platform | repo convention; CLAUDE.md/AGENTS.md: use xUnit `Assert`, not FluentAssertions |
| ModelContextProtocol | 2.2.0 (pinned) | MCP client in `McpAgentToolbox`, MCP server in test fixtures | already referenced by Agent, Agent.Tests, Tools.Tests |
| Microsoft.AspNetCore.Mvc.Testing | repo-pinned | `UseTestServer`/`GetTestClient` for the in-process Tools host | already referenced by Agent.Tests, Api.Tests, Tools.Tests |
| pytest, ruff, pyright, typer | repo-pinned in `python/uv.lock` | Python tests and CLI | repo convention (`just py-check`) |

**Installation:** none. **Version verification:** not applicable, no dependency changes `[VERIFIED: dotnet/tests/*/*.csproj read this session]`.

## Package Legitimacy Audit

No external package is installed or changed by this phase, so there is nothing to audit. Packages removed due to SLOP: none. Packages flagged SUS: none. The shared test folder uses only packages the consuming projects already reference (checked in the csproj table under "D-01").

## Architecture Patterns

### System Architecture Diagram

```
                        .NET (dotnet test, just dotnet-check)
 dotnet/tests/Shared/  ---- <Compile Include Link> + <Using Include> ---->  Agent.Tests  Api.Tests  Decisions.Tests  Tools.Tests
   Repo.cs   (BCL only)  ----------------------------------------------->     x            x            x               x
   Leaks.cs  (JsonNode + xunit Assert) --------------------------------->                              x               x
   Scripts.cs (Llm + Domain types) ------------------------------------->     x            x
   InProcessToolsHost.cs (Tools + Agent + TestHost) -------------------->     x            x
        (Tools.Tests keeps its own ToolsTestHost: McpClient, no Agent ref)

 McpAgentToolbox.ConnectAsync ──list──▶ read-only loop (not_read_only) ──▶ set == CaseToolCatalog.Names ? session : AgentToolException(protocol_error)
        │ (expectedTools param, default CaseToolCatalog.Names; FaultServer tests pass their own names)
        ▼
 AgentRunner ──ToolFailed(list)──▶ decision escalate/tool_failed, no model call

 LlmSpike probes (Agent / Schema / Model / Live)
   Cli ──▶ ProbeInterruption.RunAsync(name, outPath, execute, partial, spent, assumed)
              ├─ ok            ▶ atomic write to --out (docs/spikes/0N-*.md), exit 0
              ├─ OperationCanceledException ▶ sidecar evals/runs/probes/<probe>-<utc>.md, print spend + path, exit 130
              └─ any other exception        ▶ sidecar (+ rendered text if any), print spend + path, exit non-zero
                                              (never writes --out)

 Python:  grade_run ─labels − records─▶ build_summary(counts.labelled_not_run) ─▶ render_markdown (header note, unknown statuses in breakdown)
          DECISION_SPEC.timeout_s = 9000 ◀── test parses MaxStepsLimit, DefaultMaxRetries, DefaultTimeoutSeconds from .cs
          discover_decision_cases ─▶ pattern + duplicate check (ValueError)
 justfile: 4 private recipes ─run_rc, grade_rc─▶ print "summary:" ─▶ exit run_rc else grade_rc
```

### Recommended Project Structure

```
dotnet/tests/Shared/            # new, NOT a project, not in Carimbo.slnx
├── Repo.cs                     # BCL only; namespace Carimbo.Tests.Shared
├── Leaks.cs                    # JsonNode walk + xunit Assert; Decisions.Tests, Tools.Tests
├── Scripts.cs                  # internal static partial class Scripts (Call, FourCalls, ToolUse, Answer, Approve, Of, Json, Usage); Agent.Tests, Api.Tests
└── InProcessToolsHost.cs       # Agent.Tests, Api.Tests (Toolbox(TimeSpan?) included)
dotnet/tools/LlmSpike/
└── ProbeInterruption.cs        # BCL only, linked into Carimbo.Llm.Tests like ProbeBudget.cs
dotnet/tools/DecisionCases/
└── DecisionDirectory.cs        # BCL only: the write-mode stale/keep logic, linked into Decisions.Tests
```

### Pattern 1: Linked shared test files (D-01, D-03)

**What:** each consuming csproj gets `<Compile Include="../Shared/X.cs" Link="Shared/X.cs" />` plus one `<Using Include="Carimbo.Tests.Shared" />`; the shared files declare `namespace Carimbo.Tests.Shared;` and `internal` types, so each assembly compiles its own copy and nothing is public.
**When to use:** any helper needed by several test projects that must not become a project (D-01: no change to `Carimbo.slnx`).
**Verified by experiment:** I built two Exe projects linking one file from a sibling `Shared/` folder with a `Using` item, and ran `dotnet build -warnaserror` and `dotnet format --verify-no-changes` (SDK 10.0.400, same `.editorconfig` shape). The build passed. When I mis-indented the shared file, `dotnet format` reported `error WHITESPACE` once per consuming project, so linked files are format-checked [VERIFIED: scratchpad experiment, `/tmp/claude-1000/s/498816191576/scratchpad/linkexp`].
**Example:**
```xml
<!-- dotnet/tests/Carimbo.Agent.Tests/Carimbo.Agent.Tests.csproj -->
<ItemGroup>
  <Compile Include="../Shared/Repo.cs" Link="Shared/Repo.cs" />
  <Compile Include="../Shared/Scripts.cs" Link="Shared/Scripts.cs" />
  <Compile Include="../Shared/InProcessToolsHost.cs" Link="Shared/InProcessToolsHost.cs" />
  <Using Include="Carimbo.Tests.Shared" />
</ItemGroup>
```
Precedent: `dotnet/tests/Carimbo.Llm.Tests/Carimbo.Llm.Tests.csproj` links `../../tools/LlmSpike/ProbeBudget.cs` with `Link="ProbeBudget.cs"` (a global-namespace file) [VERIFIED: file read].

### Pattern 2: Optional expected-tools parameter on the toolbox (D-04)

**What:** add a last primary-constructor parameter `IReadOnlyCollection<string>? expectedTools = null` to `McpAgentToolbox`, defaulting to `CaseToolCatalog.Names`. The gate runs after the existing read-only loop, so `not_read_only` still fires first. Production (`Program.cs:166`) passes nothing and gets the exact catalog set.
**Why:** `AgentToolboxFaultTests.FaultServer` serves `slow_tool` and `long_error` (read-only, not catalog tools). With a hard-wired exact gate, `A_tool_that_outlives_the_call_timeout...`, `A_caller_cancellation_on_the_real_session...`, `A_tool_error_text_longer_than_the_limit...` and any new IN-02 test would all fail with `protocol_error` at connect. `FaultServer.Toolbox(...)` passes `["slow_tool","long_error", ...]`.

### Pattern 3: One probe wrapper (D-07)

See "D-07 design" under Finding-by-finding re-check.

### Anti-Patterns to Avoid
- **One monolithic shared fixture file linked everywhere:** `Carimbo.Tools.Tests` has `ProjectReference` to `Carimbo.Tools` only (plus `ModelContextProtocol`, `Mvc.Testing`, `xunit.v3`); a file naming `LlmRequest`, `Decision` or `McpAgentToolbox` does not compile there [VERIFIED: csproj read].
- **`TcpListener.Start()` for IN-11's port:** a listening socket completes the TCP handshake, so the toolbox would hang until its 30 s connect timeout and report `timeout`, not the `transport_error` the test asserts. Bind a raw `Socket` and never call `Listen` (see Pitfall 6).
- **Writing a probe sidecar through the same `WriteAtomic(outPath, …)`:** all four probes' `--out` is the committed spike doc; the sidecar must have its own path and the helper must refuse to write when the two paths are equal.
- **Running `--agent-probe --dry-run` with the real `--out`:** the agent dry run writes its rendered doc to `--out` (`AgentProbe.cs:200`), which would rewrite `docs/spikes/03-agent-probe.md` and break D-10 item 2. Point `--out` at a scratch path when verifying.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Enum to wire name | another `ConvertName(x.ToString())` or a hand-rolled snake-caser | `Wire.EnumName<T>` backed by `Wire.EnumNames` | the strict converter and the schema already use that table; `AgentRunner.SnakeCase` is a third spelling |
| Reading C# constants from Python | a regex per test | one small helper `read_csharp_int_const(path, name)` in the pin test, anchored on `const int <Name> = (\d+);` | the repo already parses `.cs` in tests (`test_repo_layout.py:662` iterates `*.cs`), so this is a known pattern |
| Atomic probe output | a new writer | the existing `WriteAtomic` pattern (`.tmp` then `File.Move(overwrite)`) | same on all four probes |
| Ledger table | free text | the Phase 10 table form (`| Finding | Severity | Disposition | Source |`) | the other four ledgers and the gate tool use it |
| Surrogate-safe truncation | `text[..N]` | `char.IsHighSurrogate(text[N-1]) ? N-1 : N` (review's code) | one line, already specified |

**Key insight:** every finding is small; the risk is in the seams (shared files vs project references, `counts` equality in an old test, a gate that rejects the test servers), not in the fixes.

## Finding-by-finding re-check (IN-01 to IN-18)

All line numbers read this session. "Holds" means the issue exists in the current tree.

| ID | Current location | Holds? | Change the locked decision implies |
|----|------------------|--------|------------------------------------|
| IN-01 | `dotnet/src/Carimbo.Api/Program.cs:19` (comment) `:20` (blank) above `:23` | yes | Delete line 19 and one blank. The text reads "// The repair budget multiplies paid calls, so it has a hard ceiling that configuration cannot lift." and sits above `private const int DefaultTimeoutSeconds = 300;`. `MaxRepairs` is validated at `Program.cs:73-75` (optional destination). |
| IN-02 | `dotnet/src/Carimbo.Agent/AgentToolbox.cs:196-197` (`Truncate` is `private static` inside the private nested `Session`) | yes | Surrogate-safe version from the review. Existing test `AgentToolboxFaultTests.A_tool_error_text_longer_than_the_limit_is_clipped_to_the_limit` (`:105-117`) only uses 500 ASCII `x`. Carimbo.Agent has no `InternalsVisibleTo` (only Validation and Extraction do), so test through the public path: add a third tool to `FaultTools` whose `McpException` message is 299 ASCII chars + one astral character (high surrogate at index 299), call it, assert `ErrorMessage.Length == 299` and `!char.IsHighSurrogate(ErrorMessage[^1])`. See Assumption A3 on round-tripping. |
| IN-03 | `AgentProbe.cs:104-129` (`RunAsync`, prints "nothing was written", returns 130), driver filter `:471`; `SchemaProbe.cs:80-100`; `ModelProbe.cs:110-131`; `Program.cs:693-710` (`Live.RunAsync`) | yes, all four | See "D-07 design". |
| IN-04 | `AgentContract.cs:66` (`WireName`, private, `JsonSerializer.Serialize(...).Trim('"')`); `AgentTelemetry.cs:72-74` (internal `WireName`); `DecisionEndpoint.cs:276-278` (`Snake<T>`) and `:344` (cache status); `EvalEndpoint.cs:599, 615, 658, 683, 691` | yes | `Wire.EnumName<T>`. **Extra sites not in D-02:** `EvalEndpoint.cs:704` (`JsonNamingPolicy.SnakeCaseLower.ConvertName(f.Kind.ToString())`, `LlmFailureKind`) and `AgentRunner.cs:592-606` (hand-rolled `SnakeCase(LlmFailureKind)`, used once at `:116`). Both produce the same strings today for every `LlmFailureKind` member (no run of capitals). Also `tools/DecisionCases/Program.cs:208, 219, 220` (`FindingSeverity`, `DecisionOutcome`, `DecisionCause`; the tool references Domain) and the Llm-layer sites `LlmCacheStore.cs:423`, `TracingLlmGateway.cs:124`, which cannot use `Wire` because `Carimbo.Llm.csproj` has no Domain reference. See Open Question 1. |
| IN-05 | `DecisionCase.cs:91-93` (`Exists`); tests `DecisionCaseTests.cs:56, 68` (assert `False`), `:81` (assert `True`), `:105` (`_ = store.Exists(...)` in the no-write test); generator write-mode removal `tools/DecisionCases/Program.cs:80-87` (`ExistingFiles(...).Where(not in outputs)` then `File.Delete`) | yes | Delete `Exists` and those four lines (the surrounding tests keep their other assertions). Nothing in `src/` calls `Exists` (grep: only the two unrelated `GetSection(...).Exists()`). Generator: see "D-06 design". |
| IN-06 | `AgentToolbox.cs:64-105` (`ConnectAsync`, loop `:78-86`); caller `AgentRunner.cs:62-74` | yes | Gate per Pattern 2. `AgentRunner` already turns an `AgentToolException` from `ConnectAsync` into `ToolFailed(new AgentToolFailure("tools/list", "list", ex.ErrorKind, ex.Message), ...)` with no model call, so `ErrorKind` `protocol_error` flows to the record unchanged. The message goes into the response, so clip each listed name (the runner already clips tool names to 64: `AgentRunner.cs:373, 502`) and cap the whole message at `MaxErrorLength` with the surrogate-safe truncate. |
| IN-07 | `DecisionSchemaTests.cs:124` | yes | Rename only (D-16). No other file names it: only `03.1-REVIEW*.md` and the ledger title mention the old name. |
| IN-08 | `AgentPromptTests.cs:78` (`"warning"`), `:79` (`"none"`) in the `required` array | yes | Replace with phrases that exist verbatim in the committed prompt (`AgentPromptCatalog.cs`, `Agent001` raw string): `"approve and reject use cause none"` and `"any finding with severity warning, escalate with cause policy_warning"`. The prompt text and `PinnedAgent001Sha256 = "6264c308385b65655ed541818a0a64c3956e1a368e2f9ddbcfbe17a6632e8e3a"` (`AgentPromptTests.cs:11`) stay untouched. |
| IN-09 | `ToolsHostTests.cs:285-320` (`ForbiddenMembers`, `ForbiddenText`, `AssertNoLabel`, local `Walk`, `context` never used); `DecisionDatasetTests.cs:19` and `:193-224` (`LeaksIn`, only `decision-labels`, `OrdinalIgnoreCase`); `CaseToolCatalogTests.cs:15-17` and `:227-255` (`LeaksIn`, intent words, `OrdinalIgnoreCase`) | yes | One `Leaks` helper, behaviour = the strictest of the three: member names compared `OrdinalIgnoreCase` against `["label","intent","decision","cause","labelling_version"]`, and the text list `["decision-labels","approve-","escalate-","reject-"]` checked `OrdinalIgnoreCase` against **string values and member names**. `ToolsHostTests` today also does a raw-text `Assert.DoesNotContain` on the whole payload (so a number or key would be caught); keep that by calling the text check on the raw text as well as the walk. Assertion message includes `context`. The three existing self-tests of the walk (`The_leak_walk_finds_a_forbidden_member...` in two classes) stay and call the helper. |
| IN-10 | `Repo.cs` x3 (identical except the namespace line); `AgentTestSupport.cs:13-53` (`InProcessToolsHost`) and `:58-135` (`Scripts`, `ScriptedGateway`, `Approve()` at `:121-128`); `DecisionEndpointTests.cs:~690-775` (`FourCalls`, `Call`, `ToolUse`, `Answer`, `Approve`, `InProcessTools`) and `:777-798` (`DecisionHost`); `ToolsTestHost.cs` | yes | See "D-01 design". |
| IN-11 | `AgentTerminalStateTests.cs:670-675` (`FreePort`, used at `:219`); `AnthropicGatewayTests.cs:1163-1270` (`A_malformed_tool_conversation_is_refused_before_any_request`; the `_` branch at `:1257` is the `tool-use-input-not-json` shape); `DecisionTracingTests.cs:155-190` (`Every_tag_key_is_allowlisted...`, comment at `:164`) | yes, all three | Port: bind a `Socket` to `IPAddress.Loopback:0`, keep it open, never `Listen`, dispose after the test. Switch: explicit `"tool-use-input-not-json"` case plus `_ => throw new ArgumentOutOfRangeException(nameof(shape))`; assert `error.Message` contains the expected fragment per shape (messages are at `AnthropicLlmGateway.cs:216, 260, 301-309, 330, 344, 357, 366-371, 389, 398-417, 430-437`: e.g. `"turn {i}"`, `"tool '{tool.Name}'"`, `"tool call '{call.Id}'"`, `"listed more than once"`). Tracing: poll `exported.Snapshot()` up to ~2 s for an activity whose `Source.Name` starts with `Microsoft.AspNetCore`, then `Assert.NotEmpty`; instrumentation is registered (`Program.cs:217` `AddAspNetCoreInstrumentation`). If flaky, drop the claim from the comment (D-18's fallback). |
| IN-12 | `AgentTerminalStateTests.cs:338` | yes | Rename only (D-16). Only `03.1-08-SUMMARY.md:108` (historical) names it. |
| IN-13 | `python/src/carimbo_evals/decision_contract.py:9-10` | yes | Replace the two lines with the review's sentence. `python/tests/test_decision_models.py` exists. |
| IN-14 | `contract.py:35` (def) plus 13 subclasses (`:39, 47, 55, 62, 69, 78, 86, 101, 110, 131, 148, 153, 166`); `decision_contract.py:16` (import) plus 10 subclasses (`:28, 36, 42, 53, 64, 70, 81, 88, 100, 116`) | yes | Rename `_Strict` to `StrictModel` in both files (24 occurrences total). No other file uses the name (grep over `python/src` and `python/tests`). `grader.py:148` `_StrictValidator` is unrelated; do not touch. |
| IN-15 | `runner.py:189-216` | yes | Validate each id against `^[a-z0-9][a-z0-9-]{0,63}$` (D-36, same pattern as `CaseIds` in `DecisionCase.cs:45`) before it is used in the path, raise `ValueError` naming the manifest on a bad id and on a duplicate. Committed manifest ids are `dc-001`..`dc-008` (all valid). Existing tests of the function are in `test_decision_runner.py:261-268`. |
| IN-16 | `runner.py:335-337` (`timeout_s=5400.0`, comment "6 x 3 x 300 s = 5400 s"); test `test_decision_runner.py:294` (`assert DECISION_SPEC.timeout_s == 5400.0`) | yes | `9000.0`; rewrite the comment to say it covers `Agent:MaxSteps` up to 10 only at the default `MaxRetries` 2 and per-call timeout 300 s. **Update `test_decision_runner.py:294`** (it pins the old value). Add the product pin (see "D-05 pin"). |
| IN-17 | `justfile`: `_skeleton-run` `:250-265`, `_dev-split-run` `:372-385`, `_eval-run` `:477-492`, `_decisions-run` `:1020-1033`; reference shape in `_live-ci-run` `:603-646` | yes, all four | Grade line gets `|| grade_rc=$?` with `grade_rc=0` before it; keep the `echo "summary: ..."` and trace line; replace the final `exit "${run_rc}"` with `if [ "${run_rc}" -ne 0 ]; then exit "${run_rc}"; fi; exit "${grade_rc}"`. The recipe is `set -euo pipefail` (the `exit` today comes after an un-guarded grade that aborts under `set -e`). |
| IN-18 | `decision_grader.py:253-266` (`grade_run`); `decision_summary.py:136-138` (counts, an unknown status already becomes a key), `:160` (`"counts": {**counts, "total": len(cases)}`), `:220` and `:227` (`count_text` iterates only `STATUSES`) | yes | See "D-08 design". |

### D-01 design (shared folder)

- Dependency sets (read from the csprojs): Agent.Tests refs Agent (-> Domain, Llm, Decisions, Extraction) and Tools; Api.Tests refs Api (-> Extraction, Agent), Tools, GroundTruth; Decisions.Tests refs Decisions, GroundTruth, Validation; Tools.Tests refs Tools only.
- `Repo.cs`: Agent, Api (needed by the shared host), Decisions, Tools. The three existing copies are byte-identical except the `namespace` line, so the move is mechanical. Api keeps `EvalEndpointTests.FindRepoRoot()` for its other uses (D-01 leaves inline finders alone), so the ledger sentence "inline finders in the other projects left in place" is true for Domain, Extraction, Llm, Validation, and for Api's own helper, but Api also gains a link to `Repo.cs` for the shared host. Say so in the row.
- `Scripts.cs`: `internal static partial class Scripts` with `Usage`, `Call`, `FourCalls`, `ToolUse`, `Answer` (both overloads), `Approve`, `Of`, `Json`. The Api copy and the Agent copy are the same code (Api inlines `new LlmUsage(1000, 200, 0, 0, 0)`; Agent has `Scripts.Usage`). `Scripts.Never()` returns the Agent-only `ScriptedGateway`; keep it in Agent.Tests as a second `partial` declaration in `namespace Carimbo.Tests.Shared` so the ~15 call sites do not change. Do not move `ScriptedGateway`: Api.Tests already has a different nested `EvalEndpointTests.ScriptedGateway`.
- `InProcessToolsHost.cs`: the Agent and Api copies differ only in `StartAsync(Ct)` (Api) vs `StartAsync()` (Agent), `DecisionDirectory` property (Agent) vs inline path (Api), and `Toolbox(TimeSpan?)` (Agent) vs `Toolbox()` (Api). Use `TestContext.Current.CancellationToken` in the shared file and the union of members. Api names it `InProcessTools` and uses it in `ReplayModeTests`, `PricingVersionReplayTests`, `DecisionTracingTests`, `DecisionGoldenResponseTests`, `DecisionEndpointTests` (`DecisionHost.StartAsync(..., InProcessTools tools, ...)`), so those files need the rename to `InProcessToolsHost` and `DecisionEndpointTests.ToolUse/Answer/Approve/FourCalls/Call` calls become `Scripts.*` (counts: 19 in `DecisionGoldenResponseTests`, 16 in `DecisionEndpointTests`, 3 in `DecisionTracingTests`, 1 in `PricingVersionReplayTests`). `DecisionEndpointTests.StepOf`, `Dc001Model`, `DecisionBody`, `Route`, `DecisionHost` stay in the Api tests.
- Tools.Tests keeps `ToolsTestHost.cs` (it returns an `McpClient`, takes an optional `casesDirectory`, and has no Agent reference). State this in the IN-10 ledger row.
- Optional, cheap: replace the three test copies of `WireName` (`AgentTerminalStateTests.cs:638`, `DecisionCaseTests.cs:118`, `DecisionDatasetTests.cs:240`) with `Wire.EnumName`.

### D-02 design (every enum on the wire)

Enum types in the production assemblies (`grep "enum "` over `src` and `tools`) [VERIFIED]: Domain: `TaxIdKind`, `DecisionOutcome`, `DecisionCause`. Agent: `AgentStatus`, `AgentDecidedBy`. Extraction: `BarcodeKeyStatus`, `AttemptKind`. Validation: `FindingSeverity`. Llm: `LlmTurnRole`, `LlmContentKind`, `LlmEffort`, `LlmCacheMode`, `LlmCacheStatus`, `LlmStopReason`, `LlmFailureKind`, `LlmHttpAttemptEnd`. That is 15 types.

`Wire.Options` writes every enum through `StrictEnumJsonConverter`, which applies to any enum type in any assembly (`CanConvert` is `typeToConvert.IsEnum`, `Wire.cs:233-237`), so the agreement test can cover all 15 by reflecting over the five assemblies. Put it in `Carimbo.Agent.Tests` (reaches all five assemblies through project references) or `Carimbo.Api.Tests`. Unit tests of `EnumName` itself (undefined value, `[Flags]`, aliased enum all throw, as `EnumNames` does) go in `Carimbo.Domain.Tests` next to `DomainTests.cs:651-693`.

Things that must not be pulled in: `LlmEfforts.ToWire` / `LlmCacheModes.ToWire` are hand-written vocabularies (effort `XHigh` is `"xhigh"` there but `"x_high"` under `Wire.Options`); they feed cache keys and the contract's `cache_mode`, so D-02 leaves them alone and the agreement test is `EnumName` vs `Wire.Options`, not vs those.

Implementation guidance: `where T : struct, Enum`; cache the name table per `T` in a generic static class so span tagging does not recompute reflection; throw `ArgumentOutOfRangeException` for a value that is not a defined member (the serializer path throws `JsonException` for the same input, `Wire.cs:271-275`). `just golden` is a compare-or-update run of `GoldenResponseTests` and `DecisionGoldenResponseTests` (`justfile:45-46`); the same two classes run in compare mode inside `dotnet test`, so they fail on any byte drift without `just golden`.

### D-05 pin

Constants to read, verbatim [VERIFIED]: `public const int MaxStepsLimit = 10;` (`AgentSettings.cs:28`), `private const int DefaultTimeoutSeconds = 300;` (`Program.cs:23`), `private const int DefaultMaxRetries = 2;` (`Program.cs:27`). Also `private const int MaxRetriesLimit = 5;` (`Program.cs:29`), which the comment must name. 10 x (2 + 1) x 300 = 9000.

Robust reading: parse the three `.cs` files with `re.search(rf"\bconst int {name} = (\d+);", text)` and fail with the file and name if the pattern is absent (so a rename or a change from a literal to an expression fails loudly, not silently). Place the test next to `test_specs_describe_both_endpoints` in `python/tests/test_decision_runner.py` and change `:294` to `9000.0`. A cross-stack fixture is heavier and adds a file nobody else reads; parsing is the lighter choice and has precedent (`test_repo_layout.py:662`). Keep `README`/`AGENTS.md` unchanged for this item: neither mentions 5400 or the decision timeout (grep).

### D-06 design (generator)

`tools/DecisionCases/Program.cs` is top-level statements with no test project. To test "a stray file survives a write" without a process-level test, move the write-mode block (`:68-88`) into a BCL-only static class `DecisionDirectory` (new file `dotnet/tools/DecisionCases/DecisionDirectory.cs`, namespace `DecisionCases`) with a method like `Write(string directory, IReadOnlyDictionary<string, byte[]> outputs, TextWriter log)` returning the kept-stray list, and link that one file into `Carimbo.Decisions.Tests` (same technique as `ProbeBudget.cs`). Rules: delete only `cases/<name>.json` files directly under `cases/` that are not in `outputs`, and any of `manifest.json`, `policy.json`, `expected.json` not in `outputs` (in practice all three are always produced, so that clause cannot fire; keep it because D-06 states it); print `kept (not generated): data/decision/<path>` for everything else; do not delete. Leave `--check` unchanged: it still reports any extra file as `stale`, which is what `decision-cases-check` relies on, and a kept stray file therefore still fails the check, as it should. `just decision-cases-check` passes today (the directory holds `cases/dc-001..008.json`, `expected.json`, `manifest.json`, `policy.json` only).

### D-07 design (probe interruption)

Shape shared by the four probes [VERIFIED]: read key from `CARIMBO_ANTHROPIC_API_KEY` then `ANTHROPIC_API_KEY`; `CancellationTokenSource` fed from `Console.CancelKeyPress` (`e.Cancel = true`); `try { text = await run.ExecuteAsync(); atomic write to --out; "PROBE DONE"; return 0 } catch (OperationCanceledException) { "INTERRUPTED: spend so far ...; nothing was written"; return 130 }`. Differences: AgentProbe keeps `records` as a local and the in-flight `RunRecord` as a local of `Driver.RunAsync`; SchemaProbe's `ProbeRun` holds `doc`/`result` builders and a `calls` list; ModelProbe's `Run` holds `records` and a `ProbeBudget ledger` (Spent plus Assumed); Live's `LiveRun` holds `doc`, `calls` and `fixtureBodies`, writes `outPath` and fixture files itself in `WriteAllAtomically` (`Program.cs:1558`), and `ExecuteAsync` returns an int. Only ModelProbe tracks an assumed amount.

Design: one BCL-only file `dotnet/tools/LlmSpike/ProbeInterruption.cs`:
- `ProbeInterruption.RunAsync(string probe, string outPath, Func<Task<string>> execute, Func<string> partialRecord, Func<(decimal Spent, decimal? Assumed)> spend, ...)` wraps the call. Success: atomic write of the returned text to `outPath`. `OperationCanceledException`: sidecar with note `interrupted`. Any other exception: sidecar with note `crashed` and `ex.GetType().Name` (never the message: provider text may be in it), and, if `execute` already returned text but the final write threw, that text too. Always print `spend` and the sidecar path, return 130 for cancellation and a non-zero code (say 70) for a crash.
- Sidecar path `evals/runs/probes/<probe>-<utc yyyyMMddTHHmmssZ>.md` under the repo root (found by walking up to `dotnet/Carimbo.slnx`, as `FindCommittedSchema` does for the schema); `evals/runs/` is git-ignored, confirmed with `git check-ignore -v evals/runs/probes/x.md` -> `.gitignore:11:evals/runs/`.
- The helper refuses (throws before writing) if the sidecar path equals `outPath`, and its test asserts a sidecar run leaves a pre-existing `outPath` byte-identical.
- Each probe exposes a `PartialRecord()` that returns what it already has in memory (its `doc`/`calls`/`records` rendering), sanitised the way the final document is: the file headers state "shapes, counts, status codes and parse outcomes only: no key, prompt, tool result or model text". The Live spike's sidecar holds the `doc` text only, not `fixtureBodies` (raw response bodies destined for `Carimbo.Llm.Tests/Fixtures`).
- For AgentProbe, `Driver` should expose its current `RunRecord` (today a local) so the partial record includes the call in flight.

Offline tests (in `Carimbo.Llm.Tests`, link `ProbeInterruption.cs` next to `ProbeBudget.cs`; `Carimbo.Llm` already provides `ILlmGateway`): a fake gateway that answers one priced call and then throws `OperationCanceledException`, and one that throws `KeyNotFoundException`; the test's `execute` lambda drives the gateway and a `ProbeBudget`, and asserts: exit codes, the sidecar exists with the spend and assumed amounts, the `interrupted`/`crashed` note and the exception type name, `outPath` untouched, and nothing in the sidecar equals the key or a model string. This tests the helper contract. It does not exercise the four wiring sites. Cover those by (a) compilation and review, and (b) running `--dry-run` offline per probe with `--out` pointed at a scratch path (agent) and checking the normal output is unchanged (Schema and Model dry runs print only). Referencing the `LlmSpike` Exe project from a test project to reach the wiring would pull in the `Anthropic` package and top-level `Program`; I did not try it and do not recommend it.

### D-08 design (`labelled_not_run`)

- `grade_run` has `labels` (from `expected.json`) and `records`; compute `len(set(labels) - set(records))` and pass it to `build_summary` through `run_meta` (key `labelled_not_run`) so the three-argument signature that `test_silent_errors.py` and others use for the extraction summary is untouched (that is the extraction `build_summary` in `summary.py`; the decision `build_summary` is only called from `decision_grader.py:266`).
- `counts` becomes `{**counts, "total": len(cases), "labelled_not_run": n}`. `STATUSES` stays the ordered known tuple; `render_markdown` builds `count_text` from `STATUSES` first, then any other key of `counts` that is not `total` or `labelled_not_run`, sorted. `build_summary` already adds an unknown status to `counts` (`:138`), so only the renderer misses it.
- Header: keep `- cases: N (...)` and, when `counts.get("labelled_not_run", 0) > 0`, append `, M labelled not run` to that line (or add one line). Use `.get` so a published summary re-rendered without the key reads the old header. A run restricted with `carimbo-evals decisions --case ...` will also show a non-zero value, so word it as "labelled cases with no record", not as a failure.
- Readers: only `render_markdown` reads decision `counts`. `replay.py` `decision_projection` (`:657-681`) reads `accuracy`, `model_accuracy`, `guard`, `recipient_guard` and per-case projections, not `counts`. `gate.py:110` reads `counts` of an extraction summary and refuses a decision summary anyway; `compare` refuses decision summaries; `results.py` renders extraction tables. The published decision summary `evals/reports/decisions-claude-haiku-5-5-20261203t144003z/summary.json` has `counts` = `{'decided': 8, 'harness_error': 0, 'infrastructure_failure': 0, 'refused': 0, 'schema_invalid': 0, 'total': 8, 'truncated': 0}` and no `labelled_not_run` (read this session), so absence is the real case.
- Test that must change: `python/tests/test_decision_grader.py:623-640` (`test_the_committed_phase_3_1_runs_regrade_...`) asserts `summary[name] == stored[name]` for `"counts"` on two committed runs. After the change the regrade has the new key and the stored file does not. Compare `counts` with the new key removed from the regraded one (and assert it is `0` there). `test_decision_grader.py:800-811` compares the keys listed there against a `reference`, check whether `counts` equality survives (it compares `summary[key] == reference[key]` where both are regraded, so it should).

### D-21 tests

`test_repo_layout.py` already parses recipe bodies (`_recipes()`); extend it with a test that, for each of the four recipes, requires `grade_rc=0`, `|| grade_rc=$?` on the grade line, and the final exit logic. A behavioural check is cheap: cut the tail from `echo "summary:` to the end of the body, run it under `bash -c` with `run_rc` and `grade_rc` preset (and `run_dir=x`), and assert the exit codes (run 3 + grade 2 -> 3; run 0 + grade 2 -> 2; both 0 -> 0) and that `summary: x/summary.md` is printed. Existing assertions that must stay true after the edit: `_dev-split-run` must still contain `grade --run "${run_dir}" --cases data/dataset` exactly once (`test_repo_layout.py:678-691`), `_decisions-run` must contain `carimbo-evals grade-decisions` (`:371`). `test_e2e_live_tier.py` reads only `_live-ci-run` and `live-ci`, which this phase does not touch.

## Closeout proof (DEBT-17, DEBT-18)

### Frozen evidence (D-11), state today

- Tag: `v1.0` exists, "Extraction, measured", commit `25e8a527f457afbd9fc73089b41457aadaeab367`, 2026-12-03 21:01:13 -0300 (= 2026-12-04T00:01:13Z) [VERIFIED: `git tag -l -n1 v1.0`, `git log -1`].
- `git diff --quiet v1.0 -- data/dataset evals/reports evals/results evals/fixtures evals/gate/ci-subset.json` exits 0 today; the wider form `git diff --quiet v1.0 -- data evals schema python/src/carimbo_models dotnet/src/Carimbo.Extraction/PromptCatalog.cs` also exits 0 [VERIFIED: run this session].
- Prompt pin: `PromptCatalog.cs` is unchanged since `v1.0` (empty diff). The pin text `["extract-003"] = "be77df54dc23bdec817b572c18c40645bd15370e4b7796b96658f45bc056ac53"` is at `ExtractorTests.cs:191` now and was `private const string PinnedExtractPromptSha256 = "be77df54dc23bdec817b572c18c40645bd15370e4b7796b96658f45bc056ac53";` at `v1.0` (`:173`). **`ExtractorTests.cs` itself differs from `v1.0`** (a Phase 8 to 10 refactor: 42 insertions, 11 deletions), so D-11 must prove the pin by value, not by an empty file diff: `git show v1.0:dotnet/tests/Carimbo.Extraction.Tests/ExtractorTests.cs | grep -o be77df54dc23...` and the same on the working tree return the same hash, plus the empty `PromptCatalog.cs` diff and `The_catalog_holds_exactly_extract_002_and_extract_003_with_pinned_texts...` passing.
- Agent prompt and tool-list pins that Phase 11 must leave alone: `PinnedAgent001Sha256` and `PinnedUserTurnSha256 = "f903e1bf01724d77f43b43cc1f1c014e05421055c59c33bb6cab98d1beecc196"` (`AgentPromptTests.cs:11, 13`), `PinnedToolListSha256 = "8d4fb66f4eeba53d13c5473f5419227b98b9836dd2055fc368cc11da6a41cd68"` (`ToolsHostTests.cs:192`). `dotnet/src/Carimbo.Decisions` and `dotnet/src/Carimbo.Tools` are unchanged since `v1.0` (`git diff --quiet` exit 0), and IN-05's `Exists` removal will be the first change under `Carimbo.Decisions`; it does not touch the prompt catalog.
- How Phase 10 recorded it: `10-VERIFICATION.md` truth 4 and its Behavioral Spot-Checks table list the command (`git diff --quiet v1.0 -- data evals schema ...`), the exit code, and `just replay-gate` printing `gate: OK: 20 cases equal gate-baseline-1`. D-71 also records the HEAD sha at which the check ran. Do the same in D-72 and `11-VERIFICATION.md`, on the final tree.

### No live recipe ran (D-10), state today

1. `GH_TOKEN=$GITHUB_TOKEN gh run list --workflow live-eval.yml --limit 100 --json databaseId,createdAt --jq '[.[] | select(.createdAt > "2026-12-04T00:01:13Z")] | length'` printed `0` this session [VERIFIED]. The only two runs of that workflow are 46321129041 (2026-11-29T23:03:01Z, failure) and 46321908752 (2026-11-29T23:11:10Z, success), both before the tag. The workflow file is `.github/workflows/live-eval.yml`.
2. `git diff --quiet v1.0 -- docs/spikes` exits 0 and `git log v1.0..HEAD -- docs/spikes` is empty [VERIFIED].
3. Local supplement: `find evals/runs -maxdepth 1 -newermt "2026-12-04 00:01:13" ! -name 'replay-*' ! -name runs` printed nothing [VERIFIED]; every run directory newer than the tag is a keyless `replay-*` one. This is local evidence only (the directory is git-ignored), so cite it as such.
4. The Phase 8 to 10 summaries mention "paid" only in negations, recipe names and "possibly-paid" (a grep over the 8-, 9- and 10- `*-SUMMARY.md` found seven hits, none a spend). A grep cannot decide this on its own; record the hits and the manual reading in `11-VERIFICATION.md`.
5. README currently reports `Phase 8: US$0`, `Phase 9: US$0`, `Phase 10: US$0` in the Spend block (`README.md` near line 392); add `Phase 11: US$0`.

### Ledgers and todos (D-12), state today [VERIFIED: files read]

| Ledger | `open` | `total` | Notes |
|--------|--------|---------|-------|
| `01-REVIEW-DISPOSITION.md` | 0 | 17 | body table present |
| `02-REVIEW-DISPOSITION.md` | 0 | 15 | body table present |
| `03-REVIEW-DISPOSITION.md` | 0 | 8 | body table present |
| `03.1-REVIEW-DISPOSITION.md` | **18** | 29 | 136 lines, frontmatter only: **no body table**; WR rows carry a `commit:` field, the 18 IN rows are `disposition: open` |
| `04-REVIEW-DISPOSITION.md` | 0 | 12 | IN-04 `skipped` with the won't-fix reason in the Source cell |

- The closed-row form (Phase 10's commit `2109118`): flip `disposition: open` to `fixed` in the frontmatter, set `open: 0`, and give the body table a `Source` cell such as `plan 10-04 (6871465, bacd97b)` or, for won't-fix, `won't fix: <reason>` with disposition `skipped`. For 3.1, write the whole body table (header `# Phase 03.1: Code Review Disposition`, the 29-row table, and the standing `Dispositions:` footer copied from `10-REVIEW-DISPOSITION.md`). The existing WR rows already have commits in their frontmatter (`d7dfe48`, `04d446c`, ...), so their Source cells can read `commit d7dfe48`. Whether the GSD review-disposition gate regenerates a missing body (as it did for the `| open | - |` rows seen in the Phase 3 diff) is not something I ran; see Assumption A5. Writing the table by hand in the same structure is safe either way.
- Total carried findings: the 16 todos list 10 (Phase 1: IN-01..09 + WR-06) + 12 (Phase 2: IN-01..08 + WR-01, WR-02, WR-04, WR-05) + 6 (Phase 3: IN-01..03 + WR-02, WR-03, WR-04) + 11 (Phase 4: IN-01..08 + WR-02, WR-03, WR-04) + 18 (Phase 3.1) = 57 [VERIFIED: sum of the todo `findings`/title lists and STATE.md's "57 open review findings of phases 1 to 4 and 3.1"]. D-13 asks for fixed vs won't-fix counts "measured from the five ledgers": the ledgers count 118 `fixed` and 2 `skipped` over all phases, but those totals include non-carried findings, so count by id against the 57 rather than by file totals. Won't-fix today: Phase 4 IN-04 (and Phase 5 IN-07 is outside the 57).
- Todos: `.planning/todos/pending/` holds exactly one file (`2026-12-03-phase-3-1-open-review-info-findings-in-01-to-in-18.md`); `.planning/todos/completed/` holds 15 files named `2026-12-03-*` plus one older unrelated file (`2026-10-09-thin-agent-slice-before-measurement.md`). The 16-of-16 check is therefore `ls .planning/todos/completed/2026-12-03-*.md | wc -l` = 16 after the move, not the directory count. Form of a move (commit `0960bcb`): `git mv`, add `completed: <date>` and `status: completed` to the frontmatter, and remove the todo from STATE.md's `### Pending Todos` (`STATE.md:438-440`).

### Docs-check range (D-09)

Three text locations plus the loop, enforced by `python/tests/test_readme_drift.py` `docs_range_drift`: `justfile` comment above `docs-check:` (`justfile:76`, "D-18 to D-71"), the `for id in D-18 ... D-71; do` loop (`justfile:79`, must list every id from D-18 to the newest `## D-NN ` heading, space separated), `AGENTS.md:64` row and `README.md:475` row (each must contain exactly one `D-18 to D-NN`). Adding `## D-72 ` to `docs/DECISIONS.md` makes the test fail until all four are moved together. D-35 and D-36 headings are at `DECISIONS.md:770` and `:805`; the stamp form is a line `**Refined by:** D-72 (2026-12-16)` directly under the heading (D-37 at `:832-833` is the model; D-35 and D-36 have none yet, and D-38/D-39 refine them without stamps, which is existing, harmless drift).

### README edits (D-13), current text

`README.md:7` milestone sentence (ends "Phase 10, Pipeline findings, is complete (2026-12-15)."); Status row `:24` (`Not started`); `### Pipeline findings (Phase 10)` section at `:126` is the template for the new section; Spend block `:380-394`; Verification bullets `:396-407`: the Phase 3.1 bullet at `:403` ends "...and the 18 info findings stay open in [`03.1-REVIEW-DISPOSITION.md`](...)." (the sentence to replace); the `docs-check` row `:475`; Layout block `:542-566` (mention `dotnet/tests/Shared` and the probe sidecar directory if desired). `test_readme_drift.py` also checks Status rows vs ROADMAP, verification links and that every run directory under `evals/results` and `evals/reports` is linked, so add no unlinked run directory (none is added here).

## Common Pitfalls

### Pitfall 1: The exact tool-set gate rejects the test servers
**What goes wrong:** after D-04, four `AgentToolboxFaultTests` fail with `protocol_error` at connect.
**Why:** `FaultServer` serves `slow_tool` and `long_error` (`AgentToolboxFaultTests.cs:139-153`), and a new IN-02 test needs a third fault tool.
**How to avoid:** Pattern 2 (optional `expectedTools`). Tests: missing tool, extra read-only tool, exact set (use a `WritingTools`-style in-process server serving a subset, a superset, and `CaseToolCatalog.Names`), and `not_read_only` still wins when a write tool is also listed.
**Warning signs:** `Assert.Equal("timeout", ex.ErrorKind)` failing with `protocol_error`.

### Pitfall 2: `counts` equality in an old test
**What goes wrong:** `test_the_committed_phase_3_1_runs_regrade_with_the_recipient_key_null_and_nothing_else_changed` fails after `labelled_not_run` is added.
**How to avoid:** compare `counts` after removing the new key from the regraded summary, and assert the key is `0`.

### Pitfall 3: D-02's enum list is incomplete
**What goes wrong:** `EvalEndpoint.cs:704` and `AgentRunner.SnakeCase` keep a second spelling; the finding closes "fixed" while the divergence it describes remains.
**How to avoid:** move both, list them in the ledger row, and say the Llm-layer sites stay because `Carimbo.Llm` has no Domain reference (Open Question 1).

### Pitfall 4: A shared file that does not compile in one consumer
**What goes wrong:** `dotnet build` fails in `Carimbo.Tools.Tests` on `LlmRequest`.
**How to avoid:** split the shared folder by dependency set (Architecture), and link each file only where its references exist.

### Pitfall 5: Closing ledger rows before the fix commits exist
**What goes wrong:** `plan 11-MM (sha)` needs the commit hash; closing in the same commit as the fix is impossible.
**How to avoid:** the ledger plan runs after the fix plans (CONTEXT's discretion note already asks for ledger and D-72 before the README plan); D-72's per-item commit list has the same dependency.

### Pitfall 6: `FreePort` fix that makes the test hang
**What goes wrong:** keeping a `TcpListener` started (bound and listening) completes the handshake without an accept, so `McpClient` waits until the 30 s connect timeout and the assertion `transport_error` becomes `timeout`.
**How to avoid:** bind a raw `Socket` to `127.0.0.1:0`, do not call `Listen`, keep it alive for the test. On Linux a bound but not listening TCP socket refuses connections; I confirmed it with a Python probe (`ConnectionRefusedError [Errno 111]`) [VERIFIED: Linux; the .NET `Socket` call is not run, see A1].

### Pitfall 7: Probe verification that rewrites a committed doc
**What goes wrong:** `--agent-probe --dry-run --out docs/spikes/03-agent-probe.md` overwrites the committed record (`AgentProbe.cs:200`), which breaks D-10 item 2.
**How to avoid:** always pass `--out <scratch>/x.md` when exercising any probe offline, and re-run `git diff --quiet v1.0 -- docs/spikes` at the end. Do not run `just agent-probe`, `schema-probe`, `model-probe` or `spike-live`: they are the paid recipes.

### Pitfall 8: Tool names in the new `protocol_error` message
**What goes wrong:** a host that lists a very long or odd tool name puts it into the response record (`ToolFailure.ErrorMessage`).
**How to avoid:** the toolbox's own contract is "fixed message (kinds, never bodies or paths)" (`AgentToolbox.cs` `Map` doc), and the `not_read_only` message already embeds `tool.Name`. D-04 asks for names, so clip each to 64 characters and the whole message to `MaxErrorLength`, surrogate-safe. Test with a 200-character name.

### Pitfall 9: The frozen proof read as "no file differs"
**What goes wrong:** `git diff v1.0 -- dotnet/tests/Carimbo.Extraction.Tests/ExtractorTests.cs` is non-empty (earlier phases refactored the pin table), so a blanket "tests unchanged" check fails for a harmless reason.
**How to avoid:** prove the prompt by `PromptCatalog.cs` diff plus the pin value in both trees (D-11 section above).

### Pitfall 10: Order-dependent shared-file edits
**What goes wrong:** IN-06 (`AgentToolboxFaultTests.cs`), IN-02 (same file), IN-10 (`AgentTestSupport.cs`, `AgentTerminalStateTests.cs`, `DecisionEndpointTests.cs`), IN-11 (`AgentTerminalStateTests.cs`, `DecisionTracingTests.cs`) and IN-12 (`AgentTerminalStateTests.cs`) touch the same files; parallel plans collide.
**How to avoid:** one plan owns each file at a time; run IN-10/IN-09 first, then the rest of the .NET test edits serially, with Python and justfile plans in parallel (they share no file with the .NET plans; `justfile` is touched by IN-17 and the docs-check loop, so those two are serial).

## Code Examples

### IN-02 surrogate-safe truncate (the review's code)
```csharp
// Source: 03.1-REVIEW.md IN-02, dotnet/src/Carimbo.Agent/AgentToolbox.cs
private static string Truncate(string text)
{
    if (text.Length <= MaxErrorLength) return text;
    var end = char.IsHighSurrogate(text[MaxErrorLength - 1]) ? MaxErrorLength - 1 : MaxErrorLength;
    return text[..end];
}
```

### IN-06 gate inside the existing try (sketch)
```csharp
// Source: derived from AgentToolbox.cs:76-88 and CaseToolCatalog.Names (CaseToolCatalog.cs:47)
var listedNames = listed.Select(t => t.Name).ToList();
var expected = _expectedTools; // default CaseToolCatalog.Names
var missing = expected.Except(listedNames, StringComparer.Ordinal).ToList();
var unexpected = listedNames.Except(expected, StringComparer.Ordinal).ToList();
if (missing.Count > 0 || unexpected.Count > 0)
{
    throw new AgentToolException("protocol_error", Describe(missing, unexpected)); // clip names; cap length
}
```
Throwing inside the `try` keeps the existing `catch` that disposes `client` and maps through `Map` (an `AgentToolException` maps to itself).

### IN-11 port that refuses without hanging
```csharp
// Source: pattern; Linux behaviour confirmed with a Python bind-without-listen probe
using var reserved = new Socket(AddressFamily.InterNetwork, SocketType.Stream, ProtocolType.Tcp);
reserved.Bind(new IPEndPoint(IPAddress.Loopback, 0));
var port = ((IPEndPoint)reserved.LocalEndPoint!).Port; // never Listen: connects are refused, the port cannot be taken
```

### D-05 pin test (sketch)
```python
# Source: derived from runner.py:335-337 and the constants listed above
def _const(path: Path, name: str) -> int:
    match = re.search(rf"\bconst int {name} = (\d+);", path.read_text(encoding="utf-8"))
    assert match, f"{path} has no 'const int {name} = <literal>;'"
    return int(match[1])

def test_decision_timeout_covers_the_host_step_ceiling_at_the_default_retries_and_timeout() -> None:
    api = REPO_ROOT / "dotnet/src/Carimbo.Api/Program.cs"
    steps = _const(REPO_ROOT / "dotnet/src/Carimbo.Agent/AgentSettings.cs", "MaxStepsLimit")
    assert DECISION_SPEC.timeout_s == steps * (_const(api, "DefaultMaxRetries") + 1) * _const(api, "DefaultTimeoutSeconds")
```

### D-21 status tail
```bash
# Source: justfile _live-ci-run:603-646 (shape), applied to the four recipes
grade_rc=0
if [ -f "${run_dir}/cases.jsonl" ]; then
  ... carimbo-evals grade ... || grade_rc=$?
fi
echo "summary: ${run_dir}/summary.md"
if [ "${run_rc}" -ne 0 ]; then exit "${run_rc}"; fi
exit "${grade_rc}"
```

## State of the Art

Not applicable: no library or API choice. One repo-internal note: `AgentToolbox.cs` and the Tools host were last changed in Phase 3.1/7; the `McpClient` API used here is ModelContextProtocol 2.2.0 as pinned.

## Runtime State Inventory

Not a rename/refactor/migration phase in the data sense: no stored string, live service config, OS registration or secret is renamed. For completeness: stored data, live service config, OS-registered state and secrets/env vars: none affected (verified by scope: the changes are source, tests, justfile, docs, planning files). Build artifacts: new linked files change what each test assembly compiles; `bin/` and `obj/` are git-ignored and rebuild on the next `dotnet build`.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | A .NET `Socket` bound to `127.0.0.1:0` and never put into `Listen` refuses connections on Linux and on the CI runner the same way the Python probe did | Pitfall 6, Code Examples | The unreachable-host test could hang or pass for the wrong reason; verify by running the test once and checking `ErrorKind == "transport_error"` |
| A2 | The surrogate pair survives the MCP error path (server `McpException` message -> JSON -> client `TextContentBlock`) so index 299 is a high surrogate on the client side | IN-02 row | The test would not exercise the truncation; check the received string length and chars in the test before asserting |
| A3 | (same item as A2, restated for the plan) the IN-02 test can reach `Truncate` through `FaultServer` without `InternalsVisibleTo`; if not, add `<InternalsVisibleTo Include="Carimbo.Agent.Tests" />` and make `Truncate` internal | IN-02 row | Small csproj edit instead |
| A4 | The ASP.NET Core server activity is exported within about 2 s of the response in the in-process host | IN-11 row | Test is flaky; D-18 already allows dropping the claim instead |
| A5 | The GSD review-disposition gate either leaves a hand-written body table alone or regenerates the same structure from the frontmatter | Ledgers | A re-run could blank hand-written Source cells; if `gsd-tools` is run on 03.1 after the edit, re-read the table |
| A6 | `Wire.EnumName` for a value that is not a defined member should throw `ArgumentOutOfRangeException` (the serializer path throws `JsonException`) | D-02 design | Only matters for a caller passing an undefined enum; no current caller does |
| A7 | The extra enum sites beyond D-02's list (`EvalEndpoint.cs:704`, `AgentRunner.SnakeCase`, `tools/DecisionCases` x3) are intended by "every site" | IN-04 row | If the user wants only the listed sites, the ledger row must name what was left; low risk, same strings |

## Open Questions

1. **How far does "every site" in D-02 reach?**
   - What we know: D-02 names 4 + 1 + 5 sites. The tree has two more production sites in assemblies that reference Domain (`EvalEndpoint.cs:704`, `AgentRunner.cs:592`), three in the DecisionCases tool, and two in `Carimbo.Llm` (`LlmCacheStore.cs:423` writes a stored cache-entry field, `TracingLlmGateway.cs:124` tags spans) which cannot reference `Wire`.
   - What's unclear: whether to move the Llm-layer ones by giving Llm its own helper (not Domain), which changes stored cache bytes' production path.
   - Recommendation: move `EvalEndpoint.cs:704`, `AgentRunner.SnakeCase` and the three DecisionCases sites; leave the two Llm sites and say so in the IN-04 ledger row (the cache-entry format must not move, and Llm has no Domain reference).

2. **Where does the partial-record text of each probe come from?**
   - What we know: each probe has in-memory state (`doc`, `calls`, `records`); none exposes a partial render except by reading its fields.
   - What's unclear: whether a plain call-list sidecar is enough or the user wants a doc-shaped partial.
   - Recommendation: CONTEXT leaves format to discretion; use the existing sanitised in-memory text plus a `calls so far` list and the spend lines, prefixed with the interrupted/crashed header.

3. **Per-probe wiring is not covered by the helper tests.**
   - Recommendation: add one structural test per probe only if cheap (for example, a test that the four `RunAsync` bodies call `ProbeInterruption.RunAsync`, by reading the source); otherwise rely on review plus the offline `--dry-run` runs described in Pitfall 7. Decide at planning.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| devenv | all verify commands (`devenv shell -- ...`) | yes | 2.4.0 | none needed |
| dotnet SDK | .NET build/test/format | yes | 10.0.400 (`dotnet --version`) | none needed |
| just | recipes | yes | 1.58.0 | none needed |
| uv | Python env | yes | 0.12.11 | none needed |
| gh + `$GITHUB_TOKEN` | D-10 item 1 | yes (token present; read-only call returned data) | n/a | n/a |
| git tag `v1.0` | D-11 | yes | commit 25e8a52 | none |
| provider key | paid recipes | not needed and must not be used | n/a | all verification is keyless |

**Missing dependencies:** none. `devenv shell` creates `.devenv/` roots; per the user's footprint ledger, run it from the repo root that is already recorded and do not clean anything unprompted.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | xUnit v3 `xunit.v3` 4.0.1 on Microsoft.Testing.Platform (.NET); pytest (markers `e2e`, `live`; `e2e` deselected by default) |
| Config file | `global.json`, `dotnet/Directory.Build.props` (`TreatWarningsAsErrors`), `.editorconfig`, `python/pyproject.toml` |
| Quick run command (.NET) | `devenv shell -- bash -c 'cd dotnet && dotnet test --project tests/Carimbo.Agent.Tests'` (swap the project; add `-- --filter-class Carimbo.Agent.Tests.AgentToolboxFaultTests` to narrow) |
| Quick run command (Python) | `devenv shell -- uv run --project python pytest python/tests/test_decision_runner.py python/tests/test_decision_grader.py python/tests/test_repo_layout.py -q` |
| Full suite command | `devenv shell -- just check` (runs dotnet-check, py-check, schema-check, datagen-check, dataset-check, decision-cases-check, e2e, docs-check, secrets-check) |
| Baseline counts (Phase 10 final tree) | .NET 2565 passed, pytest 3993 passed / 1 skipped, e2e 42 passed (`10-VERIFICATION.md`); the Phase 11 totals will be higher |

### Phase Requirements to Test Map

| Req ID | Decision / finding | Behavior | Test type | Automated command | File exists? |
|--------|--------------------|----------|-----------|-------------------|-------------|
| DEBT-15 | D-04 / IN-06 | missing tool, extra read-only tool, exact set, `not_read_only` first, long-name clip | unit (real in-process MCP servers) | `devenv shell -- bash -c 'cd dotnet && dotnet test --project tests/Carimbo.Agent.Tests'` | partly; new tests in `AgentToolboxFaultTests.cs` / `AgentTerminalStateTests.cs` (Wave 0) |
| DEBT-15 | D-15 / IN-02 | high surrogate at index 299 is dropped | unit | same project, `--filter-class Carimbo.Agent.Tests.AgentToolboxFaultTests` | new test (Wave 0) |
| DEBT-15 | D-02 / IN-04 | `EnumName` agrees with `Wire.Options` for all 15 enum types; undefined/flags/aliased throw | unit | `devenv shell -- bash -c 'cd dotnet && dotnet test --project tests/Carimbo.Domain.Tests'` and Agent.Tests | new (Wave 0) |
| DEBT-15 | D-02 | golden responses byte-identical | integration | `devenv shell -- bash -c 'cd dotnet && dotnet test --project tests/Carimbo.Api.Tests -- --filter-class Carimbo.Api.Tests.GoldenResponseTests --filter-class Carimbo.Api.Tests.DecisionGoldenResponseTests'` then `git diff --quiet -- data/contract` | yes |
| DEBT-15 | D-01, D-03 / IN-09, IN-10 | shared files compile in every consumer; one `Leaks` helper with intent words, `context` in message; strict check passes on the 8 committed cases | unit | `devenv shell -- just dotnet-check` (build -warnaserror, format, all tests) | new `Leaks` self-tests move with the helper (Wave 0) |
| DEBT-15 | D-06 / IN-05 | `Exists` gone; a stray file survives a generator write; `--check` unchanged | unit + script | `devenv shell -- bash -c 'cd dotnet && dotnet test --project tests/Carimbo.Decisions.Tests'`; `devenv shell -- just decision-cases-check` | new `DecisionDirectoryTests` (Wave 0) |
| DEBT-15 | D-07 / IN-03 | interrupt and crash write a sidecar, never `--out`, exit non-zero, no secret text | unit (fake gateway) | `devenv shell -- bash -c 'cd dotnet && dotnet test --project tests/Carimbo.Llm.Tests'` | new `ProbeInterruptionTests` (Wave 0) |
| DEBT-15 | D-14, D-16, D-17, D-18 / IN-01, 07, 08, 11, 12 | renames, prompt phrases, port, switch, tracing assertion | unit | `devenv shell -- just dotnet-check` | existing files edited |
| DEBT-15 | D-05, D-19, D-20 / IN-13..16 | 9000 s pin to the three .NET constants; `StrictModel`; id pattern and duplicates | unit | `devenv shell -- uv run --project python pytest python/tests/test_decision_runner.py python/tests/test_decision_models.py python/tests/test_decision_grader.py -q` | edited + new (Wave 0) |
| DEBT-15 | D-08 / IN-18 | `labelled_not_run`, header note, unknown status in breakdown, tolerance of absence, committed-run regrade test adjusted | unit | `devenv shell -- uv run --project python pytest python/tests/test_decision_grader.py python/tests/test_replay.py -q` | edited + new (Wave 0) |
| DEBT-15 | D-21 / IN-17 | four recipes keep grade status and print the summary line | unit (bash tail) | `devenv shell -- uv run --project python pytest python/tests/test_justfile_args.py python/tests/test_repo_layout.py -q` | new test in `test_repo_layout.py` (Wave 0) |
| DEBT-15 | scripted decision e2e and decision replay still pass | e2e over HTTP; keyless replay | e2e, integration | `devenv shell -- uv run --project python pytest python/tests/test_e2e_decisions.py python/tests/test_e2e_decision_replay.py -q -m e2e`; `devenv shell -- just replay decisions-claude-haiku-5-5-20261203t144003z` | yes |
| DEBT-15 | prompt and tool-list pins unchanged | unit | `devenv shell -- bash -c 'cd dotnet && dotnet test --project tests/Carimbo.Decisions.Tests -- --filter-class Carimbo.Decisions.Tests.AgentPromptTests'` and `... tests/Carimbo.Tools.Tests -- --filter-method "*served_tool_list_is_pinned*"` | yes |
| DEBT-17 | D-11 | frozen paths empty diff; prompt pin value equal; dataset and replays | script | `git diff --stat v1.0 -- data/dataset evals/reports evals/results evals/fixtures evals/gate/ci-subset.json` (prints nothing); `git diff --quiet v1.0 -- dotnet/src/Carimbo.Extraction/PromptCatalog.cs`; `git show v1.0:dotnet/tests/Carimbo.Extraction.Tests/ExtractorTests.cs \| grep -c be77df54dc23bdec817b572c18c40645bd15370e4b7796b96658f45bc056ac53` equals the working-tree count; `devenv shell -- just dataset-check`; `devenv shell -- just replay-all`; `devenv shell -- just replay-gate` | commands exist |
| DEBT-17 | D-10 | no live recipe ran | script | the `gh run list ... --jq` command above prints `0`; `git diff --quiet v1.0 -- docs/spikes`; README Spend block read | commands exist |
| DEBT-18 | D-12 | all five ledgers `open: 0`, each closed row has a commit or reason; 16 todos completed | script | `grep -H '^open:' .planning/phases/{01-walking-skeleton,02-validated-extraction,03-replayable-runs,03.1-thin-agent-slice,04-synthetic-dataset}/*-REVIEW-DISPOSITION.md`; `grep -c 'disposition: open' ` on each (0); `ls .planning/todos/completed/2026-12-03-*.md \| wc -l` = 16; `ls .planning/todos/pending` empty | commands exist |
| DEBT-15/18 | D-09, D-13 | docs-check range, README Status row, verification link, results links | unit | `devenv shell -- uv run --project python pytest python/tests/test_readme_drift.py -q`; `devenv shell -- just docs-check` | yes |

### Sampling Rate
- **Per task commit:** the quick command for the touched stack (one .NET test project, or the three Python files).
- **Per wave merge:** `devenv shell -- just dotnet-check` and `devenv shell -- just py-check`; add `devenv shell -- just replay-gate` after any wave that touches the Api, the grader or the runner.
- **Phase gate (before `/gsd-verify-work`):** `devenv shell -- just check`, `devenv shell -- just e2e`, `devenv shell -- just replay-all`, `devenv shell -- just replay-gate`, `devenv shell -- just dataset-check`, plus the D-10 and D-11 commands in the table, all green on the final tree.
- **Max feedback latency:** about 60 s for the quick commands (xUnit project or three pytest files).

### Wave 0 Gaps
- [ ] `dotnet/tests/Shared/{Repo,Leaks,Scripts,InProcessToolsHost}.cs` and the csproj links for Agent, Api, Decisions, Tools tests (D-01, D-03)
- [ ] `AgentToolboxFaultTests.cs`: `expectedTools` for `FaultServer`, new surrogate-error tool; new gate tests (IN-06, IN-02)
- [ ] `WireEnumNameTests` (Domain.Tests unit, Agent.Tests or Api.Tests exhaustive agreement) (IN-04)
- [ ] `dotnet/tools/DecisionCases/DecisionDirectory.cs` plus `DecisionDirectoryTests` and its link in `Carimbo.Decisions.Tests.csproj` (IN-05)
- [ ] `dotnet/tools/LlmSpike/ProbeInterruption.cs` plus `ProbeInterruptionTests` and its link in `Carimbo.Llm.Tests.csproj` (IN-03)
- [ ] Python: D-05 pin test, `labelled_not_run` and unknown-status tests, id-pattern and duplicate tests, recipe-tail test; edit `test_decision_runner.py:294` and `test_decision_grader.py:637`
- [ ] Framework install: none (all frameworks already present)

## Security Domain

`security_enforcement` is not set to false in `.planning/config.json` (key absent), so it applies. This phase adds no endpoint, auth or crypto; the relevant surface is input handling, file handling and what text reaches records.

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | unchanged |
| V3 Session Management | no | unchanged |
| V4 Access Control | no | unchanged |
| V5 Input Validation | yes | `discover_decision_cases` id pattern and duplicate check (IN-15); exact tool-set gate (IN-06); surrogate-safe clip (IN-02) |
| V6 Cryptography | no | none added; SHA-256 pins unchanged |
| V8/V12 file handling | yes | generator deletes only `cases/*.json` and the three named files (IN-05); probe sidecar under git-ignored `evals/runs/probes/`, never `--out` (IN-03) |
| V7 logging/records | yes | sidecar and `protocol_error` message carry shapes, counts, type names and clipped tool names, never keys, prompts, tool results or model text |

### Known Threat Patterns

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Path traversal through a manifest `case_id` (`../x`) | Tampering | pattern `^[a-z0-9][a-z0-9-]{0,63}$` before the path is built (IN-15); the .NET side already applies it (`CaseIds.IsValid`) |
| Wrong or hostile MCP server answers the tool list | Spoofing / Tampering | exact tool-set equality plus the existing read-only gate, before any paid call (IN-06); loopback-only URL is already enforced at startup |
| Untrusted text from the host in a record | Information disclosure | clip names and message length (Pitfall 8) |
| Paid-run evidence overwritten or lost | Repudiation | sidecar, never the committed doc; exit non-zero (IN-03) |
| Secret leakage into a sidecar | Information disclosure | helper records exception type only, not message; test asserts the key and a model string are absent |
| Generator destroying a person's file | Tampering | narrowed deletion and a printed "kept" list (IN-05) |

## Sources

### Primary (HIGH confidence) - read or run this session
- `.planning/phases/11-agent-findings-and-closeout/11-CONTEXT.md`, `03.1-REVIEW.md`, `03.1-REVIEW-DISPOSITION.md`, `10-VERIFICATION.md`, `10-VALIDATION.md`, `10-REVIEW-DISPOSITION.md`, ledgers 01, 02, 03, 04, 08, 09, `REQUIREMENTS.md`, `STATE.md`
- .NET: `AgentToolbox.cs`, `AgentRunner.cs`, `AgentContract.cs`, `AgentTelemetry.cs`, `AgentSettings.cs`, `Program.cs` (Api), `DecisionEndpoint.cs`, `EvalEndpoint.cs`, `Wire.cs`, `DecisionCase.cs`, `CaseToolCatalog.cs`, `AgentPromptCatalog.cs`, `AnthropicLlmGateway.cs`, `LlmContracts.cs`, `tools/DecisionCases/Program.cs`, `tools/LlmSpike/{AgentProbe,SchemaProbe,ModelProbe,Program,ProbeBudget}.cs`, every csproj under `dotnet/tests` and `dotnet/tools`, `Carimbo.slnx`, `Directory.Build.props`, `.editorconfig`, and the test files named in the table
- Python: `runner.py`, `decision_summary.py`, `decision_grader.py`, `decision_contract.py`, `contract.py`, `replay.py`, `gate.py`, `cli.py` (decisions options), `tests/test_decision_runner.py`, `test_decision_grader.py`, `test_repo_layout.py`, `test_justfile_args.py`, `test_readme_drift.py`, `test_e2e_live_tier.py`, `test_replay.py`
- `justfile` (`_skeleton-run`, `_dev-split-run`, `_eval-run`, `_decisions-run`, `_live-ci-run`, `docs-check`, `golden`, `check`), `README.md`, `AGENTS.md`, `docs/DECISIONS.md` (D-35, D-36, D-37, D-70, D-71)
- Commands run: `git tag`, `git diff v1.0 ...` over the frozen paths, `git check-ignore`, `gh run list` (read-only), the scratchpad link-file experiment with `dotnet build -warnaserror` and `dotnet format --verify-no-changes`, a Python bind-without-listen probe, and a JSON read of `evals/reports/*/summary.json` counts

### Secondary / Tertiary
- None. No web source was needed.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH, no change, read from csprojs
- Architecture and per-finding changes: HIGH, every location read; the shared-folder split and the toolbox parameter follow from project references I read
- Pitfalls: HIGH for 1, 2, 3, 4, 7, 9 (found by reading the affected test/recipe); MEDIUM for 6, 8 and the IN-02/IN-11 test mechanics (A1 to A4 not executed)
- Closeout state: HIGH, commands run

**Research date:** 2026-12-16
**Valid until:** until the next commit on `gsd/phase-11-agent-findings-and-closeout` changes the files listed (line numbers drift as plans land); re-grep the table's locations before editing.
