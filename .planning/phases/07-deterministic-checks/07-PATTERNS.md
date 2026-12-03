# Phase 7: Deterministic checks - Pattern Map

**Mapped:** 2026-11-30
**Files analyzed:** 22 new or modified
**Analogs found:** 21 / 22 (all analogs are git-tracked source, no mirrors)

Line numbers below were read this session; re-check them before quoting, since earlier plans in the phase will shift lines.

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|---|---|---|---|---|
| `dotnet/src/Carimbo.Extraction/Barcode/IAccessKeyBarcodeReader.cs` | service interface | transform | `ILlmGateway` in `dotnet/src/Carimbo.Llm` (typed, no-throw seam) | role-match |
| `dotnet/src/Carimbo.Extraction/Barcode/PdfiumZxingKeyReader.cs` | service | file-I/O, transform | `python/src/carimbo_datagen/scan.py` (same decode, Python) | partial |
| `dotnet/src/Carimbo.Extraction/InvoiceExtractor.cs` (edit) | service | request-response, batch | itself (attempt loop, `Parse`) | exact |
| `dotnet/src/Carimbo.Extraction/Carimbo.Extraction.csproj` (edit) | config | n/a | same file (ProjectReference list) | exact |
| `dotnet/Directory.Packages.props` (edit) | config | n/a | same file (`PackageVersion` lines) | exact |
| `dotnet/src/Carimbo.Agent/AgentRunner.cs` (edit) | service | request-response | itself, status guard lines 224-264 | exact |
| `dotnet/src/Carimbo.Agent/AgentResult.cs` (edit) | model | n/a | itself (`AgentDecidedBy`, `AgentGuard`) | exact |
| `dotnet/src/Carimbo.Api/Program.cs` (edit: DI, `Extraction:AccessKeyBarcode`) | config | request-response | itself, lines 62-134 | exact |
| `dotnet/src/Carimbo.Api/EvalEndpoint.cs`, `DecisionEndpoint.cs` (edit: contract `"4"`, `"decision-2"`, `outcome.key`, `recipient_guard`) | controller | request-response | themselves | exact |
| `dotnet/tests/Carimbo.Extraction.Tests/BarcodeKeyReaderTests.cs`, `BarcodeOverrideTests.cs` | test | file-I/O, request-response | `ExtractorTests.cs`, `RepairLoopTests.cs` | role-match |
| `dotnet/tests/Carimbo.Agent.Tests/RecipientGuardTests.cs` | test | request-response | `AgentRunnerTests.cs` + `AgentTestSupport.cs` (`InProcessToolsHost`) | exact |
| `python/src/carimbo_evals/summary.py` (add `key_source` block) | utility | transform | `silent_block`, `supplementary_rows` entries | exact |
| `python/src/carimbo_evals/grader.py` (carry per-case `key_source`) | utility | transform | itself | exact |
| `python/src/carimbo_evals/contract.py`, `decision_contract.py`, `runner.py` | model | request-response | themselves (`Literal["3"]`, `DecidedBy`) | exact |
| `python/src/carimbo_evals/decision_grader.py`, `decision_summary.py` | utility | transform | themselves | exact |
| `python/src/carimbo_evals/replay.py` (`build_overrides`: barcode off for old reports) | utility | request-response | `build_overrides` lines 107-150 | exact |
| `python/src/carimbo_evals/results.py` + `docs/RESULTS.md` (key_source table kind) | utility | batch | existing marked table kinds in `results.py` | exact |
| `python/src/carimbo_evals/repair_ablation.py` (new; first-pass vs final, repair damage) | utility | transform | `compare.py` and `summary.correct_row` | role-match |
| `python/tests/test_key_source.py`, `test_repair_ablation.py` | test | transform | `test_summary_v4.py`, `test_compare.py` | role-match |
| `python/tests/test_e2e_full_dataset.py` (edit expectations) | test | request-response | itself | exact |
| `data/contract/eval-request.json` (hand-written bump); golden responses via `just golden` | config | n/a | itself | exact |
| `docs/DECISIONS.md` (D-64+: D-12 correction, replay switch, test-look record), `README.md`, `justfile` | docs/config | n/a | prior D-50 to D-61 entries, Phase 6 recipes | role-match |

## Pattern Assignments

### `Barcode/IAccessKeyBarcodeReader.cs` and `PdfiumZxingKeyReader.cs` (service, file-I/O + transform)

**Analog:** the research spike (07-RESEARCH.md Pattern 1, verified on this host) plus the typed-outcome convention of `InvoiceExtractor` (`ExtractionOutcome` records, no exceptions on the wire). No in-repo .NET code uses PDFtoImage yet.

**Decode core** (from RESEARCH Pattern 1, verified by running):
```csharp
using var bmp = Conversion.ToImage(pdf, 0, options: new RenderOptions(Dpi: dpi));   // page 1
using var gray = bmp.Copy(SKColorType.Gray8);
var view = new ImageView(gray.GetPixels(), gray.Info.Width, gray.Info.Height, ImageFormat.Lum);
var reader = new BarcodeReader { Formats = BarcodeFormat.Code128 };  // keep TryHarder/TryRotate/TryDownscale defaults
return reader.From(view).Select(b => b.Text).FirstOrDefault(Identifiers.IsValidAccessKey);
```
**Gate** (`dotnet/src/Carimbo.Validation/Identity.cs:113-117`): `Identifiers.IsValidAccessKey(string?)` is the only validity check; do not re-implement mod 11.

**Rules to copy from RESEARCH:** ladder 220 then 300 DPI, decode once per request, `GetPageSize` pixel budget before `ToImage`, catch only `PDFtoImage.Exceptions.PdfException`, class-level `[SupportedOSPlatform]` (or `NoWarn CA1416`) because `TreatWarningsAsErrors=true`, result type `BarcodeKeyResult(Status, AccessKey, Dpi, Reason)` with reasons `no_symbol|invalid_key|ambiguous|pdf_unreadable|page_too_large`.

---

### `dotnet/src/Carimbo.Extraction/InvoiceExtractor.cs` (service, edit)

**Analog:** itself. Seams to edit:

**Constructor/optional dependency:** tests build `new InvoiceExtractor(gateway, contract, settings, validator)` (ExtractorTests.cs ~515); add a trailing `IAccessKeyBarcodeReader? keyReader = null`.

**Request construction, must stay byte-identical** (`InvoiceExtractor.cs` ~295-318): `CacheDocument = maxRepairs > 0` is in the cache key (so repair-0 is NOT a cache replay, RESEARCH Pitfall 1). Do not touch it.

**Override seam** (current lines ~335-352; override goes here, before `Parse`):
```csharp
ExtractionOutcome outcome = response.StopReason switch
{
    LlmStopReason.Refusal => new ExtractionOutcome.Refused(response.StopDetail),
    LlmStopReason.MaxTokens => new ExtractionOutcome.Truncated(),
    _ => Parse(response.Text),     // <- Parse(OverrideKey(response.Text, barcode, out evidence))
};
```
Keep `response.Text` as `RawOutput` and in `followUps.Add(new LlmTurn(LlmTurnRole.Assistant, AssistantText(response.Text)))` (the follow-up text hash is keyed, `LlmCacheKey.cs:107-116`).

**Why before Parse** (`InvoiceExtractor.cs` ~416 `invoice.PatternViolations()`; `Invoice.cs:18` `Patterns.AccessKey`): a 43-char model key is `SchemaInvalid` and ends the run in `default:`; node substitution via `JsonNode` fixes it. Skip when text is not a JSON object.

**Validator/repair flow stays unchanged** (lines ~343-380): `validator.Validate(parsed.Invoice, context.ReferenceDate)`, `RepairFeedback.Build(...)`. `KeyAndDateRules.AppendKeyCrossChecks` then checks against the barcode key (D-02).

**Result envelope:** add `KeyEvidence(KeySource, ModelAccessKey, BarcodeAccessKey, BarcodeDpi, BarcodeReason)` to `ExtractionResult` (not to `Invoice`; the model-facing schema hash `acad30b0...` is keyed). `ExtractorTests` pins the public property lists of `ExtractionContext` and `ExtractionOverrides`; do not add case identity there.

---

### `dotnet/src/Carimbo.Agent/AgentRunner.cs` (service, edit): recipient guard

**Analog:** the status guard, lines 224-264 (same file).

**Guard call pattern** (lines 224-237):
```csharp
var guardRun = await RunToolAsync(
        session, caseId, null,
        CaseToolCatalog.GetExtractionStatus,
        JsonSerializer.Serialize(new Dictionary<string, string> { ["case_id"] = caseId }),
        "guard", cancellationToken)
    .ConfigureAwait(false);
if (guardRun.Failure is { } guardFailure)
{
    return ToolFailed(guardFailure, decision, steps, response.Text, model, toolsSha256);
}
```
**Read helper** (lines 543-559, `ReadStatus`): `JsonDocument.Parse`, `TryGetProperty`, `catch (JsonException) => null`; unreadable result -> `ToolFailed(new AgentToolFailure(tool, "guard", "invalid_result", "..."), ...)`. Copy as `ReadRecipientTaxId` (`invoice.recipient.tax_id`) and `ReadBuyerCnpj` (`buyer_cnpj`).

**Result assembly** (lines 247-272): `new AgentResult(Status, finalDecision, modelDecision, decidedBy, guard, ...)`. The recipient guard runs only when `success` and `decision.Outcome is DecisionOutcome.Approve`; on mismatch final = `CodeDecision(DecisionCause.None, ...)` with outcome Reject (note `CodeDecision` currently builds escalates; add a reject variant, same file near `ToolFailed` line 411-427), `DecidedBy = AgentDecidedBy.RecipientGuard`, `ModelDecision = decision`. Status guard keeps precedence (D-05).

**Comparison:** ordinal, exactly `DecisionRules.Label` (`dotnet/src/Carimbo.Decisions/DecisionRules.cs:40`): `string.Equals(invoice.Recipient.TaxId, policy.BuyerCnpj, StringComparison.Ordinal)`.

**Catalog names:** `CaseToolCatalog.GetInvoice`, `CaseToolCatalog.GetPolicy` (`dotnet/src/Carimbo.Decisions/CaseToolCatalog.cs`).

---

### `dotnet/src/Carimbo.Agent/AgentResult.cs` (model, edit)

**Analog:** itself, lines 19-33 and 62-63.
```csharp
public enum AgentDecidedBy { Model, Guard, ToolFailure, StepBudget }   // append RecipientGuard
public sealed record AgentGuard(string ExtractionStatus, bool Overridden, AgentToolCall ToolCall);
```
Add a separate `AgentRecipientGuard(string RecipientTaxId, string BuyerCnpj, bool Matched, bool Overridden, AgentToolCall InvoiceCall, AgentToolCall PolicyCall)` and a nullable member on `AgentResult` (lines 72-86). Leave `AgentGuard` untouched so `guard_overridden` keeps meaning status guard. Every existing `new AgentResult(...)` call site (`Typed`, `ToolFailed`) needs the extra `null` argument.

---

### `dotnet/src/Carimbo.Api/Program.cs` (config, edit)

**Analog:** itself. Settings binding and validation lines 62-73; extractor factory lines 130-134.
```csharp
var extractionSettings = builder.Configuration.GetSection("Extraction").Get<ExtractionSettings>() ?? new ExtractionSettings();
...
builder.Services.AddSingleton<IInvoiceExtractor>(services => new InvoiceExtractor(
    services.GetRequiredService<ILlmGateway>(), services.GetRequiredService<ExtractionContract>(),
    services.GetRequiredService<ExtractionSettings>(), services.GetRequiredService<InvoiceValidator>()));
```
Add `public bool AccessKeyBarcode { get; init; } = true;` to `ExtractionSettings` (`InvoiceExtractor.cs:62-85`, same doc-comment style) and pass `settings.AccessKeyBarcode ? new PdfiumZxingKeyReader() : null` in the factory. Echo the effective switch in the eval response config so the summary has a barcode config entry (replay keys off its absence).

---

### `dotnet/tests/Carimbo.Agent.Tests/RecipientGuardTests.cs` (test)

**Analog:** `AgentRunnerTests.cs` with `InProcessToolsHost` from `AgentTestSupport.cs` (Tools host in-process over `data/decision`, `Repo.PathOf("data","decision")`). Cases: dc-004 approve -> reject/none, `decided_by recipient_guard`, `model_decision` kept; dc-002 CPF approve overridden; reject/escalate untouched; dc-001/003/006/007 unchanged; dc-008 status guard wins; guard tool failure escalates; every `LlmRequest` equals the no-guard request. Use xUnit `Assert` (no FluentAssertions).

### `BarcodeKeyReaderTests.cs`, `BarcodeOverrideTests.cs` (test)

**Analog:** `ExtractorTests.cs` and `RepairLoopTests.cs` (scripted gateway helpers; 179 tests). Reader tests decode committed non-test `data/dataset` / `data/skeleton` PDFs against XML keys; junk bytes `"%PDF-1.4\n garbage"`, empty, `"%PDF-"` -> `Unreadable`. Override tests: wrong digit, 43-char key, missing `access_key` member, agreed, fallback; `raw_output` and follow-up turn unchanged.

---

### `python/src/carimbo_evals/summary.py` (`key_source` block)

**Analog:** `silent_errors` entry (line 752) and `correct_row` (lines 260-280); additive like `supplementary_rows` (lines 724-732), no `summary_version` bump.
```python
"silent_errors": {name: silent_block(members) for name, members in groups.items()},
```
Add beside it `"key_source": {name: key_source_block(members) for name, members in groups.items()}`, where `key_source_block` groups cases by `case.get("key_source")` (skip None, old records) and returns `correct_row(members)` per source. Update `test_regrading_the_committed_dev_run_changes_only_the_declared_keys` (in `test_summary_v4.py`) to declare `key_source`. `compare.py` reads only `cases[]` and a few top-level keys, so it stays compatible; add a test that compares a Phase 7-shaped summary to the committed Phase 6 dev summary.

### `contract.py`, `decision_contract.py`, `runner.py`, Api endpoints (contract bump)

**Analog:** themselves. `contract.py:111,145` `contract_version: Literal["3"]` (models `extra="forbid"`); `runner.py:31` `CONTRACT_VERSION = "3"`; `EvalEndpoint.cs:30` checks `"3"`; `decision_contract.py:22` `DecidedBy = Literal["model", "guard", "tool_failure", "step_budget"]` (add `"recipient_guard"`). Bump order (RESEARCH Pitfall 6): .NET endpoint and golden tests, `just golden`, Python models, `data/contract/eval-request.json`, runner constant, then literals in `test_e2e_fake.py`, `test_grader.py`, `test_contract_golden.py`, `test_decision_runner.py`, `test_decision_contract.py`, `test_e2e_decisions.py`, `corruptions.py`. The grader reads dicts and must keep accepting older contract versions.

### `python/src/carimbo_evals/replay.py` (`build_overrides`)

**Analog:** itself, lines 107-150: fills missing overrides from single-valued summary config lists, then `overrides["cache_mode"] = "read_only"`. Add the rule: when the summary config has no barcode entry, set the barcode override off (Api setting `Extraction:AccessKeyBarcode`, request override name to be chosen consistently with `ExtractionOverrides`, whose public property list is pinned in `ExtractorTests`; changing it is a deliberate test edit). Keeps every Phase 6 report replaying. `just replay-gate` and `evals/gate/ci-subset.json` must stay green with no cache miss.

### `repair_ablation.py` + `test_repair_ablation.py` (new)

**Analog:** `summary.correct_row` / `compare.compare_summaries` for grouping and Wilson. Source data is `attempts[0].invoice` of the repair-2 dev re-run (free first-pass view, per RESEARCH Pitfall 1). Define repair-damage as value correct on `attempts[0]` and wrong in the final invoice, per field and per case. Literal `--max-repairs 0` run is optional behind its own approval (cap about US$0.25) and is a fresh sample, not a cache replay.

### `test_e2e_full_dataset.py` (edit)

**Analog:** itself. `corruptions.py:159-167` `digit_transposition` cases previously expected `validation_failed`; with the real decoder in the scripted Api, barcode-readable cases become `barcode_corrected` and correct, unreadable stay caught. Assert both.

## Shared Patterns

### Typed outcomes, no exceptions on the wire
**Source:** `InvoiceExtractor.Parse` (`ExtractionOutcome.SchemaInvalid`, etc.) and `AgentRunner.ToolFailed`.
**Apply to:** barcode reader (`Unreadable(reason)`), recipient guard (tool failure escalates, never approves).

### Cache identity preservation
**Source:** `dotnet/src/Carimbo.Llm/Cache/LlmCacheKey.cs` (`KeyedProperties` line ~46; `cache_document` lines ~100/128; follow-up `text_sha256` 107-116).
**Apply to:** every .NET change. Never edit `response.Text`, the prompt, the schema or `Invoice`; guard calls are `source: "guard"` code-run calls that never reach the model.

### Additive wire/summary change
**Source:** `supplementary_rows` (summary.py ~724) added in Phase 6 without a `summary_version` bump (D-51).
**Apply to:** `key_source` summary block and per-case `key_source`, `model_access_key_correct`.

### Generated files
**Source:** AGENTS.md Conventions. `schema/*.json` and `carimbo_models/*generated.py` do not change (envelope only). Regenerate `data/contract/*-responses/*` with `just golden`; never hand-edit.

### Package pinning
**Source:** `dotnet/Directory.Packages.props` (`<PackageVersion Include="..." Version="..." />`, exact pins). Add `PDFtoImage` 5.4.0 and `ZXingCpp` 0.5.3; add `<PackageReference Include="PDFtoImage" />` and `<PackageReference Include="ZXingCpp" />` to `Carimbo.Extraction.csproj` (currently only three ProjectReferences). Never add `ZXing.Net.Bindings.SkiaSharp`.

### Paid-step discipline
**Source:** DECISIONS D-50, D-61, D-62; AGENTS.md. Claude never runs paid recipes; `--allow-test-split` is typed by a human and in no justfile (`test_repo_layout.py`); each step has an approval checkpoint and cap; freeze the barcode design in a commit before counting test misses.

### Test-split hygiene
Do not read `evals/reports/*-test-*` per-case data, test fixtures or the test failure analysis in `docs/RESULTS.md` as design input (CONTEXT).

## No Analog Found

| File | Role | Data Flow | Reason |
|---|---|---|---|
| `PdfiumZxingKeyReader.cs` | service | file-I/O | No .NET PDF/barcode code exists yet; use RESEARCH Pattern 1 (spiked) and `scan.py` for DPI/decode behaviour |

## Metadata

**Analog search scope:** `dotnet/src/Carimbo.{Extraction,Agent,Api,Validation,Decisions}`, `dotnet/tests/Carimbo.{Agent,Extraction}.Tests`, `python/src/carimbo_evals`, `python/tests`
**Files scanned:** about 25 (targeted reads plus BoostGraph-free grep)
**Pattern extraction date:** 2026-11-30
