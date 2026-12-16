---
phase: 10-pipeline-findings
plan: 09
subsystem: decision-records
tags: [decisions, docs-gate, review-ledgers, agents-md, provenance]

requires:
  - phase: 10-pipeline-findings
    provides: "plans 10-01 to 10-08 and 10-11, whose summaries and commits D-71 and the ledgers cite"
provides:
  - "D-71 Pipeline findings (refines D-29, D-31 and D-62), recorded 2026-12-15"
  - "Refined by stamps on D-29, D-31 (with D-33) and D-62"
  - "docs-check range D-18 to D-71 in the justfile (comment and loop), AGENTS.md and README.md"
  - "AGENTS.md sentences for the --base-url refusal and the recipe-argument rule"
  - "the Phase 1, 2 and 3 review ledgers at open 0, each row with its plan and commits"
affects: [10-10 README narrative, todo moves and the phase gate]

plan_head_before: 5026d935cde8779319fe80e158dfd930b1d612b3
plan_head_after: 2109118317825732bfdf72a2eb6c85f647a75a7e

actuals:
  tokens: 5000
  tasks: 2
  commits: 2

tech-stack:
  added: []
  patterns:
    - "A decision record is written from the plan summaries and recomputed figures, and a check script requires each phrase and figure before the record is committed"
    - "A ledger row is closed with the fixing plan and its commit SHAs, and a check compares frontmatter, table and the open count"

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

key-decisions:
  - "D-71 states that the Anthropic pages checked are silent on billing a 529 or 5xx from the Messages API, quotes the two scoped not-billed sentences as what the documentation does cover, and names D-62's free-4xx rule a reasoned decision, not a documented one"
  - "D-71 records the D-04 reading the user settled on 2026-12-14: the reported assumed_usd is the close-time two-pass tally_records, dispatch reads the running total, and the reserve is the floor of max(reserve_usd, largest), so the ROADMAP criterion 1 wording is read through D-04 and left as written"
  - "D-71 keeps CONTEXT D-08 as written for the pricing-version label (an unpriced answer carries no version) and records the OTLP correction: AddOtlpExporter() 1.19.1 reads only the generic variable, so the earlier claim that the exporter honoured the traces variable was wrong"
  - "Phase 2 WR-04 also cites plan 10-04 (bc1c72d), the runner tests of both outage branches, next to plans 10-01 and 10-07"

requirements-completed: [DEBT-08, DEBT-09, DEBT-10, DEBT-11, DEBT-12, DEBT-14]

coverage:
  - id: D1
    description: "D-71 is on record after D-70 and before the open questions with its heading, Phase 10, the documentation check, the D-04 bound, the pricing-version rule, AMOUNT_NEGATIVE, the OTLP correction and every figure recomputed from committed files"
    requirement: DEBT-12
    verification:
      - kind: command
        ref: "python3 -I <plan Task 1 check> prints d-71 ok"
        status: pass
    human_judgment: true
    rationale: "Whether each bullet says what the committed code and summaries show is a reading judgment; the check pins the phrases and figures only"
  - id: D2
    description: "D-29, D-31 and D-62 point to D-71 and the docs gate covers D-18 to D-71 in all four places that name the range"
    requirement: DEBT-12
    verification:
      - kind: command
        ref: "just docs-check prints docs ok; pytest python/tests/test_readme_drift.py: 30 passed"
        status: pass
    human_judgment: false
  - id: D3
    description: "The three ledgers read open 0 with frontmatter, table and count in agreement, each fixed row citing its plan and commits"
    requirement: DEBT-14
    verification:
      - kind: command
        ref: "python3 -I <plan Task 2 check> prints ledgers ok"
        status: pass
    human_judgment: false

duration: 25 min
completed: 2026-12-15
status: complete
---

# Phase 10 Plan 09: D-71 on record and the Phase 1, 2 and 3 ledgers at open 0 Summary

**D-71 now holds the phase's decisions in one record with each plan's commits and every figure recomputed from committed files, the docs gate covers D-18 to D-71, and the review ledgers of Phases 1, 2 and 3 read open 0.**

## Commits

| Task | Commit | Message |
|------|--------|---------|
| 1 (tracer) | `e684815` | docs(10-09): record D-71 pipeline findings and extend the docs gate to it |
| 2 | `2109118` | docs(10-09): close the Phase 1, 2 and 3 review ledgers at open 0 |

## D-71 heading line

`## D-71 Pipeline findings (refines D-29, D-31 and D-62)`, `**Phase:** 10`, at line 1666 of `docs/DECISIONS.md`, directly before `## Open questions (resolve in discuss phases)`, which is still the last section.

## Frozen-path diff

`git diff --quiet v1.0 -- data evals schema python/src/carimbo_models dotnet/src/Carimbo.Extraction/PromptCatalog.cs` exited 0 at `5026d93` (the HEAD before this plan, the SHA D-71 names) and again at the end of the plan.

## Figures D-71 states (recomputed by the plan's check from committed files)

- 773 cache entries in evals/fixtures; 405 raw outputs in evals/results; 29 raw outputs in data/contract; 773 of 773 fixture entries carry anthropic-2026-11-12.
- The local `.cache/llm`: 663 answers (599 entries) with 0 negative values, from 10-05-SUMMARY.md. The committed scan counts tool-call inputs as answers too, so it prints 805 for `evals/fixtures`: the 773 entries plus 32 tool-call blocks (599 plus 64 for the cache), which D-71 says in one clause so the two numbers are not read as a contradiction.

## Ledger rows closed

| Ledger | Row | Source cell |
|--------|-----|-------------|
| Phase 1 | IN-01 | plan 10-01 (cb6ed2e) |
| Phase 1 | IN-02 | plan 10-01 (e76923d, cb6ed2e) |
| Phase 1 | IN-03 | plan 10-02 (c991734, fe42287) |
| Phase 1 | IN-04 | d3262e2 (plan 02-08) removed the literal; plan 10-08 (b59fb4c) ties the Python versions to the contract files |
| Phase 1 | IN-05 | plan 10-05 (5a734c4) |
| Phase 1 | IN-06 | plan 10-11 (b17f997, 21f93b7) |
| Phase 1 | IN-07 | plan 10-08 (42e0721, 7d99164) |
| Phase 1 | IN-08 | plan 10-04 (6871465, bacd97b) |
| Phase 1 | IN-09 | plan 10-05 (7e3c536, 539f461) |
| Phase 2 | WR-04 | plan 10-01 (6b74210), plan 10-04 (bc1c72d), plan 10-07 (21debf1, c670fd8) |
| Phase 2 | WR-05 | plan 10-02 (c991734, fe42287) |
| Phase 3 | WR-02 | plan 10-02 (a4eeb82); premise corrected in D-71 |
| Phase 3 | WR-04 | plan 10-03 (7a83d81, e9c960e) |
| Phase 3 | IN-01 | plan 10-01 (e76923d) |
| Phase 3 | IN-02 | D-31 stamp, plan 10-09 (e684815) |
| Phase 3 | IN-03 | plan 10-06 (9d6aa85, f9765c7) |

Phase 1 IN-03 and Phase 2 WR-05 share `c991734` and `fe42287` (CONTEXT D-20). Each `total` is unchanged (17, 15, 8), the `(not in the current review)` suffixes are kept, and no Source cell holds a bare `|`.

## Verification

- Task 1 check (`python3 -I`, the plan's script): `d-71 ok`.
- `devenv shell -- just docs-check`: `docs ok`.
- `devenv shell -- uv run --project python pytest python/tests/test_readme_drift.py -q`: 30 passed.
- Task 2 check: `ledgers ok`.
- `devenv shell -- just py-check`: 3990 passed, 1 skipped, 42 deselected.
- Acceptance greps: `^## D-71 ` 1; `D-70 D-71; do` in the justfile 1; `D-18 to D-71` in README.md 1 and AGENTS.md 1; `D-18 to D-70` in README.md 0; `--base-url` in AGENTS.md 1; `^open: 0$` 1 in each ledger; `^total: 17$` 1 in the Phase 1 ledger.
- `git diff --name-only 5026d93..HEAD` lists the three ledgers, AGENTS.md, README.md, docs/DECISIONS.md and justfile (this SUMMARY is added after it).

## Deviations from Plan

None - plan executed exactly as written. Two small notes:

- **Ledger edit repaired once:** the first scripted ledger edit dropped each row's trailing `|` and the `(not in the current review)` suffix; the check still passed, so I noticed it by reading the rows, restored the three files with `git checkout -- <file>` before any commit and redid the edit with the row format preserved.
- **Extra citation:** Phase 2 WR-04 also cites plan 10-04 (`bc1c72d`), the runner and summary tests of both outage branches, as the plan's "which plan closed what" note says; the plan's example form listed only plans 10-01 and 10-07.

## Authentication Gates

None.

## Known Stubs

None.

## Threat Flags

None. No new endpoint, auth path, file access or schema; only documentation and ledgers changed. T-10-29 to T-10-31 are mitigated by the two checks, `just docs-check` and `test_readme_drift.py`.

## Issues Encountered

None. Requirements DEBT-08 to DEBT-12 and DEBT-14 are declared by this plan and by plan 10-10, so they are marked only when plan 10-10 finishes, per the shared-ID gate.

## Next Phase Readiness

Plan 10-10 (README narrative, the six folded todos moving to `completed/`, the phase gate) can cite D-71 and the closed ledgers.

## Self-Check: PASSED

- Modified files exist; commits `e684815` and `2109118` are ancestors of HEAD; the D-71 check, the ledger check, `just docs-check` and the readme-drift test were re-run after the commits.
