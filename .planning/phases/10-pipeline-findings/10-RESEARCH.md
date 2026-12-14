# Phase 10: Pipeline findings - Research

**Researched:** 2026-12-14
**Domain:** .NET 10 LLM gateway cost accounting and DI disposal, OpenTelemetry OTLP exporter wiring, Python eval runner accounting, justfile argument hygiene, review-ledger closeout
**Confidence:** HIGH (every load-bearing claim below was read in source or executed this session; the one documentation question, D-02, has a clear "silent" answer)

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**Outage cost rule (DEBT-08, Phase 2 WR-04)**
- **D-01:** Billing evidence is recorded per HTTP attempt, not read from the last status. The gateway's HTTP handler (`AttemptCountingHandler` in `AnthropicLlmGateway.cs`, or its successor) records how every attempt of a call ended, SDK retries included. The categories are: an HTTP status; a failure before the request reached the provider (name resolution, connection refused, a TLS failure before any request bytes were sent); or a failure after the request may have been sent (timeout, connection reset mid-exchange). The evidence travels on `LlmGatewayException`, as `HttpAttempts` does today, and is not on the wire. `IncurredCost.Of` returns 0 only when every attempt of the call is provably unbilled, and null as soon as one attempt's billing is unknown. This generalizes D-62's `httpAttempts == 1` rule: a lone 4xx rejection stays free, and a 4xx after a retry is free when the earlier attempts are provably unbilled too.
- **D-02:** Provably unbilled means one of two things: the attempt never reached the provider, or it got a 4xx other than 408 and 499. A 529 or 5xx counts as unbilled only if Anthropic's official documentation states that such error responses are not billed. Research must find and cite the page, and D-71 quotes it. If the documentation is silent or ambiguous, 529 and 5xx stay unknown and D-71 records that the documentation was checked and found silent. Timeouts, 408, 499, failures after the request may have been sent, and failures with no status stay unknown under D-62 in every case.
- **D-03:** The wire contract is unchanged. Only the value of `incurred_cost_usd` moves, from null to `"0.00000000"`, for an attempt or step the rule now proves free. There is no contract bump. Decision steps go through the same `IncurredCost.Of`, so the decision endpoint follows automatically. If a golden response moves, it is regenerated with `just golden`, never hand-edited.

**Harness-error and unknown-call reserve (Phase 1 IN-08)**
- **D-04:** Every possibly-paid harness-error record and every call of unknown cost in a completed record is charged `max(reserve_usd, largest)`. That is the bound dispatch already assumes per case, where `largest` is the largest known case cost. Completed records are accounted first, so the bound does not depend on record order. Each record is still charged on its own, with no per-case cap, because each was a separate request that may have been billed. `may_have_reached_provider` keeps deciding whether a harness error is charged at all.
- **D-05:** The breakdown of `assumed_usd` is reported. The CLI's run line and `run.json` say how many records make it up, at least split into harness errors and unknown calls. The new `run.json` keys appear only in new runs, and every reader (grader, summary, compare, replay) tolerates their absence in published `run.json` files. The `--resume` help text explains that `assumed_usd` is rebuilt from every earlier record in `cases.jsonl`, and that a fresh run directory starts from zero.

**Proof for DEBT-08 and IN-08**
- **D-06:** The proof has three layers:
  1. .NET unit tests drive the HTTP handler through fake attempt sequences: connection refused on every attempt gives 0; one 4xx gives 0; 4xx then 5xx gives null; a timeout gives null; 408 gives null; 529 and 5xx follow the outcome of D-02.
  2. Python runner and summary tests (`summary.py` and `decision_summary.py`) cover both branches. An unbilled failure is accounted at 0, is not unpriced and gives no `cost_cap`. A may-be-billed failure charges the D-04 bound and can stop on `cost_cap`.
  3. An e2e pair (pytest marker `e2e`, part of `just e2e`) runs through the scripted host and the real runner over HTTP with a small cap. In the first, every case scripts an unbilled outage: the run completes with `spent_usd` 0, every case is an infrastructure failure and nothing stops on `cost_cap`. In the second, the cases script a may-be-billed failure and the run stops on `cost_cap`.

  `Carimbo.ScriptedHost` gains a way to script the per-attempt evidence in its `failure` object.

**Pricing-version marker (DEBT-11, Phase 3 WR-04)**
- **D-07:** `effective.pricing_version` is derived from the `Cost.PricingVersion` of the answered attempts that carry one, cache hits included (the version stored in the entry). One distinct version is reported as is. Several are reported as `mixed:` followed by the distinct versions, sorted ordinally and joined by `,` with no spaces, for example `mixed:anthropic-2026-10-04,anthropic-2026-11-12`.
- **D-08:** When no answered attempt carries a pricing version (every attempt failed, a `read_only` cache miss, or unpriced answers only), the host's current `pricing.Version` is reported, as today.
- **D-09:** The decision endpoint follows the same rule over its steps (`DecisionEndpoint.cs:130` passes `pricing.Version` today), through one shared helper. The value stays a string: no contract bump and no Python model change. `summary.config.pricing_versions` and `compare` show it as it comes.
- **D-10:** Tests: a replay of a cache entry priced under another table reports that table, and a case whose attempts were priced under two tables reports the `mixed:` value. Every published fixture carries `anthropic-2026-11-12`, which is the current table, so `just replay-all` and `just replay-gate` must still match with nothing moved.

**Negative amounts (Phase 1 IN-05)**
- **D-11:** Close IN-05 with a validator rule, not a schema change. `Patterns.Money`, the exported schemas, the prompt and every cache key (`schema_sha256` is in the key) stay unchanged. A new rule in `Carimbo.Validation` flags any negative money amount on the invoice: item amounts, the totals block and installments. NF-e amounts are never negative. The signed pattern stays, since the schema cannot change.
- **D-12:** Before the rule lands, planning measures that no published or cached model answer carries a negative money value in any attempt, repairs included. The places to check are `evals/fixtures`, `evals/results`, `data/contract` and the local `.cache/llm` if present. The count goes into verification. A pre-discussion grep found negatives only in the grader's `total_delta` fields, which are not model answers; planning re-establishes the count properly and does not cite that grep. If any answer carries a negative, execution stops and asks the user, as in Phase 8 D-03. `just replay-all` and `just replay-gate` must still match.

**Runner base URL and default paths (Phase 1 IN-07)**
- **D-13:** Every runner CLI command that takes `--base-url` refuses with exit 2 when the scheme is `http` and the host is not `127.0.0.1`, `::1` or `localhost`. `https` is allowed to any host. The check runs before the eval key is read. There is no override flag.
- **D-14:** The default schema path and the default case directories (`data/skeleton`, `data/dataset`, `data/decision`) are anchored to the repository the way `_REPO_SCHEMA_PATH` is, so the CLI works from any working directory. The two schema defaults in `grader.py` (`DEFAULT_SCHEMA_PATH` and `_REPO_SCHEMA_PATH`) become one.

**Justfile arguments (Phase 3 IN-03)**
- **D-15:** The fix covers every recipe that takes arguments: `skeleton`, `dev-split`, `eval-run`, `decisions`, `live-ci`, `replay`, `count-misses`, `replay-gate`, and their private `_*-run` recipes. Arguments reach bash only as quoted positional parameters, with `"$@"` for `eval-run`'s trailing flags. Each public recipe validates its numeric arguments (cap, reserve, repairs) and its fixed-set arguments (cache mode, effort, report name) before it starts a process or reads the key. A pytest guard, which runs in `just py-check`, fails on an unquoted `{{ arg }}` in a shell line of the justfile.

**Failure kinds (Phase 1 IN-01, IN-02)**
- **D-16:** Delete `LlmFailureKind.NotConfigured`. Nothing produces it, no record carries it, and the startup checks already cover a missing key. Map 408 to `Timeout` and 409 to `ServerError`, with cases added to `AnthropicGatewayTests`. The kind is a label only: the cost rule keys on the per-attempt evidence (D-01), and 408 stays unknown (D-62).

**Remaining info findings (review's fix, no discussion needed)**
- **D-17:** **P1 IN-06:** every action in `.github/workflows/ci.yml` and `.github/workflows/live-eval.yml` is pinned to a full commit SHA with a `# vX.Y.Z` comment, and `!.env.example` follows `.env.*` in `.gitignore`. The job names stay the same, because the `main` ruleset requires the checks `dotnet`, `python` and `contract`.
- **D-18:** **P1 IN-09:** the `FormatException` messages of `Wire.cs` (`Money.Parse` at lines 36 and 48, and `Decimal4.Parse` and any other parse that echoes its input) no longer include the input text, so no model-controlled value reaches `failure.message` that way. The value stays in `raw_output`. Tests that pin the old message fragment are updated.
- **D-19:** **P1 IN-04:** the .NET duplicate is already gone, because `EvalResponse.From` receives `ContractVersion` (`EvalEndpoint.cs:257`). The ledger row closes as fixed, citing the commit that removed the literal (find it with `git log -S`). The Python copy (`runner.py` `CONTRACT_VERSION`) is tied to the hand-written `data/contract/eval-request.json` and the golden responses by a test, if none exists yet.
- **D-20:** **P1 IN-03** is the DEBT-09 fix (D-22). Both ledger rows close with the same commit.
- **D-21:** **P3 IN-01:** remove both `Task.Delay(2, Ct)` calls in `TracingGatewayTests.cs` (lines 229 and 363), and look the spans up by tag instead of by index. **P3 IN-02:** D-31 gains a `**Refined by:** D-33 (<D-33's date>)` line, the convention D-29 already uses (`docs/DECISIONS.md:644`). D-31 is not otherwise changed.

**Gateway disposal (DEBT-09, Phase 2 WR-05)**
- **D-22:** `CostAccountingLlmGateway` (`LlmPricing.cs:107`) disposes its inner gateway only when it owns it. Ownership is settled where `DecorateGateway` (`Program.cs:372`) wraps the original registration: a factory or type registration that the decorator instantiates is owned, and an `ImplementationInstance` supplied by a test is not. Two tests: disposing the Api host disposes the gateway the decorator created, and never disposes a test-supplied instance.

**OTLP endpoint (DEBT-10, Phase 3 WR-02)**
- **D-23:** `RegisterTracing` (`Program.cs:193`) resolves the endpoint as the exporter does: `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` first, then `OTEL_EXPORTER_OTLP_ENDPOINT`. Research confirms the precedence against `OpenTelemetry.Exporter.OpenTelemetryProtocol` 1.19.1. The exporter is added when either is set. The startup line shows only scheme, host and port, never userinfo, path or query. Tests cover the four cases (traces only, generic only, both, neither) in `TracingWiringTests.cs`. The code comment and the AR-03-03 wording in `.planning/phases/03-replayable-runs/03-SECURITY.md` ("only when `OTEL_EXPORTER_OTLP_ENDPOINT` is set") are updated to match.
- **D-24:** A set endpoint variable whose value is not an absolute http(s) URI stops startup. The error names the variable and does not print its value.

**Where the notes live**
- **D-25:** One new decision record, **D-71 "Pipeline findings (refines D-29, D-31 and D-62)"**, Phase 10, in `docs/DECISIONS.md`, in the style of D-69 and D-70. It records: the per-attempt billing rule, with the documentation citation for 529 and 5xx or the recorded absence of one (D-01, D-02); the D-04 bound and the `assumed_usd` breakdown; the pricing-version rule and its `mixed:` form (D-07, D-08); the negative-amount validator rule and its replay-safety count (D-11, D-12); the `--base-url` refusal (D-13), the justfile argument rule (D-15) and the 408/409 mapping (D-16). Each item cites its commit. The record states that published runs are not recomputed, as D-62 did, and that the frozen evidence is byte-identical to `v1.0`. The refined records gain a `**Refined by:** D-71` line.
- **D-26:** Adding D-71 moves the `just docs-check` range to "D-18 to D-71" in the justfile, AGENTS.md and README.md together; `python/tests/test_readme_drift.py` enforces that they match. AGENTS.md text that describes a changed behaviour (the `--base-url` default and the cost-accounting rule, if it describes them) is updated in the same plan.
- **D-27:** The ledgers close with a plan and commit per row, in the `plan NN-MM (sha)` form Phase 8 used: `01-REVIEW-DISPOSITION.md`: IN-01 to IN-09; `02-REVIEW-DISPOSITION.md`: WR-04 and WR-05; `03-REVIEW-DISPOSITION.md`: WR-02, WR-04 and IN-01 to IN-03. All three end at `open: 0`. Each todo in Folded Todos moves to `.planning/todos/completed/` when its rows close.

**Process steps**
- **D-28 [informational]:** No paid call and no live recipe in this phase. Verification runs `just check`, `just e2e`, `just replay-all`, `just replay-gate` and `just dataset-check`, and shows `git diff v1.0` empty over the frozen paths.

### Claude's Discretion
- The shape of the per-attempt evidence type and how pre-send connection failures are distinguished, for example `HttpRequestException.HttpRequestError` or `SocketException` codes, as research finds reliable on .NET 10.
- How `account` makes the D-04 bound independent of record order (a two-pass accounting on resume or equivalent), and the exact `run.json` key names for the D-05 breakdown.
- The rule id and severity of the negative-amount rule (D-11). The default is error, which triggers repair like the other arithmetic errors. Also whether a Python-side rule-id list needs the new id.
- The ownership mechanism in `DecorateGateway` (D-22): a flag on the wrapper, a keyed inner registration, or another approach.
- How the scripted host's `failure` object expresses per-attempt evidence (D-06).
- Plan split and ordering, within one PR and with the README task in the last plan.

### Deferred Ideas (OUT OF SCOPE)
- An `--allow-insecure-remote` override for a remote plain-http Api. Not needed by anything in the repo today, so add it only when a real need appears (D-13).
- Reviewed, not folded: the Phase 3.1 info-findings todo (`resolves_phase: 11`, DEBT-15) belongs to Phase 11.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| DEBT-08 | An infrastructure failure whose attempts provably got no billable provider response is charged US$0, so an outage surfaces as failures rather than a cost-cap stop; may-be-billed failures keep the reserve (D-62) | R1 (docs silent: 529/5xx stay unknown), R3 (reliable pre-send discrimination via `HttpRequestError`, executed), Pattern 1 (evidence type), Pattern 2 (Python D-04), test map |
| DEBT-09 | Host shutdown disposes the gateway the decorator created, never a test-supplied instance | R5 (DI ownership semantics, keyed re-registration), Pattern 3 |
| DEBT-10 | Exporter switch and startup line follow the endpoint the exporter uses, `TRACES` precedence, log scheme/host/port only | R2 (**premise correction**: `AddOtlpExporter()` ignores the traces variable in 1.19.1; use an explicit `configure`), Pattern 4 |
| DEBT-11 | A replayed response reports the pricing version that priced its attempts, with a marker when they differ | Pattern 5, R-verified fixture count (773 of 773 entries `anthropic-2026-11-12`) |
| DEBT-12 | Phase 1 IN-01 to IN-09 each fixed or closed with a reason | R6, R7, R4, Pattern 6 and the finding-by-finding closeout table |
| DEBT-14 | Phase 3 IN-01 to IN-03 each fixed or closed with a reason | Pattern 6 (IN-01, IN-02), R7 (IN-03) |
</phase_requirements>

## Summary

The phase is a set of narrow fixes across four seams (the .NET gateway and endpoints, the Python runner, the justfile and the review ledgers) whose evidence is almost entirely verifiable offline. All eight research items handed over by CONTEXT.md now have an answer backed by source or by something executed in this session. Three of them change what the plan should do:

1. **D-23's premise is wrong for the call the repo makes.** In `OpenTelemetry.Exporter.OpenTelemetryProtocol` 1.19.1, `tracing.AddOtlpExporter()` builds `OtlpExporterOptions` with the `Default` configuration type, which reads only `OTEL_EXPORTER_OTLP_ENDPOINT`. `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` is read only by the cross-signal `UseOtlpExporter()` path. The Phase 3 todo and the ledger say the exporter "honours" the traces variable; with `AddOtlpExporter()` it does not (executed: with only the traces variable set the exporter targets `localhost:4317`). So the fix is not just "log the right variable": the host must also apply the traces variable to the exporter, or the startup line would name a destination the exporter does not use. `UseOtlpExporter()` is the wrong tool because it also switches on logging and metrics exporters. Use `AddOtlpExporter(o => { if traces variable set: o.Endpoint = uri })`, which reproduces the library's own traces-over-generic semantics exactly (executed for gRPC and http/protobuf, all four cases).
2. **D-02: the documentation is silent.** Nine Anthropic documentation pages were fetched and searched; none states whether 529, 5xx or any other HTTP error response from the Messages API is billed. The only "not billed" sentences are scoped to the Message Batches API and to the web-search server tool. 529 and 5xx therefore stay unknown. The same search found no statement for 4xx either: D-62's "a 4xx is free" rule rests on reasoning plus the human decision of 2026-11-29, not on documentation, and D-71 should say so.
3. **Pre-send failures can be told apart reliably.** On .NET 10, `HttpRequestError` values `NameResolutionError`, `ConnectionError`, `SecureConnectionError` (and `ProxyTunnelError`) are produced only while a connection is being established, before any request byte is written (runtime source read, and 15 failure scenarios executed against the installed runtime). Everything after the connection (`ResponseEnded`, `Unknown`, timeouts, cancellation) must stay "may have been sent".

A fourth, smaller finding: the cheapest reliable disposal mechanism is not a flag on the wrapper but re-registering the original descriptor as a keyed service, so the DI container itself owns (and disposes) a factory- or type-registered inner gateway and leaves an `AddSingleton(instance)` alone.

**Primary recommendation:** Implement per-attempt evidence in `AttemptCountingHandler` keyed on `HttpRequestError` plus the status of each attempt, carry one derived `provably unbilled` fact on the exception and through `InfrastructureFailure` and `AgentFailure` into `IncurredCost.Of`; fix disposal by keyed re-registration; fix the OTLP switch with an explicit `AddOtlpExporter` configure delegate; change nothing on the wire and regenerate no golden.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Per-attempt billing evidence | .NET gateway (`Carimbo.Llm`, HTTP handler) | .NET Api (`IncurredCost.Of`) | Only the handler sees every SDK retry and the transport exception type |
| Incurred cost on the wire | .NET Api (`EvalEndpoint`, `DecisionEndpoint`) | Python runner (reads it) | One shared rule; the runner trusts `incurred_cost_usd` |
| Spend cap and reserve accounting | Python runner (`runner.py`) | CLI (reports), summaries (display only) | The cap is a client-side budget over recorded records |
| Gateway lifetime | .NET Api composition root (`Program.cs`) | DI container | The container owns what it creates |
| OTLP exporter switch and log line | .NET Api composition root (`RegisterTracing`) | OTLP exporter library | The host decides whether to export; the library resolves the transport URL |
| Pricing-version label | .NET Api (`EvalResponse.From`, `DecisionResponse.From`) | `Carimbo.Llm` (helper, cache entry cost) | Derived from the answered attempts' stored `Cost` |
| Negative-amount check | .NET `Carimbo.Validation` | repair feedback in `Carimbo.Extraction` | Deterministic validator; schema must not change |
| `--base-url` refusal, default paths | Python CLI | grader module (schema default) | Client-side input policy |
| Recipe argument safety | justfile | pytest guard | Shell boundary |
| Ledger, decision record, README | Planning/docs files | `test_readme_drift.py` | Mechanically enforced parts |

## Standard Stack

No new library is needed. Existing pins used by this phase:

| Library / tool | Version | Purpose | Source |
|---|---|---|---|
| `Anthropic` (NuGet) | 12.53.0 | SDK whose retry loop the handler observes | `dotnet/Directory.Packages.props` [VERIFIED: read this session] |
| `OpenTelemetry.Exporter.OpenTelemetryProtocol` | 1.19.1 | OTLP exporter; source for tag `core-1.19.1` read | `dotnet/Directory.Packages.props` [VERIFIED] |
| `OpenTelemetry.Extensions.Hosting` | 1.19.1 | `AddOpenTelemetry()` | same |
| .NET SDK | 10.0.400 (devenv; `global.json` pins 10.0.100 with `latestFeature`) | `HttpRequestError`, MTP test runner | `devenv shell -- dotnet --version` [VERIFIED: executed] |
| just | 1.58.0 (devenv) | `[arg(pattern=...)]` verified to work here | executed [VERIFIED] |
| uv / pytest / ruff / pyright | per `python/uv.lock` | Python tests and gates | `just py-check` |

**Package legitimacy:** this phase installs no external package. `## Package Legitimacy Audit`: none required (the GitHub Actions pins in D-17 are references to already-used actions, resolved below, not new dependencies).

## Research Answers (the eight items CONTEXT.md handed over)

### R1. D-02: does Anthropic document that 529/5xx responses are not billed? No: silent

**Pages fetched and searched on 2026-12-14** (markdown form, `https://platform.claude.com/docs/en/<path>.md`, searched with `grep -i "bill|charg|paid|not count|incur"`):
`api/errors`, `api/handle-errors`, `api/rate-limits`, `api/service-tiers`, `api/overview`, `build-with-claude/streaming`, `build-with-claude/prompt-caching`, `build-with-claude/batch-processing`, `about-claude/pricing`. A web search restricted to Anthropic domains for "charged for failed API requests" returned only the same errors pages.

**What the error pages say about the statuses (verbatim) and nothing about billing** [CITED: https://platform.claude.com/docs/en/api/errors]:
- "529 - `overloaded_error`: The API is temporarily overloaded." and "A 529 error can occur when the API experiences high traffic across all users."
- "500 - `api_error`: An unexpected error has occurred internal to Anthropic's systems. Don't retry if the response's `x-should-retry` header is `false` ..."
- "504 - `timeout_error`: The request timed out while processing."
- The only `bill` hit on the page is "402 - `billing_error`: There's an issue with your billing or payment information."

**The only "not billed" sentences found, and why they do not apply:**
- Batch API, `errored` result: "Request encountered an error and a message was not created. Possible errors include invalid requests and internal server errors. You aren't billed for these requests." [CITED: https://platform.claude.com/docs/en/build-with-claude/batch-processing, "Retrieving batch results"]. Scope: a request inside a Message Batch, not a synchronous `/v1/messages` call.
- Pricing page: "A web search that fails with an error is not billed." [CITED: https://platform.claude.com/docs/en/about-claude/pricing]. Scope: the web-search server tool only.

**Disposition:** the documentation is silent for the synchronous Messages API. Under D-02, 529 and 5xx stay unknown; D-71 records that these pages were checked and found silent and may quote the two scoped sentences as evidence of what the documentation does and does not cover. No inference from reasoning is used.

**Side finding for D-71:** the same pages state nothing about 4xx responses either. D-62's "a 4xx other than 408 and 499 is free" is a reasoned rule plus a human decision (D-62, 2026-11-29), not a documented one. D-71 should word it that way instead of implying documentation backs it [ASSUMED: that Anthropic does not bill 4xx; inherited from D-62, unchanged here].

### R2. D-23: OTLP endpoint precedence in 1.19.1 (source read at tag `core-1.19.1`, plus executed)

Source files read from `https://github.com/open-telemetry/opentelemetry-dotnet/tree/core-1.19.1/src/OpenTelemetry.Exporter.OpenTelemetryProtocol`: `OtlpExporterOptions.cs`, `OtlpExporterOptionsExtensions.cs`, `OtlpTraceExporterHelperExtensions.cs`, `Implementation/OtlpServiceCollectionExtensions.cs`, `Implementation/ExportClient/OtlpExportClient.cs`, `Builder/OtlpExporterBuilderOptions.cs`, `Builder/OpenTelemetryBuilderOtlpExporterExtensions.cs`, and `src/Shared/Configuration/OpenTelemetryConfigurationExtensions.cs`.

Facts [CITED: those files; each confirmed by the executed probe below]:
1. **Which call reads which variable.** `OtlpExporterOptions.ApplyConfiguration` reads `TracesEndpointEnvVarName` (`OTEL_EXPORTER_OTLP_TRACES_ENDPOINT`, `OtlpSpecConfigDefinitions.cs`) only when `configurationType == Traces`. `AddOtlpExporter()` creates its options through `OtlpExporterOptions.CreateOtlpExporterOptions`, which passes `OtlpExporterOptionsConfigurationType.Default` (`OtlpServiceCollectionExtensions.AddOtlpExporterSharedServices`; the options file's own comment says: "When using the 'AddOtlpExporter' extensions configurationType never has a value other than 'Default'"). `Traces` is constructed only in `OtlpExporterBuilderOptions` (the `UseOtlpExporter()` path).
2. **`UseOtlpExporter()` side effect.** Its implementation says "We automatically turn on signals for UseOtlpExporter" and calls `.WithLogging().WithMetrics().WithTracing()`. Using it would add log and metric export, a behaviour change for a host whose stated property is "no span leaves the process by default".
3. **Signal path.** Generic endpoint (`Default` type): `appendSignalPathToEndpoint: true`; traces endpoint (`Traces` type): `false`, and any `Endpoint` set in code also sets `AppendSignalPathToEndpoint = false`. For http/protobuf, `OtlpExportClient` uses `options.Endpoint` as is when the flag is false and `AppendPathIfNotPresent("v1/traces")` when true. For gRPC it always appends `opentelemetry.proto.collector.trace.v1.TraceService/Export`.
4. **Default protocol on .NET (not .NET Framework/netstandard2.0) is gRPC** (`DefaultOtlpExportProtocol = OtlpExportProtocol.Grpc`), default endpoint `http://localhost:4317`. The repo sets no protocol, so spans go over gRPC unless `OTEL_EXPORTER_OTLP_PROTOCOL` says otherwise (README tells users to point at `http://127.0.0.1:4317`).
5. **Malformed value.** `TryGetUriValue` uses `Uri.TryCreate(value, UriKind.Absolute, ...)`; on failure it logs to the exporter's EventSource and returns false, so the variable is **ignored silently** and the next source (generic variable, then the default `localhost:4317`) is used. `jaeger:4317` is a valid absolute URI (scheme `jaeger`), so the library would accept it. A blank value counts as unset (`!string.IsNullOrWhiteSpace`).

**Executed probe** (scratch console project in the session scratchpad, packages 1.19.1, net10.0; walks the built processor to the transport's `Endpoint`):

| Case | `AddOtlpExporter()` as repo calls it | `AddOtlpExporter(o => if traces set: o.Endpoint = traces)` (recommended) | `UseOtlpExporter()` |
|---|---|---|---|
| neither | `localhost:4317` | `localhost:4317/...TraceService/Export` | same |
| traces only (gRPC) | **`localhost:4317` (traces var ignored)** | `traces.example:9999/custom/...TraceService/Export` | same as recommended |
| generic only (gRPC) | `generic.example:8888` | `generic.example:8888/...TraceService/Export` | same |
| both (gRPC) | `generic.example:8888` (**traces var ignored**) | traces wins: `traces.example:9999/custom/...` | same as recommended |
| traces only, http/protobuf | not probed | `traces.example:9999/custom` (as is) | same |
| generic only, http/protobuf | `generic...:8888` + `/v1/traces` | `generic.example:8888/v1/traces` | same |
| both, http/protobuf | generic wins | `traces.example:9999/custom` | same |
| generic malformed | falls to `localhost:4317` silently | same (host rejects first, per D-24) | same |
| traces malformed + generic ok | generic used | same (host rejects first) | generic used |

**Consequence for the plan:** keep `tracing.AddOtlpExporter(configure)` and in `configure` assign `o.Endpoint = tracesUri` only when the traces variable is set; do nothing when only the generic variable is set (so http/protobuf still gets `/v1/traces` appended). This is exactly what the library does for a `Traces` configuration, without the other two signals. The Phase 3 security note (T-03-18 residual 2) and the WR-02 todo are correct that the log can name the wrong destination, but incorrect that the exporter already honours the traces variable; the fix must make it true. D-71 or the 03-SECURITY.md edit should state the corrected fact.

**Addendum, host-configuration probe (2026-12-14, plan revision 2; executed).** A plan checker asked whether OTLP keys given only through the host configuration, as the Api's `TestHost` passes them (`builder.Configuration.AddInMemoryCollection`), reach `OtlpExporterOptions`, or whether the exporter reads only the process environment. Source (tag `core-1.19.1`): `AddOtlpExporter` registers `OtlpExporterOptions.CreateOtlpExporterOptions` through `RegisterOptionsFactory` (`OtlpServiceCollectionExtensions.AddOtlpExporterSharedServices`), whose overload passes `sp.GetRequiredService<IConfiguration>()` (`src/Shared/Options/DelegatingOptionsFactoryServiceCollectionExtensions.cs`); only the options' parameterless constructor builds its own environment-only configuration. Executed: a scratch web project outside the repo (packages `OpenTelemetry.Extensions.Hosting` and `OpenTelemetry.Exporter.OpenTelemetryProtocol` 1.19.1, `Microsoft.AspNetCore.TestHost` 10.0.12, net10.0, devenv SDK 10.0.400) built a host like `CreateApp` (`WebApplication.CreateBuilder`, `UseTestServer`, keys only in an in-memory collection, `AddOtlpExporter(configure)` on the tracing builder), ran one request, called `TracerProvider.ForceFlush(10_000)` and recorded what two `HttpListener` receivers on `127.0.0.1` got:

| Keys in the dictionary (process environment clear unless noted) | Exporter call | Traces receiver | Generic receiver | Runs |
|---|---|---|---|---|
| generic + `OTEL_EXPORTER_OTLP_PROTOCOL=http/protobuf` | `AddOtlpExporter(configure)`, nothing set | none | `POST /v1/traces` (`application/x-protobuf`) | 20 of 20 |
| traces + generic + protocol | `o.Endpoint` = traces key | `POST /traces` | none | 20 of 20 |
| traces + protocol | `o.Endpoint` = traces key | `POST /traces` | none | 5 of 5 |
| traces + protocol | nothing set | none (traces key ignored, fact 1) | none | 2 of 2 |
| generic only (no protocol key) | nothing set | none | none (gRPC by default, fact 4) | 2 of 2 |
| generic + protocol, with the process environment holding `OTEL_EXPORTER_OTLP_ENDPOINT=http://127.0.0.1:1` and `OTEL_EXPORTER_OTLP_PROTOCOL=grpc` | nothing set | none | `POST /v1/traces` (the dictionary wins) | 5 of 5 |

The DI `IConfiguration` was `builder.Configuration` (`ReferenceEquals` true), the options given to the configure delegate already held the dictionary's endpoint and `Protocol=HttpProtobuf`, and `ForceFlush` returned true in all 54 runs with the POST already received in all 50 runs that should deliver. Consequence: the host configuration is the one source of the generic endpoint and the protocol for both `RegisterTracing` and the exporter, a test can drive the receiver cases from its configuration dictionary without touching process variables, and plan 10-02 keeps its route (traces endpoint set in code, nothing else).

**Startup line text.** `Uri.TryCreate` results (executed): `https://user:pass@collector.example:4318/v1/traces?token=abc` gives `scheme=https host=collector.example port=4318`; `http://[::1]:4317` gives host `[::1]` (brackets kept by `Uri.Host`); `http://localhost` gives port 80 and `https://collector.example` port 443 (the default port is filled in); `jaeger:4317` gives scheme `jaeger`, empty host, port -1 (so D-24's explicit `http`/`https` scheme check is required, `TryCreate` alone passes it). Build the line as `$"{u.Scheme}://{u.Host}:{u.Port}"`; never `GetLeftPart(Authority)` (it keeps userinfo).

### R3. D-01: telling "never sent" from "maybe sent" in an `HttpClient` handler on .NET 10

**Where the handler sits and what it sees.** `AttemptCountingHandler` is a `DelegatingHandler` over `HttpClientHandler` (`AnthropicLlmGateway.cs:594`). The Anthropic 12.53.0 SDK runs its own retry loop in `AnthropicClient.Execute` (`MaxRetries`, default 2) and calls `HttpClient.SendAsync` once per attempt through `ExecuteOnce` (source read at tag `Anthropic-v12.53.0`, `src/Anthropic/AnthropicClient.cs`, `Execute`/`ExecuteOnce`), so the handler sees every attempt. Each attempt gets its own per-attempt timeout token (`timeoutCts`) linked to the caller's token, and carries an `x-stainless-retry-count` header. The SDK retries `IOException`, `AnthropicIOException` (a wrapped `HttpRequestException`), `OperationCanceledException` (per-attempt timeout) and statuses 408, 409, 429 and 5xx, honouring `x-should-retry`. The existing tests already assert `ex.HttpAttempts == handler.Attempts` (`AnthropicGatewayTests.cs:538`).

**Reliable discriminator: `HttpRequestException.HttpRequestError`.** Source (`dotnet/runtime` tag `v10.0.0`, `SocketsHttpHandler/ConnectHelper.cs`): `ConnectHelper.CreateWrappedException` is the only producer of `NameResolutionError`, `SecureConnectionError` and `ConnectionError` (lines 92 and 149-162; `DeduceError` maps `AuthenticationException` to `SecureConnectionError`, `SocketError.HostNotFound` or `TryAgain` to `NameResolutionError`, anything else to `ConnectionError`) and it wraps only connection establishment (TCP connect, TLS handshake, QUIC connect). `ProxyTunnelError` comes from `HttpConnectionPool.cs:786,813` (CONNECT to a proxy failed). Errors during an established exchange come from `HttpConnection.cs:934`, which maps an `IOException` to the `HttpIOException`'s error or `HttpRequestError.Unknown`. Microsoft's enum documentation: "ConnectionError: A transport-level failure occurred while connecting to the remote endpoint", "SecureConnectionError: An error occurred during the TLS handshake", "NameResolutionError: The DNS name resolution failed", "ResponseEnded: The response ended prematurely", "Unknown: A generic or unknown error occurred" [CITED: https://learn.microsoft.com/en-us/dotnet/api/system.net.http.httprequesterror].

**Executed on the installed runtime** (scratch project, `HttpClientHandler` like the gateway, loopback listeners; each row is one `PostAsync`):

| Scenario | Exception chain observed | Class |
|---|---|---|
| connection refused (127.0.0.1 and ::1) | `HttpRequestException(ConnectionError)` <- `SocketException(ConnectionRefused)` | never sent |
| DNS failure (`no-such-host.invalid`) | `HttpRequestException(NameResolutionError)` <- `SocketException(HostNotFound)` | never sent |
| TLS to a plain-TCP server that answers garbage | `HttpRequestException(SecureConnectionError)` <- `AuthenticationException` | never sent |
| TLS to a server that closes at once | `HttpRequestException(SecureConnectionError)` <- `IOException` | never sent |
| server reads the request, closes cleanly | `HttpRequestException(ResponseEnded)` <- `HttpIOException` | maybe sent |
| server reads the request, then RST | `HttpRequestException(ResponseEnded)` <- `HttpIOException` | maybe sent |
| server accepts and closes before reading (plain HTTP) | `HttpRequestException(ResponseEnded)` | maybe sent (the request may already be in the socket buffer) |
| accept then RST before reading | `HttpRequestException(ResponseEnded)` | maybe sent |
| partial response headers, then close | `HttpRequestException(ResponseEnded)` | maybe sent |
| headers OK, body truncated | `HttpRequestException(ResponseEnded)` (thrown when the body is read, i.e. after `SendAsync` returned a 200) | billed or unknown |
| no response, `HttpClient.Timeout` | `TaskCanceledException` <- `TimeoutException` | maybe sent |
| connect timeout to `10.255.255.1` (`SocketsHttpHandler.ConnectTimeout`) | `TaskCanceledException` <- `TimeoutException` | not provable at handler level, keep unknown |
| caller token cancelled while server silent | `TaskCanceledException` | not an infrastructure failure (propagates) |

The enum on this runtime, as printed: `Unknown, NameResolutionError, ConnectionError, SecureConnectionError, HttpProtocolError, ExtendedConnectNotSupported, VersionNegotiationError, UserAuthenticationError, ProxyTunnelError, InvalidResponse, ResponseEnded, ConfigurationLimitExceeded`.

**Rules the planner can use:**
- `SocketException` codes are not needed and are less reliable (the same refused connection can surface as `ConnectionError` with `ConnectionRefused`, `NetworkUnreachable`, `HostUnreachable` or `TimedOut`); `HttpRequestError` already encodes "while connecting". Use it alone.
- Never-sent set: `NameResolutionError`, `ConnectionError`, `SecureConnectionError`, `ProxyTunnelError`. Everything else that throws (`ResponseEnded`, `Unknown`, `HttpProtocolError`, `InvalidResponse`, `UserAuthenticationError`, `ConfigurationLimitExceeded`, any `OperationCanceledException`, `TimeoutException`, `IOException`) is maybe-sent.
- A response that returned (any status, 200 included) is "an HTTP status". Only a 4xx other than 408 and 499 is provably unbilled; a 200 whose body later fails (the last two rows) must never count as unbilled, which the status rule gives for free because 200 is not 4xx.
- Pooled-connection reuse after a server-side close does not surface as `ConnectionError`; it is `ResponseEnded`/`Unknown` and stays maybe-sent (conservative, correct).
- Handler-level limitation: a timeout during `ConnectTimeout` is in truth unbilled but indistinguishable from a read timeout; keeping it unknown is the safe side.
- Tests: `new HttpRequestException(HttpRequestError.ConnectionError, "msg", new SocketException((int)SocketError.ConnectionRefused))` is a public constructor on .NET 8+, so fake sequences need no sockets. `RecordingHandler` (`AnthropicGatewayTests.cs:1118`) serves only responses today; it needs a `ScriptStep` variant that throws (or a per-attempt `OnAttempt` that throws).

### R4. D-12: negative money in any model answer: measured, zero

Read-only measurement run 2026-12-14. A "model answer" is the text the model produced: `response.text` of a cache entry (one entry per attempt, so repairs are separate entries), and the `raw_output` strings in run records and golden responses. Parsed JSON is walked for any negative number or any string matching `^-\s*\d+([.,]\d+)?$`. Grader fields (`total_delta`) live in `summary.json`, outside every scanned field. Script: the one in Code Examples (`negscan.py`), run with `python3 -I`.

| Location | Command | Files | Answers scanned | Not JSON | Negative values |
|---|---|---|---|---|---|
| `evals/fixtures` | `python3 -I negscan.py cache evals/fixtures` | 773 | 773 | 8 | **0** |
| `.cache/llm` (local, git-ignored) | `python3 -I negscan.py cache .cache/llm` | 599 | 599 | 16 | **0** |
| `evals/results` | `python3 -I negscan.py cases evals/results` | 9 `cases.jsonl` | 405 `raw_output` | 0 | **0** |
| `data/contract` | `python3 -I negscan.py contract data/contract` | 24 | 29 `raw_output` | 7 | **0** |
| `evals/reports` | same, `cases` mode | 0 `cases.jsonl` | 0 | | (the reports hold no raw output; their evidence is the fixtures row) |

The "not JSON" answers were inspected: all 8 (fixtures) and 16 (`.cache/llm`) have empty `text` and `stop_reason` `tool_use` (agent steps; the arguments live in `blocks[].tool_call`). A second scan of those `tool_call` blocks (32 in fixtures, 64 in `.cache/llm`) found no negative number. The 7 in `data/contract` are deliberate invalid or empty `raw_output` golden scenarios; none contains a negative-looking token (regex `(?<![\w.\-])-\s?\d`). `.cache/llm` entry versions: `llm-cache-entry-3` 451, `-2` 141, `-1` 7 (the 7 version-1 entries have no `blocks`; their `text` was scanned). The grader-side negatives exist as expected: 32 `"total_delta": -...` values across `summary.json` files under `evals/reports` and `evals/results`; they are grader output, not answers. **Count to carry into verification: 0 of 773 + 599 + 405 + 29 answers.** No stop-and-ask is triggered. The negative rule additionally must pass `DatasetGroundTruthGateTests` (no ground-truth XML under `data/dataset` or `data/skeleton` has a negative `<v...>` element: `grep -lE "<v[A-Za-z0-9]*>-[0-9]"` matched 0 files).

### R5. D-22: how `DecorateGateway` sees the original and the simplest ownership mechanism

`DecorateGateway` (`Program.cs:372`) takes `services.LastOrDefault(d => d.ServiceType == typeof(ILlmGateway) && !d.IsKeyedService)`, removes it, and registers a new factory descriptor with `original.Lifetime`. Inside the factory `CreateOriginal` (`Program.cs:402`) returns, in order: `original.ImplementationInstance` if set, else `original.ImplementationFactory(provider)`, else `ActivatorUtilities.CreateInstance(provider, original.ImplementationType!)`. The decorated chain `TracingLlmGateway(CachingLlmGateway?(CostAccountingLlmGateway(inner)))` is returned from that factory, so the container tracks only the outermost `TracingLlmGateway`. None of the three wrappers is `IDisposable`; `AnthropicLlmGateway` is `IDisposable` (`Dispose()` at line 111 disposes the SDK client and the `HttpClient`). Result today: the inner gateway is created by the factory, held by the wrapper chain and never disposed. Registrations in the repo: the real gateway is `services.AddSingleton<ILlmGateway>(_ => new AnthropicLlmGateway(options))` (factory); replay is `AddSingleton<ILlmGateway, ReplayOnlyLlmGateway>()` (type); `Carimbo.ScriptedHost` and tests use `AddSingleton<ILlmGateway>(new ScriptedLlmGateway(...))` (instance).

**Container semantics** [CITED: https://learn.microsoft.com/en-us/dotnet/core/extensions/dependency-injection/guidelines]: "The container is responsible for cleanup of types it creates, and calls Dispose on IDisposable (or DisposeAsync on IAsyncDisposable) instances." and, for `builder.Services.AddSingleton(new ExampleService())`: "The `ExampleService` instance is **not** created by the service container. The framework does **not** dispose of the services automatically." Singletons are "disposed when the service container is disposed, usually at application shutdown." A singleton is only disposed if it was resolved (created) before shutdown.

**Recommended mechanism (simplest, no new disposability on three wrappers): re-register the original as a keyed service and let the container own it.** In `DecorateGateway`, replace `services.Remove(original)` plus `CreateOriginal` with: add a keyed descriptor with the same implementation kind and lifetime (`ImplementationFactory` becomes `(sp, _) => factory(sp)`; `ImplementationType` stays a type registration; `ImplementationInstance` stays an instance registration), then the decorating factory does `provider.GetRequiredKeyedService<ILlmGateway>(key)`. The container then disposes a factory- or type-created inner gateway at host shutdown and leaves a supplied instance alone, exactly the D-22 rule, with the lifetime preserved. `hostRegistered` checks use `!d.IsKeyedService`, so they are unaffected. `CostAccountingLlmGateway` stays a plain wrapper (still matches the "disposes only when it owns" outcome without adding a flag). **Alternative if the plan prefers the CONTEXT wording literally:** make `CostAccountingLlmGateway`, `CachingLlmGateway` and `TracingLlmGateway` `IDisposable` forwarding to their inner, with `CostAccountingLlmGateway(inner, table, ownsInner: false)` and the decorator passing `ownsInner: original.ImplementationInstance is null`; more code, three classes gain `Dispose`, and tests construct these wrappers directly with fakes, so the default must stay `false`.

**Test shape:** two Api-level tests with a `DisposeCountingGateway : ILlmGateway, IDisposable`: (a) registered via factory, build the host, `GetRequiredService<ILlmGateway>()` (forces creation), dispose the host (`await app.DisposeAsync()` or the test host's `Dispose`), assert disposed once; (b) registered as an instance, same steps, assert not disposed. Existing test helper pattern: `TracingWiringTests` hosts via `host.App.Services` with `ConfigureServices` callbacks (`EvalEndpointTests.cs:927` already resolves `ILlmGateway`).

### R6. D-19: the commit that removed the .NET duplicate, and the Python test

- **Commit:** `d3262e2` (2026-10-08, `feat(02-08): validate every extraction and report findings and attempts under contract 2`). `git show d3262e2 -- dotnet/src/Carimbo.Api/EvalEndpoint.cs` shows `-            "1",` replaced by `+            contractVersion,` and the new `string contractVersion` parameter of `EvalResponse.From`; the parent (`d3262e2^`) still had `ContractVersion = "1"` at line 29 and the literal `"1"` at line 208, matching the IN-04 text ([VERIFIED: git show, `git log -S'string contractVersion'`]). Current call site: `EvalEndpoint.cs:257` passes `ContractVersion` (const `"4"` at line 31).
- **Python side today:** `runner.py:31` `CONTRACT_VERSION = "4"` is used by `build_payload` (line 222). `python/tests/test_contract_golden.py::test_build_payload_reproduces_the_golden_request` asserts `build_payload(...) == data/contract/eval-request.json`, which ties `CONTRACT_VERSION` to the request example's `"contract_version": "4"` indirectly. The golden **responses** are tied only through literal `"4"` assertions (`test_contract_golden.py:72`, `:180`), not through the constant, and `test_runner.py:801,816` assert the literal too. **Gap:** nothing compares the constant itself to the committed files. Add one test: `CONTRACT_VERSION == json(eval-request.json)["contract_version"]` and `== every eval-responses/*.json["contract_version"]` (same for `DECISION_CONTRACT_VERSION` against `decision-request.json` and `decision-responses`; `runner.py:36` is `"decision-2"`).

### R7. D-15: justfile inventory (justfile has 971 lines; just 1.58.0)

Recipes with parameters (header line numbers) and every unquoted `{{ param }}` interpolation in a body (35 lines in all):

| Recipe | Parameters | Interpolation lines |
|---|---|---|
| `skeleton` (149) | `max_cost="1.00" max_repairs="2" cache_mode="read_write"` | 153, 154, 156 |
| `_skeleton-run` (159) | `max_cost max_repairs cache_mode` | 171, 205, 231, 240 |
| `dev-split` (260) | `max_cost="2.50" cache_mode="read_write"` | 264, 265, 267 |
| `_dev-split-run` (270) | `max_cost cache_mode` | 282, 341, 350 |
| `eval-run` (371) | `model effort max_cost reserve *flags` | 372 (all five, `{{ flags }}` unquoted and word-split) |
| `_eval-run` (375) | same | 438, 441, 442, 443 |
| `live-ci` (462) | none (reads `LIVE_MODEL`, `LIVE_MAX_COST_USD` env, already validated) | none |
| `_live-ci-run` (485) | `model cap` | 490, 491 (`model="{{ model }}"`, `cap="{{ cap }}"`: injection into a quoted string is still injection) |
| `replay` (736) | `report` | 740, 747, 749 |
| `count-misses` (753) | `report` | 754 |
| `replay-gate` (788) | `mode="check"` | 793, 796, 810 |
| `decisions` (826) | `max_cost="1.00" cache_mode="read_write" model="" reserve="0.25"` | 830, 831, 833 (model and reserve already `"$3"`/`"$4"`) |
| `_decisions-run` (840) | `max_cost cache_mode model="" reserve="0.25"` | 854, 855, 876, 951, 960 |
| `_with-provider-key` (108), `_with-replay-api` (625) | `+cmd` / `fixtures +cmd` | already `[positional-arguments]` with `"$@"`; `fixtures` is interpolated at 747/749/754 by callers |

Lines that merely interpolate `{{ just_executable() }}` and `{{ justfile() }}` or the `codegen` variables are not arguments (the guard must exempt exactly those).

**Mechanism verified on just 1.58.0 (executed in a scratch justfile):** `[arg('max_cost', pattern='[0-9]+(\.[0-9]+)?')]` plus `[arg('cache_mode', pattern='read_write|read_only|refresh|off')]` with `[positional-arguments]` rejects `'1.0; echo PWNED'` and `bogus` with `error: argument ... does not match pattern ...` before the recipe body runs, and a trailing `*flags` carrying `--x 'a b'` arrives as separate positional arguments (`${*:3}`). So both asks of D-15 (validate before any process starts, pass quoted positionals) are met by `[arg(pattern=)]` + `[positional-arguments]` + `"$1"`/`"${@:5}"`. CI installs just through `extractions/setup-just@v4` with no `just-version`, so it takes the latest release [ASSUMED: that this keeps supporting `[arg(pattern=)]`, which is true of 1.58.0 and later; the minimum just version that introduced the attribute was not looked up]. Fixed sets: cache mode `off|read_write|read_only|refresh` (`Program.cs` message "Llm:Cache:Mode must be one of off, read_write, read_only, refresh."), effort `low|medium|high|xhigh|max` (`LlmEfforts.TryParse`, `LlmContracts.cs:153-`), `replay-gate` mode `check|update`, repairs `0..5` (`ExtractionSettings.MaxRepairsLimit = 5`, `InvoiceExtractor.cs:79`), report and model names `[A-Za-z0-9._-]+`. Numeric caps: decimal `[0-9]+(\.[0-9]+)?` (the `live-ci` recipe already uses this exact regex).

**Guard test shape:** parse `justfile`, for each recipe collect its parameter names (strip `=default`, `*`, `+`), flag any body line containing `{{ name }}` for those names (any quoting). Existing precedent for reading the justfile in tests: `python/tests/test_e2e_live_tier.py:45` (`_recipe_body`), `test_readme_drift.py`.

### R8. D-04, D-05: `account`, `charge_harness_error` and the `run.json` readers

**Today** (`runner.py`, read in full for lines 380-470 and 560-788):
- `account(record)` (about line 618): reads `response.cost_usd` into `notional`; takes `incurred_cost_usd` if the key is present (null included), else `cost_usd`. A known value goes to `spent` and updates `largest`. A null with the key present is "unpriced": every call (`attempts`, else `steps`) with a known `incurred_cost_usd` is added to `spent`, `largest = max(largest, known)`, and `assumed += reserve_usd * max(unknown_calls, 1)`. A record with no `incurred_cost_usd` key (contract 2) is charged one `reserve_usd`.
- `charge_harness_error(record)` (about line 656): `assumed += reserve_usd` only when `may_have_reached_provider(record)` (line 397: false for statuses in `NO_PROVIDER_CALL_STATUSES`, or no status with `error_type` in `UNSENT_ERROR_TYPES`).
- Dispatch (about line 757): `reserve = max(reserve_usd, largest)`; stop with `cost_cap` when `spent + assumed + reserve > max_cost_usd`.
- Resume: every record of a selected case is charged via `charge()` in file order (so `largest` depends on record order today); `run.json` is written with `write_run_json` (keys: `run_id, base_url, cases_dir, case_ids, concurrency, reference_date, overrides, max_cost_usd, spent_usd, notional_usd, assumed_usd, unpriced_cases, stopped_reason, completed, harness_errors, skipped, started_at, finished_at`). `RunReport` (line ~96) carries `completed, harness_errors, spent_usd, assumed_usd, unpriced_cases, stopped_reason, skipped, notional_usd`. The CLI prints the run line at `cli.py:418-421` (extraction) and `:1030-1034` (decision), and has `--resume` at `cli.py:217` and `:940`.

**DEBT-08's Python half needs no accounting change.** Once the .NET side returns `"0.00000000"` for a provably unbilled outage, `parse_cost` gives `Decimal(0)`: it goes to `spent` (0), updates `largest` (0), is not unpriced and charges nothing, so there is no `cost_cap`. A test for exactly this already exists for a cache miss (`test_runner.py::test_a_cache_miss_with_no_cost_and_zero_incurred_is_free_not_unpriced`); the new tests are the unbilled-outage variants plus the D-04 branch.

**D-04 recommendation (order independence).** Two passes over the records the resume selects, then live accounting as today: pass 1 computes `largest` over every completed record's known cost (case-level incurred, else the sum of its calls' known incurred, else `cost_usd`) without charging; pass 2 charges every unknown call and every possibly-paid harness error `max(reserve_usd, largest)` and adds known amounts to `spent`. In the live path `largest` is the running maximum, as dispatch already uses. Existing tests that assert `assumed_usd` (`test_runner.py` 247-391, `test_decision_runner.py` 573-614) use reserves larger than any known cost in the record, so their expected values should not move; the ones to re-check are any where a known cost exceeds `reserve_usd`.

**D-05 recommendation.** Add `assumed_harness_errors` and `assumed_unknown_calls` (integers) to `RunReport` (default 0, so nothing else constructs differently), to `run.json` (new runs only) and to the two CLI run lines (`assumed=<usd> (harness_errors=N unknown_calls=M)`). Readers: grader reads only `case_ids` and `stopped_reason` from `run.json` (`grader.py:610-690`), `replay.py` reads `overrides` and `reference_date`, `publish.py` copies the file byte for byte, `results.py:827` only checks presence, `runner._prior_case_ids` reads `case_ids`, and `compare.py` reads `incomplete` state from summaries; none reads cost keys from `run.json`, so absent new keys in published files are tolerated by construction. `summary.py` and `decision_summary.py` `_totals` need no change: an unbilled-outage case simply has `incurred_cost_usd` `"0.00000000"` and is not counted in `unpriced_incurred_cases`, while a may-be-billed case still is, and `incomplete_state` already flags `infrastructure_failure` counts separately (`summary.py:425-460`).

## Architecture Patterns

### System Architecture Diagram

```
 eval runner (Python)                          Api host (.NET)                                        provider
 ---------------------                          --------------                                         --------
 runner.run_cases ──POST /eval/extractions──▶ EvalEndpoint ─▶ InvoiceExtractor ─▶ ILlmGateway chain
   │  dispatch bound:                                              │            TracingLlmGateway
   │  spent+assumed+max(reserve,largest)                           │              └ CachingLlmGateway ─ cache hit: stored Cost (pricing_version of the entry)
   │      ≤ max_cost                                               │                  └ CostAccountingLlmGateway ─ prices from host table
   │                                                               │                      └ AnthropicLlmGateway (keyed inner, container-owned)
   │                                                               │                           └ SDK retry loop ──▶ AttemptCountingHandler ──▶ HttpClientHandler ──▶ api.anthropic.com
   │                                                               │                                  per attempt: Responded(status) | NotSent | MaybeSent
   │                                                               ◀── LlmGatewayException{Kind,HttpStatus,HttpAttempts,Attempts[], ProvablyUnbilled}
   │                                         InfrastructureFailure / AgentFailure carry ProvablyUnbilled
   │                                         IncurredCost.Of(response?, failureKind, provablyUnbilled) ─▶ "0.00000000" | null | notional
   ◀── response JSON: incurred_cost_usd, attempts[], effective.pricing_version (single | "mixed:a,b")
   account(): known → spent;  unknown call or possibly-paid harness error → assumed += max(reserve, largest)
   run.json: + assumed_harness_errors, assumed_unknown_calls (new runs only)
```

### Recommended edit locations

```
dotnet/src/Carimbo.Llm/        AnthropicLlmGateway.cs (handler evidence, 408/409 map), LlmContracts.cs (evidence type, enum cleanup),
                               new PricingVersions helper (or in LlmPricing.cs)
dotnet/src/Carimbo.Extraction/ InvoiceExtractor.cs (InfrastructureFailure carries the fact), RepairFeedback.cs (sentence for the new rule)
dotnet/src/Carimbo.Agent/      AgentResult.cs, AgentRunner.cs (AgentFailure carries the fact)
dotnet/src/Carimbo.Api/        Program.cs (DecorateGateway, RegisterTracing), EvalEndpoint.cs, DecisionEndpoint.cs (IncurredCost.Of, pricing label)
dotnet/src/Carimbo.Validation/ Findings.cs (RuleIds), ArithmeticRules.cs or a new NegativeAmountRules.cs, InvoiceValidator.cs
dotnet/src/Carimbo.Domain/     Wire.cs (message text only)
dotnet/tests/Carimbo.ScriptedHost/Program.cs   (failure evidence)
python/src/carimbo_evals/      runner.py, cli.py, grader.py
justfile, .github/workflows/*.yml, .gitignore, docs/DECISIONS.md, AGENTS.md, README.md, .planning ledgers
```

### Pattern 1: per-attempt evidence recorded by the handler, one derived fact travels

**What:** the handler records, for each attempt, `Responded(status)`, `NotSent` or `MaybeSent`. `LlmGatewayException` keeps `HttpAttempts` (unchanged, so `ProbeBudget`/`ModelProbe` and existing tests compile) and gains the evidence list plus one derived `ProvablyUnbilled` boolean. `InfrastructureFailure` and `AgentFailure` carry the boolean, not the list.
**Why a boolean downstream:** `AgentFailure` and `InfrastructureFailure` are positional records compared by value in tests (`AgentTerminalStateTests.cs:466,550,586` assert `Assert.Equal(new AgentFailure(...), result.Failure)`); a list-valued member would compare by reference and break equality, a `bool` does not.
**Legacy callers:** exceptions built without evidence (tests, `CachingLlmGateway`'s cache miss, `ScriptedLlmGateway` today) derive `ProvablyUnbilled` from the old rule (`HttpAttempts == 1 && HttpStatus is 4xx except 408 and 499`), so every existing assertion keeps its value.
**Example** (shape, not final code):

```csharp
// Carimbo.Llm
public enum LlmAttemptEnd { Responded, NotSent, MaybeSent }
public readonly record struct LlmHttpAttempt(LlmAttemptEnd End, int? Status)
{
    public bool ProvablyUnbilled => End == LlmAttemptEnd.NotSent
        || (End == LlmAttemptEnd.Responded && Status is >= 400 and < 500 and not 408 and not 499);
}

// AttemptCountingHandler.SendAsync (sketch)
var slot = state?.BeginAttempt();            // replaces CountAttempt(); default end = MaybeSent
try
{
    var response = await base.SendAsync(request, cancellationToken).ConfigureAwait(false);
    slot?.Complete(LlmAttemptEnd.Responded, (int)response.StatusCode);
    // existing request-id capture
    return response;
}
catch (HttpRequestException ex) when (ex.HttpRequestError is HttpRequestError.NameResolutionError
    or HttpRequestError.ConnectionError or HttpRequestError.SecureConnectionError or HttpRequestError.ProxyTunnelError)
{
    slot?.Complete(LlmAttemptEnd.NotSent, null);
    throw;
}
// any other exception leaves the default MaybeSent
```

`Classify` passes `state.Attempts` evidence into every `LlmGatewayException` it builds. `IncurredCost.Of(response, failureKind, provablyUnbilled)` replaces the `(httpStatus, httpAttempts)` pair: `response is null` gives `0m` for `CacheMiss` or `provablyUnbilled`, else null; the answered-call branch is unchanged. Both endpoints already funnel through `IncurredCost.Of` (`EvalAttempt.IncurredAmount`, `DecisionStepBody.IncurredAmount`).

**D-16 in the same area:** `KindOf` gains `408 => Timeout` and `409 => ServerError`; `NotConfigured` (`LlmContracts.cs:321`) is the only occurrence in the repo (grep over `.cs`, `.py`, schema, docs, data: one hit), and failure kinds are free strings on the Python side (`contract.py`), so deleting it needs no other change. `AnthropicGatewayTests.cs:593-594` currently pin `408 -> BadRequest` and `409 -> BadRequest`; those two `InlineData` rows must be changed, not only added to.

### Pattern 2: the D-04 bound

See R8. The unit of change is `account` and `charge_harness_error` in `runner.py` and the resume loop that feeds them; `reserve = max(reserve_usd, largest)` for dispatch stays.

### Pattern 3: disposal

See R5 (keyed re-registration).

### Pattern 4: OTLP wiring

```csharp
// Program.cs sketch; throws InvalidOperationException naming the variable, never the value (D-24)
private static (Uri? Endpoint, string? Variable) ResolveTraceEndpoint(IConfiguration configuration)
{
    foreach (var name in new[] { "OTEL_EXPORTER_OTLP_TRACES_ENDPOINT", "OTEL_EXPORTER_OTLP_ENDPOINT" })
    {
        var raw = NullIfBlank(configuration[name]);          // blank == unset, same as the library
        if (raw is null) { continue; }
        if (!Uri.TryCreate(raw, UriKind.Absolute, out var uri) || uri.Scheme is not ("http" or "https"))
        {
            throw new InvalidOperationException($"{name} must be an absolute http or https URL.");
        }
        return (uri, name);
    }
    return (null, null);
}
// tracing.AddOtlpExporter(o => { if (tracesUri is not null) { o.Endpoint = tracesUri; } });   // only when the traces variable is set
// line: $"tracing: OTLP export to {uri.Scheme}://{uri.Host}:{uri.Port}"   (no path, query or userinfo)
```

Validate every set variable, not only the winner (D-24 says "a set endpoint variable"): a malformed generic variable behind a valid traces variable should also stop startup. Keep the exact current no-exporter line text unless a test is updated with it (`TracingWiringTests.cs:181` asserts `tracing: no exporter (OTEL_EXPORTER_OTLP_ENDPOINT unset)`; the new wording must name both variables). The existing `NoExporter()` helper sets only the generic variable to empty; a test host that inherits a real `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` from the environment would now export, so the helper should blank both.

**Tests:** the four cases (traces only, generic only, both, neither) as startup-line assertions through `host.Logs.Messages`, plus a pure-function test of the resolver for userinfo, path, query, IPv6 and a malformed value. To assert the exporter actually uses the endpoint (the phrase in DEBT-10), the strongest offline check is a loopback receiver: set `OTEL_EXPORTER_OTLP_PROTOCOL=http/protobuf`, `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT=http://127.0.0.1:<p1>/traces`, `OTEL_EXPORTER_OTLP_ENDPOINT=http://127.0.0.1:<p2>`, send one request, and assert the `<p1>` listener got a `POST /traces` and `<p2>` got none; the batch delay can be shortened with `OTEL_BSP_SCHEDULE_DELAY` [ASSUMED: that variable name and unit (ms), from the OpenTelemetry specification, was not exercised here]. If that proves flaky the resolver plus line tests are the minimum. (Superseded by plan 10-02: the receiver test is required, with no fallback; the R2 host-configuration probe shows `ForceFlush` delivering in every run.)

### Pattern 5: pricing-version label

One helper shared by both endpoints, applied where `answered` is already computed (`EvalResponse.From`, `DecisionResponse.From`), keeping the existing `pricingVersion` parameter as the fallback:

```csharp
internal static string PricingVersionOf(IEnumerable<LlmResponse> answered, string hostVersion)
{
    var versions = answered.Select(r => r.Cost?.PricingVersion).Where(v => !string.IsNullOrEmpty(v))
        .Distinct(StringComparer.Ordinal).Order(StringComparer.Ordinal).ToArray();
    return versions.Length switch { 0 => hostVersion, 1 => versions[0]!, _ => "mixed:" + string.Join(',', versions) };
}
```

`LlmCost.PricingVersion` is a non-null string (`LlmContracts.cs:292`), the cache entry stores and re-reads it (`LlmCacheStore.cs:217,373`), and a hit returns `entry.Response` with that stored `Cost` (`CachingLlmGateway.cs:36-41`), so a replayed entry reports the table that priced it. Verified numbers: all 773 entries under `evals/fixtures` carry `pricing_version` `anthropic-2026-11-12` (counted by script), `pricing_version` is not rendered in any published `summary.md`, `score_projection` leaves `pricing_versions` out (`replay.py` docstring), and `compare.py` only prints `pricing_versions` as "what changed" without refusing, so `just replay-all` and `just replay-gate` cannot move (and `just replay-gate` was run green at the start of this research: `gate: OK: 20 cases equal gate-baseline-1`). One wrinkle: a `mixed:` value contains commas; it is a list element in `summary.config.pricing_versions` (JSON), so no ambiguity there, but any comma-joined rendering of that list would be ambiguous (none exists today).

### Pattern 6: negative-amount rule, and the repair-feedback coupling

New `RuleIds` constant (value equals name, per the file's rule), for example `AMOUNT_NEGATIVE`, severity Error (drives repair like the arithmetic errors). Money fields to check, read from `Invoice.cs:229-277`: item `Total`, `IcmsBase`, `IcmsAmount`, `IpiAmount`; totals `IcmsBase`, `IcmsAmount`, `IcmsStBase`, `IcmsStAmount`, `ProductsTotal`, `Freight`, `Insurance`, `Discount`, `OtherExpenses`, `IpiAmount`, `InvoiceTotal`; installment `Amount`. (`Quantity`/`UnitPrice` are `Decimal4` and `IcmsRate`/`IpiRate` are `Rate`, both unsigned by pattern.) Coupling to know: `Carimbo.Extraction/RepairFeedback.cs` holds a fixed sentence per rule id and falls back to `UnknownRuleSentence` for an id without one; add a fixed sentence (no echoed value) for the new id. There is **no** Python-side rule-id list to update: `python/tests/test_vectors.py`'s `RULES` set covers only the identifier vectors (CNPJ, CPF, key), the grader reads `rule_id` as an arbitrary string, and `data/vectors/validator-vectors.json` is not rule-complete. `Money.Parse` tests that pin negative parsing (`DomainTests.cs:44,80,114-122,179`) stay valid because the signed pattern stays. Cache-key effect: none (no schema or prompt change); the repair follow-up content only changes for answers with a negative, of which there are none (R4).

## Don't Hand-Roll

| Problem | Don't build | Use instead | Why |
|---|---|---|---|
| Pre-send vs post-send transport failure | A `SocketException` code table | `HttpRequestException.HttpRequestError` (R3) | Set only by connection establishment in the runtime; codes vary by OS and path |
| Disposal ownership | A hand-rolled ownership flag on three wrappers | DI keyed re-registration (R5) | The container already encodes "created by me vs supplied" |
| Endpoint precedence | Re-implementing the exporter's rules in the host | Let the exporter's `Traces` semantics apply via `o.Endpoint` set only for the traces variable (R2) | Keeps `/v1/traces` append and gRPC path behaviour identical to the library |
| Recipe argument validation | Bash `case`/regex blocks per recipe | `[arg(pattern=...)]` + `[positional-arguments]` (R7) | Rejects before any process, verified on 1.58.0 |
| Locating a commit by content | Manual blame | `git log -S` (done: `d3262e2`) | Reproducible citation for the ledger |

**Key insight:** every "obvious" implementation in this phase has a cheaper correct form already provided by the platform (container ownership, transport error enum, exporter semantics, `just` attributes). The risk is in the inherited premises (the traces variable, "docs say 5xx free"), not in the code.

## Runtime State Inventory

Not a rename or migration phase. Closest items: the executor must not change any cache key (D-11) or any published artifact (D-28). `.cache/llm` (local, git-ignored) and `evals/fixtures` are read-only inputs to the measurement in R4. None -- verified by the `git diff --stat v1.0 -- data/dataset evals/reports evals/results evals/fixtures evals/gate` run (empty) at the start of this research.

## Common Pitfalls

### Pitfall 1: believing the traces variable is already honoured
**What goes wrong:** the plan "log the right variable and add the exporter when either is set" yields a startup line that names the traces endpoint while spans still go to `localhost:4317` or the generic endpoint (executed).
**How to avoid:** assign `o.Endpoint` for the traces variable (Pattern 4) and test the loopback receiver, or at least the resolver. **Warning sign:** a test that only inspects the log line passes either way.

### Pitfall 2: using `UseOtlpExporter()` to "get precedence for free"
**What goes wrong:** it calls `WithLogging().WithMetrics().WithTracing()` and exports logs and metrics to the same collector, breaking the "no data leaves by default" property and adding signals nobody reviewed. **How to avoid:** `AddOtlpExporter(configure)` only.

### Pitfall 3: treating `Unknown`, `ResponseEnded` or a timeout as "never sent"
**What goes wrong:** a server that accepted the request and closed early (executed: `ResponseEnded`, also when it closed before reading) would be charged US$0 and a real outage with billed attempts would stop being capped. **How to avoid:** the never-sent set is exactly four members of `HttpRequestError` (R3); everything else is maybe-sent.

### Pitfall 4: a 200 whose body fails counts as billed, a retried-then-answered call keeps today's rule
A body-read failure surfaces after `SendAsync` returned (the SDK uses `ResponseHeadersRead`), so the handler records `Responded(200)`; the 4xx rule excludes it automatically. Separately, `IncurredCost.Of` prices an *answered* call at its final response only, so an earlier maybe-billed attempt of the same answered call is not counted anywhere (pre-existing, outside D-01's "every attempt of the call" for failures). Not in scope; mention in D-71 so no one reads D-01 as covering it.

### Pitfall 5: list-valued members on `AgentFailure` and `InfrastructureFailure`
Record equality on lists is by reference; existing tests compare these records with `Assert.Equal`. Carry a boolean (Pattern 1).

### Pitfall 6: a keyed re-registration must keep the original's lifetime and implementation kind
Collapsing an `ImplementationInstance` into a factory would make the container "own" and dispose a test's instance, the exact thing D-22 forbids. Convert each of the three kinds to its keyed equivalent and add a test for the instance case.

### Pitfall 7: a gateway that was never resolved is never disposed
The Api test must resolve `ILlmGateway` before disposing the host or it proves nothing.

### Pitfall 8: `just` arguments starting with `--`
`eval-run`'s trailing flags are `--cases ...`; with `*flags` and `[positional-arguments]` they arrived intact in the executed probe, but re-check through the three recipe layers (`eval-run` → `_with-provider-key` → `_eval-run`), each of which re-parses its arguments.

### Pitfall 9: `golden` and `test_the_fixtures_are_exactly_the_scenario_set`
Adding a new golden scenario (for example an unbilled outage) adds a file under `data/contract/eval-responses` and requires the Python scenario-set test to be updated. Prefer unit and e2e tests for the new behaviour; the existing `infrastructure_failure.json` scenario is `overloaded` (529) and stays `incurred_cost_usd: null` because 529 stays unknown, so **no golden file should move**.

### Pitfall 10: `.gitignore` negation order and `.env.example`
`.gitignore` has `.env` (line 13) and `.env.*` (line 14); `!.env.example` must come after line 14. No `.env.example` file exists today, so the line is forward-looking; verify with `git check-ignore -v .env.example` after adding the file or a temp copy.

### Pitfall 11: README and AGENTS.md drift test
`test_readme_drift.py` also checks that the justfile `docs-check` loop lists every id from D-18 to the newest (adding D-71 means adding `D-71` to the `for id in ...` list, not only the three "D-18 to D-71" strings), the README Status row against the ROADMAP, and `evals/results|reports` links. Narrative README lines that become false: line 124 ("WR-04 and WR-05 stay open, both for Phase 10"), line 390 (same), and any "open N of M" ledger statements.

## Code Examples

### D-12 measurement script (read-only; saved in the session scratchpad, re-runnable verbatim)

```python
# negscan.py  usage: python3 -I negscan.py cache DIR | cases DIR | contract DIR
import json, os, re, sys
NEG_STR = re.compile(r'^-\s*\d+([.,]\d+)?$')
def walk(o, path=''):
    if isinstance(o, dict):
        for k, v in o.items(): yield from walk(v, f'{path}.{k}')
    elif isinstance(o, list):
        for i, v in enumerate(o): yield from walk(v, f'{path}[{i}]')
    elif isinstance(o, bool): return
    elif isinstance(o, (int, float)):
        if o < 0: yield path, o
    elif isinstance(o, str):
        if NEG_STR.match(o.strip()): yield path, o
def raw_outputs(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == 'raw_output' and isinstance(v, str): yield v
            else: yield from raw_outputs(v)
    elif isinstance(o, list):
        for v in o: yield from raw_outputs(v)
def main():
    mode, root = sys.argv[1], sys.argv[2]
    files = scanned = unparsable = hits_n = 0
    for dp, _, fns in os.walk(root):
        for fn in sorted(fns):
            p = os.path.join(dp, fn)
            if mode == 'cache' and fn.endswith('.json') and fn != 'MANIFEST.json':
                files += 1; d = json.load(open(p)); texts = [d['response']['text']]
            elif mode == 'cases' and fn == 'cases.jsonl':
                files += 1; texts = [t for line in open(p) if line.strip() for t in raw_outputs(json.loads(line))]
            elif mode == 'contract' and fn.endswith('.json'):
                files += 1; texts = list(raw_outputs(json.load(open(p))))
            else: continue
            for t in texts:
                scanned += 1
                try: parsed = json.loads(t)
                except Exception: unparsable += 1; continue
                hits_n += len(list(walk(parsed)))
    print(f'{mode} {root}: files={files} answers_scanned={scanned} unparsable_as_json={unparsable} negative_values={hits_n}')
main()
```
Output this session: `cache evals/fixtures: files=773 answers_scanned=773 unparsable_as_json=8 negative_values=0`; `cache .cache/llm: files=599 answers_scanned=599 unparsable_as_json=16 negative_values=0`; `cases evals/results: files=9 answers_scanned=405 unparsable_as_json=0 negative_values=0`; `contract data/contract: files=24 answers_scanned=29 unparsable_as_json=7 negative_values=0`. The executor should rerun it immediately before the rule lands (the `.cache/llm` directory is mutable) and paste the output into `10-VERIFICATION.md`.

### justfile recipe shape

```just
[arg('max_cost', pattern='[0-9]+(\.[0-9]+)?')]
[arg('cache_mode', pattern='read_write|read_only|refresh|off')]
[positional-arguments]
dev-split max_cost="2.50" cache_mode="read_write":
    #!/usr/bin/env bash
    set -euo pipefail
    just_cmd=("{{ just_executable() }}" --justfile "{{ justfile() }}")
    if [ "$2" = "read_only" ]; then
      exec "${just_cmd[@]}" _dev-split-run "$1" "$2"
    fi
    exec "${just_cmd[@]}" _with-provider-key "${just_cmd[@]}" _dev-split-run "$1" "$2"
```
Private recipes read `"$1"`, `"$2"` the same way (`"${@:5}"` for `eval-run` flags). `max_cost` is a decimal but the reserve must also pass the existing `reserve <= cap` awk check, which stays.

### GitHub Actions pins (resolved 2026-12-14 with `git ls-remote --tags`; re-resolve at execution)

| Action | Currently | Resolve to |
|---|---|---|
| `actions/checkout` | `@v7` | `3d3c42e5aac5ba805825da76410c181273ba90b1  # v7.0.1` |
| `actions/setup-dotnet` | `@v6` | `0f4a354dd5547a28c70b7853dbd95d5b67886e73  # v6.1.0` |
| `astral-sh/setup-uv` | `@v7` | `37802adc94f370d6bfd71619e3f0bf239e1f3b78  # v7.6.0` |
| `extractions/setup-just` | `@v4` | `53165ef7e734c5c07cb06b3c8e7b647c5aa16db3  # v4.0.0` |
| `actions/upload-artifact` (live-eval.yml only) | `@v7` | `cf430e030ddbb5b0abf93d22962f4752f3646cd9  # v7.0.2` |

Use of each: `ci.yml` has checkout (3), setup-dotnet (2), setup-uv (2), setup-just (3); `live-eval.yml` has checkout, setup-dotnet, setup-uv, setup-just and upload-artifact. For annotated tags, resolve the `^{}` commit; the SHAs above are the peeled commits for the tags shown. Job names `dotnet`, `python`, `contract` do not change.

## Change-to-test map (what each change touches)

| Change | Source files | Existing tests to update or extend | New tests | Golden / frozen risk |
|---|---|---|---|---|
| Per-attempt evidence, `IncurredCost.Of`, D-16 | `AnthropicLlmGateway.cs`, `LlmContracts.cs`, `InvoiceExtractor.cs:141`, `AgentResult.cs:56`, `AgentRunner.cs:116`, `EvalEndpoint.cs:645,737`, `DecisionEndpoint.cs:314` | `AnthropicGatewayTests.cs:593-594` (408, 409 rows change), `:524-551` (attempts tests), `EvalEndpointTests.cs:2025` and `DecisionEndpointTests.cs:420` (`httpAttempts: 2` tests keep their values via the legacy rule), `RecordingHandler` (`:1118`, add throwing steps) | handler sequences: refused x all attempts = 0; one 4xx = 0; 4xx then 5xx = null; timeout = null; 408 = null; refused then 4xx = 0; 529/5xx = null (R1); `ResponseEnded` = null | None expected: golden `infrastructure_failure.json` is a 529 and stays null; run `just golden` only if a scenario is added, then `git diff data/contract` must show only intended files |
| ScriptedHost evidence | `Carimbo.ScriptedHost/Program.cs:65-71` | `test_e2e_full_dataset.py:168` (`server_error` 500 stays unknown) | new `python/tests/test_e2e_outage.py` (marker `e2e`) with two scripts | none |
| D-04, D-05 | `runner.py`, `cli.py:418-421,1030-1034,217,940` | `test_runner.py` 247-391, `test_decision_runner.py` 536-614 (values should hold; re-check any with known cost above the reserve) | account tests for the bound, order independence on resume, breakdown keys, readers tolerate absence | none |
| Disposal | `Program.cs:372-420` | `EvalEndpointTests.cs:927` (type of resolved gateway) | two disposal tests | none |
| OTLP | `Program.cs:193-215`, `03-SECURITY.md` lines 67, 103, 114 | `TracingWiringTests.cs:27,176-190` (log text and helper) | four-case tests, resolver unit tests, optional loopback receiver | none |
| Pricing label | `EvalEndpoint.cs:254,487,539`, `DecisionEndpoint.cs:130,168,216` | `EvalEndpointTests`, `DecisionEndpointTests` cache tests; goldens carry `anthropic-2026-11-12` everywhere (verified for all 22 golden files: 12 eval, 10 decision) | replay of an entry priced under another table; a two-table case gives `mixed:` | none (published fixtures all `anthropic-2026-11-12`) |
| Negative rule | `Findings.cs` (`RuleIds`), `ArithmeticRules.cs` or new file, `RepairFeedback.cs` | `ArithmeticRuleTests`, `NeverThrowsTests`, `VectorTests`, `DatasetGroundTruthGateTests` (no negatives in ground truth), `Carimbo.Extraction.Tests` repair tests | rule fires for each of the 16 money fields and not for 0.00; repair sentence | none if R4 holds; rerun R4 first |
| `Wire.cs` messages | `Wire.cs:36,48,120,125,182,187` | no test pins the old text (`grep` for "is not a monetary", "is not a decimal", "is not a rate": no hits in `dotnet/tests`, `python`, `docs`) | assert message does not contain the input | none |
| `--base-url`, default paths | `cli.py:201,546,699,924`, `grader.py:45-46`, `cli.py:199,449,610,697,769,923,1047` | CLI tests in `python/tests` | exit 2 for `http://example.com`, allowed for `http://[::1]:5080`, `https://example.com`; check precedes the key read (`cli.py:314,595,713,975`); defaults resolve from another cwd | none |
| justfile | 35 interpolation lines (R7) | `test_e2e_recipe_replay.py`, `test_e2e_live_tier.py` (recipe bodies are parsed; update if recipe text moves) | guard test; invalid-argument refusals via `just --dry-run` style or direct invocation of a failing arg | none |
| CI pins, `.gitignore` | `.github/workflows/*.yml`, `.gitignore` | none | optional test that every `uses:` has a 40-hex SHA | none |
| Decision record, ranges, ledgers, README | `docs/DECISIONS.md`, `justfile` docs-check, `AGENTS.md:64`, `README.md:457` (+ narrative), 3 ledgers, 6 todos | `test_readme_drift.py` | none | none |

**Findings closeout table** (the ledger rows):

| Row | Closes by | Note |
|---|---|---|
| P1 IN-01, IN-02 | D-16 | enum delete plus 408/409 map |
| P1 IN-03, P2 WR-05 | D-22 | one commit for both rows |
| P1 IN-04 | `d3262e2` (R6) plus the new constant-vs-files test | "fixed" cites `d3262e2` |
| P1 IN-05 | D-11 | validator rule; R4 count in the verification |
| P1 IN-06 | D-17 | pins and `.gitignore` |
| P1 IN-07 | D-13, D-14 | |
| P1 IN-08 | D-04, D-05 | |
| P1 IN-09 | D-18 | |
| P2 WR-04 | D-01..D-03, D-06 | |
| P3 WR-02 | D-23, D-24 | |
| P3 WR-04 | D-07..D-10 | |
| P3 IN-01, IN-02 | D-21 | `TracingGatewayTests.cs:229,363`; the second test is named "...ordered by start" and asserts order via `OrderBy(StartTimeUtc)`: replace the order assertion with a tag-set assertion (spans looked up by `ReplicateSalt`) and rename it |
| P3 IN-03 | D-15 | |

Ledger mechanics: edit three places per ledger: the YAML `disposition:` for the row, the `open:` count (Phase 1: 9, Phase 2: 2, Phase 3: 5, all to 0), and the table row's Source cell (`plan NN-MM (sha)`); `total` does not change. Move each folded todo from `.planning/todos/pending/` to `completed/` (the six files listed in CONTEXT; do not touch the Phase 3.1 todo).

## State of the Art

| Old approach | Current approach | When | Impact |
|---|---|---|---|
| Classify transport failures by `SocketException.SocketErrorCode` | `HttpRequestException.HttpRequestError` | .NET 8 (public enum and constructor) | stable, set by the runtime's connection layer |
| Exporter endpoint from `OTEL_EXPORTER_OTLP_ENDPOINT` only with `AddOtlpExporter()` | signal-specific variables only via `UseOtlpExporter()` (1.19.1) | present in 1.19.1 | host must apply the traces variable itself |
| Interpolate recipe args | `[arg(pattern=)]` + positional parameters | just 1.58.0 (verified) | validation before the body runs |

**Deprecated/outdated:** `LlmFailureKind.NotConfigured` (never produced); the "exporter already honours the traces variable" statement in `03-SECURITY.md` (T-03-18 residual 2) and in the WR-02 ledger title.

## Assumptions Log

| # | Claim | Section | Risk if wrong |
|---|---|---|---|
| A1 | Anthropic does not bill a 4xx rejection (the basis of D-62; the docs checked are silent) | R1 | The "lone 4xx is free" rule over-credits; mitigated because it is already shipped behaviour and a human decision |
| A2 | `extractions/setup-just@v4` installs a just that supports `[arg(pattern=)]` (true of 1.58.0 locally; the introducing version was not looked up) | R7 | CI fails on the justfile; mitigate by pinning `just-version` or checking the changelog before the recipe edit |
| A3 | `OTEL_BSP_SCHEDULE_DELAY` (ms) shortens the batch export for the optional loopback test | Pattern 4 | Test is slower or flaky; fall back to resolver and log tests. Superseded 2026-12-14: plan 10-02 makes the receiver test required and forces the export with `TracerProvider.ForceFlush`, which the R2 host-configuration probe showed delivering in every run |
| A4 | The `HttpRequestError` semantics hold for the runtime patch actually deployed (source read at tag `v10.0.0`, behaviour executed on the devenv's 10.0.400 SDK runtime) | R3 | A later patch could move an error between members; the executed table is the guard, keep a test per scenario that does not need sockets |
| A5 | D-08's phrase "unpriced answers only carry no version" vs code where an unpriced answer's `Cost` still has a `PricingVersion` | Pattern 5 | Only affects a cached unpriced entry priced under an older table: reports that table instead of the host's; see Open Question 1 |

## Open Questions (RESOLVED)

1. **D-07/D-08 wording versus code for unpriced answers.** RESOLVED (user, 2026-12-14): CONTEXT D-08 is kept as written and the recommendation below is not adopted. Only priced answered attempts (a non-null `Cost.AmountUsd`) count for the label, so a response whose answers are all unpriced reports the host's current table; plan 10-03 implements it with an unpriced-only replay test, and plan 10-09 records it in D-71 (its Rejected list names this question's reading).
   - Known: `LlmPricingTable.Price` returns `new LlmCost(null, Version, "unpriced_model:...")` for an unknown model, so an unpriced answer does carry a `PricingVersion` (and a cache entry stores it).
   - Unclear: D-08 lists "unpriced answers only" under "no answered attempt carries a pricing version".
   - Recommendation: treat any answered attempt with a non-empty `Cost.PricingVersion` as carrying one (Pattern 5). The two readings differ only for a cached unpriced answer recorded under another table; no published artifact has one (all 773 entries carry the current table). Record the reading in D-71.
2. **D-14 scope.** RESOLVED (CONTEXT D-14 and plan 10-08): only the schema default and the three case directories are anchored to the repository (`carimbo_evals.paths`); the `evals/...` output and evidence defaults stay relative to the working directory on purpose, stated in the `paths.py` docstring, and plan 10-09 records it in D-71. CONTEXT names the schema and the three case directories. The CLI also has cwd-relative `evals/runs/<id>` (`cli.py:394,614,628,1008`), `publish.py` `REPORTS_ROOT`/`FIXTURES_ROOT` and `gate.py` `DEFAULT_BASELINE`. Recommendation: anchor only what D-14 lists, and say in D-71 that the `evals/...` defaults stay cwd-relative on purpose (outputs and committed-evidence roots are written where the user is), or add them if the user wants; do not leave it implicit.
3. **`ProbeBudget` (`dotnet/tools/LlmSpike`) keeps D-62's single-attempt rule.** RESOLVED (plans 10-01 and 10-07): `LlmGatewayException` keeps `HttpStatus` and `HttpAttempts` with their meaning beside the new attempt evidence (10-01), only the `InfrastructureFailure` and `AgentFailure` members move to `ProvablyUnbilled` (10-07), so `ProbeBudget` is untouched and the paid probes keep the stricter rule; plan 10-09 notes it in D-71. It reads `ex.HttpStatus` and `ex.HttpAttempts` (`ModelProbe.cs:248`, `ProbeBudget.cs:38-40`). It stays correct (only more conservative than D-01) if `HttpAttempts` keeps its meaning. Recommendation: leave it, keep `HttpAttempts` on the exception, and note in D-71 that the paid probes keep the stricter rule.
4. **Exact `run.json` key names.** RESOLVED (CONTEXT Claude's Discretion, plan 10-04): `assumed_harness_errors` and `assumed_unknown_calls`, in `RunReport`, new `run.json` files and both run lines. Recommendation `assumed_harness_errors` and `assumed_unknown_calls` (Discretion).

## Environment Availability

| Dependency | Required by | Available | Version | Fallback |
|---|---|---|---|---|
| devenv | every command | yes | 2.4.1 | none needed |
| .NET SDK | .NET build and tests, e2e host | yes | 10.0.400 | none |
| uv + Python | runner tests | yes | uv 0.12.11 | none |
| just | recipes | yes | 1.58.0 | none |
| git remote read (tags) | CI action SHAs | yes | `git ls-remote` worked | resolve at execution |
| Anthropic API / provider key | none (no paid call in this phase) | not used | n/a | n/a |

Baseline at the start: `AnthropicGatewayTests` 98 of 98 green (6 s), `test_runner.py test_decision_runner.py test_readme_drift.py` 233 passed (3 s), `just replay-gate` OK on 20 of 20 cases (12 s), `git diff --stat v1.0 -- <frozen paths>` empty, working tree clean.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| .NET | xUnit v3 `xunit.v3` 4.0.1 on Microsoft.Testing.Platform (`global.json` `test.runner`), SDK 10.0.400 |
| Python | pytest (markers `e2e`, `live`; default selection `-m "not e2e and not live"`, `python/pyproject.toml:65`) |
| Config | `global.json`, `python/pyproject.toml` |
| Quick run (.NET) | `cd dotnet && dotnet test --project tests/Carimbo.Llm.Tests -- --filter-class Carimbo.Llm.Tests.AnthropicGatewayTests` (run in 8 s; under `devenv shell --`) |
| Quick run (Python) | `uv run --project python pytest python/tests/test_runner.py python/tests/test_decision_runner.py -q` |
| Full suite | `just check` (dotnet-check, py-check, schema-check, datagen-check, dataset-check, decision-cases-check, e2e, docs-check, secrets-check) |

### Phase Requirements to Test Map
| Req | Behavior | Type | Automated command | Exists |
|---|---|---|---|---|
| DEBT-08 | handler sequences (refused x N = 0, 4xx = 0, 4xx then 5xx = null, timeout = null, 408 = null, 529/5xx = null) | unit | `cd dotnet && dotnet test --project tests/Carimbo.Llm.Tests -- --filter-class Carimbo.Llm.Tests.AnthropicGatewayTests` | partial (rows to add) |
| DEBT-08 | `IncurredCost.Of` / endpoints return `"0.00000000"` for unbilled, null otherwise, for extraction and decision | unit | `cd dotnet && dotnet test --project tests/Carimbo.Api.Tests -- --filter-class Carimbo.Api.Tests.EvalEndpointTests` (and `DecisionEndpointTests`) | partial |
| DEBT-08 | runner: unbilled failure accounted 0, not unpriced, no `cost_cap`; may-be-billed charges `max(reserve, largest)` and can stop | unit | `uv run --project python pytest python/tests/test_runner.py python/tests/test_decision_runner.py -q` | partial |
| DEBT-08 | summary: unbilled outage not in `unpriced_incurred_cases`, still an infrastructure failure | unit | `uv run --project python pytest python/tests -q -k "summary"` | to add |
| DEBT-08 | e2e pair over HTTP through the scripted host | e2e | `uv run --project python pytest python/tests/test_e2e_outage.py -q -m e2e` | Wave 0 |
| IN-08 | order-independent bound on resume; `run.json` breakdown keys; readers tolerate absence | unit | `uv run --project python pytest python/tests/test_runner.py python/tests/test_decision_runner.py python/tests/test_replay.py -q` | partial |
| DEBT-09 | host disposal disposes created gateway, never a supplied instance | unit | `cd dotnet && dotnet test --project tests/Carimbo.Api.Tests -- --filter-class Carimbo.Api.Tests.GatewayDisposalTests` | Wave 0 |
| DEBT-10 | four endpoint cases: line, resolver, malformed value stops startup without echoing it | unit | `cd dotnet && dotnet test --project tests/Carimbo.Api.Tests -- --filter-class Carimbo.Api.Tests.TracingWiringTests` | partial |
| DEBT-11 | replay of an entry under another table reports it; two tables report `mixed:a,b`; both endpoints | unit | `cd dotnet && dotnet test --project tests/Carimbo.Api.Tests` (filter on the new class) | Wave 0 |
| DEBT-11 | published replays and gate unchanged | integration | `just replay-all` and `just replay-gate` | yes |
| DEBT-12 | IN-05 rule, IN-09 messages, IN-01/02 mapping | unit | `cd dotnet && dotnet test --project tests/Carimbo.Validation.Tests` and `Carimbo.Domain.Tests`, `Carimbo.Llm.Tests` | partial |
| DEBT-12 | IN-07 refusal and anchored defaults | unit | `uv run --project python pytest python/tests -q -k "base_url or defaults"` | Wave 0 |
| DEBT-12 | IN-03 (P3) justfile guard | unit | `uv run --project python pytest python/tests/test_justfile_args.py -q` | Wave 0 |
| DEBT-12 | IN-04 constant matches committed files | unit | `uv run --project python pytest python/tests/test_contract_golden.py -q` | partial |
| DEBT-14 | TracingGatewayTests without `Task.Delay` | unit | `cd dotnet && dotnet test --project tests/Carimbo.Llm.Tests -- --filter-class Carimbo.Llm.Tests.TracingGatewayTests` | partial |
| Frozen evidence (D-28) | no byte moved | git | `git diff --stat v1.0 -- data/dataset evals/reports evals/results evals/fixtures evals/gate` (must print nothing); also prompt `extract-003` path | yes |
| D-12 | negative count 0 before the rule lands | script | `python3 -I negscan.py ...` (Code Examples), output pasted in `10-VERIFICATION.md` | yes (script in this file) |

### Sampling Rate
- **Per task commit:** the matching quick command above (.NET class filter or the two Python runner files).
- **Per wave merge:** `just dotnet-check` and `just py-check`, plus `just replay-gate` after any wave that touches the .NET Api or the runner.
- **Phase gate:** `just check`, `just replay-all`, `just replay-gate`, `just dataset-check`, the frozen-path `git diff --stat v1.0`, and the R4 scan rerun, all green before `/gsd-verify-work`.

### Wave 0 Gaps
- [ ] `python/tests/test_e2e_outage.py` (marker `e2e`): two scripted-host runs, copy the `host` fixture from `test_e2e_fake.py:125-190`; ScriptedHost `failure` evidence first.
- [ ] `python/tests/test_justfile_args.py`: guard for unquoted `{{ param }}` (R7).
- [ ] `dotnet/tests/Carimbo.Api.Tests/GatewayDisposalTests.cs`: `DisposeCountingGateway` fake.
- [ ] `RecordingHandler` throwing steps (`AnthropicGatewayTests.cs:1118`).
- [ ] Pricing-label test class (cache entry seeded with another table's `Cost`).
- [ ] Framework install: none; all frameworks exist.

**Scripted host evidence shape (Discretion, recommended):** in the script's `failure` object accept `"attempts": ["not_sent", "not_sent", {"status": 400}, "maybe_sent"]`; the host builds `LlmGatewayException(kind, "scripted failure", status, attempts: evidence)` (HttpAttempts is the list length, last status fills `HttpStatus`). Without `attempts` the object behaves as today (so `test_e2e_full_dataset.py:168` is unchanged). The e2e pair: script A every case `{"kind": "network", "attempts": ["not_sent","not_sent","not_sent"]}` with `--max-cost-usd 0.10 --reserve-usd 0.05`: expect `spent_usd` 0, `stopped_reason` None, every record `infrastructure_failure`; script B `{"kind": "network", "attempts": ["not_sent","maybe_sent"]}`: expect `cost_cap` after `floor(cap / reserve)` dispatches (concurrency 1 for determinism). Both finish quickly; no key is read besides the host's ephemeral `CARIMBO_EVAL_API_KEY`.

## Security Domain

`security_enforcement` is enabled (`.planning/config.json`, level 1, block on high).

### Applicable ASVS Categories
| ASVS Category | Applies | Standard Control |
|---|---|---|
| V2/V3 Authentication, Session | no change | unchanged (static `X-Api-Key`) |
| V4 Access Control | no | |
| V5 Input Validation | yes | `--base-url` scheme/host allow-list (D-13); `[arg(pattern=)]` on every recipe argument (D-15); endpoint variables parsed with `Uri.TryCreate` plus scheme check (D-24); model-controlled amount text removed from `failure.message` (D-18) |
| V6 Cryptography | no | |
| V7 Error handling and logging | yes | startup line shows scheme, host, port only (no userinfo/path/query); startup error names the variable, never its value; `FormatException` no longer echoes model input |
| V10 Malicious code / V14 Config, supply chain | yes | GitHub Actions pinned to full commit SHAs (D-17) |

### Known Threat Patterns
| Pattern | STRIDE | Standard mitigation |
|---|---|---|
| Shell injection through a recipe argument (`just eval-run ... '; cmd'`) | Tampering / EoP | positional parameters plus `[arg(pattern=)]` (verified refusal of `1.0; echo PWNED`) |
| Eval key sent in clear to a remote host through `--base-url http://remote` | Information disclosure | refuse non-loopback `http` before the key is read; no override (deferred) |
| Credentials in an OTLP endpoint logged (`https://user:pass@host`) | Information disclosure | log `scheme://host:port` only; test with userinfo and query |
| Spans leaving the process unintentionally | Information disclosure | exporter only when a valid variable is set; do not use `UseOtlpExporter()` (it also exports logs and metrics) |
| Mutable action tag (`@v7`) repointed | Tampering | full-SHA pins with version comment |
| Model-controlled text echoed into an error message | Tampering / Info disclosure | messages carry no input text; value stays in `raw_output` |
| Failing open on cost (an unbilled misclassification) | Repudiation (spend) | never-sent set limited to four `HttpRequestError` members; everything else unknown |

## Sources

### Primary (HIGH confidence)
- `OpenTelemetry.Exporter.OpenTelemetryProtocol` source at tag `core-1.19.1` (`https://github.com/open-telemetry/opentelemetry-dotnet`): the eight files listed in R2, read in full.
- `anthropics/anthropic-sdk-csharp` tag `Anthropic-v12.53.0`: `src/Anthropic/AnthropicClient.cs` (`Execute`, `ExecuteOnce`, `ShouldRetry`), `Core/ClientOptions.cs`, `Core/HttpClientPassthroughHandler.cs`.
- `dotnet/runtime` tag `v10.0.0`: `SocketsHttpHandler/ConnectHelper.cs`, `HttpConnection.cs`, `HttpConnectionPool.cs`.
- Executed probes (scratch projects, this session): OTLP endpoint table (R2), 14 HTTP failure scenarios (R3), `Uri` parsing, `just [arg(pattern)]` behaviour (R7), negative-amount scans (R4).
- Anthropic documentation pages listed in R1 (markdown form fetched 2026-12-14).
- Repo files read this session: `CONTEXT.md`, `REQUIREMENTS.md`, `AnthropicLlmGateway.cs`, `LlmContracts.cs`, `LlmPricing.cs`, `Program.cs`, `EvalEndpoint.cs`, `DecisionEndpoint.cs`, `InvoiceExtractor.cs`, `AgentResult.cs`, `AgentRunner.cs`, `CachingLlmGateway.cs`, `Wire.cs`, `Findings.cs`, `RepairFeedback.cs`, `Invoice.cs`, `ScriptedHost/Program.cs`, `runner.py`, `cli.py`, `grader.py`, `summary.py`, `decision_summary.py`, `justfile`, workflows, ledgers, `DECISIONS.md` D-62.

### Secondary (MEDIUM confidence)
- Microsoft Learn: `HttpRequestError` enum reference and DI guidelines (quoted in R3 and R5).

### Tertiary (LOW confidence)
- A web search summary that third-party blogs disagree on whether a 529 is billed: not used for any decision (D-02 requires official documentation).

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH, nothing new is added.
- Architecture: HIGH for gateway, DI, OTLP (source plus executed); MEDIUM for the e2e design (not yet written) and the optional loopback exporter test.
- Pitfalls: HIGH, most were reproduced.
- D-02: HIGH that the documentation is silent (nine pages grepped); the commercial truth about 5xx billing is unknown and deliberately not inferred.

**Research date:** 2026-12-14
**Valid until:** 2026-12-28 for the action SHAs and the `just` version note; the code findings hold until the pinned packages or runtime change.
