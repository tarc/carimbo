---
created: 2026-12-03T23:31:09.000Z
title: Phase 2 WR-01: two totals-label assertions cannot fail
area: testing
resolves_phase: 8
severity: minor
source: .planning/phases/02-validated-extraction/02-REVIEW-DISPOSITION.md
findings:
  - WR-01
files:
  - python/tests/test_danfe_labels.py:78-82
  - python/tests/test_danfe_labels.py:29-41
audit_acknowledged:
  milestone: v1.0
  at: 2026-12-03
completed: 2026-12-09
status: completed
---

Phase 2 review WR-01 (warning, open): totals-label test cannot fail for three labels

## Problem

Ledger: `.planning/phases/02-validated-extraction/02-REVIEW-DISPOSITION.md`, id WR-01, severity warning, disposition open.
Ledger title: Two of the totals-label assertions cannot fail, so the "labels stay honest" guard is weaker than advertised
Source: `.planning/phases/02-validated-extraction/02-REVIEW.md`, heading `### WR-01: ...` at line 49.
Current location: `python/tests/test_danfe_labels.py:78-82` (`test_every_totals_label_is_printed`; the review cites `:79-82`) with the label table `_TOTALS_LABELS` at `:29-41`. Re-read: the assertion is still `assert label in page`, a substring test, and `VALOR DO ICMS`, `BASE DE CÁLCULO DO ICMS` and `DESCONTO` are still in the table, so the finding still holds as written.

**File:** `python/tests/test_danfe_labels.py:79-82`
**Issue:** `test_every_totals_label_is_printed` uses substring containment on the collapsed page text.
- `"VALOR DO ICMS"` is a substring of `"VALOR DO ICMS ST"`, and `"BASE DE CÁLCULO DO ICMS"` is a substring of `"BASE DE CÁLCULO DO ICMS ST"`. Both pass as long as the ST labels are printed, even if the plain ICMS boxes were renamed or dropped.
- `"DESCONTO"` is also a bare word that could match elsewhere on the page (for example an items-table header).
- The module docstring says the tests keep the quotes honest when the renderer changes. For those three fields they would not notice a change.

## Solution

**Fix:** Assert the label together with its neighbour, so the match is positional. For example, check the ordered sequence of the CÁLCULO DO IMPOSTO block:

```python
block = page[page.index("CÁLCULO DO IMPOSTO"):page.index("TRANSPORTADOR")]
cursor = 0
for field, label in _TOTALS_LABELS.items():
    pos = block.find(label + " ", cursor)   # trailing space/value boundary
    assert pos >= 0, f"{case_id}: {field} ({label}) missing or out of order"
    cursor = pos + len(label)
```

Alternatively match with a regex of the form `rf"(?<![A-Z]){re.escape(label)} [\d.,]+"`, which requires the label to be followed by its value.

When fixed, set the ledger entry to `fixed` with the commit, and move this file to `.planning/todos/completed/`.
