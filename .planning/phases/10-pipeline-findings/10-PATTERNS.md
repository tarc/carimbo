# Phase 10: Pipeline findings - Pattern Map

**Mapped:** 2026-12-14
**Files analyzed:** 27 (mostly modifications; 4 new)
**Analogs found:** 25 / 27 (all analog paths are git-tracked source)

Note: this phase mostly edits existing code, so the "analog" is usually the file itself (the pattern to extend) plus a sibling that shows the test or doc convention. Line numbers are from the working tree at `dd84787`. RESEARCH.md was read to line 398 only (Patterns 1-4, R1-R8); line numbers below come from the code itself.

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|---|---|---|---|---|
| `dotnet/src/Carimbo.Llm/AnthropicLlmGateway.cs` (handler evidence, `KindOf` 408/409) | service/handler | request-response | itself, `AttemptCountingHandler` L576-610 | exact |
| `dotnet/src/Carimbo.Llm/LlmContracts.cs` (evidence type, drop `NotConfigured`, exception field) | model | request-response | itself, `LlmGatewayException` L340-356 | exact |
| `dotnet/src/Carimbo.Api/EvalEndpoint.cs` (`IncurredCost.Of`, pricing label) | service | request-response | itself L725-760 | exact |
| `dotnet/src/Carimbo.Api/DecisionEndpoint.cs` (pricing label, ~L130) | service | request-response | `EvalEndpoint.cs` | exact |
| `dotnet/src/Carimbo.Extraction/InvoiceExtractor.cs`, `dotnet/src/Carimbo.Agent/AgentResult.cs`, `AgentRunner.cs` (carry bool) | model | request-response | existing `InfrastructureFailure` / `AgentFailure` records | exact |
| `dotnet/src/Carimbo.Api/Program.cs` (`DecorateGateway` keyed re-registration, `RegisterTracing`) | config/composition | event-driven (host lifetime) | itself L190-216, L368-410 | exact |
| `dotnet/src/Carimbo.Llm/LlmPricing.cs` (pricing-version helper, `CostAccountingLlmGateway`) | utility | transform | itself L107-125 | role-match |
| `dotnet/src/Carimbo.Domain/Wire.cs` (message text) | utility | transform | itself L28-48, L114 | exact |
| `dotnet/src/Carimbo.Validation/NegativeAmountRules.cs` (new) + `Findings.cs` (`RuleIds`) + `InvoiceValidator.cs` | service | transform | `ArithmeticRules.cs`, `KeyAndDateRules.cs` | role-match |
| `dotnet/tests/Carimbo.ScriptedHost/Program.cs` (`failure` evidence) | test host | request-response | itself L45-71 | exact |
| `dotnet/tests/Carimbo.Llm.Tests/AnthropicGatewayTests.cs` (+ `RecordingHandler` throw step) | test | request-response | itself L593-594, L1110-1140 | exact |
| `dotnet/tests/Carimbo.Api.Tests/TracingWiringTests.cs` (4 endpoint cases) | test | event-driven | itself L170-195 | exact |
| `dotnet/tests/Carimbo.Api.Tests/` new gateway-disposal tests | test | event-driven | `TracingWiringTests` host helpers, `EvalEndpointTests.cs:927` | role-match |
| `dotnet/tests/Carimbo.Llm.Tests/TracingGatewayTests.cs` (remove `Task.Delay`, lookup by tag) | test | event-driven | itself L229, L363 | exact |
| `python/src/carimbo_evals/runner.py` (`account`, `charge_harness_error`, `RunReport`, `write_run_json`) | service | batch | itself L610-665, dispatch ~L757 | exact |
| `python/src/carimbo_evals/cli.py` (`--base-url` refusal, anchored defaults, run line, `--resume` help) | controller (CLI) | request-response | itself L201, L218, L418, L546, L610, L699, L923, L1030, L1047 | exact |
| `python/src/carimbo_evals/grader.py` (merge schema defaults) | utility | file-I/O | itself L45-46 | exact |
| `python/tests/test_runner.py`, `test_decision_runner.py` (D-04 branches) | test | batch | `test_a_cache_miss_with_no_cost_and_zero_incurred_is_free_not_unpriced` | exact |
| `python/tests/test_e2e_unbilled_outage.py` (new e2e pair) | test | request-response | `python/tests/test_e2e_live_tier.py` | role-match |
| `python/tests/test_justfile_args.py` (new guard) | test | file-I/O | `test_e2e_live_tier.py::_recipe_body`, `test_readme_drift.py` | role-match |
| `python/tests/test_contract_constants.py` or `test_contract_golden.py` addition | test | file-I/O | `test_contract_golden.py` | exact |
| `justfile` (every arg recipe) | config | request-response | `live-ci` / `_live-ci-run` (already validates with regex), `_with-provider-key` (`"$@"`) | role-match |
| `.github/workflows/ci.yml`, `live-eval.yml`, `.gitignore` | config | n/a | `ci.yml` L21-40 | exact |
| `docs/DECISIONS.md` (D-71, Refined-by lines) | doc | n/a | D-70 at L1635-1657, D-29 header L643-645 | exact |
| `AGENTS.md`, `README.md`, justfile docs-check range | doc | n/a | `python/tests/test_readme_drift.py` enforced | exact |
| Ledgers `0{1,2,3}-REVIEW-DISPOSITION.md`, six todos | doc | n/a | Phase 8/9 ledgers | role-match |

## Pattern Assignments

### `AnthropicLlmGateway.cs` per-attempt evidence (service/handler, request-response)

**Analog:** itself. Current handler counts only (L576-610):

```csharp
private sealed class CallState
{
    private int attempts;
    public int Attempts => Volatile.Read(ref attempts);
    public string? RequestId { get; set; }
    public void CountAttempt() => Interlocked.Increment(ref attempts);
}

private sealed class AttemptCountingHandler(HttpMessageHandler inner, AsyncLocal<CallState?> current) : DelegatingHandler(inner)
{
    protected override async Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken)
    {
        var state = current.Value;
        state?.CountAttempt();
        var response = await base.SendAsync(request, cancellationToken).ConfigureAwait(false);
        if (state is not null && response.Headers.TryGetValues("request-id", out var values))
            state.RequestId = values.FirstOrDefault();
        return response;
    }
}
```

Extend: replace `CountAttempt()` with a begin-attempt slot whose default end is MaybeSent; set `Responded(status)` after `base.SendAsync`; catch `HttpRequestException` with `HttpRequestError` in `{NameResolutionError, ConnectionError, SecureConnectionError, ProxyTunnelError}` and mark `NotSent`, then rethrow. Keep `Attempts` (still read by `Classify`). Sketch is in RESEARCH Pattern 1.

**Classify pattern** (L536-562): every `new LlmGatewayException(..., httpAttempts: state.Attempts)` call (four sites) also passes the evidence list from `state`.

**KindOf** (L566-574): add `408 => LlmFailureKind.Timeout`, `409 => LlmFailureKind.ServerError` before the `_` arm. Existing tests at `AnthropicGatewayTests.cs:593-594` pin 408/409 to `BadRequest`; change those rows.

### `LlmContracts.cs` (model)

**Analog:** itself. `LlmGatewayException` (L340-356) is a primary-constructor class with `HttpAttempts` as a default parameter (`int httpAttempts = 1`). Add an optional trailing parameter (evidence list) and a computed `ProvablyUnbilled`; when no evidence is passed, derive from the legacy rule `HttpAttempts == 1 && HttpStatus is >= 400 and < 500 and not 408 and not 499`, so existing callers and tests keep their values. Remove `NotConfigured` from `LlmFailureKind` (L319-321, the only occurrence in the repo).

### `EvalEndpoint.cs` `IncurredCost.Of` (service)

**Analog:** itself, L725-760. Current rule:

```csharp
public static decimal? Of(LlmResponse? response, LlmFailureKind? failureKind, int? httpStatus = null, int httpAttempts = 1)
{
    if (response is null)
    {
        return failureKind == LlmFailureKind.CacheMiss
            || (httpAttempts == 1 && httpStatus is >= 400 and < 500 and not 408 and not 499)
            ? 0m : null;
    }
    return response.Cache?.Status == LlmCacheStatus.Hit ? 0m : response.Cost?.AmountUsd;
}
```

Replace the `(httpStatus, httpAttempts)` pair with `bool provablyUnbilled`. Update the doc comment (it states the old rule). Both `EvalAttempt.IncurredAmount` (~L645) and `DecisionStepBody.IncurredAmount` (`DecisionEndpoint.cs` ~L314) call it; update both call sites. Update the XML doc to the D-01/D-02 wording.

### `DecisionEndpoint.cs` + `EvalEndpoint.cs` pricing label (D-07 to D-09)

**Analog:** `EvalEndpoint.cs` `pricingVersion = pricing.Version` (~L254) flows into `EvalResponse.From` (~L487); `DecisionEndpoint.cs:130` passes `pricing.Version`. Add one shared helper (suggested in `LlmPricing.cs` next to `LlmPricingTable`, `internal static`): distinct non-null `Cost.PricingVersion` of the answered attempts, sorted with `StringComparer.Ordinal`, one gives itself, several give `"mixed:" + string.Join(",", ...)`, none gives the host `pricing.Version`.

### `Program.cs` `DecorateGateway` (composition, D-22)

**Analog:** itself, L368-410. Current shape removes the original and re-creates it inside the decorating factory via `CreateOriginal` (L402), so the container never tracks the inner gateway:

```csharp
var original = services.LastOrDefault(d => d.ServiceType == typeof(ILlmGateway) && !d.IsKeyedService);
...
services.Remove(original);
services.Add(new ServiceDescriptor(typeof(ILlmGateway),
    provider => { ILlmGateway gateway = new CostAccountingLlmGateway(CreateOriginal(provider, original), provider.GetRequiredService<LlmPricingTable>()); ... return new TracingLlmGateway(gateway); },
    original.Lifetime));
```

Recommended (RESEARCH R5): re-add the original as a keyed descriptor with the same kind and lifetime (factory becomes `(sp, _) => factory(sp)`, type stays type, instance stays instance), and the decorating factory calls `provider.GetRequiredKeyedService<ILlmGateway>(key)`. Delete `CreateOriginal`. `!d.IsKeyedService` filters already exist, so other checks are unaffected.

### `Program.cs` `RegisterTracing` (D-23, D-24)

**Analog:** itself L190-216 (current code reads only `OTEL_EXPORTER_OTLP_ENDPOINT`, calls `tracing.AddOtlpExporter()`, returns `"tracing: OTLP export to {endpoint}"`). Use `NullIfBlank` (L364) as the blank-equals-unset helper. Key correction from research: `AddOtlpExporter()` ignores the traces variable in 1.19.1, so call `tracing.AddOtlpExporter(o => { if (tracesUri is not null) o.Endpoint = tracesUri; })`. Throw `InvalidOperationException($"{name} must be an absolute http or https URL.")` naming the variable only, validating every set variable. Log `$"{u.Scheme}://{u.Host}:{u.Port}"`, never `GetLeftPart(Authority)`.

### `Wire.cs` (D-18)

**Analog:** itself L28-48 (`Money.Parse`) and L114 (`Decimal4.Parse`). Drop the interpolated input from every `FormatException` message; leave `raw_output` untouched. Update tests that assert the old fragment (grep `FormatException` and the message in `dotnet/tests`).

### `Carimbo.Validation/NegativeAmountRules.cs` (new, service, transform)

**Analog:** `ArithmeticRules.cs` (static internal class with `Append(invoice, findings)` style) and `KeyAndDateRules.cs`; wiring in `InvoiceValidator.Validate` (L24-40) which calls `IdentityRules.Append(invoice, findings)` then `KeyAndDateRules.Append...` in fixed order (items by ascending index, totals, installments). Finding construction: `Finding.Error(path, RuleIds.X, expected, actual)` as used at `InvoiceValidator.cs` for `NULL_VALUE`. Add a `RuleIds` const in `Findings.cs` (L53-75, alphabetical-by-theme list of `public const string X = "X"`). Paths use the indexed form `items[1].icms_amount`; amounts are invariant `0.00` text. Check whether `data/vectors/validator-vectors.json` or a Python rule-id list needs the new id (D-11 discretion). Place the call between the arithmetic and installment sections so the fixed order is documented in the class summary.

### `Carimbo.ScriptedHost/Program.cs` (test host)

**Analog:** itself L45-71. Current failure parse:

```csharp
if (root.TryGetProperty("failure", out var failure) && failure.ValueKind == JsonValueKind.Object)
{
    var kind = Enum.Parse<LlmFailureKind>(failure.GetProperty("kind").GetString()!.Replace("_", string.Empty), ignoreCase: true);
    int? httpStatus = failure.TryGetProperty("http_status", out var status) && status.ValueKind == JsonValueKind.Number ? status.GetInt32() : null;
    throw new LlmGatewayException(kind, "scripted failure", httpStatus);
}
```

Add an optional property (for example `attempts`: array of `"not_sent" | "maybe_sent" | {"status": n}`) parsed with the same `TryGetProperty` guard and passed to the exception evidence parameter.

### `runner.py` D-04 / D-05 (service, batch)

**Analog:** itself L610-665. Current `account` assumes `reserve_usd * max(unknown, 1)` and `charge_harness_error` adds `reserve_usd`; dispatch reserve is `max(reserve_usd, largest)` (~L757). Changes: two-pass on resume (compute `largest` over completed records first), charge `max(reserve_usd, largest)` for each unknown call and each possibly-paid harness error, count them (`assumed_unknown_calls`, `assumed_harness_errors`) on `RunReport` with default 0, and write them in `write_run_json` for new runs only. Nonlocal-closure style (`nonlocal spent, notional, assumed, largest, unpriced`) is the convention; keep it. CLI run lines at `cli.py:418-421` and `:1030-1034`; `--resume` help at `:217` and `:940`.

### `cli.py` `--base-url` refusal and paths (controller)

**Analog:** itself (the four `--base-url` options at ~L201, ~L546, ~L699, ~L924; exit-2 refusal convention used by `run` for test-split, `--allow-test-split`). Add one helper `_refuse_remote_http(base_url)` called first in each command, before the eval key is read, using `urllib.parse.urlsplit`; allow hosts `127.0.0.1`, `::1`, `localhost`; print `error: ...` and `raise typer.Exit(2)` as the neighbours do. For default paths, anchor like `grader._REPO_SCHEMA_PATH` (`Path(__file__).resolve().parents[N] / "data" / ...`); verify the exact existing expression at `grader.py:45-46` before copying, then make one constant used by both.

### `test_e2e_unbilled_outage.py` (new e2e)

**Analog:** `python/tests/test_e2e_live_tier.py` (uses `pytestmark = pytest.mark.e2e`, `REPO_ROOT`, `STARTUP_TIMEOUT_S`, scripted host started as a subprocess with `socket` port discovery, `_recipe_body` helper, `Decimal` cap assertions). Copy its host-start/stop fixtures and run-the-CLI pattern; script `failure` with the new evidence field, assert `spent_usd == 0`, every case `infrastructure_failure`, no `cost_cap` (first test) and `stopped_reason == "cost_cap"` (second). Also see `test_e2e_fake.py` for the simplest e2e.

### `test_justfile_args.py` (new guard)

**Analog:** `test_e2e_live_tier.py:45` `_recipe_body` (regex on `^name\b.*:$` header, then indented body) and `test_readme_drift.py`. Parse each recipe header for parameter names (strip `=default`, `*`, `+`), flag any body line with `{{ name }}`; exempt `just_executable()`, `justfile()` and the `codegen` vars (RESEARCH R7).

### `justfile` (config)

**Analog:** `[positional-arguments]` + `"$@"` in `_with-provider-key` (L108) and `_with-replay-api` (L625); the `live-ci` recipe already validates its cap with `[0-9]+(\.[0-9]+)?`. Use `[arg('max_cost', pattern='[0-9]+(\.[0-9]+)?')]`, `[arg('cache_mode', pattern='read_write|read_only|refresh|off')]`, etc. (verified on just 1.58.0 in RESEARCH R7), and `"$1"`/`"${@:5}"` in bodies. Replace interpolations at the lines listed in R7 (149-240, 260-350, 371-443, 485-491, 736-754, 788-810, 826-960). The `replay`/`count-misses` interpolation of `evals/fixtures/{{ report }}` becomes `"evals/fixtures/${report}"` after assignment from `$1`.

### CI workflows (D-17)

**Analog:** `.github/workflows/ci.yml` L21-40: every `uses: owner/repo@vN` becomes `uses: owner/repo@<40-char sha> # vN.N.N` (resolve via `gh api repos/<owner>/<repo>/git/ref/tags/<tag>`, with `GH_TOKEN=$GITHUB_TOKEN`). Job names `dotnet`, `python`, `contract` must not change. `.gitignore`: add `!.env.example` after `.env.*`.

### `docs/DECISIONS.md` D-71

**Analog:** D-70 at L1635-1657: header `## D-71 Pipeline findings (refines D-29, D-31 and D-62)`, `**Phase:** 10`, `**Context:**`, `**Decision:**` with a "Reading guide" first bullet and commits cited as `plan 10-0N (sha)`, byte-identity bullet with command outputs, then `**Rationale:**`, `**Rejected:**`. Refined-by convention: `**Refined by:** D-59 (2026-11-29), D-62 (2026-11-29)` directly under the title (D-29 at L643-645). Add `**Refined by:** D-71` to D-29, D-31 (also D-33 with date, P3 IN-02) and D-62. Move the docs-check range to "D-18 to D-71" in `justfile`, `AGENTS.md` and `README.md` together.

### `.github`/ledger/todo files

Ledgers: follow `plan NN-MM (sha)` rows from the Phase 8/9 ledgers (see `.planning/phases/08-*/*REVIEW-DISPOSITION.md`); header counts end at `open: 0`. Move the six todos from `.planning/todos/pending/` to `completed/` with `git mv`.

## Shared Patterns

### Provably-unbilled rule (single source)
**Source:** `EvalEndpoint.cs` `IncurredCost.Of` L725-760. **Apply to:** eval and decision endpoints; the evidence type lives in `Carimbo.Llm`, the bool travels on `InfrastructureFailure` and `AgentFailure` (positional records compared by value in `AgentTerminalStateTests.cs:466,550,586`, so use a `bool`, not a list).

### Frozen evidence
**Apply to:** all plans. `data/dataset`, `extract-003`, `evals/reports`, `evals/results`, `evals/fixtures`, `evals/gate/ci-subset.json` byte-identical to `v1.0`; verify `git diff v1.0 -- <paths>` empty, `just replay-all`, `just replay-gate`. Goldens move only via `just golden`.

### Errors never echo model- or env-controlled values
**Source:** `Classify` messages in `AnthropicLlmGateway.cs` L536-562 (type name and status only). **Apply to:** `Wire.cs` messages (D-18), `RegisterTracing` errors (D-24).

### Test conventions
.NET: xUnit v3 `Assert` only (no FluentAssertions). Python: pytest, markers `e2e`/`live`, `REPO_ROOT = Path(__file__).resolve().parents[2]`. Fake HTTP attempts: `new HttpRequestException(HttpRequestError.ConnectionError, "msg", new SocketException((int)SocketError.ConnectionRefused))` is public on .NET 8+; `RecordingHandler` (`AnthropicGatewayTests.cs:1118`) serves responses only, so add a throwing `ScriptStep` variant next to `ScriptStep` (L1110).

## No Analog Found

| File | Role | Data Flow | Reason |
|---|---|---|---|
| Disposal tests (`DisposeCountingGateway`) | test | event-driven | No existing test asserts host-shutdown disposal; build from `TracingWiringTests` host helper plus `host.App.Services` |
| `test_contract_constants` (CONTRACT_VERSION vs committed JSON) | test | file-I/O | Closest is `test_contract_golden.py`, which asserts literal `"4"` only; new assertions are small |

## Metadata

**Analog search scope:** `dotnet/src/*`, `dotnet/tests/*`, `python/src/carimbo_evals`, `python/tests`, `justfile`, `.github/workflows`, `docs/DECISIONS.md`.
**Files scanned:** about 25 read in part; RESEARCH.md lines 399-729 not read (Patterns 5-6 and the closeout table), so the planner should read them for D-17 SHAs, the IN-finding table and the validation architecture.
**Pattern extraction date:** 2026-12-14
