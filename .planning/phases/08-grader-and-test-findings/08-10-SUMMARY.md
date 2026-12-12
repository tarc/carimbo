---
phase: 08-grader-and-test-findings
plan: 10
subsystem: docs
tags: [readme, gap-closure, g-08-1, d-69, roadmap]
status: complete
gap_closure: true
gap_ids: [G-08-1]

requires:
  - phase: 08-09
    provides: the README Phase 8 section that UAT test 1 read and found G-08-1 in
provides:
  - "README `### Grader and test findings (Phase 8)` opening paragraph that claims agreement with .NET only for the inputs the first bullet lists, names the decimal-range difference D-69 records, and points at Not measured yet"
  - "Phase 8 reopened consistently in README (line 7, Status row, `- Phase 8:` bullet) and ROADMAP (progress row In Progress, checklist bullet unticked) until the G-08-1 re-test and re-verification"
  - "STATE.md Phase 08 blocker line matching 08-REVIEW-DISPOSITION.md (11 fixed, open 0)"
affects: [08-VERIFICATION.md, 08-UAT.md, phase completion, /gsd-ship]

requirements-completed: [DEBT-01]

actuals:
  tokens: 2500
  tasks: 2
  commits: 2

plan_head_before: 16d39ce12c103d7d9358fff790b419febc8ae139
plan_head_after: 006f266df81bf68661d4041484ebf86166a18317

tech-stack:
  added: []
  patterns: []

key-files:
  created: []
  modified:
    - README.md
    - .planning/ROADMAP.md
    - .planning/STATE.md

key-decisions:
  - "The Phase 8 opening paragraph ends with a verification sentence that holds both while 08-VERIFICATION.md reads human_needed and after re-verification (all five ROADMAP success criteria met), so the completion step does not touch line 107 again"
  - "docs/DECISIONS.md is not edited: D-69's amendment already names the oversized amount as the one known remaining difference"

duration: 25 min
completed: 2026-12-11
---

# Phase 8 Plan 10: gap closure G-08-1 Summary

The README Phase 8 opening paragraph now ties its .NET agreement claim to the inputs the first bullet lists, names the oversized-amount difference D-69 records, and Phase 8 is reopened in README and ROADMAP until re-verification.

## Accomplishments

- Task 1 (tracer), commit `9a89d90`: README line 107 replaced with the qualified paragraph. Region-scoped greps on that paragraph: `` `decimal` range `` 1, `schema_invalid` 1, `Not measured yet` 1, `Its verification found all five ROADMAP success criteria met` 1, `rejects the inputs that the first bullet below lists, as the .NET extractor does` 1. Old unqualified sentence 0 and old `The phase passed its verification` 0. First Phase 8 bullet is `Grader schema verdict (D-69).` (1), the line-381 bullet still exists (1), and Not measured yet sits below the Phase 8 section (1). `test_readme_drift.py` and `test_repo_layout.py`: 97 passed. `just docs-check`: `docs ok`.
- Task 2, commit `006f266`: ROADMAP progress row reopened (via `roadmap.update-plan-progress 08`), checklist bullet unticked and its `(completed 2026-12-10)` annotation removed, README line 7, Status row (`In progress`) and the first sentence of the `- Phase 8:` bullet reworded (link to 08-VERIFICATION.md kept), STATE.md `[Phase 08]` blocker line corrected. All in one commit.

### Task 2 precondition

`grep -c '^status: human_needed$' 08-VERIFICATION.md` printed 1 and `test ! -e 08-10-SUMMARY.md` held. The review ledger was recounted first: `open: 0` with 11 `disposition: fixed` rows.

### `roadmap.update-plan-progress 08` output (verbatim)

```json
{
  "updated": true,
  "phase": "08",
  "plan_count": 10,
  "summary_count": 9,
  "status": "In Progress",
  "complete": false,
  "verification_stale_check_indeterminate": false
}
```

The row grep then read `| 8. Grader and test findings | 9/10 | In Progress |  |`.

### Acceptance criteria (Task 2), all as expected

| Check | Result |
|---|---|
| ROADMAP row `[0-9]+/10 | In Progress` | 1 |
| README Status row `In progress` | 1 |
| README Status row `Complete` | 0 |
| ROADMAP `- [x] **Phase 8:` | 0 |
| ROADMAP `- [ ] **Phase 8: Grader and test findings**` | 1 |
| `completed 2026-12-10` in ROADMAP | 0 |
| `^- Phase 8:` in README | 1 |
| `- Phase 8:` bullet with 08-VERIFICATION.md link | 1 |
| `Phase 8, Grader and test findings, is complete` | 0 |
| `... is in progress again until its UAT re-test and re-verification` | 1 |
| `^- Phase 8: verification passed` | 0 |
| `^- Phase 8: 5/5 ... one human check pending` | 1 |
| `Plan 08-10 rewrote that sentence, and the re-test is pending` | 1 |
| STATE `leaves 2 warnings and 4 info findings open` | 0 |
| STATE `all 11 fixed (open 0)` | 1 |
| STATE `[Phase 08]` first sentence intact | 1 |
| `git diff --name-only c159103 -- . ':!.planning'` | README.md only |
| `git diff --numstat c159103 -- README.md` | `4 4 README.md` |
| frozen paths vs v1.0 (`git diff --quiet v1.0 -- ...`) | exit 0 |
| `test_readme_drift.py`, `test_repo_layout.py`, `test_results_drift.py` | 186 passed |

### `just check`

`devenv shell -- just check` exited 0 on the tree after commit `006f266` (final lines: `40 passed, 3823 deselected` for the e2e tier, `docs ok`, `secrets ok`). It is re-run after the metadata commits; see the end of this plan's report to the orchestrator.

### Human check (deferred to UAT)

The G-08-1 re-test (Task 2 `<human-check>`) is not performed by the executor. The verifier harvests it into 08-UAT.md for `/gsd-verify-work 8`.

## Deviations from Plan

None - plan executed exactly as written.

## Known Stubs

None.

## Threat Flags

None. The plan changes README prose and planning files only.

## Restoration at re-verification

This plan does not do it; it names the tool path that succeeds and who makes the README edits. The current report is stale (see `<interfaces>`), and `phase.complete 08` refuses a stale report, so `/gsd-verify-work 8` on its own is not the first step. The sequence:
1. `/gsd-execute-phase 08 --gaps-only` runs this plan (the only plan with `gap_closure: true` and no SUMMARY). Its verification gates then re-run the verifier, which regenerates 08-VERIFICATION.md and its digest over the final 08-01 to 08-10 PLAN and SUMMARY files. The expected status is `human_needed`, because the verifier harvests the `<human-check>` blocks of 08-09 Task 2 and 08-10 Task 2. execute-phase then merges the new item into 08-UAT.md and stops; it does not advance the phase. If the status is `passed` instead, execute-phase's own `update_roadmap` step runs `phase.complete 08`, and step 3 below happens in that session.
2. `/gsd-verify-work 8` re-tests G-08-1 and any pending UAT row. When every row passes, it sets the report's status to `passed` (its `phase uat-passed --uat-only` canonicalisation). Its auto-transition (transition.md) then runs `gsd_run query phase.complete 08`, which marks the Phase 8 progress row Complete with the day's date and re-ticks the Phase 8 checklist bullet with the same date.
3. The session that ran step 2 makes these README edits (AGENTS.md README rule) before it commits the transition's ROADMAP and STATE changes, and commits them together, as 898e16d did for the first completion. It puts the `phase.complete 08` JSON output in that commit's message body, not in a SUMMARY. The edits:
   a. README `## Status`: the Phase 8 State cell becomes `Complete (YYYY-MM-DD)` with the ROADMAP date.
   b. README line 7: the last sentence goes back to "Phase 8, Grader and test findings, is complete."
   c. README `- Phase 8:` bullet: its first sentence goes back to the pre-reopen form, "verification passed, 5/5 ROADMAP success criteria verified, with DEBT-01 to DEBT-04 and DEBT-13 accounted for ([`08-VERIFICATION.md`](.planning/phases/08-grader-and-test-findings/08-VERIFICATION.md))". In the UAT sentences that follow, "the re-test is pending" becomes "the re-test passed". The link to 08-VERIFICATION.md stays.
   d. The Phase 8 opening paragraph (line 107) needs no change: its verification sentence holds in both states.
   e. STATE.md line 419: "its re-test is pending" becomes "its re-test passed".
   Do not edit any 08-*-PLAN.md or 08-*-SUMMARY.md after step 1: the report's digest hashes them, so any edit makes it stale again. `devenv shell -- just check` must pass on that commit; status_drift and verification_drift then check the Complete pair and the bullet link. The planner checked this restored state in a scratch worktree with the drift test: 30 passed.
4. Before `/gsd-ship`, run `gsd_run query verification.status .planning/phases/08-grader-and-test-findings`. `passed`: ship. `stale`: the regenerated report declared README.md in `covered_files`, so step 3's README edits moved its digest. In that case run `/gsd-execute-phase 08` once more (the route `verification.status` names; it resumes at the verification gates and runs no plan), then `/gsd-verify-work 8`. The UAT rows already pass, so it sets the report to `passed`. Re-completing an already-complete phase leaves STATE's position unchanged (gsd-core #5165), and the ROADMAP date stays. Then ship.
If the re-test fails instead, the phase stays reopened and a new gap plan follows; the reopened wording stays as it is.

This SUMMARY is final once the plan ends. The verifier's digest hashes it, so nobody appends to it after re-verification; the `phase.complete` JSON goes in the completion commit's message.

## Self-Check: PASSED

- README.md, .planning/ROADMAP.md and .planning/STATE.md exist and carry the edits above.
- Commits `9a89d90` and `006f266` are ancestors of HEAD.
