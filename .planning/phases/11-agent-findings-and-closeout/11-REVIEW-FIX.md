---
phase: 11-agent-findings-and-closeout
fixed_at: 2026-12-17T00:00:00Z
review_path: /home/tarci/projects/carimbo/.planning/phases/11-agent-findings-and-closeout/11-REVIEW.md
iteration: 3
findings_in_scope: 2
fixed: 2
skipped: 0
status: all_fixed
---

# Phase 11: Code Review Fix Report

**Fixed at:** 2026-12-17
**Source review:** /home/tarci/projects/carimbo/.planning/phases/11-agent-findings-and-closeout/11-REVIEW.md
**Iteration:** 3

**Summary:**
- Findings in scope: 2 (IN-06 and IN-07 of the round 3 review)
- Fixed: 2
- Skipped: 0

IN-06 and IN-07 were fixed in iteration 3 (commits d444d46 and 7492def). The other ten entries below are copied from the previous report so the record of the earlier runs survives this one: WR-05, IN-03, IN-04, IN-05, IN-01 and IN-02 were fixed in iteration 2 (commits 41ca9a8, a9d6600, 50bfc36, 4e4a5ba, bc0699b, e0603cc), and WR-01 to WR-04 in iteration 1 (commits 1c71464, 5ce1c3f, f5051c1, d271c70). Across the three rounds the totals are 0 critical, 5 warnings and 7 info findings, 12 in all, all fixed.

Each claim was re-checked against the source before fixing: `ProbeInterruption.RunAsync` still evaluated `console ?? Console.Out` in both catch branches, D-73 still cited `11-REVIEW.md, round 2, WR-05`, and the README Phase 11 bullet still linked `11-REVIEW.md` and said "two rounds". The round 2 report that lists WR-05 survives in commit `e7e3a1f` and the round 1 report in `aac6950` (found with `git log -- .planning/phases/11-agent-findings-and-closeout/11-REVIEW.md`).

## Verification

Ran in the main checkout on branch `gsd/phase-11-agent-findings-and-closeout` (no worktree, as the caller asked), after the last commit, with a clean working tree:

- `just dotnet-check` (after the IN-07 change): exit 0 (build with warnings as errors, format check, 2608 tests, 0 failed).
- `just py-check` (after the IN-06 change): exit 0 (4024 passed, 1 skipped, 42 deselected; the one warning is the existing dataset size-budget warning). This includes `python/tests/test_readme_drift.py`.
- `just docs-check`: `docs ok`.
- `git diff --quiet v1.0 -- data evals schema python/src/carimbo_models`: exit 0, so the frozen paths are untouched.

## Fixed Issues

### IN-06: D-73 and the README Phase 11 bullet cite a `11-REVIEW.md` round that this round overwrites

**Files modified:** `docs/DECISIONS.md`, `README.md`
**Commit:** d444d46
**Applied fix:** D-73 was written on this unshipped branch and its Context was already corrected in place by 79bea7c, so its source citation was corrected in place too, with no new superseding record. The Context sentence now names WR-05 by what survives: the report commit `e7e3a1f` (with a note that `11-REVIEW.md` holds only the latest round), `11-REVIEW-FIX.md` and `11-REVIEW-DISPOSITION.md`, and gives `aac6950` for the round 1 report of IN-01 and IN-02. The README Phase 11 bullet no longer links `11-REVIEW.md`: it says the code review found 0 critical issues, 5 warnings and 7 info findings over three rounds, all 12 fixed, explains that `11-REVIEW.md` holds only the latest round and cites `aac6950` and `e7e3a1f` for rounds 1 and 2 (as the Phase 7 bullet cites commits), describes round 3 (IN-06, IN-07), and links `11-REVIEW-FIX.md` (all three rounds) and `11-REVIEW-DISPOSITION.md` (12 findings). The totals were checked against the ledger (`total: 12`, ten fixed rows plus these two). `just docs-check` and `test_readme_drift.py` pass.

### IN-07: `console ?? Console.Out` is evaluated twice in `RunAsync`

**Files modified:** `dotnet/tools/LlmSpike/ProbeInterruption.cs`
**Commit:** 7492def
**Applied fix:** `RunAsync` resolves `var output = console ?? Console.Out;` once at its top and passes `output` to `Abort` in both catch branches. No behaviour changed; the interruption tests pass unchanged.

### WR-05: D-72 and the README still describe `--check` and the tool-set gate as they were before WR-03 and WR-04

**Files modified:** `docs/DECISIONS.md`, `README.md`, `AGENTS.md`, `justfile`
**Commit:** 41ca9a8
**Applied fix:** (iteration 2) following the file's convention (an entry is superseded by a new one, with a `**Refined by:**` stamp on the old one), added D-73 and stamped D-72 `**Refined by:** D-73 (2026-12-17)`; D-72's text is unchanged. D-73 supersedes three D-72 sentences: the tool-set gate also refuses a repeated name and its message order, `--check` separates `stale:` from `extra (not generated, remove by hand)` and still exits 1 for both, and only a Ctrl-C ends a probe as `interrupted`. The README Tool set, Generator and Probe interruptions bullets and the section's lead sentence follow, and the docs-check range moved from D-72 to D-73 in the `justfile` (comment and id loop), `AGENTS.md` and `README.md`. `just docs-check` and `test_readme_drift.py` pass. Wording of the decision: requires human verification that D-73 says what the code does (each claim was read against `Program.cs`, `DecisionDirectory.cs` and `AgentToolbox.cs`).

### IN-03: The README Phase 11 bullet cites counts from a `11-REVIEW.md` that every round overwrites

**Files modified:** `README.md`
**Commit:** a9d6600
**Applied fix:** (iteration 2) the Phase 11 bullet in Verification and UAT now names the two rounds as the Phase 10 bullet does (totals 0 critical, 5 warnings, 5 info; round 1 found 4 warnings and 2 info, round 2 found 1 warning and 3 info, all 10 fixed), says what each finding was, and links `11-REVIEW-FIX.md` and `11-REVIEW-DISPOSITION.md`. It does not claim a ledger count.

### IN-04: The `; duplicated:` part is appended after the lists it can be cut off by

**Files modified:** `dotnet/src/Carimbo.Agent/AgentToolbox.cs`, `dotnet/tests/Carimbo.Agent.Tests/AgentToolboxFaultTests.cs`
**Commit:** 50bfc36
**Applied fix:** (iteration 2) the message is now `missing: ...; duplicated: ...; unexpected: ...` (the duplicated part still only when a name repeats), so the 300-character cut drops unexpected names, not the repetition. `A_duplicate_is_still_named_when_many_long_unexpected_names_push_the_message_past_the_cut` (four catalog names, one repeat, six 100-character unexpected names) pins it; the WR-03 test assertion moved to the new order. The comment in the code says why.

### IN-05: Small duplication introduced by the fixes

**Files modified:** `dotnet/src/Carimbo.Agent/AgentToolbox.cs`, `dotnet/src/Carimbo.Agent/AgentRunner.cs`, `dotnet/tools/DecisionCases/DecisionDirectory.cs`
**Commit:** 4e4a5ba
**Applied fix:** (iteration 2) `McpAgentToolbox.MaxToolNameLength` is one `internal const` that `AgentRunner.Clip` also uses (its own copy is removed). `DecisionDirectory.Write` and `Check` both consume a private `Leftovers(directory, outputs)` that returns the leftover files in ordinal order, each with whether the generator owns it; it returns one interleaved list rather than two lists so the write-mode log keeps its order, and it is materialised before `Write` deletes anything. No behaviour changed; the existing `DecisionDirectoryTests` and Agent tests pass unchanged.

### IN-01: Any `OperationCanceledException` is reported as `interrupted` (exit 130), including HTTP timeouts

**Files modified:** `dotnet/tools/LlmSpike/ProbeInterruption.cs`, `dotnet/tools/LlmSpike/AgentProbe.cs`, `dotnet/tools/LlmSpike/ModelProbe.cs`, `dotnet/tools/LlmSpike/SchemaProbe.cs`, `dotnet/tools/LlmSpike/Program.cs`, `dotnet/tests/Carimbo.Llm.Tests/ProbeInterruptionTests.cs`
**Commit:** bc0699b
**Applied fix:** (iteration 2) `ProbeInterruption.RunAsync` takes the token the Ctrl-C handler cancels (`userCancellation`, required, after `spend`) and catches `OperationCanceledException` only `when (userCancellation.IsCancellationRequested)`; anything else, an `HttpClient` timeout included, falls to the crash branch as `crashed (TaskCanceledException)` with exit 70. The four probes pass their `cancellation.Token`. Tests: `A_request_timeout_is_a_crash_and_not_an_interruption` and `A_cancellation_while_the_ctrl_c_token_is_cancelled_is_an_interruption_even_as_a_TaskCanceledException`; the existing interruption tests now pass an already cancelled token.

### IN-02: A test swaps `Console.Out` process-wide

**Files modified:** `dotnet/tools/LlmSpike/ProbeInterruption.cs`, `dotnet/tests/Carimbo.Llm.Tests/ProbeInterruptionTests.cs`
**Commit:** e0603cc
**Applied fix:** (iteration 2) `RunAsync` takes an optional last parameter `TextWriter? console` (default `Console.Out`) and passes it to the private `Abort`, which writes its console line there. The crash-line test builds its own `StringWriter` and passes it; `Console.SetOut` is gone from the repository's tests.

### WR-01: Tool-name clip can split a surrogate pair, the same defect IN-02 fixed for the message tail

**Files modified:** `dotnet/src/Carimbo.Agent/AgentToolbox.cs`, `dotnet/src/Carimbo.Agent/AgentRunner.cs`, `dotnet/tests/Carimbo.Agent.Tests/AgentToolboxFaultTests.cs`, `dotnet/tests/Carimbo.Agent.Tests/AgentTerminalStateTests.cs`
**Commit:** 1c71464
**Applied fix:** (iteration 1) one shared `McpAgentToolbox.ClipSafe` that backs off a high surrogate at the cut now serves `NameList`, `Truncate` and `AgentRunner.Clip`. Covered by `A_host_tool_name_cut_inside_a_surrogate_pair_is_clipped_before_the_pair_and_the_message_stays_valid_text` (AgentToolboxFaultTests, hostile host via a raw tools/list) and `A_model_chosen_tool_name_cut_inside_a_surrogate_pair_is_clipped_before_the_pair` (AgentTerminalStateTests); both fail without the source change.

### WR-02: The `not_read_only` message copies the host's tool name with no clip

**Files modified:** `dotnet/src/Carimbo.Agent/AgentToolbox.cs`, `dotnet/tests/Carimbo.Agent.Tests/AgentToolboxFaultTests.cs`
**Commit:** 5ce1c3f
**Applied fix:** (iteration 1) the message now goes through `NameList` (64-character clip) and `Truncate`. Covered by `A_long_write_tool_name_is_clipped_to_64_characters_in_the_not_read_only_message` (100-character write tool).

### WR-03: The exact-set gate accepts a host that lists the same tool name twice

**Files modified:** `dotnet/src/Carimbo.Agent/AgentToolbox.cs`, `dotnet/tests/Carimbo.Agent.Tests/AgentToolboxFaultTests.cs`
**Commit:** f5051c1
**Applied fix:** (iteration 1) `RequireExpectedToolSet` also groups the listing by name and throws `protocol_error` with a clipped `; duplicated: ...` part when any name occurs twice. The message is unchanged when there is no duplicate, so the earlier assertions still hold. Covered by `A_host_that_lists_a_catalog_tool_twice_is_refused_naming_the_duplicate` (its expected text moved with IN-04 in iteration 2).

### WR-04: `DecisionCases --check` and write mode disagree about extra files, so the printed remedy cannot fix a kept file

**Files modified:** `dotnet/tools/DecisionCases/DecisionDirectory.cs`, `dotnet/tools/DecisionCases/Program.cs`, `dotnet/tests/Carimbo.Decisions.Tests/DecisionDirectoryTests.cs`
**Commit:** d271c70
**Applied fix:** (iteration 1) new `DecisionDirectory.Check` shares `IsOwned` with write mode. Check mode still exits 1 on any extra file, but prints `extra (not generated, remove by hand): data/decision/<path>` for a file write mode keeps, and prints the generator `Run:` hint only when a `stale:` file exists. `data/decision` is unchanged. Covered by `Check_of_a_matching_directory_finds_nothing`, `Check_calls_a_missing_or_different_output_and_an_owned_leftover_stale_and_a_kept_file_extra` and `A_file_Check_calls_extra_is_still_there_after_write_mode_and_is_still_extra`; also exercised by hand with a scratch `data/decision/README.md` (removed afterwards).

---

_Fixed: 2026-12-17_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 3_
