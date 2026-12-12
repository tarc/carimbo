---
phase: 08-grader-and-test-findings
plan: 09
subsystem: docs
tags: [readme, todos, phase-gate, d-69]
status: complete

requires:
  - phase: 08-01 to 08-08
    provides: the grader and test fixes, the regrade evidence, D-69 and the closed ledgers that the README and the todo moves cite
provides:
  - "README section `### Grader and test findings (Phase 8)` with the D-69 narrative, the regrade figures, US$0 spend and the review states"
  - "five folded todos completed and unlinked from STATE.md Pending Todos"
  - "phase gate green on the final tree: just check, replay-gate, replay-all, frozen paths equal to v1.0"
affects: [08-VERIFICATION.md, phase completion (README Status row and verification bullet)]

actuals:
  tokens: 4500
  tasks: 2
  commits: 2

plan_head_before: 84904ce535d1ba88970c7930e39c5c6d43c359ed
plan_head_after: 411aa7b631d9de9a375bc9d0c4cb4186909add68

tech-stack:
  added: []
  patterns: []

key-files:
  created:
    - .planning/todos/completed/2026-12-03-phase-1-wr-06-grader-schema-verdict-is-more-lenient-than-net.md
    - .planning/todos/completed/2026-12-03-phase-2-wr-01-two-totals-label-assertions-cannot-fail.md
    - .planning/todos/completed/2026-12-03-phase-2-open-review-info-findings-in-01-to-in-08.md
    - .planning/todos/completed/2026-12-03-phase-3-wr-03-compose-loopback-test-checks-only-quoted-short.md
    - .planning/todos/completed/2026-12-03-phase-4-wr-02-text-equals-xml-test-does-not-prove-every-grad.md
  modified:
    - README.md
    - .planning/STATE.md

key-decisions:
  - "The Phase 8 Status row reads `In progress` and no `- Phase 8:` verification bullet exists; both are written with the ROADMAP completion after verification (AGENTS.md README rule)"
  - "The README states the printed-text claim in full (90 of 90 text DANFEs) because 08-03 recorded `## D-07 check`, not `## D-07 decision`"

requirements-completed: [DEBT-01, DEBT-02, DEBT-03, DEBT-04, DEBT-13]

metrics:
  duration: "about 25 minutes, most of it the offline gate"
  completed: 2026-12-09
---

# Phase 8 Plan 09: the README for Phase 8, the folded todos and the phase gate

**The README now tells a reviewer what Phase 8 changed (grader verdict strictness, regrade of 682 case rows, parse boundary, guard tests that can fail, US$0 spend, ledger counts) and what still differs (an amount beyond the .NET decimal range), the five folded todos are completed, and the offline phase gate is green on the final tree.**

## Tasks

| Task | Name | Commit |
|------|------|--------|
| 1 (tracer) | the Phase 8 README narrative end to end through the drift gate | `b07193e` |
| 2 | the five folded todos completed, then the phase gate | `411aa7b` |

## What was written

- README intro: milestone v1.1 and Phase 8 in progress; Status row `In progress`, mirroring the ROADMAP row `8/9 | In Progress` (precondition checked before the first edit).
- `### Grader and test findings (Phase 8)` after the Phase 7 section: grader verdict and the unchanged `grader-003` label, the regrade figures copied from 08-07-SUMMARY.md (`regrade: runs=14 cases=682 published_diff=3 old_diff=0`, the three pre-existing skeleton-20261008T001300Z differences accepted by the human), parse boundary, the guard tests, replay results, ledger open counts 9, 3, 5 and 10.
- `### Spend`: `Phase 8: US$0`.
- `### Verification and UAT`: Phase 4 bullet now says WR-01 and WR-02 are fixed and 10 stay open; Phase 2 bullet says WR-02, WR-04 and WR-05 stay open, WR-01, WR-03 and WR-06 are fixed and IN-01 to IN-08 were settled in Phase 8 (the UF `EX` sentence is kept). Counts match the ledger frontmatter (`open:` 9, 3, 5, 10).
- `### Not measured yet`: the oversized-amount difference, as D-69 states it.
- STATE.md `### Pending Todos`: exactly the five folded lines removed (5 deletions); the other 11 lines and `## Deferred Items` unchanged.

## Verification

Task 1 (tracer gate re-run): `pytest python/tests/test_readme_drift.py python/tests/test_repo_layout.py -q` 97 passed; ROADMAP progress row grep prints 1; acceptance greps: section 1, `In progress` row 1, `Complete` row 0, `^- Phase 8:` 0, `Phase 8: US$0` 1.

Task 2:

- Pending-todo find for the five names: empty. `find .planning/todos/completed -name '2026-12-03-*' | wc -l` prints 5; the Phase 2 info-findings todo has `status: completed`.
- STATE.md consistency check: `linked 11 present 11`, exit 0; grep for the five folded links: 0.
- `devenv shell -- just check`: exit 0 (ends `docs ok`, `secrets ok`).
- `devenv shell -- just replay-gate`: exit 0, `gate: declared exclusions: 0`, `gate: OK: 20 cases equal gate-baseline-1`.
- `devenv shell -- just replay-all`: exit 0, `replay-all: 8 run(s), 0 did not match`.
- `git diff --quiet v1.0 -- data/dataset evals schema python/src/carimbo_models dotnet/src/Carimbo.Extraction/PromptCatalog.cs dotnet/src/Carimbo.Extraction/RepairFeedback.cs`: exit 0.
- D-02 driver re-run (plan `<verification>`): exit 1 as expected for the accepted pre-existing differences; final line `regrade: runs=14 cases=682 published_diff=3 old_diff=0`, identical to 08-07-SUMMARY.md. The scratch worktree was removed (`git worktree list` shows only the main tree).

Human check (end-of-phase harvest): the README prose of `### Grader and test findings (Phase 8)` and the two review-state sentences are for the verifier to read against D-69, 08-03 (`## D-07 check`) and 08-07.

## Deviations from Plan

None - plan executed exactly as written.

## Known Stubs

None.

## Threat Flags

None. A docs and bookkeeping plan; no network, auth or file-access surface.

## Requirements

DEBT-01 to DEBT-04 and DEBT-13 are declared by this last plan and are marked complete after it.

## Next Phase Readiness

Phase 8 has all 9 plan summaries. Verification can run; after it passes, the completion step marks Phase 8 Complete in ROADMAP.md and, in the same commit, sets the README Status row to `Complete (YYYY-MM-DD)` and adds the `- Phase 8:` bullet linking 08-VERIFICATION.md.

## Self-Check: PASSED

README.md, the five completed todos and this file exist; commits `b07193e` and `411aa7b` are ancestors of HEAD; `git rev-list --count 84904ce..HEAD` was 2 at write time, matching `commits: 2`.
