---
phase: 11-agent-findings-and-closeout
reviewed: 2026-12-17T00:00:00Z
depth: standard
files_reviewed: 8
files_reviewed_list:
  - README.md
  - dotnet/src/Carimbo.Agent/AgentRunner.cs
  - dotnet/src/Carimbo.Agent/AgentToolbox.cs
  - dotnet/tests/Carimbo.Agent.Tests/AgentTerminalStateTests.cs
  - dotnet/tests/Carimbo.Agent.Tests/AgentToolboxFaultTests.cs
  - dotnet/tests/Carimbo.Decisions.Tests/DecisionDirectoryTests.cs
  - dotnet/tools/DecisionCases/DecisionDirectory.cs
  - dotnet/tools/DecisionCases/Program.cs
findings:
  critical: 0
  warning: 1
  info: 3
  total: 4
status: issues_found
---

# Phase 11: Code Review Report (round 2, incremental)

**Reviewed:** 2026-12-17
**Depth:** standard
**Files Reviewed:** 8
**Status:** issues_found

## Summary

This is an incremental re-review of the changes since aac6950: the four fix commits for WR-01 to WR-04 (1c71464, 5ce1c3f, f5051c1, d271c70) and the README phase-completion diff (bb13713). Round 1 raised WR-01 to WR-04 and IN-01 and IN-02. IN-01 and IN-02 of round 1 are outside the scope of the fix run and stay open in the disposition ledger. They are not re-raised here.

All four code fixes are correct and complete. I found no new bug in them.

- WR-01 and WR-02: `ClipSafe` backs off a high surrogate at the cut and is safe for the constants in use (`max` of 64 and 300, so `text[max - 1]` is always in range after the length guard). `NameList`, `Truncate` and `AgentRunner.Clip` all route through it. The `not_read_only` message now goes through `NameList` and `Truncate`. A lone surrogate cannot arrive inside a name under the limit, because System.Text.Json refuses one when it reads the listing.
- WR-03: the duplicate check groups by ordinal name and adds a `; duplicated: ...` part only when needed, so the earlier messages and assertions are unchanged. The `not_read_only` loop runs first, so a write tool still wins.
- WR-04: `DecisionDirectory.Check` shares `IsOwned` and the enumeration with `Write`, so stale and extra now match what write mode will delete or keep. `Program.cs` exits 1 on either list, prints the generator hint only when a stale file exists, and prints "up to date" only when both lists are empty. The three new tests cover matching, mixed and kept-after-write cases.

The remaining findings are documentation drift caused by those fixes (one warning) and minor items.

## Warnings

### WR-05: D-72 and the README still describe `--check` and the tool-set gate as they were before WR-03 and WR-04

**File:** `docs/DECISIONS.md:1712` (and `1708`); `README.md:~142` (the "Tool set" and "Generator" bullets). Both are contradicted by `dotnet/tools/DecisionCases/Program.cs:42-66` and `dotnet/src/Carimbo.Agent/AgentToolbox.cs:123-145`.
**Issue:**
- The D-72 bullet on the generator says "`--check` is unchanged and still reports every extra file as stale." After d271c70, `--check` prints a kept file as `extra (not generated, remove by hand)` and prints `stale:` only for what a rerun fixes. The statement is now false in a record that is the cited source of truth for the phase, and `just docs-check` does not see it.
- The D-72 tool-set bullet and the README "Tool set" bullet say the `protocol_error` names "the missing and the unexpected tools". After f5051c1 it also names a duplicated tool, and a host that lists a catalog tool twice (no name missing or unexpected) is now refused where it was accepted before.

AGENTS.md says decisions are recorded as superseding entries rather than rewrites, so the change cannot be fixed by silently editing the old text.
**Fix:** Add a short D-73 (or a dated "Amended" line under D-72, following whatever convention earlier amendments used). It should state that `--check` separates `stale:` (fixed by rerunning the generator) from `extra` (removed by hand), still exits 1 for both, and that the gate also refuses a duplicated tool name. Then update the two README bullets to name duplicates and the `extra` output. Keep the README/DECISIONS statements consistent with `python/tests/test_readme_drift.py` and `just docs-check`.

## Info

### IN-03: The README Phase 11 bullet cites counts from a `11-REVIEW.md` that every round overwrites

**File:** `README.md:414`
**Issue:** The bullet says the code review "found 0 critical issues, 4 warnings and 2 info findings" and links `11-REVIEW.md`. This is the round-1 count. `11-REVIEW.md` is overwritten by each round, so after this round the linked file reports different counts (the same defect as Phase 10 IN-03). The bullet also does not say that WR-01 to WR-04 were fixed (the disposition and fix report show it) or that IN-01 and IN-02 are open, so a reader cannot tell the outcome without opening the ledger. The phase-completion commit bb13713 predates the fix commits, so the bullet was accurate when written.
**Fix:** Name the rounds, as the Phase 10 bullet does: "round 1 found 0 critical, 4 warnings and 2 info findings; WR-01 to WR-04 were fixed (`11-REVIEW-FIX.md`, `11-REVIEW-DISPOSITION.md`), IN-01 and IN-02 stay open; round 2 found ...". Link the fix report and the disposition, which are stable.

### IN-04: The `; duplicated:` part is appended after the lists it can be cut off by

**File:** `dotnet/src/Carimbo.Agent/AgentToolbox.cs:141-144`
**Issue:** The message is `missing: ...; unexpected: ...; duplicated: ...` and then goes through `Truncate` (300 characters). Each name can take 64 characters plus a separator, so a host that serves many unexpected names pushes the `duplicated` part past the cut, and it is dropped silently. The error kind is still `protocol_error`, so no check is bypassed, but the one fact the new code adds is the first to be lost. Not reachable with a well-behaved host; this is a diagnostics-only weakness.
**Fix:** Either put `duplicated` before `unexpected`, or accept the loss and say so in the comment. A test with 5 long unexpected names plus a duplicate would pin whichever is chosen.

### IN-05: Small duplication introduced by the fixes

**File:** `dotnet/src/Carimbo.Agent/AgentToolbox.cs:64` and `dotnet/src/Carimbo.Agent/AgentRunner.cs:372`; `dotnet/tools/DecisionCases/DecisionDirectory.cs:30-33` and `77-83`
**Issue:**
- `MaxToolNameLength = 64` is declared in both `McpAgentToolbox` and `AgentRunner`, with a comment saying they are "the same clip". The two now share `ClipSafe` but not the constant, so they can drift apart.
- `Write` and `Check` both enumerate `ExistingFiles(...).Where(not in outputs).Order(...)` and classify with `IsOwned`. A later change to one that misses the other would bring back the WR-04 disagreement.
**Fix:** Make one constant `internal` on `McpAgentToolbox` and use it from `AgentRunner`. In `DecisionDirectory`, extract a private `Leftovers(directory, outputs)` returning the owned and the kept lists, and have `Write` and `Check` both consume it.

---

_Reviewed: 2026-12-17_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
