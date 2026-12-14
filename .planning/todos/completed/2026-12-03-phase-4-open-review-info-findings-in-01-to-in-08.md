---
created: 2026-12-03T23:31:49.000Z
title: Phase 4 open review info findings IN-01 to IN-08
area: general
resolves_phase: 9
severity: cosmetic
source: .planning/phases/04-synthetic-dataset/04-REVIEW-DISPOSITION.md
findings:
  - IN-07
  - IN-08
  - IN-01
  - IN-02
  - IN-03
  - IN-04
  - IN-05
  - IN-06
files:
  - .planning/phases/04-synthetic-dataset/04-REVIEW-DISPOSITION.md
  - .planning/phases/04-synthetic-dataset/04-REVIEW.md
audit_acknowledged:
  milestone: v1.0
  at: 2026-12-03
completed: 2026-12-14
status: completed
---

Phase 4 review: 8 info findings still open (cosmetic); details per id below

## Problem

Ledger: `.planning/phases/04-synthetic-dataset/04-REVIEW-DISPOSITION.md`. Every id below is `disposition: open`, severity info, in that ledger. Line numbers are as reviewed and may have moved since.

- IN-07: (new) The blur severe sigma of 1.8 is validated by one reader on one invoice, and the reader transcribed mild (1.2) just as correctly. File: `python/src/carimbo_datagen/scan.py:44-52` and `docs/DECISIONS.md` D-41, first bullet (entry at lines 913-932). Source: `04-REVIEW.md:62`.
- IN-08: (new) `_pinned_source_date_epoch` mutates process-global state; it is not thread-safe and its restore can raise. File: `python/src/carimbo_datagen/scan.py:104-114`. Source: `04-REVIEW.md:68`.
- IN-01: `dataset_check` does not handle generation `ValueError`, unlike `dataset_build`. File: `python/src/carimbo_datagen/cli.py:233-248` vs `220-224`. Source: `04-REVIEW.md:122`.
- IN-02: `dataset.py` reaches into `cli.py` privates and duplicates constants. File: `python/src/carimbo_datagen/dataset.py:23-31, 49-62`. Source: `04-REVIEW.md:128`.
- IN-03: Garbled comment above the `QUOTA` table. File: `python/src/carimbo_datagen/quota.py:79-84`. Source: `04-REVIEW.md:139`.
- IN-04: A fully discounted line item exists (nfe-0087, `vProd == vDesc == 6.16`). File: `python/src/carimbo_datagen/dataset_spec.py:470-485, 522-526`. Source: `04-REVIEW.md:145`.
- IN-05: `rl_config.useA85 = 0` mutates reportlab global state on every call. File: `python/src/carimbo_datagen/scan.py:98`. Source: `04-REVIEW.md:151`.
- IN-06: The `barcode_readable` flag is constant within four of the eight rendering slices. File: `python/src/carimbo_datagen/scan.py:37-41` (observed in `data/dataset/manifest.json`). Source: `04-REVIEW.md:157`.

## Solution

Each finding's suggested fix is in the cited review text. When an id is fixed, mark it `fixed` with its commit in the ledger and remove its bullet here; move this file to `.planning/todos/completed/` once no id is left open.
