---
phase: 08-grader-and-test-findings
plan: 03
subsystem: testing
tags: [danfe, text-layer, ground-truth, pypdfium2, pytest, negative-tests]
status: complete

requires:
  - phase: 04
    provides: the 154-case dataset (90 text-layer cases), manifest.json and the D-40 printed-text claim
  - phase: 02
    provides: carimbo_evals.ground_truth.invoice_from_xml, the graded truth
provides:
  - "printed_problems(invoice, pages): a pure check of every graded Invoice field as the DANFE prints it (DEBT-03)"
  - "13 header field paths proven next to their own labels or inside their own blocks, 11 totals each after its own label, every item on its own printed row, every installment in order"
  - "19 negative tests that feed doctored page lines to the same function and name the field"
affects: [08-08 ledgers (04 WR-02 cites 3325b48 and b97f820)]

actuals:
  tokens: 19000
  tasks: 3
  commits: 2

plan_head_before: 86469ccc0e5923804059d495ac29d5c01a683387
plan_head_after: 3325b48bab66a9a4beb870e7bccda6a9ee178986

tech-stack:
  added: []
  patterns:
    - "pure check over page lines, fed real lines in the positive test and doctored copies in the negative tests"
    - "item region equality plus a line-start cursor walk, so a short value is proven on its own row"
    - "negative cases built by a scenario factory that selects its case by inspecting invoice_from_xml and returns the field path a problem must name"

key-files:
  created: []
  modified:
    - python/tests/test_dataset_text_equals_xml.py

key-decisions:
  - "Problems are named by field path, items and installments by zero-based position (items[3].unit_price, installments[1]); the negative tests match on that prefix"
  - "Installment triples are located in the stripped text between FATURA / DUPLICATAS and CÁLCULO DO IMPOSTO, in order with a cursor, because the renderer prints several per line"
  - "A null recipient IE is expected as the single line INSCRIÇÃO ESTADUAL HORA DE ENTRADA / SAÍDA, a present IE as the three-line form"

patterns-established:
  - "A guard test's negative cases assert first that the original pages pass and that the mutation changed the pages, so a no-op mutation cannot pass silently"

requirements-completed: [DEBT-03]

coverage:
  - id: D1
    description: "Every graded field of the 90 text-layer DANFEs is proven as printed (header, totals next to labels, each item on its own row, installments), with expected values from invoice_from_xml"
    requirement: DEBT-03
    verification:
      - kind: unit
        ref: "python/tests/test_dataset_text_equals_xml.py#test_every_graded_string_is_printed_exactly_as_the_xml_says"
        status: pass
    human_judgment: false
  - id: D2
    description: "Negative tests show the check fails, naming the field, when a value is dropped or truncated, including short item values repeated on another row"
    requirement: DEBT-03
    verification:
      - kind: unit
        ref: "python/tests/test_dataset_text_equals_xml.py#test_printed_problems_names_the_field_when_a_value_is_dropped_or_truncated"
        status: pass
    human_judgment: false

duration: 25 min
completed: 2026-12-09
---

# Phase 8 Plan 03: the text-equals-XML test proves every graded field as the DANFE prints it Summary

**`printed_problems` proves all 13 header paths, 11 totals, every item row and every installment of the 90 text-layer DANFEs against `invoice_from_xml`, and 19 negative tests show it fails by field when a value is dropped or truncated.**

## Performance

- **Duration:** 25 min
- **Completed:** 2026-12-09
- **Tasks:** 3 (two commits; Task 3 is the D-07 record below)
- **Files modified:** 1

## Accomplishments

- Task 1 (tracer, `b97f820`): `_pages(case_id)`, `_item_region`, `_item_columns` and the item check inside the pure `printed_problems`. The stripped item region of each page (after the CST or CSOSN column header, up to `DADOS ADICIONAIS` or the page end) must equal the ordered concatenation of the XML rows, and every row must start at a line start. All 90 cases passed on the first run, so expansion went ahead.
- Task 2 (`3325b48`): the header checks, the totals walk and the installment check joined `printed_problems`. `_graded_strings(invoice)` now returns one anchored entry per header path (13), the raw-XML lookups, `_printed` and `_text` are gone, and the module docstring states the extended claim. 19 negative tests were added, one per header path plus `recipient.ie-null`, `totals.icms_amount`, `installments`, `items-unit_price`, `items-unit-repeated` and `items-quantity-repeated`, plus a coverage test over the 13 paths and a test that a case without installments asserts no installment text.
- The unit and quantity negative cases use a case where another row prints the same text (nfe-0001 repeats `UN`; the quantity case is chosen by inspection, nfe-0017), which a page-wide substring check would have passed.

## Verification

- `devenv shell -- uv run --project python pytest python/tests/test_dataset_text_equals_xml.py -q`: 114 passed (90 case tests, 19 negative tests, the 13-path coverage test, the no-installment test, the ninety-case test and the two helper tests).
- Negative selection: 19 passed; the collect gate printed `header negatives: 13 of 13`.
- `devenv shell -- just py-check`: 3783 passed, 1 pre-existing size warning on data/dataset (unrelated, 19,562,414 bytes against the 18,000,000-byte warning line).
- `git diff --quiet v1.0 -- data docs/DECISIONS.md` exits 0: no dataset byte and no D-40 note changed.
- ruff format, ruff check and pyright are clean on the module.

## Deviations from Plan

None - plan executed exactly as written.

Two notes, neither a deviation. The unit-price negative case truncates `230,3636` to `230,363`; because column boundaries are whitespace-insensitive, the check first accepts the shortened price and reports the shifted total on the same item (`items[1].total`), so the problem still names the item. That is the flagged assumption of the plan, not a defect. The Task 1 and Task 2 acceptance greps were run and match the expected counts.

## D-07 check

No committed DANFE departs from its XML on a graded field; D-07 did not trigger (90 of 90 text cases). Tasks 1 and 2 passed on all 90 cases with no `## D-07 findings` section, so the Task 3 pause predicate is false and this record satisfies the checkpoint. No case of `_TEXT_CASES` is excluded, skipped or expected to fail, and D-40 keeps its claim (DECISIONS untouched).

## Known Stubs

None.

## Threat Flags

None. The plan adds a test only; no network, auth or schema surface.

## Next Phase Readiness

Plan 08-08 closes the ledger for 04 WR-02 citing `b97f820` and `3325b48`. DEBT-03 is the only requirement of this plan and it is complete here. DEBT-13 is not touched.

## Self-Check: PASSED

- python/tests/test_dataset_text_equals_xml.py exists; `def printed_problems`, `invoice_from_xml`, `FATURA / DUPLICATAS` and `CÁLCULO DO IMPOSTO` are present.
- Commits `b97f820` and `3325b48` are ancestors of HEAD.
- `git rev-list --count 86469cc..HEAD` at write time is 2, matching `commits: 2`.
