---
phase: 09-generator-findings
plan: 03
subsystem: data-generator
status: complete
tags: [datagen, twin-tags, barcode-unreadable, reportlab, pinned-state, tdd]

requires:
  - phase: 04-synthetic-dataset
    provides: "WR-04 (twin inherits base's barcode_unreadable), IN-05, IN-07, IN-08 of the review"
provides:
  - "_twin_tags and _with_barcode_tag in dataset.py, used by build_dataset_files and _entry"
  - "python/tests/test_dataset_tags.py: both directions through the pure functions and through _entry"
  - "_pinned_pdf_state in scan.py, restoring SOURCE_DATE_EPOCH and rl_config.useA85 on every exit"
  - "a DEGRADATION comment pointing to D-41 (evidence) and D-70 (measured blur slices; written by plan 09-05)"
affects: [09-04, 09-05]

actuals:
  tokens: 4000
  tasks: 2
  commits: 4
plan_head_before: fb208015c95d2be5854f5c81c5300a4813c5aca9
plan_head_after: f93543fe7fff43da1152ca4e815d5950865b29de

tech-stack:
  added: []
  patterns:
    - "A case's barcode_unreadable tag is derived from its own measured flag, never inherited"
    - "One context manager owns every process-global the twin writer touches, restores with a tolerant pop"

key-files:
  created:
    - python/tests/test_dataset_tags.py
  modified:
    - python/src/carimbo_datagen/dataset.py
    - python/src/carimbo_datagen/scan.py
    - python/tests/test_scan.py

key-decisions:
  - "_twin_tags drops text_layer and barcode_unreadable from the base's tags; _with_barcode_tag sets or clears barcode_unreadable from the case's own flag for bases and twins alike (D-07)"
  - "_pinned_pdf_state replaces _pinned_source_date_epoch and also scopes rl_config.useA85; the single-thread, no-lock assumption is stated in its docstring (D-12)"
  - "DEGRADATION and scan_parameters() are unchanged, so the manifest's generator.scan block does not move; only a comment gained the D-41 and D-70 pointers (D-13)"

requirements-completed:
  - DEBT-06
  - DEBT-16

coverage:
  - id: D1
    description: "A readable twin of an unreadable base is not tagged barcode_unreadable, and an unreadable twin of a readable base is"
    requirement: DEBT-06
    verification:
      - kind: unit
        ref: "python/tests/test_dataset_tags.py#test_a_readable_twin_of_an_unreadable_base_is_not_tagged_barcode_unreadable"
        status: pass
      - kind: unit
        ref: "python/tests/test_dataset_tags.py#test_an_unreadable_twin_of_a_readable_base_is_tagged_barcode_unreadable"
        status: pass
    human_judgment: false
  - id: D2
    description: "_entry sets or clears barcode_unreadable from its own flag whatever tags came in"
    requirement: DEBT-06
    verification:
      - kind: unit
        ref: "python/tests/test_dataset_tags.py#test_entry_sets_and_clears_barcode_unreadable_from_its_own_flag"
        status: pass
    human_judgment: false
  - id: D3
    description: "The committed manifest still tags barcode_unreadable exactly when barcode_readable is false, and data/dataset regenerates byte-identical"
    requirement: DEBT-06
    verification:
      - kind: unit
        ref: "python/tests/test_dataset_manifest.py#test_barcode_unreadable_is_tagged_exactly_when_the_flag_is_false"
        status: pass
      - kind: command
        ref: "just dataset-check; git diff --quiet v1.0 -- data"
        status: pass
    human_judgment: false
  - id: D4
    description: "write_image_only_pdf leaves rl_config.useA85 and SOURCE_DATE_EPOCH as the caller had them, after a normal write and after a raising one, and the pin tolerates a block that clears the variable"
    requirement: DEBT-16
    verification:
      - kind: unit
        ref: "python/tests/test_scan.py#test_writing_a_pdf_restores_the_reportlab_a85_setting"
        status: pass
      - kind: unit
        ref: "python/tests/test_scan.py#test_the_pin_tolerates_a_block_that_clears_source_date_epoch"
        status: pass
      - kind: unit
        ref: "python/tests/test_scan.py#test_writing_a_pdf_restores_source_date_epoch"
        status: pass
    human_judgment: false
  - id: D5
    description: "The single-thread statement in the docstring and the D-41 and D-70 pointers in the DEGRADATION comment"
    requirement: DEBT-16
    verification: []
    human_judgment: true
    rationale: "Wording of a docstring and a comment; the acceptance greps prove the text exists, a reviewer judges that it says the right thing"

duration: 14 min
completed: 2026-12-14
---

# Phase 9 Plan 03: twin tags follow the twin's own barcode flag, and the twin PDF writer leaves no global changed

**A case's `barcode_unreadable` tag is now set or cleared from its own measured flag (a twin never inherits its base's), and `write_image_only_pdf` restores reportlab's `useA85` and `SOURCE_DATE_EPOCH` on every path, with no committed byte moved.**

## What was built

- `dataset.py`: `_twin_tags(base_tags, rendering, severity)` returns the base's tags without `text_layer` and `barcode_unreadable`, plus `image_only`, the rendering and the severity; `_with_barcode_tag(tags, readable)` removes the tag and adds it back only when the flag is False. `build_dataset_files` calls the first, `_entry` the second, so bases and twins follow one rule.
- `test_dataset_tags.py`: 6 tests (two pure-function directions and four `_entry` cases, incoming tag present or absent times flag True or False).
- `scan.py`: `_pinned_pdf_state()` replaces `_pinned_source_date_epoch()`; it pins `SOURCE_DATE_EPOCH` and `rl_config.useA85 = 0`, restores both in `finally` (tolerant `os.environ.pop(..., None)`), and its docstring says the generator runs in a single thread, the pin is not thread-safe and there is no lock. The module-global `useA85` assignment before the `with` is gone. The blur-severe comment now points to D-41 and D-70.
- `test_scan.py`: `test_writing_a_pdf_restores_the_reportlab_a85_setting` (caller value 1 and 0, normal and raising write) and `test_the_pin_tolerates_a_block_that_clears_source_date_epoch`.

## TDD record

| Cycle | RED | GREEN |
|-------|-----|-------|
| Task 1 (tracer) | `518c488` test(09-03): 3 failed, 3 passed. The `_entry` case (incoming tag present, flag True) failed on `assert ('barcode_unreadable' in [...]) is not True`; the two pure-function tests failed with `AttributeError` for the missing functions, referenced inside the test body. `gsd_run check tdd-red-evidence` over the JUnit report returned `RED_EVIDENCE_OK` (`target_test_failed`). Semantic assessment: the target executed and failed on the planned assertion because `_entry` only ever added the tag, not on an import or fixture fault. | `d883519` fix(09-03): 6 passed |
| Task 2 | `b63fca9` test(09-03): 2 failed (`assert 0 == 1` for caller `useA85` of 1, `AttributeError` for `_pinned_pdf_state`), the `useA85` 0 case passed as expected before the change. Checked from the pytest output, not through the classifier. | `f93543f` fix(09-03): 39 passed in test_scan.py |

No REFACTOR commit was needed. The tracer feedback gate: the tracer's `<verify>` is automated-only, so it was re-run end to end (6 passed, committed-manifest invariant 1 passed, `just dataset-check` ok) before Task 2.

## Verification

- `pytest python/tests/test_dataset_tags.py`: 6 passed. `pytest python/tests/test_dataset_manifest.py -k barcode_unreadable`: 1 passed.
- `pytest python/tests/test_scan.py`: 39 passed; the four-test selector (two a85 cases, tolerance, epoch restore): 4 passed.
- `just dataset-check`: `ok: data/dataset matches a regeneration from seed 20261022`, after each task.
- `git diff --quiet v1.0 -- data`: exit 0.
- `just py-check`: 3850 passed, 40 deselected, 1 warning (the existing dataset size-budget warning, 19,562,414 bytes against the 18,000,000 line; not touched here).
- Acceptance greps: `_twin_tags` 1, `_with_barcode_tag` 1, `if t != "text_layer"` 0, `_with_barcode_tag(tags, readable)` 1; `_pinned_source_date_epoch` 0, `_pinned_pdf_state` 1, the tolerant pop 1, `del os.environ` 0, D-41 1, D-70 1, single thread 1.

## Deviations from Plan

None - plan executed exactly as written.

The plan names one commit per task; the TDD flag gave a RED and a GREEN commit each (4 in all, plus the SUMMARY commit that follows), which is the TDD reference's commit pattern.

## Issues Encountered

None.

## Notes for plan 09-05

The comment in `scan.py` cites D-70, which plan 09-05 writes; until then the pointer is dangling by design. Commit SHAs for the 04 ledger and D-70: `d883519` (IN-WR-04 / DEBT-06 fix), `f93543f` (IN-05, IN-07 code half, IN-08), with RED commits `518c488` and `b63fca9`.

## Known Stubs

None.

## Threat Flags

None. No network endpoint, auth path or file access was added; nothing is written under data/.

## Self-Check: PASSED

- python/tests/test_dataset_tags.py: FOUND
- python/src/carimbo_datagen/dataset.py, python/src/carimbo_datagen/scan.py, python/tests/test_scan.py: FOUND (modified)
- Commits `518c488`, `d883519`, `b63fca9`, `f93543f`: FOUND on the branch
- `commits:` measured from the ledger: 4 (`fb20801..f93543f`)
