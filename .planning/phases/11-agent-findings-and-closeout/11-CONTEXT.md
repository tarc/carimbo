# Phase 11: Agent findings and closeout - Context

**Gathered:** 2026-12-16
**Status:** Ready for planning

<domain>
## Phase Boundary

Settle the 18 open Phase 3.1 info findings (IN-01 to IN-18 in `03.1-REVIEW-DISPOSITION.md`, ledger open 18 of 29): each ends fixed, or closed won't-fix with a written reason. Then close milestone v1.1 with proof:
- no measured evidence moved: the frozen paths equal the `v1.0` tag, and prompt `extract-003` and its pin are unchanged;
- no live recipe ran;
- the ledgers of Phases 1, 2, 3, 3.1 and 4 all read `open: 0`;
- all 16 carried-over todos are in `.planning/todos/completed/`.

Requirements: DEBT-15, DEBT-17, DEBT-18. The agent prompt and the served tool-list pins stay unchanged. The scripted decision e2e and the replay of the published decision run (`decisions-claude-haiku-5-5-20261203t144003z`) must still pass. No new capability is added.

</domain>

<decisions>
## Implementation Decisions

### Refactor reach (IN-04, IN-09, IN-10)
- **D-01:** **IN-10:** one `Repo.cs` and one scripted-fixture file live under `dotnet/tests/Shared/` and are linked into each test project that needs them with `<Compile Include="…" Link="…" />`. This follows the existing precedent in `Carimbo.Llm.Tests.csproj`, which links `tools/LlmSpike/ProbeBudget.cs`. The fixture file holds `Approve()` with the `CARIMBO0000177` evidence and the `ToolUse`/`Answer`/`Call`/`FourCalls` helpers. It also holds the in-process Tools host if it can be shared cleanly. The three `Repo.cs` copies (Agent, Decisions, Tools tests) and the fixture copies in `AgentTestSupport.cs` and `DecisionEndpointTests.cs` are removed. No new project is added to `Carimbo.slnx`. The inline repo-root finders in the other test projects (Domain, Extraction, Api, Llm, Validation) are left as they are, and the ledger row says so.
- **D-02:** **IN-04:** add a public `Wire.EnumName<T>(T value)` next to `Wire.EnumNames` in `Carimbo.Domain/Wire.cs`. **Every** site that converts an enum to its wire name uses it: the four the review names (`AgentContract.cs`, `AgentTelemetry.cs`, two in `DecisionEndpoint.cs`), the second `DecisionEndpoint.cs` cache-status site, and the five inline `JsonNamingPolicy.SnakeCaseLower.ConvertName(x.ToString())` calls in `EvalEndpoint.cs` (barcode status, severity, attempt kind, cache status, stop reason). Property-path naming in `Invoice.cs` and `DomainReflection.cs` converts property names, not enums, and is out of scope. A test asserts that `EnumName` agrees with `Wire.Options` serialization for every value of every enum on the wire. `just golden` must leave the golden responses byte-identical.
- **D-03:** **IN-09:** one `Leaks` helper lives in the shared folder of D-01. Every leak walk uses it: `ToolsHostTests`, `DecisionDatasetTests.Committed_case_files_carry_no_label` and `CaseToolCatalogTests`. It checks `decision-labels` and the intent words `approve-`, `escalate-` and `reject-` everywhere, and its assertion message includes `context` (tool and case). A pre-discussion grep found no intent word in the 8 committed `data/decision/cases/*.json` files, so the stricter check is expected to pass. Planning re-checks this rather than citing the grep.

### Agent guards (IN-05, IN-06, IN-16)
- **D-04:** **IN-06:** `ConnectAsync` in `AgentToolbox.cs` requires, after listing and before returning the session, that the listed tool names equal `CaseToolCatalog.Names` exactly: none missing and none extra. On a mismatch it throws `AgentToolException("protocol_error", …)` naming the missing and unexpected names, so the run ends before any model call. The existing `not_read_only` check stays. Tests cover a missing tool, an extra read-only tool, and the exact set. The served tool list and its pins do not change.
- **D-05:** **IN-16:** `DECISION_SPEC.timeout_s` in `python/src/carimbo_evals/runner.py` becomes 9000 s, which covers the host's step ceiling: `AgentSettings.MaxStepsLimit` 10 × (`DefaultMaxRetries` 2 + 1) × `DefaultTimeoutSeconds` 300 s per call. A test pins the product against the three .NET constants, so a change to one of them fails the check. Planning picks how the test reads them, for example by parsing the C# constants or through a cross-stack fixture. The trade-off, accepted, is that a hung request now waits longer before it is recorded as a harness error.
  - **Limit found after the discussion:** `Llm:Anthropic:MaxRetries` is configurable up to `MaxRetriesLimit` 5, and `Llm:Anthropic:TimeoutSeconds` has no upper bound (`Program.cs:299-308`). 9000 s therefore covers every `Agent:MaxSteps` value only at the default retries and per-call timeout. The runner comment and D-72 say exactly that: raising `MaxRetries` or `TimeoutSeconds` above their defaults still needs a larger `timeout_s`. The finding closes as fixed for the step setting it names.
- **D-06:** **IN-05:** delete `CaseStore.Exists` (`Carimbo.Decisions/DecisionCase.cs`) and its tests. The Api already returns 404 through `CaseNotFoundException` from `Load`. In write mode, the `DecisionCases` generator (`dotnet/tools/DecisionCases/Program.cs`) removes only stale `cases/*.json` files and the three known top-level files (`manifest.json`, `policy.json`, `expected.json`). Any other file under `data/decision` is listed on output and left in place. `just decision-cases-check` still passes, and a test shows a stray file surviving a write.

### Live-probe evidence (IN-03)
- **D-07:** **IN-03** applies to **all four** live probes, which share the shape: `AgentProbe.cs`, `SchemaProbe.cs`, `ModelProbe.cs` and the gateway spike in `dotnet/tools/LlmSpike/Program.cs`. On cancellation or on any unexpected exception, each probe writes the partial record to a git-ignored sidecar file: the calls so far, the spend so far (plus the assumed amount where the probe tracks one), and an "interrupted" or "crashed" note with the exception type. It **never** writes over the committed `docs/spikes/0N-*.md`. It prints the spend and the sidecar path either way, and exits non-zero. One shared helper serves the four probes. Offline tests drive the interrupt and crash paths with a fake gateway, with no paid call. They may link the probe source into `Carimbo.Llm.Tests` as `ProbeBudget.cs` is linked. The probe prompts, budgets and normal output paths are unchanged.

### Closeout proof (IN-18, DEBT-17, DEBT-18)
- **D-08:** **IN-18:** new decision summaries carry `counts.labelled_not_run`, the number of labelled cases with no record in the run (labels minus records). The `summary.md` header shows it when it is non-zero. `render_markdown` includes any unrecognised status key in the "cases: N (…)" breakdown. Every reader (grader, summary, `compare`, `results`, replay) tolerates the key's absence from the published decision `summary.json`. `decision_projection` in `replay.py` does not read `counts`, so `just replay-all` cannot move.
- **D-09:** One new decision record, **D-72 "Agent findings (refines D-35 and D-36)"**, in `docs/DECISIONS.md` in the style of D-69 to D-71. It records the exact tool-set gate (D-04), the 9000 s decision timeout ceiling (D-05), `labelled_not_run` (D-08), the probe sidecars (D-07) and the narrowed generator deletion (D-06), each with its commit. It states that the frozen evidence is byte-identical to `v1.0`. D-35 and D-36 gain a `**Refined by:** D-72` line. The `just docs-check` range moves to "D-18 to D-72" in the justfile, AGENTS.md and README.md together, which `python/tests/test_readme_drift.py` enforces. AGENTS.md text describing changed behaviour is updated in the same plan, if it describes it.
- **D-10:** The proof that no live recipe ran is recorded with its output in `11-VERIFICATION.md`:
  1. `gh run list --workflow live-eval.yml` shows no run created after the `v1.0` tag (2026-12-03 21:01 -0300). Use `GH_TOKEN=$GITHUB_TOKEN`.
  2. `git diff v1.0 -- docs/spikes` is empty, because every live probe rewrites its spike doc.
  3. The summaries of Phases 8 to 11 name no paid step.
  4. README reports US$0 for Phases 8 to 11.
- **D-11:** The frozen-evidence proof (DEBT-17) runs on the final tree: `git diff v1.0 --stat` over `data/dataset`, `evals/reports`, `evals/results`, `evals/fixtures` and `evals/gate/ci-subset.json` is empty; the `extract-003` prompt file and its SHA-256 pin are unchanged; and `just dataset-check`, `just replay-all` and `just replay-gate` pass.
- **D-12:** Closing the ledgers (DEBT-18): each 3.1 row closes with `plan 11-MM (sha)` or a won't-fix reason, in the form Phases 8 to 10 used, and `03.1-REVIEW-DISPOSITION.md` ends at `open: 0` of 29. Verification re-reads all five carried-over ledgers (01, 02, 03, 03.1, 04) for `open: 0`, and checks that every closed row carries a commit or a reason. The folded todo moves to `.planning/todos/completed/`, which makes 16 of 16 there.
- **D-13:** README, in the last plan:
  - the Phase 11 Status row reads `Complete (YYYY-MM-DD)`;
  - an "Agent findings (Phase 11)" narrative section is added;
  - the spend list gains `Phase 11: US$0`;
  - a `- Phase 11:` Verification bullet links `11-VERIFICATION.md`;
  - the Phase 3.1 bullet no longer says "the 18 info findings stay open" and instead says the ledger reads open 0 after Phase 11;
  - a **short v1.1 close**: the milestone sentence at the top says v1.1 is complete, and one paragraph gives the totals, measured from the five ledgers rather than written from memory (fixed and won't-fix of the 57 carried findings), the 16 todos completed, US$0 spent and the frozen paths equal to `v1.0`.

### Clear-cut findings (the review's own fix, no discussion needed)
- **D-14:** **IN-01:** delete the orphan comment above `DefaultTimeoutSeconds` in `dotnet/src/Carimbo.Api/Program.cs`, or move it to the `MaxRepairs` validation.
- **D-15:** **IN-02:** `Truncate` in `AgentToolbox.cs` does not end on a lone high surrogate, as the review's code shows. A test covers a high surrogate at index 299.
- **D-16:** **IN-07:** rename the test to `Every_property_of_the_root_and_EvidenceItem_has_a_description`. **IN-12:** rename it to `The_decision_agent_exposes_only_DecideAsync_and_only_the_four_read_only_tools_are_offered`.
- **D-17:** **IN-08:** in `AgentPromptTests.cs`, replace the weak required words `"none"` and `"warning"` with the phrases that carry each rule, taken from the committed prompt. The prompt and its SHA-256 pin are unchanged.
- **D-18:** **IN-11:**
  - `FreePort()` keeps the listener bound without accepting, or uses a reserved port, so there is no window between choosing the port and connecting.
  - The malformed-tool-conversation switch gets an explicit `"tool-use-input-not-json"` case and `_ => throw`, and each shape asserts the message names the expected turn or tool.
  - The tracing test asserts that an ASP.NET Core server span was exported, with a short wait. If that cannot be made reliable, the claim is dropped from the comment instead.
- **D-19:** **IN-13:** replace the stale sentence in `decision_contract.py` with the review's wording about `data/contract/decision-responses` and `test_decision_models.py`. **IN-14:** rename `_Strict` in `contract.py` to the public `StrictModel` and update both modules.
- **D-20:** **IN-15:** `discover_decision_cases` validates each `case_id` against the D-36 pattern `^[a-z0-9][a-z0-9-]{0,63}$` and raises `ValueError` on a duplicate.
- **D-21:** **IN-17:** four private recipes grade without capturing the status: `_decisions-run`, `_skeleton-run`, the dev-split run and the eval-run (checked during the discussion). In each, capture the grade status (`grade_rc`). Always print the `summary:` line, then exit with `run_rc` if it is non-zero, else with `grade_rc`. This is the shape `_live-ci` already uses. The `test_justfile_args.py` guard (D-71) must still pass.

### Process steps
- **D-22 [informational]:** No paid call and no live recipe in this phase. The probe changes (D-07) are tested offline only. Verification runs `just check`, `just e2e`, `just replay-all`, `just replay-gate` and `just dataset-check`, plus the D-10 and D-11 proofs.

### Claude's Discretion
- The sidecar's exact path and format (D-07), as long as it is git-ignored (for example `evals/runs/probes/<probe>-<utc>.md`) and never over a committed spike doc.
- How the D-05 pin test reads the .NET constants.
- Whether the in-process Tools host also moves into the shared folder (D-01), or only `Repo.cs` and the scripted-model fixtures.
- How `labelled_not_run` reads in the markdown header (D-08).
- Plan split and wave order, within one PR, with the README task (D-13) in the last plan and the ledger and D-72 work before it.

### Folded Todos
- `2026-12-03-phase-3-1-open-review-info-findings-in-01-to-in-18.md` (`resolves_phase: 11`, assigned by the v1.1 roadmap): DEBT-15, ledger `03.1-REVIEW-DISPOSITION.md` IN-01 to IN-18. It moves to `.planning/todos/completed/` when its rows close (D-12).

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### The findings
- `.planning/phases/03.1-thin-agent-slice/03.1-REVIEW.md` §Info (IN-01 to IN-18): each finding's file, issue and suggested fix. Line numbers are as reviewed and may have moved.
- `.planning/phases/03.1-thin-agent-slice/03.1-REVIEW-DISPOSITION.md`: the ledger this phase closes (open 18 of 29).
- `.planning/todos/pending/2026-12-03-phase-3-1-open-review-info-findings-in-01-to-in-18.md`: the folded todo.

### Milestone rules
- `.planning/REQUIREMENTS.md`: DEBT-15, DEBT-17, DEBT-18 and the done rule (won't-fix when a fix would move frozen evidence or need a paid call).
- `.planning/ROADMAP.md` §Phase 11: the four success criteria and the phase-end README rule.
- `.planning/PROJECT.md` §Current Milestone: the list of frozen evidence.
- `AGENTS.md`: branching, the README rules and the live-step caps.

### Prior closeout patterns
- `.planning/phases/10-pipeline-findings/10-CONTEXT.md`: the D-71 record style, the `plan NN-MM (sha)` ledger form, the docs-check range move and the verification command set.
- `.planning/phases/10-pipeline-findings/10-VERIFICATION.md`: how the frozen-path proof was recorded.
- `.planning/phases/0{1,2,3,4}-*/0N-REVIEW-DISPOSITION.md`: the other four ledgers, all reading `open: 0` today, to be re-read in verification.

### Decision records
- `docs/DECISIONS.md` §D-35 (Tools host and agent loop), §D-36 (decision-1 contract and grading), §D-69 to §D-71 (style of the v1.1 records).

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `<Compile Include="../../tools/LlmSpike/ProbeBudget.cs" Link="ProbeBudget.cs" />` in `dotnet/tests/Carimbo.Llm.Tests/Carimbo.Llm.Tests.csproj`: the linked-file precedent for D-01 and the probe tests of D-07.
- `Wire.EnumNames` (`dotnet/src/Carimbo.Domain/Wire.cs:340`): where `EnumName<T>` goes (D-02).
- `CaseToolCatalog.Names` (`dotnet/src/Carimbo.Decisions/CaseToolCatalog.cs:47`): the set the IN-06 gate compares against.
- `AgentSettings.MaxStepsLimit = 10` (`dotnet/src/Carimbo.Agent/AgentSettings.cs:28`): the input to D-05.
- `_live-ci`'s `run_rc` / `grade_rc` handling in the `justfile` (around line 603): the shape for D-21.

### Established Patterns
- Ledger rows close as `plan NN-MM (sha)`; won't-fix rows carry the reason in the ledger.
- Each v1.1 phase adds one decision record and moves the docs-check range in three files at once.
- New summary keys appear only in new runs, and readers tolerate their absence in published files (Phase 10 D-05).

### Integration Points
- `ConnectAsync` (`dotnet/src/Carimbo.Agent/AgentToolbox.cs:63`): the IN-06 gate goes after `ListToolsAsync`, inside the try, so `client` is disposed on failure.
- `decision_summary.py` (`counts`, `render_markdown`) and `decision_grader.py` (`grade_run`): IN-18.
- `replay.py` `decision_projection`: does not read `counts` (checked), so IN-18 is replay-safe.
- `_decisions-run` (justfile, around line 1018) and `_skeleton-run` (around line 250): IN-17.

</code_context>

<specifics>
## Specific Ideas

- In the IN-10 ledger row, state that the inline repo-root finders outside the three copied `Repo.cs` files were deliberately left in place.
- In the IN-03 row, record that the fix covers all four probes, not only the one named.
- The v1.1 totals in README are counted from the five ledgers' frontmatter at the time of the last plan, not written from memory.

</specifics>

<deferred>
## Deferred Ideas

- A permanent `just frozen-check` recipe (git diff against a tag over the frozen paths). The freeze is scoped to v1.1, so this belongs to whichever milestone next freezes evidence.
- Moving the remaining inline repo-root finders (Domain, Extraction, Api, Llm, Validation tests) onto the shared `Repo.cs`: test-only tidying beyond IN-10's named copies.
- Running `/gsd-audit-milestone` and `/gsd-complete-milestone` for v1.1: after Phase 11 ships, not part of the phase.

</deferred>

---

*Phase: 11-agent-findings-and-closeout*
*Context gathered: 2026-12-16*
