---
created: 2026-12-03T23:31:09.000Z
title: Phase 2 WR-04: infrastructure failures with no answered attempt consume cost-cap reserve
area: general
resolves_phase: 10
severity: minor
source: .planning/phases/02-validated-extraction/02-REVIEW-DISPOSITION.md
findings:
  - WR-04
files:
  - python/src/carimbo_evals/runner.py:619-660
  - python/src/carimbo_evals/summary.py:140-175
  - dotnet/src/Carimbo.Api/EvalEndpoint.cs:727-758
audit_acknowledged:
  milestone: v1.0
  at: 2026-12-03
completed: 2026-12-15
status: completed
---

Phase 2 review WR-04 (warning, open): infrastructure failures still charge cost-cap reserve

## Problem

Ledger: `.planning/phases/02-validated-extraction/02-REVIEW-DISPOSITION.md`, id WR-04, severity warning, disposition open.
Ledger title: Infrastructure failures with no answered attempt are counted as "unpriced" and consume cost-cap reserve (carried forward, open)
Source: `git show 28162c7:.planning/phases/02-validated-extraction/02-REVIEW.md`, heading at line 61; the current `02-REVIEW.md` no longer carries this finding.
Current location: `python/src/carimbo_evals/runner.py:619-660` (`account`, reserve charged for an unknown incurred cost) and `:397-411` (`may_have_reached_provider`); `python/src/carimbo_evals/summary.py:140-175` (`_totals`, `unpriced_incurred_cases`); `dotnet/src/Carimbo.Api/EvalEndpoint.cs:637-653` (`EvalAttempt.IncurredAmount`) and `:727-758` (`internal static class IncurredCost`, the review cites `:248-263`).
Status note: partly fixed since the review. `IncurredCost.Of` (EvalEndpoint.cs:737-758) now returns US$0 incurred, through `EvalAttempt.IncurredAmount`, for a cache miss that made no provider call and for a failed call with no response whose HTTP status is a 4xx other than 408 and 499 when that was the call's only HTTP attempt (`httpAttempts == 1`); commit 4cc5247 added the single-attempt condition (the SDK retries inside one call, so after a retry an earlier attempt may have been billed) and commit 9b24e82 keeps 408 and 499 unknown (D-62). Still unknown (`incurred_cost_usd` null), so the runner's `account()` charges `reserve_usd` times the number of unknown calls (at least one) and `_totals` counts an `unpriced_incurred_cases` case: a 5xx, a timeout, a connection error, a failure with no HTTP status, a 4xx after a retry, and 408 and 499. A systemic outage of that kind still trips the cap after a few cases. The fix the review asks for, treating a failure with no answered attempt as cost 0 unless a timeout or a `cost_warning` says otherwise, is not applied to those kinds.

**File:** `python/src/carimbo_evals/runner.py:309-318`, `python/src/carimbo_evals/summary.py:111-117`, `dotnet/src/Carimbo.Api/EvalEndpoint.cs:248-263`
**Issue:** The endpoint returns `cost_usd = null` with no `cost_warning` when no attempt was answered. The runner's `account()` and the summary's `_totals` treat any null `cost_usd` on a completed record as unpriced. Each auth, network or rate-limit failure then adds `reserve_usd` (default 0.25) and counts as an unpriced case; a systemic outage trips the cap after a few cases and the run stops with exit code 3 ("cost cap") instead of surfacing the failures.

## Solution

**Fix:** Treat a completed record whose outcome is `infrastructure_failure` and whose attempts hold no response (no usage, no `cost_warning`) as cost 0. Keep the conservative reserve only when `cost_warning` is set or the failure kind is `timeout`. Add runner and summary tests for both branches.

When fixed, set the ledger entry to `fixed` with the commit, and move this file to `.planning/todos/completed/`.
