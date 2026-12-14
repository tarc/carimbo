---
created: 2026-12-03T23:31:09.000Z
title: Phase 4 WR-03: cli.py docstring claims a lazy import that does not happen
area: general
resolves_phase: 9
severity: minor
source: .planning/phases/04-synthetic-dataset/04-REVIEW-DISPOSITION.md
findings:
  - WR-03
files:
  - python/src/carimbo_datagen/cli.py:3-4
  - python/src/carimbo_datagen/cli.py:30
  - python/src/carimbo_datagen/quota.py:21
audit_acknowledged:
  milestone: v1.0
  at: 2026-12-03
completed: 2026-12-14
status: completed
---

Phase 4 review WR-03 (warning, open): cli.py claims a lazy import but loads the scan stack

## Problem

Ledger: `.planning/phases/04-synthetic-dataset/04-REVIEW-DISPOSITION.md`, id WR-03, severity warning, disposition open.
Ledger title: Module docstring claims lazy import, but `cli.py` imports the whole scan stack at import time
Source: `.planning/phases/04-synthetic-dataset/04-REVIEW.md`, heading `### WR-03: ...` at line 104.
Current location: `python/src/carimbo_datagen/cli.py:3-4` (docstring) and `:30` (`from carimbo_datagen.quota import DATASET_SEED`); `python/src/carimbo_datagen/quota.py:21` (`from carimbo_datagen.scan import RENDERINGS`). Re-read: both lines are as the review describes, so the finding still holds.

**File:** `python/src/carimbo_datagen/cli.py:3-4, 30`
**Issue:** The docstring says `carimbo_datagen.dataset` is "imported lazily so the skeleton commands never load the scan stack". But line 30, `from carimbo_datagen.quota import DATASET_SEED`, imports `quota`, which at module level does `from carimbo_datagen.scan import RENDERINGS`. That pulls in numpy, pypdfium2, zxingcpp, PIL and reportlab. So every `carimbo-datagen build`/`check` invocation (including `just datagen-check`) loads the full stack, and the stated isolation does not exist. The comment misleads anyone reasoning about import cost or optional dependencies.

## Solution

**Fix:** Either import lazily inside `dataset_build`/`dataset_check` (read `DATASET_SEED` there, or move the constant to a light module such as `ids.py`), or delete the claim from the docstring.

When fixed, set the ledger entry to `fixed` with the commit, and move this file to `.planning/todos/completed/`.
