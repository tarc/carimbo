---
phase: 09-generator-findings
plan: 06
subsystem: docs
status: complete
tags: [readme, d-70, todos, phase-gate, datagen]

requires:
  - phase: 09-generator-findings
    provides: "plan 09-05: D-70 and the two review ledgers at open 0 (Phase 4) and open 2 (Phase 2)"
provides:
  - "README `### Generator findings (Phase 9)` section citing D-70, Phase 9 spend US$0, updated Phase 2 and Phase 4 review-state sentences, and a not-measured bullet for the recipient-name limit"
  - "the four folded todos under .planning/todos/completed/ and STATE.md Pending Todos reduced to 7 lines"
  - "the phase gate green on the final tree (just check, just replay-gate, frozen paths equal to v1.0)"
affects: [phase-9-verification]

actuals:
  tokens: 3200
  tasks: 2
  commits: 2
plan_head_before: bf1e834229dea8fc5e034139bed925b2916f06c4
plan_head_after: 3839321eb2eccec65163570a5c8521e9a7590bb1

tech-stack:
  added: []
  patterns:
    - "The README's Phase 9 Status row stays `In progress` and its verification bullet stays absent until the ROADMAP completion after verification, so test_readme_drift status_drift holds"

key-files:
  created:
    - .planning/todos/completed/2026-12-03-phase-2-wr-02-recipient-name-rule-truncates-names-that-conta.md
    - .planning/todos/completed/2026-12-03-phase-4-wr-03-cli-py-docstring-claims-a-lazy-import-that-doe.md
    - .planning/todos/completed/2026-12-03-phase-4-wr-04-twin-tags-inherit-barcode-unreadable-from-the.md
    - .planning/todos/completed/2026-12-03-phase-4-open-review-info-findings-in-01-to-in-08.md
  modified:
    - README.md
    - .planning/STATE.md

key-decisions:
  - "Every README figure for Phase 9 was copied from D-70 or the 09-05 summary; the prose claims only what the figures show (n = 5 per blur slice, numpy and Pillow still load in the skeleton commands)"
  - "Phase 9 Status row `In progress` and no `- Phase 9:` bullet until verification (AGENTS.md README rule)"

requirements-completed:
  - DEBT-05
  - DEBT-06
  - DEBT-07
  - DEBT-16

coverage:
  - id: D1
    description: "README tells a reviewer what Phase 9 changed (D-70), states Phase 9 spend US$0, matches the two review ledgers and records the recipient-name limit as not measured"
    requirement: DEBT-16
    verification:
      - kind: unit
        ref: "python/tests/test_readme_drift.py and python/tests/test_repo_layout.py (97 passed)"
        status: pass
    human_judgment: true
    rationale: "No test reads the prose: a reviewer judges that every figure matches D-70 or a plan summary and that the claims go no further than the evidence"
  - id: D2
    description: "The four folded todos are completed and unlinked from STATE.md Pending Todos; 7 pending todos remain and each is linked"
    requirement: DEBT-16
    verification:
      - kind: other
        ref: "python3 -I Pending Todos consistency check (prints linked 7 present 7)"
        status: pass
    human_judgment: false
  - id: D3
    description: "The phase gate holds on the final tree: just check, just replay-gate and the frozen-path diff against v1.0"
    requirement: DEBT-16
    verification:
      - kind: command
        ref: "devenv shell -- just check (exit 0)"
        status: pass
      - kind: command
        ref: "devenv shell -- just replay-gate (gate: OK: 20 cases equal gate-baseline-1)"
        status: pass
      - kind: command
        ref: "git diff --quiet v1.0 -- data evals schema python/src/carimbo_models dotnet/src/Carimbo.Extraction/PromptCatalog.cs (exit 0)"
        status: pass
    human_judgment: false

duration: 20 min
completed: 2026-12-14
---

# Phase 9 Plan 06: the README for Phase 9, the folded todos and the phase gate

**README now carries the Phase 9 narrative from D-70 (recipient-name guard, twin tags, scan-stack isolation, Phase 4 info findings, US$0 spend, the untested recipient-name limit), the four folded todos are completed, and the phase gate is green with every frozen path equal to v1.0.**

## Performance

- **Duration:** about 20 min (the `just check` run took about 8 min of it)
- **Tasks:** 2
- **Files modified:** 2 edited, 4 todo files moved (8 paths in the second commit)

## Accomplishments

- README.md: line 7 says Phase 9 is in progress until its verification; the Phase 9 Status row reads `In progress`; the Phase 8 ledger bullet now says "the open counts after Phase 8 were"; new `### Generator findings (Phase 9)` section with five bullets (Recipient names, Twin tags, Skeleton commands, Phase 4 info findings, Review ledgers); `Phase 9: US$0` in Spend; the Phase 4 and Phase 2 review-state sentences match the ledgers (Phase 4 open 0 of 12 with IN-04 won't-fix; Phase 2 open 2 of 15, WR-04 and WR-05); a `Not measured yet` bullet for the recipient-name rule limit.
- Four folded todos moved with `gsd_run todo complete` after confirming `ledgers ok` in 09-05-SUMMARY.md; the four STATE.md Pending Todos lines were deleted, leaving 7 lines and the `## Deferred Items` table unchanged.
- Phase gate on the final tree: `just check` exit 0 (docs ok, secrets ok, e2e 40 passed), `just replay-gate` printed `gate: declared exclusions: 0` and `gate: OK: 20 cases equal gate-baseline-1`, and the frozen-path diff against v1.0 exited 0.

## Task Commits

1. **Task 1 (tracer): the Phase 9 README narrative through the drift gate** - `0e79b9d` (docs)
2. **Task 2: the four folded todos completed, STATE.md Pending Todos** - `3839321` (docs)

Measured from the plan ledger: `plan_head_before` `bf1e834`, 2 commits, `plan_head_after` `3839321`.

The tracer's `<verify>` is automated only, so it was run end to end after the edit: `pytest test_readme_drift.py test_repo_layout.py` printed `97 passed`, and the ROADMAP row grep printed 1 (`5/6 | In Progress`). All eight Task 1 acceptance greps gave the expected counts (1, 1, 0, 0, 1, 0, 0, 0).

## Verification output

- Pending Todos check: `linked 7 present 7`, exit 0. `find .planning/todos/completed -name '2026-12-03-*' | wc -l` printed 9. The Phase 4 info-findings todo has a `status: completed` line. The grep for the four filenames in STATE.md now prints 0.
- `git diff --quiet v1.0 -- data evals schema python/src/carimbo_models dotnet/src/Carimbo.Extraction/PromptCatalog.cs`: exit 0.
- No live recipe and no paid model call ran; `just replay-gate` is keyless.

## Human check (harvested by the verifier at end of phase)

Read README.md `### Generator findings (Phase 9)`, the Phase 9 spend line, the two updated review-state sentences under `### Verification and UAT` and the new `### Not measured yet` bullet. Expected: every figure matches D-70 or a plan summary; the prose claims no more isolation than the test shows (numpy and Pillow still load), does not call blur severe hard but readable, names IN-04 as closed won't-fix with its reason, and the ledger states match the two ledgers. Not paused for, per `human_verify_mode: end-of-phase`.

## Deviations from Plan

None - plan executed exactly as written.

**Total deviations:** 0. **Impact:** none.

## Issues Encountered

None.

## Known Stubs

None.

## Threat Flags

None. Only the README, four todo files and STATE.md changed; T-9-11, T-9-12 and T-9-16 are mitigated by the drift tests, the Pending Todos check and the frozen-path diff.

## Next Phase Readiness

All six plans of Phase 9 are done. Left for the completion step after verification: ROADMAP Phase 9 Complete, README Status row `Complete (YYYY-MM-DD)`, line 7 "is complete (YYYY-MM-DD)", and the `- Phase 9:` bullet linking `09-VERIFICATION.md`, in one commit.

## Self-Check: PASSED

- FOUND: README.md `### Generator findings (Phase 9)`, four files under .planning/todos/completed/
- FOUND commits: `0e79b9d`, `3839321` (ancestors of HEAD)
