---
created: 2026-12-03T23:31:49.000Z
title: Phase 2 open review info findings IN-01 to IN-08
area: general
resolves_phase: 8
severity: cosmetic
source: .planning/phases/02-validated-extraction/02-REVIEW-DISPOSITION.md
findings:
  - IN-01
  - IN-02
  - IN-03
  - IN-04
  - IN-05
  - IN-06
  - IN-07
  - IN-08
files:
  - .planning/phases/02-validated-extraction/02-REVIEW-DISPOSITION.md
  - .planning/phases/02-validated-extraction/02-REVIEW.md
audit_acknowledged:
  milestone: v1.0
  at: 2026-12-03
completed: 2026-12-09
status: completed
---

Phase 2 review: 8 info findings still open (cosmetic); details per id below

## Problem

Ledger: `.planning/phases/02-validated-extraction/02-REVIEW-DISPOSITION.md`. Every id below is `disposition: open`, severity info, in that ledger. Line numbers are as reviewed and may have moved since.

- IN-01: The label table is duplicated in C# and Python with no cross-check. File: `dotnet/tests/Carimbo.Extraction.Tests/ExtractorTests.cs:118-131`, `python/tests/test_danfe_labels.py:29-41`. Source: `02-REVIEW.md:81`.
- IN-02: The prompt pin does not enforce "text change implies version bump". File: `dotnet/tests/Carimbo.Extraction.Tests/ExtractorTests.cs:152-165`. Source: `02-REVIEW.md:87`.
- IN-03: The production (`tpAmb` 1) branch of the recipient-name rule is asserted but untested. File: `docs/DANFE-MAPPING.md:82`, `dotnet/src/Carimbo.Extraction/InvoiceExtractor.cs:55`. Source: `02-REVIEW.md:93`.
- IN-04: Case ids from `cases.jsonl` are joined into a path without validation (carried forward, open). Not in the current review: text in `git show 28162c7:.planning/phases/02-validated-extraction/02-REVIEW.md` (heading at line 105).
- IN-05: The enum name table has latent hazards for aliased and flags enums (new). Not in the current review: text in `git show 28162c7:.planning/phases/02-validated-extraction/02-REVIEW.md` (heading at line 111).
- IN-06: The `NULL_VALUE` repair sentence is unreachable through the extractor and untested (new). Not in the current review: text in `git show 28162c7:.planning/phases/02-validated-extraction/02-REVIEW.md` (heading at line 117).
- IN-07: `Wire.Options` still accepts duplicate JSON properties, so "accepts only what the schema allows" is overstated (new). Not in the current review: text in `git show 28162c7:.planning/phases/02-validated-extraction/02-REVIEW.md` (heading at line 123).
- IN-08: The exhaustive null-leaf test has a loose sanity bound (new). Not in the current review: text in `git show 28162c7:.planning/phases/02-validated-extraction/02-REVIEW.md` (heading at line 129).

## Solution

Each finding's suggested fix is in the cited review text. When an id is fixed, mark it `fixed` with its commit in the ledger and remove its bullet here; move this file to `.planning/todos/completed/` once no id is left open.
