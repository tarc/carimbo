---
phase: 10-pipeline-findings
plan: 02
subsystem: api-composition-root
tags: [opentelemetry, otlp, di, disposal, dotnet, xunit]

requires:
  - phase: 03-replayable-runs
    provides: RegisterTracing, the OTLP switch and 03-SECURITY.md (T-03-18, T-03-20)
  - phase: 02-extraction
    provides: DecorateGateway and the Phase 2 WR-05 finding
provides:
  - ResolveTraceEndpoint, the traces-first OTLP endpoint resolution with per-variable validation
  - startup line naming scheme, host and port and the winning variable
  - keyed inner-gateway registration so the container disposes a gateway it created
  - loopback receiver tests and GatewayDisposalTests
affects: [10-07 and later plans touching Program.cs, /gsd-secure-phase on Phase 3 notes]

plan_head_before: a06d77db5e49d429d65f73eae0fc36314ae96720
plan_head_after: fe42287ee0f7f7ceaa1eb6bccd923d7bed2f48c4

actuals:
  tokens: 15900
  tasks: 2
  commits: 3

tech-stack:
  added: []
  patterns:
    - "Take the endpoint from the same IConfiguration the exporter reads; set it in code only for the traces variable, which AddOtlpExporter() 1.19.1 ignores"
    - "Move the original registration under a private key with the same kind and lifetime so the DI container owns what it created"

key-files:
  created:
    - dotnet/tests/Carimbo.Api.Tests/GatewayDisposalTests.cs
  modified:
    - dotnet/src/Carimbo.Api/Program.cs
    - dotnet/tests/Carimbo.Api.Tests/TracingWiringTests.cs
    - .planning/phases/03-replayable-runs/03-SECURITY.md

key-decisions:
  - "The traces variable is assigned to OtlpExporterOptions.Endpoint in the configure delegate only when it wins; the generic variable is left to the exporter so the /v1/traces path is appended by the library, and Program.cs sets neither the protocol nor the generic endpoint (D-23)"
  - "Every set endpoint variable is validated, not only the winner, and the error names the variable and never its value (D-24)"
  - "DecorateGateway keeps the original descriptor's kind and lifetime under the key carimbo:inner-gateway; a supplied instance stays an instance and is never disposed (D-22, D-20)"

requirements-completed: [DEBT-09, DEBT-10, DEBT-12]

coverage:
  - id: D1
    description: "The OTLP switch, the endpoint the exporter uses and the startup line agree in all four cases (traces only, generic only, both, neither); the line shows scheme, host and port only"
    requirement: DEBT-10
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Api.Tests/TracingWiringTests.cs (The_host_logs_the_traces_variable_when_only_it_is_set, The_host_logs_the_generic_variable_when_only_it_is_set, The_host_logs_the_traces_variable_when_both_are_set, The_host_logs_that_no_exporter_is_registered_when_neither_variable_is_set, The_startup_line_shows_scheme_host_and_port_only, The_startup_line_keeps_the_brackets_of_an_ipv6_host)"
        status: pass
    human_judgment: false
  - id: D2
    description: "Spans really go where the line says: a loopback receiver gets the export on the traces path with both variables set, and on /v1/traces with only the generic one"
    requirement: DEBT-10
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Api.Tests/TracingWiringTests.cs#With_both_variables_the_spans_reach_the_traces_receiver_and_not_the_generic_one"
        status: pass
      - kind: unit
        ref: "dotnet/tests/Carimbo.Api.Tests/TracingWiringTests.cs#With_only_the_generic_variable_the_spans_land_on_its_traces_path"
        status: pass
    human_judgment: false
  - id: D3
    description: "A malformed endpoint variable stops startup naming the variable and never its value, whichever variable it is and even behind a valid traces value"
    requirement: DEBT-10
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Api.Tests/TracingWiringTests.cs (A_malformed_endpoint_stops_startup_naming_the_variable_and_not_the_value, A_malformed_generic_value_stops_startup_even_behind_a_valid_traces_value)"
        status: pass
    human_judgment: false
  - id: D4
    description: "The host disposes a factory- or type-registered gateway once and never a supplied instance"
    requirement: DEBT-09
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Api.Tests/GatewayDisposalTests.cs (A_gateway_registered_by_factory_is_disposed_once_with_the_host, A_gateway_registered_by_type_is_disposed_once_with_the_host, A_supplied_gateway_instance_is_never_disposed_by_the_host)"
        status: pass
    human_judgment: false
  - id: D5
    description: "03-SECURITY.md T-03-18, T-03-20, residual 2 and AR-03-03 describe the two-variable switch and record that the earlier traces-variable claim was wrong"
    requirement: DEBT-12
    verification:
      - kind: command
        ref: "grep -c OTEL_EXPORTER_OTLP_TRACES_ENDPOINT .planning/phases/03-replayable-runs/03-SECURITY.md prints 4"
        status: pass
    human_judgment: true
    rationale: "Wording of a security note; a reader judges whether it says the right thing"

duration: 30min
completed: 2026-12-15
status: complete
---

# Phase 10 Plan 02: the trace endpoint the exporter really uses, and gateway disposal Summary

**The OTLP switch and startup line now follow the traces-first endpoint the exporter uses (scheme, host and port only, malformed values refused without being printed), and a keyed re-registration makes the DI container dispose a gateway it created and never one a test supplied.**

## Performance

- **Duration:** about 30 min
- **Completed:** 2026-12-15
- **Tasks:** 2 (one tracer, one TDD)
- **Files modified:** 4 (1 created)

## Commits

| Task | Commit | Message |
|------|--------|---------|
| 1 (tracer) | `a4eeb82` | feat(10-02): follow the exporter's traces-first endpoint in the OTLP switch and startup line |
| 2 RED | `c991734` | test(10-02): add failing gateway disposal tests |
| 2 GREEN | `fe42287` | feat(10-02): let the container own and dispose the gateway the host created |

Task 2's commit (`fe42287`, with its RED `c991734`) closes Phase 2 WR-05 and Phase 1 IN-03 (D-20).

## Startup-line texts

- Exporter on: `tracing: OTLP export to <scheme>://<host>:<port> (from <VARIABLE NAME>)`, for example `tracing: OTLP export to http://127.0.0.1:1 (from OTEL_EXPORTER_OTLP_TRACES_ENDPOINT)`. The endpoint `https://user:pass@collector.example:4318/v1/traces?token=abc` logs as `https://collector.example:4318`; an IPv6 host keeps its brackets (`http://[::1]:4317`).
- Exporter off: `tracing: no exporter (OTEL_EXPORTER_OTLP_TRACES_ENDPOINT and OTEL_EXPORTER_OTLP_ENDPOINT unset)`.
- Refusal: `<VARIABLE NAME> must be an absolute http or https URL.` (an `InvalidOperationException` from `CreateApp`).

## Receiver test

`TracingWiringTests.With_both_variables_the_spans_reach_the_traces_receiver_and_not_the_generic_one` and `TracingWiringTests.With_only_the_generic_variable_the_spans_land_on_its_traces_path` both pass, with no skip and no waiver. Two `HttpListener` receivers on free `127.0.0.1` ports; the endpoints and `OTEL_EXPORTER_OTLP_PROTOCOL=http/protobuf` go in through the host configuration dictionary only; pass or fail comes from which listener received a POST and on which path (`/traces` on the traces listener, nothing on the generic one; `/v1/traces` on the generic one when it is alone) after `TracerProvider.ForceFlush(10_000)` returned true, and from the startup line naming the receiving listener. The class (21 tests) passed on three consecutive runs. A mutation check (replacing the `options.Endpoint = endpoint.Uri` assignment) made the both-variables test fail, so the test does guard the explicit endpoint.

## TDD (Task 2)

- **RED:** `A_gateway_registered_by_factory_is_disposed_once_with_the_host` and `A_gateway_registered_by_type_is_disposed_once_with_the_host` failed on `Assert.Equal(1, disposals.Count)` (actual 0); `A_supplied_gateway_instance_is_never_disposed_by_the_host` passed, as the guard it is. Semantic assessment: the tests compiled, ran and failed on the planned assertion because the decorating factory built the chain over an instance the container never owned. The runner output is Microsoft.Testing.Platform console text, which `gsd_run check tdd-red-evidence` has no adapter for (and `workflow.tdd_mode` is not set), so the classifier was not run and the evidence is the console log read by hand.
- **GREEN:** `DecorateGateway` re-adds the original as a keyed descriptor of the same kind and lifetime and wraps `GetRequiredKeyedService<ILlmGateway>(key)`; `CreateOriginal` is deleted; all three pass.
- **REFACTOR:** none.

## Deviations from Plan

None - plan executed exactly as written.

## Authentication Gates

None.

## Known Stubs

None.

## Threat Flags

None. No new endpoint, auth path or schema surface; T-10-04 to T-10-09 are mitigated by the tests named above (the plan's grep guards for `UseOtlpExporter`, `GetLeftPart` and `SetEnvironmentVariable` all print 0).

## Issues Encountered

None. `just dotnet-check` ran 2498 tests, none failing, after each task. `git diff --quiet v1.0 -- data evals schema python/src/carimbo_models dotnet/src/Carimbo.Extraction/PromptCatalog.cs` exits 0 and `data/contract` is unmoved. `git diff --name-only a06d77d..HEAD` lists exactly the four `files_modified` of the plan. Only singleton gateway registrations are tested, as the plan flagged; the keyed descriptor keeps whatever lifetime the original had.

## Next Phase Readiness

Ready for the next plan of Phase 10. `Program.cs` now has `ResolveTraceEndpoint` and the keyed inner-gateway constant; later plans editing the composition root should leave `CreateOriginal` deleted.

## Self-Check: PASSED
