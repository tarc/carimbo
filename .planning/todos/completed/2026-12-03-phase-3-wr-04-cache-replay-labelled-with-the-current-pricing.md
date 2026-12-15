---
created: 2026-12-03T23:31:09.000Z
title: Phase 3 WR-04: cache replay labelled with the current pricing version
area: general
resolves_phase: 10
severity: minor
source: .planning/phases/03-replayable-runs/03-REVIEW-DISPOSITION.md
findings:
  - WR-04
files:
  - dotnet/src/Carimbo.Api/EvalEndpoint.cs:254
  - dotnet/src/Carimbo.Api/EvalEndpoint.cs:487
  - dotnet/src/Carimbo.Llm/Cache/LlmCacheKey.cs
audit_acknowledged:
  milestone: v1.0
  at: 2026-12-03
completed: 2026-12-15
status: completed
---

Phase 3 review WR-04 (warning, open): replay is labelled with the host's pricing version

## Problem

Ledger: `.planning/phases/03-replayable-runs/03-REVIEW-DISPOSITION.md`, id WR-04, severity warning, disposition open.
Ledger title: A cache replay is labelled with the current pricing version while its costs come from the pricing version stored in the entry
Source: `git show 16b0195:.planning/phases/03-replayable-runs/03-REVIEW.md`, heading at line 128; the current `03-REVIEW.md` no longer carries this finding.
Current location: `dotnet/src/Carimbo.Api/EvalEndpoint.cs:254` (`var pricingVersion = pricing.Version;`) passed on at `:262`, carried in the response record at `:487` and `:539`; the cache key in `dotnet/src/Carimbo.Llm/Cache/LlmCacheKey.cs` still has no pricing term. The review cites `EvalEndpoint.cs:210, 288, 412` and `LlmCacheKey.cs:42-75`.
Status note: latent, not live. The current pricing table is `anthropic-2026-11-12` (`dotnet/src/Carimbo.Llm/pricing.json`). Measured on 2026-12-03 with `grep -rhoE '"pricing_version": *"[^"]*"'` over every committed run: each run under `evals/reports` and each entry under `evals/fixtures` carries `anthropic-2026-11-12` throughout (the decisions report directory has none in its report files, its fixtures carry `anthropic-2026-11-12`), and every run under `evals/results` carries `anthropic-2026-10-04` throughout. Each committed run carries a single version, so no committed number is mislabelled today; the defect shows on the next pricing-version change, when a replayed entry priced under `anthropic-2026-11-12` would be reported under the new version.

**File:** `dotnet/src/Carimbo.Api/EvalEndpoint.cs:210, 288, 412` (with `dotnet/src/Carimbo.Llm/Cache/LlmCacheKey.cs:42-75`)
**Issue:** `effective.pricing_version` is always `pricing.Version` of the running host. On a hit, the attempt's `Cost` (amount and `PricingVersion`) is replayed as recorded. The pricing version is deliberately not in the cache key, so after a pricing table bump the response says `effective.pricing_version = <new>` next to `cost_usd` computed with `<old>`. `summary.config.pricing_versions` is built from this field, so the summary and `summary.md` assert a pricing provenance for the notional cost that is false for replayed runs. The reproducibility evidence is the product here, so a silently wrong provenance label is a correctness defect, not a style point. The seeded `evals/results/*` runs are unaffected today because the version has not changed.

## Solution

**Fix:** Derive the reported version from what priced the attempts, for example the `Cost.PricingVersion` of the answered attempts, and report all distinct values (or a `mixed` marker) when they differ.

```csharp
var versions = answered.Select(r => r.Cost?.PricingVersion).Where(v => v is not null).Distinct().ToArray();
var pricingVersion = versions.Length == 1 ? versions[0]! : versions.Length == 0 ? pricing.Version : "mixed";
```

Alternatively, keep the label and add a `Cost.PricingVersion != pricing.Version` warning to the response.

When fixed, set the ledger entry to `fixed` with the commit, and move this file to `.planning/todos/completed/`.
