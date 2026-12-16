---
created: 2026-12-03T23:31:09.000Z
title: Phase 2 WR-05: cost-accounting decorator never disposes the inner gateway
area: general
resolves_phase: 10
severity: minor
source: .planning/phases/02-validated-extraction/02-REVIEW-DISPOSITION.md
findings:
  - WR-05
files:
  - dotnet/src/Carimbo.Api/Program.cs:366-409
  - dotnet/src/Carimbo.Llm/LlmPricing.cs:107-121
audit_acknowledged:
  milestone: v1.0
  at: 2026-12-03
completed: 2026-12-15
status: completed
---

Phase 2 review WR-05 (warning, open): cost-accounting decorator never disposes the inner gateway

## Problem

Ledger: `.planning/phases/02-validated-extraction/02-REVIEW-DISPOSITION.md`, id WR-05, severity warning, disposition open.
Ledger title: The cost-accounting decorator never disposes the inner gateway (carried forward, open)
Source: `git show 28162c7:.planning/phases/02-validated-extraction/02-REVIEW.md`, heading at line 67; the current `02-REVIEW.md` no longer carries this finding.
Current location: `dotnet/src/Carimbo.Api/Program.cs:366-409` (`DecorateGateway` and `CreateOriginal`; the review cites `:151-157` and `:160-173` under the old name `DecorateGatewayWithCostAccounting`) and `dotnet/src/Carimbo.Llm/LlmPricing.cs:107-121` (`CostAccountingLlmGateway`, the review cites `:107`). Re-read: `CostAccountingLlmGateway` still has no `IDisposable`, `CreateOriginal` still builds the inner gateway outside the container, and `AnthropicLlmGateway` (`AnthropicLlmGateway.cs:42,111-114`) still owns the disposable client and `HttpClient`, so the finding still holds.

**File:** `dotnet/src/Carimbo.Api/Program.cs:151-157` and `:160-173`, `dotnet/src/Carimbo.Llm/LlmPricing.cs:107`
**Issue:** `DecorateGatewayWithCostAccounting` builds the original gateway by calling its factory directly, so the container never tracks that instance, and `CostAccountingLlmGateway` is not `IDisposable`. `AnthropicLlmGateway` owns an `HttpClient` and the SDK client, so on host shutdown or when a `WebApplicationFactory` host is disposed the inner gateway is never disposed.

## Solution

**Fix:** Make `CostAccountingLlmGateway` implement `IDisposable` and forward to `(inner as IDisposable)?.Dispose()`, only for instances the wrapper created (not a pre-built `ImplementationInstance` owned by a test).

When fixed, set the ledger entry to `fixed` with the commit, and move this file to `.planning/todos/completed/`.
