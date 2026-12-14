---
created: 2026-12-03T23:31:09.000Z
title: Phase 4 WR-04: twin tags inherit barcode_unreadable from the base
area: general
resolves_phase: 9
severity: minor
source: .planning/phases/04-synthetic-dataset/04-REVIEW-DISPOSITION.md
findings:
  - WR-04
files:
  - python/src/carimbo_datagen/dataset.py:243-257
  - python/src/carimbo_datagen/dataset.py:285-312
audit_acknowledged:
  milestone: v1.0
  at: 2026-12-03
completed: 2026-12-14
status: completed
---

Phase 4 review WR-04 (warning, open): twin tags inherit barcode_unreadable from the base

## Problem

Ledger: `.planning/phases/04-synthetic-dataset/04-REVIEW-DISPOSITION.md`, id WR-04, severity warning, disposition open.
Ledger title: Twin tags inherit `barcode_unreadable` from the base, so the tag can contradict the twin's own flag
Source: `.planning/phases/04-synthetic-dataset/04-REVIEW.md`, heading `### WR-04: ...` at line 110.
Current location: `python/src/carimbo_datagen/dataset.py:243-257` (the twin loop; `base_entry["tags"]` at `:247`) and `:285-312` (`_entry`, which only adds `barcode_unreadable` at `:298-299`). The review cites `:187-201` and `:228-257`. Re-read: the tag set is still seeded from the base entry's tags minus `text_layer` only, so the finding still holds (latent: all 90 text bases decode).

**File:** `python/src/carimbo_datagen/dataset.py:187-201, 228-257`
**Issue:** A twin's tag set starts from `base_entry["tags"]`, which already includes `barcode_unreadable` if the base's text PDF failed to decode. `_entry` only ever adds that tag, never removes it. If the base were unreadable but its `image_clean` twin readable, the twin would carry `barcode_unreadable` with `barcode_readable: true`. This is latent today: all 90 text bases decode. D-09 makes the flag per case ("measured by zxing-cpp on the rendered page"). A future DPI or renderer change would hit it. `test_barcode_unreadable_is_tagged_exactly_when_the_flag_is_false` would catch it only after the fact.

## Solution

**Fix:** Strip the inherited tag before recomputing:

```python
tags = {t for t in base_entry["tags"] if t not in ("text_layer", "barcode_unreadable")} | {...}
```

and have `_entry` set or clear `barcode_unreadable` from `readable`.

When fixed, set the ledger entry to `fixed` with the commit, and move this file to `.planning/todos/completed/`.
