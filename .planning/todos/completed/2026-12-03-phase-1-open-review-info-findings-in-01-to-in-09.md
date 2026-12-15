---
created: 2026-12-03T23:31:49.000Z
title: Phase 1 open review info findings IN-01 to IN-09
area: general
resolves_phase: 10
severity: cosmetic
source: .planning/phases/01-walking-skeleton/01-REVIEW-DISPOSITION.md
findings:
  - IN-08
  - IN-09
  - IN-01
  - IN-02
  - IN-03
  - IN-04
  - IN-05
  - IN-06
  - IN-07
files:
  - .planning/phases/01-walking-skeleton/01-REVIEW-DISPOSITION.md
  - .planning/phases/01-walking-skeleton/01-REVIEW.md
audit_acknowledged:
  milestone: v1.0
  at: 2026-12-03
completed: 2026-12-15
status: completed
---

Phase 1 review: 9 info findings still open (cosmetic); details per id below

## Problem

Ledger: `.planning/phases/01-walking-skeleton/01-REVIEW-DISPOSITION.md`. Every id below is `disposition: open`, severity info, in that ledger. Line numbers are as reviewed and may have moved since.

- IN-08: Assumed spend for harness errors is a flat `reserve_usd`, accumulates across resumes, and is not scaled to the largest observed cost. File: `python/src/carimbo_evals/runner.py:289-298,309-311`. Source: `01-REVIEW.md:87`.
- IN-09: The `FormatException` message copies the model-controlled amount into `failure.message`. File: `dotnet/src/Carimbo.Domain/Wire.cs:36,48` and `dotnet/src/Carimbo.Extraction/InvoiceExtractor.cs:173-183`. Source: `01-REVIEW.md:95`.
- IN-01: `LlmFailureKind.NotConfigured` is never produced or consumed. Not in the current review: text in `git show c459e72:.planning/phases/01-walking-skeleton/01-REVIEW.md` (heading at line 200).
- IN-02: HTTP 408 and 409 are classified as `BadRequest`. Not in the current review: text in `git show c459e72:.planning/phases/01-walking-skeleton/01-REVIEW.md` (heading at line 206).
- IN-03: The inner `AnthropicLlmGateway` is never disposed. Not in the current review: text in `git show c459e72:.planning/phases/01-walking-skeleton/01-REVIEW.md` (heading at line 212).
- IN-04: Contract version `"1"` is duplicated as a literal. Not in the current review: text in `git show c459e72:.planning/phases/01-walking-skeleton/01-REVIEW.md` (heading at line 218).
- IN-05: Negative invoice totals are accepted. Not in the current review: text in `git show c459e72:.planning/phases/01-walking-skeleton/01-REVIEW.md` (heading at line 224).
- IN-06: CI action references are mutable tags, and `.gitignore` ignores `.env.example`. Not in the current review: text in `git show c459e72:.planning/phases/01-walking-skeleton/01-REVIEW.md` (heading at line 230).
- IN-07: Cwd-relative default paths in the grader and CLI. Not in the current review: text in `git show c459e72:.planning/phases/01-walking-skeleton/01-REVIEW.md` (heading at line 236).

## Solution

Each finding's suggested fix is in the cited review text. When an id is fixed, mark it `fixed` with its commit in the ledger and remove its bullet here; move this file to `.planning/todos/completed/` once no id is left open.
