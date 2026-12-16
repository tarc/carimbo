---
created: 2026-12-03T23:31:49.000Z
title: Phase 3 open review info findings IN-01 to IN-03
area: general
resolves_phase: 10
severity: cosmetic
source: .planning/phases/03-replayable-runs/03-REVIEW-DISPOSITION.md
findings:
  - IN-01
  - IN-02
  - IN-03
files:
  - .planning/phases/03-replayable-runs/03-REVIEW-DISPOSITION.md
  - .planning/phases/03-replayable-runs/03-REVIEW.md
audit_acknowledged:
  milestone: v1.0
  at: 2026-12-03
completed: 2026-12-15
status: completed
---

Phase 3 review: 3 info findings still open (cosmetic); details per id below

## Problem

Ledger: `.planning/phases/03-replayable-runs/03-REVIEW-DISPOSITION.md`. Every id below is `disposition: open`, severity info, in that ledger. Line numbers are as reviewed and may have moved since.

- IN-01: Sleep used to order spans in a unit test. File: `dotnet/tests/Carimbo.Llm.Tests/TracingGatewayTests.cs:229`. Source: `03-REVIEW.md:59`.
- IN-02: D-31 attribute list was not annotated as refined. File: `docs/DECISIONS.md:679` (D-31) and `docs/DECISIONS.md:714` (D-33). Source: `03-REVIEW.md:65`.
- IN-03: `justfile` interpolates recipe arguments unquoted into bash. Not in the current review: text in `git show 16b0195:.planning/phases/03-replayable-runs/03-REVIEW.md` (heading at line 165).

## Solution

Each finding's suggested fix is in the cited review text. When an id is fixed, mark it `fixed` with its commit in the ledger and remove its bullet here; move this file to `.planning/todos/completed/` once no id is left open.
