---
phase: 07-deterministic-checks
plan: 01
subsystem: docs
tags: [decisions, barcode, recipient-guard, meas-01, test-look, docs-check]

requires:
  - phase: 06-gated-ci-and-results
    provides: D-48 to D-63, the published Phase 6 test reports and the exact-baseline gate
provides:
  - D-64 barcode-first access key design, frozen before any Phase 7 paid step or test contact
  - D-65 recipient guard design (approve answers only, decision-2 contract)
  - D-66 MEAS-01 method, correcting CONTEXT D-12 (cache_document is keyed)
  - D-67 the Phase 7 test look procedure (cap rule, freeze, count-misses, comparison)
  - docs-check range D-18 to D-67 in justfile, README.md and AGENTS.md
  - AGENTS.md Phase 7 per-step cap sentence and requirement pointers
affects: [07-02, 07-03, 07-04, 07-05, 07-06, 07-07, 07-08, 07-09, 07-10, 07-11, 07-12, 07-13, 07-14, 07-15]

actuals:
  tokens: 5000
  tasks: 2
  commits: 2

plan_head_before: 70567d2cffdd1b64edb614497f2242560f02dfb4
plan_head_after: a183f4cf7a41e15c4dc772928e46dc49090ca609

tech-stack:
  added: []
  patterns:
    - "Decisions recorded before the code, the spend and the test look (Phase 6 D-50 pattern)"

key-files:
  created: []
  modified:
    - docs/DECISIONS.md
    - justfile
    - README.md
    - AGENTS.md
    - .planning/REQUIREMENTS.md

key-decisions:
  - "D-64: decode page 1 only at 220 then 300 DPI, Code 128, valid access keys only, substitute before strict parsing with raw output untouched; key_source on the reported attempt; Extraction:AccessKeyBarcode switch with replay and --test-split-barcode-off sending false"
  - "D-65: recipient guard overrides model approves only, after the status guard, Ordinal comparison, decided_by recipient_guard, decision-2 contract"
  - "D-66: CONTEXT D-12 corrected; MEAS-01 is the first-pass view of the repair-2 dev re-run, the literal repair-0 run is optional at about US$0.25"
  - "D-67: one look per model seeded from the Phase 6 test fixtures, FREEZE_SHA before counting misses, cap = new attempts at most x 3 x Phase 6 mean notional per attempt plus reserve, stop and ask above US$5"

requirements-completed: [DGEN-01, AGT-07, MEAS-01]

coverage:
  - id: D1
    description: "D-64 to D-67 recorded in docs/DECISIONS.md with the content the plan lists, before any Phase 7 paid step or test-fixture contact"
    requirement: "DGEN-01"
    verification:
      - kind: other
        ref: "devenv shell -- just docs-check"
        status: pass
    human_judgment: false
  - id: D2
    description: "docs-check range D-18 to D-67 agrees across justfile, README.md and AGENTS.md"
    verification:
      - kind: unit
        ref: "python/tests/test_readme_drift.py and python/tests/test_repo_layout.py (59 passed)"
        status: pass
    human_judgment: false
  - id: D3
    description: "The decision texts state the right design (barcode, guard, MEAS-01 method, test look) for the later plans to implement"
    verification: []
    human_judgment: true
    rationale: "Design adequacy of a decision record is not asserted by any test; the human settled the inputs in CONTEXT and the 2026-11-30 decisions, verification reviews the wording"

duration: 12min
completed: 2026-11-30
status: complete
---

# Phase 7 Plan 01: the phase's decisions on record before the code, the spend and the look

**D-64 to D-67 freeze the barcode design, the recipient guard, the MEAS-01 method and the test-look procedure before any paid step or test-fixture contact, and `just docs-check` now covers D-18 to D-67.**

## Performance

- **Duration:** 12 min
- **Started:** 2026-11-30T17:21:00Z
- **Completed:** 2026-11-30T17:33:00Z
- **Tasks:** 2
- **Files modified:** 5

## Accomplishments

- D-64 (barcode-first access key, refines D-05): ladder 220 then 300 DPI, five unreadable reasons, 25,000,000-pixel budget, substitution before strict parsing, the three `key_source` values, the `Extraction:AccessKeyBarcode` switch with `overrides.access_key_barcode`, replay sending false for reports without `access_key_barcodes`, `--test-split-barcode-off`, the additive summary block, the gate rebuild, the test-split hygiene scoped to the Phase 7 .NET reader and the two unchanged Phase 4 label checks, and the stated small expected gain.
- D-65 (recipient guard, refines D-35): approve answers only, after the status guard, Ordinal comparison, `recipient_guard`, `tool_failed` on an unreadable call, `decision-2`, dc-004 never approved, the misread-as-buyer limit.
- D-66 (MEAS-01): corrects CONTEXT D-12 (`cache_document = maxRepairs > 0` is keyed, so a repair-0 run is a fresh sample costing about US$0.23 on Haiku 5.5 dev), defines `first_pass`, `repair_fixed` and `repair_damaged`, and makes the literal repair-0 run optional behind its own approval.
- D-67 (the test look, executes D-52): both Phase 6 test report names, cache seeding rule, FREEZE_SHA, counts-only `just count-misses`, the per-step cap rule, the US$5 stop-and-ask, the compare and exact McNemar comparison with descriptive-only image rows.
- docs-check range extended to D-67 in the justfile loop and comment, README.md and AGENTS.md; AGENTS.md carries the Phase 7 per-step cap sentence; REQUIREMENTS.md points DGEN-01, AGT-07 and MEAS-01 at D-64, D-65 and D-66.

## Task Commits

1. **Task 1 (tracer): D-64 to D-67 and the docs gate** - `3ec9365` (docs)
2. **Task 2: spend rule and requirement pointers** - `a183f4c` (docs)

## Files Created/Modified

- `docs/DECISIONS.md` - D-64 to D-67 inserted before `## Open questions`, which stays last.
- `justfile` - docs-check loop and comment to D-67.
- `README.md`, `AGENTS.md` - docs-check rows to D-18 to D-67; AGENTS.md spend sentence.
- `.planning/REQUIREMENTS.md` - requirement pointers; checkboxes left unticked for verification.

## Decisions Made

See `key-decisions` above; the records themselves are the deliverable.

## Deviations from Plan

None - plan executed exactly as written.

The tracer gate: Task 1's `<verify>` is automated only, so it was re-run (`just docs-check` printed `docs ok`; the two pytest files passed, 59 tests) and execution continued to Task 2.

## Issues Encountered

None. README.md line 74 still reads "Decisions D-50 to D-63" for the Phase 6 section, which is correct for that phase and not checked by the range drift test; the Phase 7 README narrative belongs to the last plan of the phase.

## Known Stubs

None.

## Threat Flags

None. No code, endpoint or dependency changed.

## User Setup Required

None.

## Next Phase Readiness

The design is on record. Later plans implement D-64 and D-65 against the written text; no plan may touch test fixtures before FREEZE_SHA (D-67).

## Self-Check: PASSED

- FOUND: docs/DECISIONS.md `## D-64 ` to `## D-67 ` headings, `## Open questions` last
- FOUND: commits 3ec9365 and a183f4c on gsd/phase-07-deterministic-checks
- PASSED: `just docs-check`, test_readme_drift.py and test_repo_layout.py (59 passed), all acceptance greps
