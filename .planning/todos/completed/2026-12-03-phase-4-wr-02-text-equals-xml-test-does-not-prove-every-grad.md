---
created: 2026-12-03T23:31:09.000Z
title: Phase 4 WR-02: text-equals-XML test does not prove every graded string is printed
area: testing
resolves_phase: 8
severity: minor
source: .planning/phases/04-synthetic-dataset/04-REVIEW-DISPOSITION.md
findings:
  - WR-02
files:
  - python/tests/test_dataset_text_equals_xml.py:82-117
audit_acknowledged:
  milestone: v1.0
  at: 2026-12-03
completed: 2026-12-09
status: completed
---

Phase 4 review WR-02 (warning, open): text-equals-XML test covers part of the graded surface

## Problem

Ledger: `.planning/phases/04-synthetic-dataset/04-REVIEW-DISPOSITION.md`, id WR-02, severity warning, disposition open.
Ledger title: `test_dataset_text_equals_xml` does not prove "every graded string is printed" (D-05)
Source: `.planning/phases/04-synthetic-dataset/04-REVIEW.md`, heading `### WR-02: ...` at line 94.
Current location: `python/tests/test_dataset_text_equals_xml.py:82-117` (`_graded_strings` at `:82`, `test_every_graded_string_is_printed_exactly_as_the_xml_says` at `:113`); claim in `docs/DECISIONS.md` D-40. Re-read: `_graded_strings` still lists only names, natOp, the invoice total, the access key and seven item fields, and the test is still a `strip(value) in printed` substring test, so the finding still holds.

**File:** `python/tests/test_dataset_text_equals_xml.py:82-117` (claim in `docs/DECISIONS.md` D-40, "Printed text and renderer fidelity")
**Issue:** Two weaknesses leave the D-05 guarantee ("ground truth always equals what is printed") unproven for much of the graded surface.

1. **Coverage.** The checked fields are names, natOp, item code/description/NCM/unit/quantity/price/total, vNF and the access key. The schema also grades `number`, `series`, `issue_date`, issuer CNPJ/IE/UF, recipient tax id/IE/UF, item `cst_csosn`, `cfop`, `icms_*`, `ipi_*`, and the totals `icms_*`, `icms_st_*`, `freight`, `discount`, `ipi_amount` and `products_total`. They are not checked, and neither are the installments. D-40 states that `totals.discount` and `totals.freight` are graded because the DANFE prints them, yet nothing verifies that the printed text contains them. A renderer that dropped or truncated one of these would pass.
2. **Weak oracle.** Each assertion is `strip(value) in printed`, a substring test over the whole document with all whitespace removed. Short values trivially match elsewhere on the page: units such as `M`, `UN`, `PAR`, quantities such as `1,0000`, and NCM fragments. Item N's unit, quantity or price can be missing or truncated and the test still passes because another row or label contains the same characters.

## Solution

**Fix:** Extend `_graded_strings` with the missing fields, formatted with Decimal, and the CNPJ/CPF and date masks as printed. For per-item fields, assert on the item's own printed row, for example `f"{ncm} 0{cst} {cfop}"` as `test_tax_groups` already does. Alternatively, narrow the D-40 and test docstring claims to "the strings listed".

When fixed, set the ledger entry to `fixed` with the commit, and move this file to `.planning/todos/completed/`.
