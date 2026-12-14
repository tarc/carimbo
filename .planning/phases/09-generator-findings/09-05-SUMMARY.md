---
phase: 09-generator-findings
plan: 05
subsystem: docs
status: complete
tags: [decisions, d-70, docs-check, review-ledger, datagen]

requires:
  - phase: 09-generator-findings
    provides: "plans 09-01 to 09-04: the commits D-70 and the ledgers cite"
provides:
  - "D-70 Generator findings (refines D-40 and D-41) in docs/DECISIONS.md, with IN-04 closed won't-fix and IN-06 and IN-07 read from committed files"
  - "Refined by D-70 stamps on D-40 and D-41"
  - "the docs gate (justfile loop and comment, AGENTS.md, README.md) covering D-18 to D-70"
  - "04-REVIEW-DISPOSITION.md at open 0 of 12 and 02-REVIEW-DISPOSITION.md at open 2 of 15"
affects: [09-06]

actuals:
  tokens: 6600
  tasks: 2
  commits: 2
plan_head_before: f686af59f6a15c1e7c5a77a5dffe850e1dc142e1
plan_head_after: 5e3a528df37c1f8e2d82f7187ec3c0c9d5cadf5b

tech-stack:
  added: []
  patterns:
    - "A decision record states each figure in the exact phrase a check script computes from the committed files, so a figure typed from memory fails the check"
    - "A won't-fix finding is closed `skipped` with its reason in the ledger's Source cell and the record that documents it"

key-files:
  created: []
  modified:
    - docs/DECISIONS.md
    - justfile
    - AGENTS.md
    - README.md
    - .planning/phases/04-synthetic-dataset/04-REVIEW-DISPOSITION.md
    - .planning/phases/02-validated-extraction/02-REVIEW-DISPOSITION.md

key-decisions:
  - "D-70 records the recipient-name guard, the twin tags, the scan-stack isolation with the fpdf2 caveat, IN-01, IN-02, IN-03, IN-05 and IN-08, each with its plan commits, and states that both byte gates stay identical to v1.0"
  - "IN-04 is won't-fix: item 12 of nfe-0087 is fully discounted because _shares caps a slot at the item's gross total, and the ICMS and ST bases ignore the per-item discount; capping would change dataset-001 bytes (DEBT-17)"
  - "IN-06: barcode_readable is constant in 7 of the 8 twin renderings (rotation severe 4 of 8 varies), so the flag is no independent covariate within those slices"
  - "IN-07: Haiku 5.5 blur mild 1 of 5 and severe 0 of 5, Sonnet 5.5 mild 4 of 5 and severe 2 of 5 on the test split; at n = 5 the figures neither establish severe as hard but readable nor show mild and severe indistinguishable"

requirements-completed:
  - DEBT-05
  - DEBT-06
  - DEBT-07
  - DEBT-16

coverage:
  - id: D1
    description: "D-70 is on record after D-69 and before Open questions, and every figure it quotes equals what the committed summary.json files, manifest.json and nfe-0087.xml show"
    requirement: DEBT-16
    verification:
      - kind: other
        ref: "python3 -I figure check over docs/DECISIONS.md (prints d-70 figures ok)"
        status: pass
    human_judgment: false
  - id: D2
    description: "The docs gate reaches D-70 in the justfile loop and comment, AGENTS.md and README.md"
    requirement: DEBT-16
    verification:
      - kind: command
        ref: "just docs-check"
        status: pass
      - kind: unit
        ref: "python/tests/test_readme_drift.py"
        status: pass
    human_judgment: false
  - id: D3
    description: "Ten Phase 4 rows and Phase 2 WR-02 are closed with their commit or won't-fix reason; frontmatter, table and open count agree in both ledgers"
    requirement: DEBT-16
    verification:
      - kind: other
        ref: "python3 -I ledger check over the two REVIEW-DISPOSITION.md files (prints ledgers ok)"
        status: pass
    human_judgment: false
  - id: D4
    description: "The wording of D-70 (the IN-04 won't-fix reason, the IN-06 and IN-07 readings) says what the files show and no more"
    requirement: DEBT-16
    verification: []
    human_judgment: true
    rationale: "The figure check proves each quoted figure; a reviewer judges that the prose draws no conclusion beyond n = 5 per slice"

duration: 10 min
completed: 2026-12-14
---

# Phase 9 Plan 05: D-70 on record and the Phase 4 and Phase 2 ledgers closed

**D-70 settles the Phase 9 generator findings in one record (IN-04 won't-fix, IN-06 and IN-07 read from the committed manifest and the two Phase 6 test summaries), the docs gate covers D-18 to D-70, and the Phase 4 ledger reads open 0.**

## Performance

- **Duration:** about 10 min
- **Started:** 2026-12-14T12:40:45Z
- **Completed:** 2026-12-14T12:50Z (approximate)
- **Tasks:** 2
- **Files modified:** 6

## Accomplishments

- `## D-70 Generator findings (refines D-40 and D-41)`, Phase 9, recorded 2026-12-14 after D-69 and before `## Open questions`. Bullets: reading guide, byte identity, recipient-name guard (plan 09-02), twin tags (plan 09-03), scan-stack isolation with the fpdf2 caveat (plan 09-01), IN-01, IN-02, IN-03, IN-05 and IN-08 (plans 09-01, 09-03, 09-04), IN-04, IN-06, IN-07, each with its commits; rationale and seven rejected options.
- IN-04 closed won't-fix: item 12 of nfe-0087 (`vProd == vDesc == 6.16`) is fully discounted; the code facts are quoted from `dataset_spec.py` (`_shares`, `_with_freight_and_discount`) and `spec.py` (`ItemSpec.total`, `icms_base`, `st_base`, `CaseSpec.invoice_total`); capping the discount would change dataset-001 bytes (DEBT-17).
- IN-06 from `data/dataset/manifest.json`: `barcode_readable` is constant in 7 of the 8 twin renderings; rotation severe is 4 of 8. The review title's count is called stale without repeating it.
- IN-07 from the two Phase 6 test summaries, with the four JSON pointers named: Haiku 5.5 blur mild 1 of 5 and blur severe 0 of 5; Sonnet 5.5 blur mild 4 of 5 and blur severe 2 of 5. D-70 draws no conclusion beyond n = 5 per slice, makes no transcription and calls no model.
- D-40's stamp reads `D-46 (2026-11-05), D-70 (2026-12-14)` and D-41 carries `**Refined by:** D-70 (2026-12-14)`. No earlier record's text was rewritten (the diff of docs/DECISIONS.md removes one line, the old D-40 stamp).
- `just docs-check` loop, its comment, the AGENTS.md row and the README.md row name D-18 to D-70.
- 04-REVIEW-DISPOSITION.md: WR-03, WR-04, IN-01, IN-02, IN-03, IN-05, IN-06, IN-07 and IN-08 `fixed` with plan commits or D-70, IN-04 `skipped` with the won't-fix reason; `open: 0`, `total: 12`. 02-REVIEW-DISPOSITION.md: WR-02 `fixed` by plan 09-02 (`b859ed9`, `0e3500e`); `open: 2`.

## Task Commits

1. **Task 1 (tracer): D-70 and the docs gate** - `0557067` (docs)
2. **Task 2: the two ledgers** - `5e3a528` (docs)

Measured from the plan ledger: `plan_head_before` `f686af5`, 2 commits, `plan_head_after` `5e3a528`.

The Task 1 tracer's `<verify>` is automated only, so it was re-run end to end after the commit's content was final (figure check, `just docs-check`, `test_readme_drift.py`, `just py-check`) before Task 2.

## Byte gates

Run at `f686af5` (HEAD before this plan's first commit), before D-70 was written:

- `just datagen-check`: `ok: data/skeleton matches a regeneration from seed 20261004`
- `just dataset-check`: `ok: data/dataset matches a regeneration from seed 20261022`
- `git diff --quiet v1.0 -- data`: exit 0

This plan changed nothing under `data/`, `evals/` or `python/`; `git diff --name-only f686af5..HEAD` lists only the four docs and the two ledgers.

## Verification

- Figure check: `d-70 figures ok` (computed from both summary.json files, manifest.json and nfe-0087.xml).
- Ledger check: `ledgers ok`; `open: 0` and `total: 12` each match once in 04-REVIEW-DISPOSITION.md.
- `just docs-check`: `docs ok`. `pytest python/tests/test_readme_drift.py`: 30 passed. `just py-check`: 3857 passed, 40 deselected, 1 warning (the existing dataset size-budget warning).
- Acceptance greps: `^## D-70 ` 1, `D-69 D-70; do` 1, `D-18 to D-70` 1 in README.md and 1 in AGENTS.md, `D-18 to D-69` in README.md 0, `D-46 (2026-11-05), D-70` 1, `^\*\*Refined by:\*\* D-70` 1; `## Open questions` is still the last section.

## Deviations from Plan

None - plan executed exactly as written.

**Total deviations:** 0. **Impact:** none.

## Issues Encountered

None.

## Known Stubs

None.

## Threat Flags

None. Only documentation, a recipe's loop and two review ledgers changed; T-9-03, T-9-09 and T-9-10 are mitigated by the ledger check, the figure check and `docs-check` with `test_readme_drift.py`.

## Next Phase Readiness

Ready for plan 09-06, the phase's last plan: the todo moves, the README narrative (what works today, spend, what is not measured) and the phase gate. README.md's Status row and Verification bullet for Phase 9 are written there.

## Self-Check: PASSED

- FOUND: docs/DECISIONS.md holds `## D-70 Generator findings (refines D-40 and D-41)` at line 1635
- FOUND commits: `0557067`, `5e3a528` (ancestors of HEAD)
