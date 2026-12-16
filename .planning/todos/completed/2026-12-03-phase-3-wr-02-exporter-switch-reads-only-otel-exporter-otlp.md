---
created: 2026-12-03T23:31:09.000Z
title: Phase 3 WR-02: exporter switch reads only OTEL_EXPORTER_OTLP_ENDPOINT
area: general
resolves_phase: 10
severity: minor
source: .planning/phases/03-replayable-runs/03-REVIEW-DISPOSITION.md
findings:
  - WR-02
files:
  - dotnet/src/Carimbo.Api/Program.cs:182-209
audit_acknowledged:
  milestone: v1.0
  at: 2026-12-03
completed: 2026-12-15
status: completed
---

Phase 3 review WR-02 (warning, open): tracing switch and log ignore the traces-specific endpoint

## Problem

Ledger: `.planning/phases/03-replayable-runs/03-REVIEW-DISPOSITION.md`, id WR-02, severity warning, disposition open.
Ledger title: Exporter switch and startup log read only `OTEL_EXPORTER_OTLP_ENDPOINT`, but the exporter honours the traces-specific variable (confirms T-03-18 residual)
Source: `git show 16b0195:.planning/phases/03-replayable-runs/03-REVIEW.md`, heading at line 92; the current `03-REVIEW.md` no longer carries this finding.
Current location: `dotnet/src/Carimbo.Api/Program.cs:182-209` (`RegisterTracing`; the review cites `:124` and `:135-143`). Re-read: the endpoint is still `NullIfBlank(configuration["OTEL_EXPORTER_OTLP_ENDPOINT"])` (line 189), `AddOtlpExporter()` is called only when it is set, and the startup line still prints the endpoint verbatim (line 209), so the finding still holds.

**File:** `dotnet/src/Carimbo.Api/Program.cs:124, 135-143`
**Issue:** I checked the shipped assembly (`OpenTelemetry.Exporter.OpenTelemetryProtocol` 1.19.1): `OtlpExporterOptions` reads `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` and gives it precedence over `OTEL_EXPORTER_OTLP_ENDPOINT`. Two consequences follow.
1. With both set, spans go to the traces endpoint while the startup line says `tracing: OTLP export to <generic endpoint>`. The log names a destination that is not the actual one, which defeats its purpose as the "where do spans go" statement (T-03-18, AR-03-03).
2. With only `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` set, `AddOtlpExporter()` is never called, so nothing is exported. That fails closed, but contradicts the standard OTel variable semantics, and the log says "unset".

The log also prints the endpoint verbatim, so an endpoint with embedded userinfo (`https://user:pass@host`) would put credentials in the log.

## Solution

**Fix:** Resolve the endpoint the way the exporter does and log only scheme, host and port.

```csharp
var endpoint = NullIfBlank(configuration["OTEL_EXPORTER_OTLP_TRACES_ENDPOINT"])
               ?? NullIfBlank(configuration["OTEL_EXPORTER_OTLP_ENDPOINT"]);
...
: $"tracing: OTLP export to {Redact(endpoint)}";   // Uri.TryCreate -> $"{u.Scheme}://{u.Authority}" without UserInfo
```

Update the comment and the AR-03-03 wording ("only when `OTEL_EXPORTER_OTLP_ENDPOINT` is set") and add a test with each variable set.

When fixed, set the ledger entry to `fixed` with the commit, and move this file to `.planning/todos/completed/`.
