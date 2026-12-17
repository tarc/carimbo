---
phase: 11-agent-findings-and-closeout
verified: 2026-12-17T16:15:00Z
status: passed
score: 4/4 must-haves verified
covered_files:
  - .planning/phases/11-agent-findings-and-closeout/11-01-PLAN.md
  - .planning/phases/11-agent-findings-and-closeout/11-01-SUMMARY.md
  - .planning/phases/11-agent-findings-and-closeout/11-02-PLAN.md
  - .planning/phases/11-agent-findings-and-closeout/11-02-SUMMARY.md
  - .planning/phases/11-agent-findings-and-closeout/11-03-PLAN.md
  - .planning/phases/11-agent-findings-and-closeout/11-03-SUMMARY.md
  - .planning/phases/11-agent-findings-and-closeout/11-04-PLAN.md
  - .planning/phases/11-agent-findings-and-closeout/11-04-SUMMARY.md
  - .planning/phases/11-agent-findings-and-closeout/11-05-PLAN.md
  - .planning/phases/11-agent-findings-and-closeout/11-05-SUMMARY.md
  - .planning/phases/11-agent-findings-and-closeout/11-06-PLAN.md
  - .planning/phases/11-agent-findings-and-closeout/11-06-SUMMARY.md
  - .planning/phases/11-agent-findings-and-closeout/11-07-PLAN.md
  - .planning/phases/11-agent-findings-and-closeout/11-07-SUMMARY.md
  - .planning/phases/11-agent-findings-and-closeout/11-08-PLAN.md
  - .planning/phases/11-agent-findings-and-closeout/11-08-SUMMARY.md
  - .planning/phases/11-agent-findings-and-closeout/11-09-PLAN.md
  - .planning/phases/11-agent-findings-and-closeout/11-09-SUMMARY.md
  - .planning/phases/11-agent-findings-and-closeout/11-10-PLAN.md
  - .planning/phases/11-agent-findings-and-closeout/11-10-SUMMARY.md
  - .planning/phases/11-agent-findings-and-closeout/11-11-PLAN.md
  - .planning/phases/11-agent-findings-and-closeout/11-11-SUMMARY.md
  - .planning/phases/11-agent-findings-and-closeout/11-12-PLAN.md
  - .planning/phases/11-agent-findings-and-closeout/11-12-SUMMARY.md
  - README.md
  - docs/DECISIONS.md
  - dotnet/src/Carimbo.Agent/AgentRunner.cs
  - dotnet/src/Carimbo.Agent/AgentToolbox.cs
  - dotnet/src/Carimbo.Domain/Wire.cs
  - dotnet/tools/DecisionCases/DecisionDirectory.cs
  - dotnet/tools/DecisionCases/Program.cs
  - dotnet/tools/LlmSpike/ProbeInterruption.cs
  - justfile
  - python/src/carimbo_evals/decision_summary.py
  - python/src/carimbo_evals/runner.py
covered_digest: "v4:sha256:28b59cd75698f600916deccf8ac3b0a65532a040f37684a0b8ad3f3feb3dd958"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 4/4
  gaps_closed: []
  gaps_remaining: []
  regressions: []
---

# Phase 11: Agent findings and closeout Verification Report

**Phase Goal:** As a reviewer, I want the agent slice's info findings settled, and the milestone closed with proof that no measured evidence moved and that no carried-over finding is still open.
**Verified:** 2026-12-17T16:15:00Z
**Status:** passed (with 1 documentation warning, see Warnings)
**Re-verification:** Yes. The 2026-12-16 report was stale: review-fix commits 1c71464, 5ce1c3f, f5051c1 and d271c70 changed covered source after it. This run re-checks every truth on HEAD 8a45eed and regenerates the fingerprint.

## Goal Achievement

### Observable Truths (ROADMAP success criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | Phase 3.1 IN-01 to IN-18 each end fixed or won't-fix with reason in `03.1-REVIEW-DISPOSITION.md`; agent prompt and tool-list pins unchanged; scripted decision e2e and replay of the published decision run pass | VERIFIED | Ledger frontmatter `open: 0, total: 29`. All 18 `IN-01`..`IN-18` rows read `fixed`, each with a plan and commit hashes (read from the file). `git diff v1.0 -- dotnet/tests` has no added or removed line carrying the `PinnedAgent001Sha256` (6264c308), `PinnedUserTurnSha256` (f903e1bf) or `extract-003` (be77df54) hashes. `just replay-all` re-run here: `replay matches decisions-claude-haiku-5-5-20261203t144003z: 8 cases`, then `8 run(s), 0 did not match`, all at `spent=0.00000000`. `just e2e` (42 passed) is covered by the `just check` pass on HEAD 8a45eed. |
| 2 | `git diff v1.0` over `data/dataset`, `evals/reports`, `evals/results`, `evals/fixtures`, `evals/gate/ci-subset.json` empty; `extract-003` and its pin unchanged; `just dataset-check`, `replay-all`, `replay-gate` pass | VERIFIED | `git diff --quiet v1.0 -- <path>` exited 0 for each of the five paths, and for `docs/spikes`, `schema`, `python/src/carimbo_models`, `data/contract` and `dotnet/src/Carimbo.Extraction/PromptCatalog.cs`. Re-run here: `just dataset-check` printed `ok: data/dataset matches a regeneration from seed 20261022`; `just replay-gate` printed `gate: OK: 20 cases equal gate-baseline-1`; `just replay-all` exited 0 with 8 runs, 0 mismatches. The four review-fix commits touch only `AgentToolbox.cs`, `AgentRunner.cs`, `DecisionDirectory.cs`, `Program.cs` (DecisionCases) and tests, none of them a frozen path. |
| 3 | No live recipe ran during v1.1: summaries record no paid step; README reports US$0 for Phases 8 to 11 | VERIFIED | `GH_TOKEN=$GITHUB_TOKEN gh run list --workflow live-eval.yml` shows two runs, both 2026-11-29, before the `v1.0` tag (2026-12-03). README line 410 reads `Phase 11: US$0`, and Phases 8 to 10 sit above it. Every replay here ran keyless with `incurred=0.00000000`. No provider key was read in this run. |
| 4 | Every ledger of Phases 1, 2, 3, 3.1 and 4 reads `open: 0`; each closed row carries its fix commit or won't-fix reason; all 16 carried-over todos in `.planning/todos/completed/`; README no longer describes any finding as open | VERIFIED | Ledger frontmatter re-read now: P1 open 0 of 17, P2 open 0 of 15, P3 open 0 of 8, P3.1 open 0 of 29, P4 open 0 of 12; no `\| open \|` row in any of the five. `.planning/todos/pending` is empty; `.planning/todos/completed` holds the 16 `2026-12-03-*` carried-over todos plus the earlier Phase 3.1 seed todo. The README Phase 11 bullet and Status line 7 state the phase and milestone complete (2026-12-16), with the Verification and UAT bullet linking `11-VERIFICATION.md`. |

**Score:** 4/4 truths verified (0 behavior-unverified)

### Behavior-dependent invariants

| Invariant | Evidence | Status |
|-----------|----------|--------|
| Tool-set gate refuses before the first model call; surrogate-safe clip | I read `AgentToolbox.cs` lines 123-150 on HEAD. `RequireExpectedToolSet` compares the listed names to the expected set and now also refuses a duplicated name (WR-03). `ClipSafe` backs off a trailing high surrogate, and `NameList` and `Truncate` both route through it (WR-01, WR-02). I ran `AgentToolboxFaultTests` here: 22 passed, 0 failed (the class had 19 tests before the review fixes). | VERIFIED |
| Generator write mode deletes only owned files; `--check` agrees with it | I ran `DecisionDirectoryTests` here: 8 passed, 0 failed. `just decision-cases-check` is covered by the `just check` pass. | VERIFIED |
| Probe interruption writes a sidecar, never over `docs/spikes` | `ProbeInterruption.cs` exists with its tests, and `docs/spikes` equals `v1.0`. | VERIFIED |
| Decision timeout 9000 s pinned to the .NET constants; `counts.labelled_not_run` tolerated when absent | `runner.py` and `decision_summary.py` carry them, with tests. The published decision replay still matches (8 cases). | VERIFIED |

### Required Artifacts

| Artifact | Status | Details |
|----------|--------|---------|
| `dotnet/tests/Shared/{Repo,Leaks,Scripts,InProcessToolsHost}.cs` | VERIFIED | Present and linked into the test projects (IN-09, IN-10); build and tests pass in `just check`. |
| `Wire.EnumName<T>` | VERIFIED | In `dotnet/src/Carimbo.Domain/Wire.cs`, used by production sites (IN-04). |
| `dotnet/tools/LlmSpike/ProbeInterruption.cs` | VERIFIED | Present and tested (IN-03). |
| `McpAgentToolbox` expected-tool gate | VERIFIED | `AgentToolbox.cs:123-145`, see invariants. |
| `docs/DECISIONS.md` D-72 | VERIFIED | `just docs-check` printed `docs ok` (range D-18 to D-72). Content drift noted under WR-05. |
| `03.1-REVIEW-DISPOSITION.md` | VERIFIED | open 0 of 29. |

### Requirements Coverage

| Requirement | Source Plans | Status | Evidence |
|-------------|--------------|--------|----------|
| DEBT-15 | 11-01 to 11-12 | SATISFIED | Truth 1: IN-01 to IN-18 all `fixed` with commits. |
| DEBT-17 | 11-12 | SATISFIED | Truths 2 and 3: frozen paths equal `v1.0`, `dataset-check`, `replay-all`, `replay-gate` pass, no live run after `v1.0`. |
| DEBT-18 | 11-11, 11-12 | SATISFIED | Truth 4: five ledgers at open 0, 16 todos completed. |

Every requirement ID declared in the 12 PLAN frontmatters (DEBT-15, DEBT-17, DEBT-18) is mapped to Phase 11 in REQUIREMENTS.md and marked `[x]` and `Complete` there. REQUIREMENTS.md maps no other ID to Phase 11, so there are no ORPHANED requirements. (DEBT-16 belongs to Phase 9.)

### Anti-Patterns Found

None. No TBD, FIXME or XXX markers were found in the phase's changed files, and `just check` passed on HEAD (2605 .NET tests, 4024 pytest passed with 1 skipped, 42 e2e passed, decision cases up to date, docs ok, secrets ok). `just secrets-check` re-run here: `secrets ok`.

### Phase 11's own review (11-REVIEW.md round 2, 11-REVIEW-DISPOSITION.md: open 6 of 10)

Round 2 found 0 critical, 1 warning and 3 info. WR-01 to WR-04 from round 1 are `fixed` and verified in code and tests above. Still open in the ledger: WR-05, IN-03, IN-04, IN-05 (round 2) and IN-01, IN-02 (round 1).

These are new findings about Phase 11's own code and docs. The goal's "no carried-over finding is still open" and DEBT-18 name the five v1.0 ledgers (Phases 1, 2, 3, 3.1, 4), all at open 0. REQUIREMENTS.md "Done rule" and ROADMAP criterion 4 do not cover a Phase 11 ledger. None of the open rows moves measured evidence or reopens a carried-over finding, so none is a BLOCKER.

### Warnings

| ID | Severity | Observation |
|----|----------|-------------|
| WR-05 | WARNING | `docs/DECISIONS.md:1712` (D-72) still says "`--check` is unchanged and still reports every extra file as stale". I confirmed the text is present. d271c70 made it false: `--check` now separates `stale` from `extra (not generated, remove by hand)`. D-72 (line 1708) and README line 144 say the tool-set `protocol_error` names only missing and unexpected tools, while the code (`AgentToolbox.cs:141-144`) also names duplicated ones. `just docs-check` does not see this. The fix, per AGENTS.md "superseding entries rather than rewrites", is a short D-73 or an amendment line, plus the two README bullets. This does not defeat a truth: IN-05 (narrowed deletion) and IN-06 (exact tool set) are fixed and tested, and the stale sentences understate stricter behavior. It is a record-accuracy defect in the document the phase cites as its source of truth. |
| IN-03 | INFO | README line 414 cites round-1 review counts ("4 warnings and 2 info") from `11-REVIEW.md`, which every round overwrites, and does not say WR-01 to WR-04 were fixed. It was accurate when written (bb13713). |
| IN-04, IN-05, IN-01, IN-02 | INFO | Diagnostics-order, small duplication, timeout reported as `interrupted`, and a process-wide `Console.Out` swap in a test. None affects a truth. |

Recommendation for the maintainer, not a gate: close WR-05 and IN-03 before `/gsd-ship` (documentation only, no frozen path touched), and mark the remaining rows fixed, `deferred` or `skipped` with a reason, as Phases 8 to 10 did. Adding a README or DECISIONS edit does not re-trigger code verification, but it would change the fingerprint of the two files above.

### Human Verification Required

None. No truth is left present-but-behavior-unverified.

### Deferred Items

None.

### Gaps Summary

No gaps. All four ROADMAP success criteria hold on the current tree (HEAD 8a45eed). The only open items are the Phase 11 review findings above; WR-05 is the one worth fixing, because D-72 now misdescribes two behaviors that changed after it was written.

---

_Verified: 2026-12-17T16:15:00Z_
_Verifier: Claude (gsd-verifier)_
