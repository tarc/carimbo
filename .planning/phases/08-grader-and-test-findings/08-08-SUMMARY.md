---
phase: 08-grader-and-test-findings
plan: 08
subsystem: docs
tags: [decisions, d-69, docs-check, review-ledgers]
status: complete

requires:
  - phase: 08-01 to 08-07
    provides: the fixing commits, the regrade evidence and the D-03 outcome that D-69 and the ledgers cite
provides:
  - "D-69, refining D-42 and D-25, with the regrade evidence and the D-03 outcome"
  - "docs-check range D-18 to D-69 in justfile, AGENTS.md and README.md"
  - "eleven findings closed in four review ledgers, each with its fixing commit"
affects: [08-09 (phase gate, five todo moves, README narrative)]

actuals:
  tokens: 9000
  tasks: 2
  commits: 2

plan_head_before: 9150efbd83bb59c0a9146a1bd9beb704c4a1206d
plan_head_after: 0deda617a84f2da1bb7e05d9272424b59d4bf0aa

tech-stack:
  added: []
  patterns:
    - "decision records are superseding entries: D-42 and D-25 get `Refined by` stamps, no earlier text is rewritten"

key-files:
  created: []
  modified:
    - docs/DECISIONS.md
    - justfile
    - AGENTS.md
    - README.md
    - .planning/phases/01-walking-skeleton/01-REVIEW-DISPOSITION.md
    - .planning/phases/02-validated-extraction/02-REVIEW-DISPOSITION.md
    - .planning/phases/03-replayable-runs/03-REVIEW-DISPOSITION.md
    - .planning/phases/04-synthetic-dataset/04-REVIEW-DISPOSITION.md

key-decisions:
  - "D-69 recorded as one record (not a D-69 plus D-70): a second record only adds a range bump (CONTEXT D-04, Claude's discretion)"
  - "D-40 keeps its claim and gets no superseding note: 08-03 recorded that D-07 did not trigger (90 of 90 text cases)"
  - "The label stays grader-003; D-69 states that a grader-003 summary written before it was graded by the more lenient verdict"

requirements-completed: []  # DEBT-01..04 and DEBT-13 stay Pending: plan 08-09 also declares them and has no SUMMARY yet (requirements.ready-ids)

metrics:
  duration: "about 10 minutes"
  completed: 2026-12-09
---

# Phase 8 Plan 08: the decision record and the closed ledgers for Phase 8

**D-69 is on record with the regrade evidence and the human's `accept-preexisting` reply copied from plan 08-07, the docs gate now reaches D-69 in every text that names the range, and all eleven Phase 8 findings are closed in their ledgers with their commits.**

## Tasks

| Task | Name | Commit |
|------|------|--------|
| 1 (tracer) | D-69 recorded and the docs gate covers it end to end | `e089e4c` |
| 2 | the eleven findings closed in their ledgers | `0deda61` |

## D-69

Heading line: `## D-69 Grader strictness and the parse boundary (refines D-42 and D-25)`, on line 1590 of `docs/DECISIONS.md`, directly before `## Open questions (resolve in discuss phases)`, which is still the last section.

- D-42's stamp now reads `**Refined by:** D-49 (2026-11-06), D-69 (2026-12-09)`; D-25 gained `**Refined by:** D-69 (2026-12-09)`; D-40 is untouched (the `narrow` case did not arise, 08-03 `## D-07 check`).
- The regrade evidence is copied from `08-07-SUMMARY.md`: the merge-base `a33fae2ea6369f892508ff4a4adba172713ee713`, HEAD `01958fef42d8fcc90db82dcb5c194b1f759476e4`, the final line `regrade: runs=14 cases=682 published_diff=3 old_diff=0`, the three differing cases of `skeleton-20261008T001300Z`, the replay results (`gate: OK: 20 cases equal gate-baseline-1`, `replay-all: 8 run(s), 0 did not match`) and the D-03 reply `accept-preexisting` (2026-12-09T23:21:55Z).
- The record also holds the grader strictness (full-match patterns, `FormatChecker`, duplicate-key rejection), why the label stays `grader-003`, `AllowDuplicateProperties = false`, the enum fail-fast, the IN-06 null asymmetry as intended and the remaining oversized-amount difference.

The range `D-18 to D-69` is named in the justfile comment, the justfile loop (`... D-67 D-68 D-69; do`), the AGENTS.md row and the README.md row.

## Ledgers

Open counts after the edits (frontmatter `open:`, frontmatter dispositions and table rows agree): 01 9, 02 3, 03 5, 04 10.

| Ledger | Finding | Source cell |
|--------|---------|-------------|
| 01 | WR-06 | plan 08-01 (31c7549, 2a686f1); regrade in plan 08-07, D-69 |
| 02 | WR-01 | plan 08-02 (84b366f, c9e10f9) |
| 02 | IN-01 | plan 08-02 (11b8244) |
| 02 | IN-02 | plan 08-06 (b24b9b3) |
| 02 | IN-03 | plan 08-02 (11b8244) |
| 02 | IN-04 | Phase 5 IN-05 (f3a5007) grader half; plan 08-06 (37137fe) Api half; plan 08-01 (2a686f1) committed-ids test |
| 02 | IN-05 | plan 08-05 (d25db6d) |
| 02 | IN-06 | plan 08-06 (b24b9b3); asymmetry recorded in D-69 |
| 02 | IN-07 | plan 08-05 (964e025) |
| 02 | IN-08 | plan 08-05 (d25db6d) Domain and Validation parts; plan 08-06 (b24b9b3) extractor part |
| 03 | WR-03 | plan 08-04 (33f9b0d, 9105af6) |
| 04 | WR-02 | plan 08-03 (b97f820, 3325b48) |

Each row keeps its existing `(not in the current review)` flag. No row was skipped as a won't-fix. The Task 2 ledger check printed `ledgers ok`.

## Verification

- `devenv shell -- just docs-check` prints `docs ok`.
- `devenv shell -- just py-check` exit 0 (3809 passed, 40 deselected, which includes `test_readme_drift.py`).
- `pytest python/tests/test_readme_drift.py python/tests/test_repo_layout.py -q`: 97 passed.
- Acceptance greps: `^## D-69 ` 1, `D-68 D-69; do` 1, `D-18 to D-69` 1 in README.md and 1 in AGENTS.md, `D-18 to D-68` 0 in README.md, `D-49 (2026-11-06), D-69` 1.
- `git diff --name-only 9150efb..HEAD` lists only docs/DECISIONS.md, justfile, AGENTS.md, README.md and the four ledgers: nothing under data/, evals/, schema/, python/src, dotnet/ or .planning/todos.

## Deviations from Plan

None - plan executed exactly as written.

## Known Stubs

None.

## Threat Flags

None. A docs-only plan; no network, auth or file-access surface.

## Next Phase Readiness

Plan 08-09 does the five todo moves, the README narrative and the phase gate. The pending requirements DEBT-01 to DEBT-04 and DEBT-13 are still declared by 08-09, so they stay Pending until it finishes.
