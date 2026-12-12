---
phase: 08-grader-and-test-findings
plan: 02
subsystem: tests
tags: [danfe, labels, pytest, negative-tests, prompt-catalog]

requires:
  - phase: 02
    provides: the skeleton DANFE label test and the extract-003 prompt labels
provides:
  - "totals_block_problems: positional walk of the CÁLCULO DO IMPOSTO block with value checks"
  - "negative tests for dropped, renamed and mis-valued totals labels"
  - "a test tying _TOTALS_LABELS to the Extract003 totals line"
  - "a tpAmb 1 DANFE render test for the recipient-name box"
affects: [08-08 ledgers (WR-01, IN-01, IN-03)]

actuals:
  tokens: 6000
  tasks: 3
  commits: 3

plan_head_before: 1da62fa3533a9dd4bda7ddb21ee86f2277dad817
plan_head_after: 11b8244a4b470bb2b9211a71d554a4816087703d

tech-stack:
  added: []
  patterns:
    - "anchored regex match at a cursor instead of substring membership"
    - "pure check function plus negative tests that feed it doctored text"

key-files:
  created: []
  modified:
    - python/tests/test_danfe_labels.py

key-decisions:
  - "The walk returns the first problem only, so each negative test asserts exactly one problem naming its field"
  - "The two missing-block forms (no heading, no TRANSPORTADOR) share one test that loops over both"

requirements-completed: [DEBT-02, DEBT-13]

duration: 15min
completed: 2026-12-09
status: complete

coverage:
  - id: D1
    description: "Dropping or renaming VALOR DO ICMS, BASE DE CÁLCULO DO ICMS or DESCONTO at its printed position makes the totals check report a problem naming the field, with the ST labels still present"
    requirement: DEBT-02
    verification:
      - kind: unit
        ref: "python/tests/test_danfe_labels.py#test_the_totals_walk_fails_when_a_label_is_dropped_or_renamed"
        status: pass
      - kind: unit
        ref: "python/tests/test_danfe_labels.py#test_the_totals_walk_checks_each_value"
        status: pass
      - kind: unit
        ref: "python/tests/test_danfe_labels.py#test_the_totals_walk_reports_a_missing_block"
        status: pass
    human_judgment: false
  - id: D2
    description: "The 11 field (LABEL) pairs of the Extract003 totals line equal _TOTALS_LABELS; prompt bytes unchanged"
    requirement: DEBT-13
    verification:
      - kind: unit
        ref: "python/tests/test_danfe_labels.py#test_the_label_table_equals_the_extract_003_prompt_pairs"
        status: pass
    human_judgment: false
  - id: D3
    description: "A tpAmb 1 DANFE prints NOME / RAZÃO SOCIAL <recipient> and not the homologation notice, rendered into tmp_path"
    requirement: DEBT-13
    verification:
      - kind: unit
        ref: "python/tests/test_danfe_labels.py#test_a_production_danfe_prints_the_recipient_name_in_its_box"
        status: pass
    human_judgment: false
---

# Phase 8 Plan 02: the totals-label test can fail, and the label table is tied to the prompt Summary

**`test_every_totals_label_is_printed` now walks the CÁLCULO DO IMPOSTO block in printed order, matching each label at a cursor and requiring its own XML value, so VALOR DO ICMS can no longer be satisfied by VALOR DO ICMS ST; negative tests prove it fails on drop, rename and wrong value.**

## Accomplishments

- `totals_block_problems(page, expected)` takes the text between `CÁLCULO DO IMPOSTO` and `TRANSPORTADOR`, walks 12 labels (VALOR APROX. TRIBUTOS ungraded) with an anchored `label amount` regex, and returns one problem string naming the field; a missing heading or carrier yields a problem, never an exception. NFC and whitespace collapse apply to page and labels, and a decomposed-accent test pins that.
- Negative tests (9 under `-k totals_walk`): drop and rename of `icms_amount`, `icms_base` and `discount` (ST labels asserted still present), a wrong `VALOR DO ICMS` amount, both missing-block forms, and the NFD page.
- `test_the_label_table_equals_the_extract_003_prompt_pairs` parses only the Extract003 literal, its single `- totals:` line and the 11 pairs, with named failure messages for each missing piece. Prompt bytes untouched.
- `test_a_production_danfe_prints_the_recipient_name_in_its_box` renders case-001 with both `tpAmb` replaced by 1 into `tmp_path` and checks the name box and the absent notice.

## Commits

- `84b366f` test(08-02): walk the totals labels in printed order with their values (Task 1, WR-01)
- `c9e10f9` test(08-02): prove the totals walk fails on a dropped, renamed or mis-valued label (Task 2, WR-01)
- `11b8244` test(08-02): tie the label table to the extract-003 prompt and render a tpAmb 1 DANFE (Task 3, IN-01 and IN-03)

## Verification

- `just py-check` exit 0 (3762 passed, 40 deselected); ruff, format and pyright clean.
- `git diff --quiet v1.0 -- data dotnet/src/Carimbo.Extraction/PromptCatalog.cs docs/DANFE-MAPPING.md` exit 0; `git status --short` clean after the run.
- `grep -c "label in page"` is 0 in the test module.

## Deviations from Plan

None - plan executed exactly as written. (The two missing-block forms are one looping test rather than two parametrized cases; `-k totals_walk` still reports 9 passed.)

## Known Stubs

None.

## Threat Flags

None. Test-only change; nothing written outside `tmp_path`.

## Self-Check: PASSED

- FOUND: python/tests/test_danfe_labels.py
- FOUND commits 84b366f, c9e10f9 and 11b8244 (ancestors of HEAD)
