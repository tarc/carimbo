---
phase: 11-agent-findings-and-closeout
reviewed: 2026-12-17T19:00:00Z
depth: standard
files_reviewed: 14
files_reviewed_list:
  - AGENTS.md
  - README.md
  - docs/DECISIONS.md
  - dotnet/src/Carimbo.Agent/AgentRunner.cs
  - dotnet/src/Carimbo.Agent/AgentToolbox.cs
  - dotnet/tests/Carimbo.Agent.Tests/AgentToolboxFaultTests.cs
  - dotnet/tests/Carimbo.Llm.Tests/ProbeInterruptionTests.cs
  - dotnet/tools/DecisionCases/DecisionDirectory.cs
  - dotnet/tools/LlmSpike/AgentProbe.cs
  - dotnet/tools/LlmSpike/ModelProbe.cs
  - dotnet/tools/LlmSpike/ProbeInterruption.cs
  - dotnet/tools/LlmSpike/Program.cs
  - dotnet/tools/LlmSpike/SchemaProbe.cs
  - justfile
findings:
  critical: 0
  warning: 0
  info: 2
  total: 2
  necessity: 0
status: issues_found
---

# Phase 11: Code Review Report (round 3, incremental)

**Reviewed:** 2026-12-17T19:00:00Z
**Depth:** standard
**Files Reviewed:** 14
**Status:** issues_found

## Summary

Round 3 reviewed the changes since `e7e3a1f`: the round-2 fix commits bc0699b, e0603cc, 50bfc36, 4e4a5ba, 41ca9a8, a9d6600 and 79bea7c. No bug, security or correctness defect was found in the code. Two info findings concern traceability of documents that cite `11-REVIEW.md`, which this round overwrites, and one cosmetic duplication.

What was checked and found sound:

- **Ctrl-C wiring.** All four callers (`AgentProbe.cs:114-148`, `ModelProbe.cs:109-146`, `SchemaProbe.cs:79-115`, `Program.cs:692-720`, the last being the gateway spike) create one `CancellationTokenSource`, register the same `CancelKeyPress` handler (`e.Cancel = true; cancellation.Cancel()`), pass `cancellation.Token` to their run object and pass that same token as `userCancellation`. The gateway spike gets the same treatment as the three probes, and its `run.CleanTemporaryFiles` hook is still the `onAbort` argument.
- **Genuine Ctrl-C reaching `RunAsync` as an `OperationCanceledException`.** `AnthropicLlmGateway.CompleteAsync` (`AnthropicLlmGateway.cs:97`) rethrows when the caller's token is cancelled, and `AnthropicGatewayTests.cs:504` and `:896` pin that. The direct SDK paths (`SchemaProbe.cs:436`, `Program.cs:845`) rethrow `OperationCanceledException` before their catch-all. A Ctrl-C therefore does not surface as `LlmGatewayException` or get recorded as a failed call.
- **Misreporting.** The `when (userCancellation.IsCancellationRequested)` filter applies only to `OperationCanceledException`. An unrelated exception thrown while the token is cancelled still falls to the crash branch (exit 70), which is the right outcome. An `OperationCanceledException` from a timeout that coincides with a Ctrl-C is reported as interrupted, which is also right.
- **`DecisionDirectory.Leftovers`.** It filters out produced paths, orders ordinally, classifies with `IsOwned` and materialises with `ToList()`. `Write` calls it after writing the outputs and before deleting, so the log order (removed and kept interleaved in ordinal order) and the deletions are identical to the old lazy `Order` pipeline. `Check` still lists `stale` as outputs in ordinal order followed by owned leftovers, and `extra` for kept files. `Program.cs:44-77` prints exactly the strings D-73 quotes.
- **D-73 and README quotes.** `missing: ...; duplicated: ...; unexpected: ...` matches `AgentToolbox.cs:144-149`; `extra (not generated, remove by hand): data/decision/<path>`, `stale:`, the `Run:` hint condition, the exit 1 rule and `decision cases are up to date` match `DecisionCases/Program.cs`; `crashed (TaskCanceledException)` and the exit codes 130 and 70 match `ProbeInterruption.cs` and the new tests. The three D-72 sentences D-73 says it supersedes exist verbatim in D-72 (`none missing, none extra`, `--check is unchanged and still reports every extra file as stale`, `A Ctrl-C ends the probe as interrupted (exit 130)`). All commit hashes cited in D-73 resolve and have the matching subjects. `A_duplicate_is_still_named_when_many_long_unexpected_names_push_the_message_past_the_cut` is arithmetically sound (the prefix is about 115 characters, six names clip to 64 each, so the cut lands inside the unexpected list and the message is exactly 300).
- **D-72 versus D-73 renaming.** The docs-check range reads D-18 to D-73 in `justfile:76` (comment) and `:80` (loop ends `D-71 D-72 D-73; do`), `AGENTS.md:65`, and `README.md:494`; no `D-18 to D-72` or `D-71 D-72; do` remains outside `.planning`. The remaining D-72 mentions are correct to keep: the D-35 and D-36 stamps, the D-72 heading and body, `AGENTS.md:121` (probe sidecar sentence, still true), and README bullets that name D-72 as the original source and D-73 where the behaviour changed.
- **README Phase 11 bullet versus the ledger.** 0 critical, 5 warnings and 5 info over two rounds, round 1 with 4 warnings and 2 info (WR-01..04, IN-01, IN-02), round 2 with 1 warning and 3 info (WR-05, IN-03..05), all 10 fixed, agree with `11-REVIEW-DISPOSITION.md` (`total: 10`, `open: 0`) and `11-REVIEW-FIX.md` (iteration 2 reports six fixed this round, four copied from iteration 1).

## Info

### IN-06: D-73 and the README Phase 11 bullet cite a `11-REVIEW.md` round that this round overwrites

**File:** `docs/DECISIONS.md:1729`, `README.md:414`
**Issue:** D-73 says "the code review of Phase 11 found ... (`11-REVIEW.md`, round 2, WR-05)" and that "IN-01 and IN-02" were round 1 findings still open. A decision record is the cited source of truth and is superseded rather than edited, but `11-REVIEW.md` holds only the latest round, so after this round is committed the reference cannot be checked: the file shows round 3 and these ids (WR-05, IN-01, IN-02) no longer name the findings D-73 means (ids restart per round). The README bullet at line 414 describes "the code review (`11-REVIEW.md`) ... over two rounds", with counts that are correct on their own, but the link now leads to a round 3 report that does not show them; if this round's findings are fixed, "two rounds" and the totals become three rounds and larger totals. IN-03 fixed the README half of this for the counts but left the link and the round count tied to the file.
**Fix:** In D-73, name the source by what survives: `11-REVIEW-FIX.md` (iteration 2) and `11-REVIEW-DISPOSITION.md` (ids WR-05, IN-03..05), or give the commit that added the round 2 review, and drop "round 2" and the file name from the Context sentence. In the README bullet, after this round's fixes land, update "two rounds" and the totals from the ledger (`11-REVIEW-DISPOSITION.md` `total`), or keep the counts only in the fix report and link that instead of `11-REVIEW.md`. If this round ends with no fix commits, "two rounds" stays true but the bullet should still say a third round found only info findings, as the Phase 7 bullet does for its rounds.

### IN-07: `console ?? Console.Out` is evaluated twice in `RunAsync`

**File:** `dotnet/tools/LlmSpike/ProbeInterruption.cs:59,65`
**Issue:** The default for the new `console` parameter is resolved separately in each catch branch. It is harmless but repeats the default in two places and makes a later change (for example a third branch) easy to miss.
**Fix:** Resolve it once, either in the signature by making `Abort` take `TextWriter? console` and default inside it (`console ??= Console.Out;` as its first statement), or at the top of `RunAsync` with `var output = console ?? Console.Out;` and pass `output` in both branches.

---

_Reviewed: 2026-12-17T19:00:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
