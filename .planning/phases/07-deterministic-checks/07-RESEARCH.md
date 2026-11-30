# Phase 7: Deterministic checks - Research

**Researched:** 2026-11-29
**Domain:** .NET 10 PDF barcode decode (PDFium + zxing-cpp), deterministic override inside a cached LLM repair loop, a code guard on a hand-written agent loop, additive eval-summary extension that keeps `compare` working
**Confidence:** HIGH on the barcode stack, the pipeline seams and the cache-identity findings (all read or run this session); MEDIUM on the Phase 6 replay-compatibility risk (cannot be measured without looking at `test`)

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**Carried forward (locked earlier, not re-discussed)**
- Exactly one more look at the `test` split, on the same models as the Phase 6 baseline (Haiku 5.5 and Sonnet 5.5, effort `medium`, `extract-003`, repair budget 2, `max_tokens` 32000), for a change designed from `dev` evidence only, measured with `compare` and McNemar against `claude-haiku-5-5-test-20261129t163716z` and `claude-sonnet-5-5-test-20261129t181259z` (DECISIONS D-52, D-60). Paid `test` runs need the typed `--allow-test-split` flag and a recorded human approval (D-48, D-49, D-53). The look is counted per answered attempt (D-61).
- **Do not read Phase 6 `test` failures as design input.** The barcode and guard designs come from `dev` evidence and the Phase 3.1 dc-004 miss only. Downstream agents must not mine `evals/reports/*-test-*`, the test failure analysis in `docs/RESULTS.md`, or test fixtures for design ideas.
- `compare` refuses a different manifest, grader version, tolerance or `summary_version` (it refuses an older `summary_version` as "from an older grader"; `python/src/carimbo_evals/compare.py`). `grader-003`, `failure-tags-1`, `dataset-001` and the slice declarations stay frozen.
- Labelling rule `decision-labels-1` stays as written (D-34): rule 2, recipient `tax_id` other than `buyer_cnpj`, gives reject.
- Published runs under `evals/results/`, `evals/reports/`, `evals/fixtures/` and `evals/gate/` are never rewritten. New runs are published under new names.
- The PR gate is an exact baseline (D-55). Any cache miss fails it. An intended change updates `evals/gate/ci-subset.json` in the same PR, after re-recording fixtures through a capped recipe.
- Attempt-level cost accounting of D-62 applies to every paid step.
- **Dev evidence on record (Haiku 5.5 dev, `claude-haiku-5-5-dev-20261129t032614z`):** `access_key` 54/54 correct, `issuer.cnpj` 53/54, one `KEY_ISSUER_CNPJ_MISMATCH` and one `CNPJ_CHECK_DIGIT` finding, text row 28/30. D-02's "12/30 to up to 24/30" came from the Haiku 4.5 Phase 5 dev run, so the barcode gain on the baseline models is expected to be small.

**Barcode key in the pipeline**
- **D-01:** Deterministic override after each attempt. The barcode is decoded once per request at intake, from page 1 of the PDF. After each model answer, before the validators run, a decoded key with a valid check digit replaces the model's `access_key`, and the model's own reading is kept on the record. The extraction prompt, the schema and every first-attempt request stay byte-identical, so they remain cache hits against the Phase 6 fixtures. A decoded string that fails the access-key pattern or check digit counts as unreadable. Reversibility: costly (the extraction wire contract gains `key_source` and the model's reading: eval contract bump, golden responses, Pydantic models, every downstream report reads them).
- **D-02:** Issuer CNPJ mismatch goes to the existing repair loop. `issuer.cnpj` stays as the model read it. The existing `KEY_ISSUER_CNPJ_MISMATCH` rule, now measured against the barcode key, feeds the unchanged repair loop, and the repair prompt version is unchanged. The barcode fixes the key, and the model re-reads the CNPJ box. A repair request whose feedback text changed is a new cache key, which is an accepted paid miss.
- **D-03:** **Fallback.** When the barcode is unreadable, the model's `access_key` stands, `key_source` says so, and these cases are reported separately (see D-10).

**Recipient guard**
- **D-04:** Force reject on approve. After the status guard, when the extraction succeeded and the model approved, a code check compares the extracted `recipient.tax_id` with the policy `buyer_cnpj`. On a difference, code replaces the decision with **reject, cause `none`** (rule 2), and the model's own decision is kept as `model_decision`, as the status guard does. Labels, decision cases, the decision schema and the agent prompt stay unchanged, so model requests stay cache-compatible. Reversibility: costly (a new `decided_by` value and guard record fields change the decision wire contract: contract bump, golden decision responses, Pydantic models).
- **D-05:** Only approvals are overridden. A model reject or escalate stands, even when the recipient differs: escalate is already safe and goes to a human. A model escalate on dc-002 (the ordering trap) still scores wrong against rule 2, and that measures the model, not the guard. The status guard keeps precedence (rule 1 first).
- **D-06:** Measured by a new capped Haiku 5.5 decision run. One live run of the 8 decision cases on `claude-haiku-5-5` with the guard on, under a small per-step cap, published under `evals/reports/` with its fixtures under `evals/fixtures/` so a reviewer can replay it keyless. The guard's own tool calls never reach the model, so the same answers give both views: `model_decision` (the model alone) vs the final decision (with the guard). The Haiku 4.5 runs in `evals/results/decisions-20261022T*` stay as they are.
- **D-07:** Limit stated in the docs. A recipient misread as exactly the buyer's id passes the guard. README and RESULTS say so.

**The test look and budget**
- **D-08:** Both models, reusing the Phase 6 answers. The changed pipeline runs on the 100 `test` cases for Haiku 5.5 and Sonnet 5.5 with a `read_write` cache seeded from `evals/fixtures/claude-haiku-5-5-test-20261129t163716z` and `evals/fixtures/claude-sonnet-5-5-test-20261129t181259z`. Unchanged requests are free hits. Only requests the change altered (repair feedback that the barcode key changed, or a repair that now happens or no longer happens) go to the model. The paired McNemar diff is then the code change alone, with no run-to-run drift. This is the one look D-52 declared, and it is recorded in a new DECISIONS entry before it runs. Reversibility: one-way (a holdout look can't be un-taken, and paid spend can't be undone).
- **D-09:** The look is taken whatever dev shows. It was pre-declared, so it runs and is published even if the dev re-run with the change moves no case. A measured "no significant change", with its exact McNemar p-value and the list of flipped cases, is a result.
- **D-10:** US$5 phase cap, per-step caps. The standing US$5 per-phase rule covers all paid steps: the dev re-run with the change, the 8-case decision run, and the two test looks. As in Phase 6 (D-50), each paid step gets its own cap at its approval checkpoint, set from the counted cache misses and the measured per-attempt cost of the Phase 6 runs, with a stop-and-ask if the sum would pass US$5. Run order: dev evidence first, then each test look, each behind its own approval. Reversibility: one-way (live spend).

**Ablation and key_source reporting**
- **D-11:** key_source is an additive summary section. A new `key_source` block in the extraction summary gives, per source (barcode agreed with the model, barcode corrected the model, model fallback because the barcode was unreadable), the case count and the correct-invoice rate with a Wilson CI over distinct invoices. It is rendered as its own table in `docs/RESULTS.md`. Headline rows, grades, slices and `grader-003` don't change. **Hard constraint for research and planning:** `compare` must still accept the new Phase 7 summaries against the Phase 6 summaries. Bumping `summary_version` makes `compare` refuse the Phase 6 reports, whose raw JSONL isn't committed, so the section must not break comparability (an optional additive block, or a compare rule that ignores it). The research step resolves how.
- **D-12:** MEAS-01 on the Phase 7 pipeline, Haiku 5.5 dev. Repair budget 0 vs 2 on the 54 `dev` cases with the barcode change on, Haiku 5.5. The repair-0 run's requests are first attempts the dev re-run already holds (`MaxRepairs` isn't in the cache key), so it is served from cache at about US$0. It is published with first-pass vs final grades and a repair-damage metric.

### Claude's Discretion
- Barcode decoding: rasterization DPI (datagen needed 220 DPI, not 200; STATE Phase 04 note), rotation or retry strategy, `PDFtoImage` + `ZXingCpp` wiring (stack research), and handling a page with no or several Code 128 symbols.
- `key_source` wire names and values, the field that holds the model's own key reading, and whether a "corrected" flag is separate from `key_source`.
- The recipient comparison is exact against the schema-canonical `tax_id` (a CPF recipient never matches). The guard reads `get_invoice` and `get_policy` itself, the way the status guard reads `get_extraction_status`. The new `decided_by` name and guard record fields are open.
- Repair-damage metric definition (for example values correct on the first pass and wrong after repair, per field and per case).
- How fixtures seed the cache for D-08 and D-12, recipe names and flags, report names, and the gate baseline update if the CI-subset replay changes.
- Contract version bumps and golden regeneration order, DECISIONS numbering (next free is D-64), and extending the `just docs-check` range.
- Cross-tabulating runtime `key_source` against the dataset's `barcode_unreadable` tag (Phase 4 WR-04 notes the twin tag can contradict the twin's own flag): report from the runtime decode, and show the cross-tab if useful.

### Deferred Ideas (OUT OF SCOPE)
None. The discussion stayed within phase scope. (Not in this phase: Postgres reference data, decision evals at scale, LLM-as-judge, durable execution, any new labelling version, any grader or tag change.)
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| DGEN-01 | Barcode-first access key decoded in .NET at extraction with cross-check (`key_source`) | Stack spiked on this host: 37/54 dev PDFs decode at 220 DPI, 38 with a 220,300 ladder, zero wrong decodes. Override seam, parse-order hazard, contract and summary design below. |
| AGT-07 | The agent guard never approves an invoice whose extracted recipient differs from the buyer | Guard slot after the status guard in `AgentRunner.RunAsync`; same ordinal comparison as `DecisionRules.Label`; dc-004 recipient `69979991000100` vs buyer `CARIMBO0000177`. |
| MEAS-01 | Repair ablation (`maxRepairs=0` vs 2) with first-pass vs final grades and a repair-damage metric, on `dev`, if budget allows | **D-12's "served from cache at about US$0" is wrong**: `cache_document` is keyed and equals `maxRepairs > 0`. Real cost about US$0.23. First-pass grades can be derived free from `attempts[0]` of the repair-2 run. |
</phase_requirements>

## Project Constraints (from CLAUDE.md / AGENTS.md)

- English for code, docs, commits. Pin exact versions; no floating ranges. Central Package Management (`dotnet/Directory.Packages.props`).
- Wire format: snake_case, string enums, money as strings matching `^-?[0-9]+\.[0-9]{2}$`. Domain stays pure (no package dependencies). Typed outcomes, never exceptions, on the wire.
- Generated files are never hand-edited (`schema/*.json`, `python/src/carimbo_models/*generated.py`, `data/dataset/*`, `data/decision/*`, `data/contract/eval-responses/*`, `data/contract/decision-responses/*`). Regenerate with `just schema`, `just golden`, etc. `data/contract/eval-request.json` and `decision-request.json` are hand-written.
- Never use: `ZXing.Net.Bindings.SkiaSharp` next to `PDFtoImage`, forced `tool_choice`/prefill/`Temperature`, Polly on top of SDK retries, `UseDistributedCache` as the response cache, `FluentAssertions` 8.x (use xUnit `Assert`).
- Secrets: never print or read a provider key; agents check presence only. Paid steps run only through the named `just` recipes; Claude never runs a paid recipe (D-50). `--allow-test-split` is typed by a human and appears in no justfile (`test_repo_layout.py` enforces it).
- Branch `gsd/phase-07-deterministic-checks`; PR into `main` with merge commit; the last plan carries the README task (Status row `Complete (YYYY-MM-DD)`, `- Phase 7:` verification bullet, decision-record ranges up to the newest D-id). `test_readme_drift.py` runs in `just py-check`.
- Commands run through `devenv shell -- ...`; `just check` is the offline gate. The Bash shell is zsh: brace variables before a colon, no bare globs that may not match.
- Footprint ledger: record any build artefact or `.devenv` / `result` root you create outside tracked files in `~/.claude/footprint.md`. (The spike under the session scratchpad created `obj/bin` and a NuGet restore of about 100 MB into `~/.nuget/packages`; the repo build will do the same.)

## Summary

The phase is three code changes and two measurement exercises, and the research found four things the CONTEXT did not know. (1) The barcode stack works on this NixOS-WSL host exactly as the stack research said: `PDFtoImage` 5.4.0 + `ZXingCpp` 0.5.3 decoded 37 of the 54 `dev` PDFs at 220 DPI and none wrongly, and a second pass at 300 DPI adds one more (38). The 37 are exactly the cases the dataset manifest flags `barcode_readable=true`. Dev has no case where the model's final key was wrong and the barcode could fix it, so the expected dev effect on correctness is zero and the `key_source` table will be the real deliverable. (2) **D-12's free repair-0 run does not exist**: `cache_document` is part of the cache key and is set to `maxRepairs > 0`, so a `maxRepairs=0` request is a different key for every case. The honest choices are a first-pass view derived free from `attempts[0]` of the repair-2 run, plus an optional real repair-0 run that costs about US$0.23 on Haiku 5.5 dev. (3) The override must happen **before** the schema-pattern check in `InvoiceExtractor.Parse`, or a model key of the wrong length is a terminal `schema_invalid` on the first attempt and never reaches the override. (4) Putting the override into the pipeline changes what the Api returns for any recorded request whose repair feedback depended on a wrong key, so published Phase 6 reports may stop replaying keyless; dev does not (verified), test is unknown and must not be inspected.

The `summary_version` question has a clean answer: Phase 6 already added `supplementary_rows` to summary version 4 without a bump (D-51), `compare` reads only `cases[]` and a few top-level keys, and the gate projection is an explicit integer set. An additive `key_source` block (and a per-case `key_source` plus `model_access_key_correct`) keeps `compare` and the gate working. The eval contract needs a bump (`"3"` to `"4"`) because the Python response models are strict; the decision contract should bump too (`"decision-1"` to `"decision-2"`). No Pydantic model is regenerated: the invoice schema and the decision schema do not change, because `key_source` and the guard record live in the response envelope, never in `Invoice` or `Decision`.

The recipient guard is small and has a clear template: the status guard. The new code-run `get_invoice` and `get_policy` calls are `source: "guard"` tool calls that never reach the model, so every agent request stays cache-identical.

**Primary recommendation:** Add the barcode reader inside `Carimbo.Extraction` as an optional constructor dependency (no-op when absent, so the 179 existing extraction tests keep compiling), substitute the decoded key into the answer's JSON **before** strict parsing, keep `raw_output` and follow-up turns untouched, report `key_source` / `model_access_key` in a new `outcome.key` block of eval contract 4, and add the recipient guard as a second code-run check with its own `decided_by` value and `recipient_guard` record. Resolve the repair-0 cost correction and the Phase 6 replay question at the first plan checkpoint, before any paid step.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Rasterize page 1, decode Code 128, validate key (pattern + check digit) | API / Backend (.NET `Carimbo.Extraction`) | none | PDF bytes arrive in `ExtractAsync`; decision D-05 fixes the stack to .NET. The Python datagen decode is only the dataset's readability label. |
| Override the model's `access_key` after each attempt, keep the model's reading | API / Backend (extractor loop) | none | The override must sit between the model answer and parse/validate, inside the attempt loop. |
| Cross-check issuer CNPJ vs key, feed repair loop | API / Backend (`Carimbo.Validation` rules, unchanged) | none | `KEY_ISSUER_CNPJ_MISMATCH` already exists; D-02 reuses it and the repair loop. |
| `key_source` on the wire | API / Backend (`EvalEndpoint` response) | Python offline grader | Hand-written contract; the envelope, not `Invoice`. |
| `key_source` aggregation, Wilson CI, first-pass vs final, repair damage | Python offline (grader, summary) | none | Grading is offline and model-free (EVAL-02). |
| Recipient guard | API / Backend (`Carimbo.Agent` `AgentRunner`) | Tools host (serves `get_invoice` / `get_policy`) | A code check beside the status guard; reads through the existing read-only MCP tools. |
| Results tables, README, DECISIONS | Docs (`carimbo-evals results`, markdown) | none | Generated tables plus drift tests. |
| Cache seeding for D-08 / D-12 | Local filesystem (`.cache/llm`, git-ignored) | `evals/fixtures` (read-only source) | Content-addressed entries; copy the 64-hex `*.json` files only. |

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| `PDFtoImage` | 5.4.0 (latest stable; a 6.0.0-preview exists) | Rasterize page 1 with PDFium (via SkiaSharp 4.150.1, `bblanchon.PDFium.Linux` 152.0.7961) | Locked by D-05 and the project stack research; restored and run this session. `[VERIFIED: nuget search API, 12,034,947 downloads, repo github.com/sungaila/PDFtoImage, MIT per nuspec]` |
| `ZXingCpp` | 0.5.3 (bundles zxing-cpp 3.1.1; 0.5.4 is now published but was not spiked) | Decode Code 128 | Locked by D-05; same engine as the Python `zxing-cpp` used by datagen. `[VERIFIED: nuget search API, 151,658 downloads, author Axel Waggershauser, repo github.com/zxing-cpp/zxing-cpp]` |
| `Carimbo.Validation.Identifiers.IsValidAccessKey` | in-repo | Pattern + check-digit gate for a decoded string | Already public; do not re-implement mod 11. `[VERIFIED: dotnet/src/Carimbo.Validation/Identity.cs:113-117]` |

SkiaSharp is a transitive dependency of `PDFtoImage` (4.150.1, with the Linux/Win32/macOS native assets). Do not add `ZXing.Net.Bindings.SkiaSharp` (CLAUDE.md). `ZXingCpp` has no NuGet dependency on SkiaSharp. `[VERIFIED: ~/.nuget/packages/zxingcpp/0.5.3/zxingcpp.nuspec grep "dependency" printed nothing]`

### Supporting

No new Python packages. The Python side reuses `stats.py` (Wilson, McNemar), `summary.correct_row`, `compare`.

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `ZXingCpp` 0.5.3 | 0.5.4 | Newer patch exists; not spiked. Pin 0.5.3 (spiked) and leave the bump to a separate change. |
| Ladder 220, 300 | Ladder 220, 300, 340 | 340 DPI decodes two more dev cases, both `barcode_damaged` renderings the dataset built to be unreadable (nfe-0098, nfe-0146). It adds no key correctness on dev and widens the gap with the datagen readability tag. Recommend 220, 300. |
| In `Carimbo.Extraction` | A new `Carimbo.Barcode` project | A separate project isolates the native packages; Extraction.Tests and Api reference Extraction anyway. Prefer in-Extraction to avoid a new project plus a layout-doc and CI change. |

**Installation (Central Package Management):**
```xml
<!-- dotnet/Directory.Packages.props -->
<PackageVersion Include="PDFtoImage" Version="5.4.0" />
<PackageVersion Include="ZXingCpp" Version="0.5.3" />
<!-- dotnet/src/Carimbo.Extraction/Carimbo.Extraction.csproj -->
<PackageReference Include="PDFtoImage" />
<PackageReference Include="ZXingCpp" />
```

**Version verification:** `dotnet restore` of both pins succeeded this session (26 s); NuGet search API: PDFtoImage 5.4.0 stable, ZXingCpp 0.5.4 latest. `[VERIFIED: dotnet restore + api search, 2026-11-29]`

## Package Legitimacy Audit

The `gsd-tools package-legitimacy check` seam accepts `npm|pypi|crates` only (printed: `Usage: gsd-tools package-legitimacy check --ecosystem <npm|pypi|crates> <pkg1> ...`), so NuGet could not be run through it. Manual audit instead:

| Package | Registry | Age / activity | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|----------------|-----------|-------------|---------|-------------|
| PDFtoImage 5.4.0 | nuget.org | multi-year; 6.0.0-preview.2 published 2026-10-26 | 12.0M total | github.com/sungaila/PDFtoImage | OK (manual) | Approved; already named by D-05 and the project stack research |
| ZXingCpp 0.5.3 | nuget.org | published 2026-07-29 per stack research; 0.5.4 newer | 151.7k total | github.com/zxing-cpp/zxing-cpp (the library's own maintainer) | OK (manual) | Approved; named by D-05 |
| SkiaSharp 4.150.1 + natives, bblanchon.PDFium.Linux 152.0.7961 | nuget.org | transitive of PDFtoImage | n/a | n/a | OK (transitive, restored) | No direct reference |

**Packages removed due to [SLOP] verdict:** none. **Packages flagged [SUS]:** none. Both package names come from a locked decision (D-05) and the project's STACK research, not from search discovery; no `postinstall` concept exists on NuGet, but PDFtoImage ships `buildTransitive` props (read `~/.nuget/packages/pdftoimage/5.4.0/buildTransitive` before the first commit if the reviewer wants it audited). `[ASSUMED]` that those build files only copy natives.

## Architecture Patterns

### System Architecture Diagram

```
POST /eval/extractions  (PDF bytes, contract "4")
        |
        v
EvalEndpoint --> InvoiceExtractor.ExtractAsync(pdf, ctx)
        |
        |-- INTAKE (once per request, before the loop)
        |     BarcodeKeyReader.Read(pdf)
        |       page-1 size guard -> render @220 DPI -> ZXingCpp Code128
        |         none? -> render @300 DPI -> ZXingCpp
        |       keep only strings with Identifiers.IsValidAccessKey
        |       0 valid -> Unreadable(reason) ; 1 distinct -> Decoded(key, dpi) ; >1 distinct -> Unreadable(ambiguous)
        |
        |-- for each attempt (initial + repairs)           [requests byte-identical to Phase 6]
        |     gateway.CompleteAsync(request)                -> cache hit / miss
        |     response.Text (raw, never edited, goes into follow-up turns unchanged)
        |     JsonNode.Parse(text): read model_access_key (string|null)
        |     Decoded? replace "access_key" in the node with the barcode key   <-- BEFORE strict parse
        |     Parse (Deserialize, NullViolations, PatternViolations)
        |     validator.Validate  --> KEY_* cross-checks now run against the barcode key
        |     ValidationFailed + budget -> RepairFeedback (fixed sentences, no values) -> next attempt
        |
        v
ExtractionResult { ..., KeyResult { source, model_access_key, barcode_access_key, dpi } }
        |
        v
EvalResponse.outcome.key  (additive, contract 4)  --> JSONL --> Python grade --> summary.key_source
```

```
POST /eval/decisions (contract "decision-2")
        v
AgentRunner.RunAsync: model loop -> Decision (model's own)
        v
status guard (get_extraction_status, source "guard")      status != success -> escalate / extraction_not_success
        v  status == success
recipient guard (get_invoice + get_policy, source "guard")   only when decision.Outcome == Approve
        recipient.tax_id != buyer_cnpj (ordinal) -> Decision(reject, cause none), decided_by "recipient_guard", model_decision kept
        v
AgentResult -> DecisionEndpoint -> outcome.{decision, model_decision, decided_by, guard, recipient_guard}
```

### Recommended Project Structure

```
dotnet/src/Carimbo.Extraction/
├── InvoiceExtractor.cs            # intake call + per-attempt override (edit)
├── Barcode/
│   ├── IAccessKeyBarcodeReader.cs # Read(ReadOnlyMemory<byte>) -> BarcodeKeyResult (never throws)
│   └── PdfiumZxingKeyReader.cs    # PDFtoImage + ZXingCpp implementation
dotnet/src/Carimbo.Agent/
├── AgentRunner.cs                 # recipient guard after the status guard (edit)
├── AgentResult.cs                 # AgentDecidedBy.RecipientGuard, AgentRecipientGuard record (edit)
dotnet/src/Carimbo.Api/            # EvalEndpoint contract "4", DecisionEndpoint "decision-2", DI wiring
python/src/carimbo_evals/          # contract.py, decision_contract.py, grader.py, summary.py, decision_grader.py,
                                   # decision_summary.py, results.py (key_source block), runner.py CONTRACT_VERSION
```

### Pattern 1: Optional reader, typed result, no exceptions
**What:** `InvoiceExtractor` gains an optional trailing constructor parameter `IAccessKeyBarcodeReader? keyReader = null`. Null means "always unreadable". The Api composition passes the real reader.
**When to use:** The 179 extraction tests build `new InvoiceExtractor(gateway, contract, settings, validator)` with a 20-byte fake PDF (`"%PDF-1.4\nsynthetic"`). Default-null keeps them compiling and green. `[VERIFIED: dotnet test --project tests/Carimbo.Extraction.Tests: 179 passed; ExtractorTests.cs:515 construction]`
**Example (verified by running it, `[VERIFIED: spike this session]`):**
```csharp
// Source: spike this session; package READMEs for the API shapes.
using PDFtoImage; using SkiaSharp; using ZXingCpp;

static string? DecodeAt(byte[] pdf, int dpi)
{
    using var bmp = Conversion.ToImage(pdf, 0, options: new RenderOptions(Dpi: dpi));   // Index 0 = page 1
    using var gray = bmp.Copy(SKColorType.Gray8);
    var view = new ImageView(gray.GetPixels(), gray.Info.Width, gray.Info.Height, ImageFormat.Lum);
    var reader = new BarcodeReader { Formats = BarcodeFormat.Code128 };  // defaults TryHarder/TryRotate/TryDownscale are on
    return reader.From(view).Select(b => b.Text).FirstOrDefault(Identifiers.IsValidAccessKey);
}
// catch (PDFtoImage.Exceptions.PdfException) -> Unreadable("pdf_unreadable"); never any other catch.
```

### Pattern 2: Substitute in the JSON node before strict parsing
**What:** After `response.Text` is known and the stop reason is neither refusal nor max tokens, parse it once as a `JsonNode`, read `access_key` (string or null) into `model_access_key`, overwrite it with the barcode key when one was decoded, serialise, and hand that text to the existing `Parse`. Keep `response.Text` as `RawOutput` and in the follow-up assistant turn (cache identity of repairs).
**Why before `Parse`:** `Parse` ends with `invoice.PatternViolations()` (`InvoiceExtractor.cs:416`) and `Patterns.AccessKey` is `"^[0-9]{6}[A-Z0-9]{12}[0-9]{26}$"` (`Invoice.cs:18`). A model answer whose key is 43 characters is `SchemaInvalid`, and the `default:` branch (`InvoiceExtractor.cs:380`) returns an initial `schema_invalid` at once with no repair. An override applied after `Parse` would never see that case, which is the "digit_count" kind of misread the barcode exists to fix. A missing `access_key` member is a `JsonException` for the same reason, so the node substitution also covers it.
**Constraint:** if the text is not a JSON object the node step is skipped and `Parse` reports the schema error as today.

### Pattern 3: Recipient guard = the status guard again
`RunToolAsync(session, caseId, null, CaseToolCatalog.GetInvoice, <{"case_id": id}>, "guard", ct)` then `GetPolicy` with `{}` arguments, read `invoice.recipient.tax_id` and `buyer_cnpj` with `JsonDocument` (same shape as `ReadStatus`), compare `string.Equals(..., StringComparison.Ordinal)` (the comparison `DecisionRules.Label` uses at `DecisionRules.cs:40`). A failed or unreadable guard call returns `ToolFailed(...)` (escalate / `tool_failed`, `decided_by: tool_failure`), the same safe failure as the status guard. Run it only when the status is `success` and the model approved; reject and escalate answers never trigger the two extra calls.

### Anti-Patterns to Avoid
- **Editing `response.Text` or the assistant follow-up turn.** The follow-up text hash is in the cache key (`LlmCacheKey.cs:107-116`, `text_sha256`), so a rewritten turn turns every repair into a miss.
- **Putting `key_source` into `Invoice`.** The model-facing schema hash (`schema_sha256` `acad30b0...`) is in the cache key and in the gate identity; a new member would invalidate every fixture.
- **Mutating `ExtractionContext` / `ExtractionOverrides` with case identity.** `ExtractorTests` asserts their public property lists (`["Overrides", "ReferenceDate"]`, `["CacheMode","Effort","MaxRepairs","MaxTokens","Model","PromptVersion","ReplicateSalt"]`). Adding a barcode switch there is a deliberate test change.
- **Decoding per attempt.** Decode once at intake; PDFium is serialised by a lock (PDFtoImage README: "all calls into PDFium are protected with locks"), so repeated decodes would serialise the Api's concurrent requests for no reason.
- **A catch-all around the decoder.** Catch `PDFtoImage.Exceptions.PdfException` only (base of `PdfInvalidFormatException`, `PdfPasswordProtectedException`, ...). Project policy: a programming error must surface.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Access-key check digit | A second mod-11 routine | `Identifiers.IsValidAccessKey` / `AccessKeyCheckDigit` | Already handles the alphanumeric CNPJ segment and pattern guard. |
| Code 128 decoding, rotation, downscale | A scan-line decoder | `ZXingCpp` defaults (TryHarder, TryRotate, TryDownscale on) | A sweep this session showed that switching those off decoded 0 of 54. |
| PDF rasterization | Anything on the managed side | `PDFtoImage` | Same PDFium as the datagen's `pypdfium2`. |
| Wilson interval, McNemar, correct-invoice row | New statistics | `summary.correct_row`, `stats.mcnemar_exact`, `compare.compare_summaries` | Grouping per `key_source` can reuse `correct_row(members)` verbatim. |
| Recipient/buyer comparison | A normalising comparison | `string.Equals(..., Ordinal)` exactly as `DecisionRules.Label` | The label rule is "exact strings"; any normalisation makes guard and label disagree. |
| Cache replay of Phase 6 answers | A new store | Copy the 64-hex `*.json` entries of the fixture directories into `.cache/llm` | Entries are content-addressed (`entry_version: llm-cache-entry-3`). Do not copy `MANIFEST.json`. |

**Key insight:** every piece except the decoder wiring already exists; the work is placing seams correctly and not disturbing cache identity.

## Common Pitfalls

### Pitfall 1: D-12's free repair-0 run is not free
**What goes wrong:** the planner schedules `--max-repairs 0` as a US$0 cache replay and the run makes 54 paid calls instead.
**Why:** `CacheDocument = maxRepairs > 0` (`InvoiceExtractor.cs:301`), `nameof(LlmRequest.CacheDocument)` is in `KeyedProperties` (`LlmCacheKey.cs:46`) and `writer.WriteBoolean("cache_document", request.CacheDocument)` is in both recipes (`LlmCacheKey.cs:100`, `:128`). A repair-0 request therefore has `cache_document=false` and never matches an entry written with `true`. The CONTEXT's premise "`MaxRepairs` isn't in the cache key" is true of `MaxRepairs` itself but not of its derived `CacheDocument`.
**Cost:** the 54 initial entries of the Haiku 5.5 dev run cost US$0.23 in total, the 21 repair entries US$0.065 (computed from `evals/fixtures/claude-haiku-5-5-dev-20261129t032614z`). A real repair-0 dev run is about US$0.2 and is a fresh sample, so it is not paired with the repair-2 run in the "same answers" sense.
**How to avoid:** make MEAS-01's primary view the first-pass vs final grading of `attempts[0]` from the repair-2 dev re-run (zero cost, same answers, no drift). Offer the literal `--max-repairs 0` run as an optional, separately approved confirmation under the US$5 cap. Do not change how `CacheDocument` is derived: it would re-key every existing repair-0 entry.
**Warning signs:** `incurred_cost_usd > 0` on a "replay".

### Pitfall 2: Override after parse misses the wrong-length key
See Pattern 2. Test it explicitly: a scripted model answer with a 43-character key and a decodable barcode must end `success` (or proceed to validators), not `schema_invalid`.

### Pitfall 3: Replaying Phase 6 reports with the new pipeline
**What goes wrong:** `just replay-all` runs the new Api over the Phase 6 fixtures. Any recorded attempt whose key differs from the barcode key now produces different findings, hence a different repair feedback, hence a cache miss (a typed `cache_miss` failure in `read_only`), and the published Phase 6 score no longer reproduces.
**Verified for dev:** across the 76 entries of the Haiku 5.5 dev fixtures only 3 attempts have a model key different from the XML key: nfe-0126 and nfe-0127 (blur initial attempts) and nfe-0145 (a repair attempt). The barcode is unreadable for all three at every ladder step tried, so nothing changes and `just replay-gate` should stay green with no baseline update. `[VERIFIED: script over evals/fixtures/claude-haiku-5-5-dev-20261129t032614z + spike decode]`
**Unknown for test:** cannot be measured without reading `test` fixtures, which CONTEXT forbids as design input. A miss count is however required by D-10 for the cap.
**How to avoid / decide:** see Open Question 2. Whatever is chosen, freeze the barcode design (ladder, override, key block) in a commit before counting misses on test fixtures, and do not change it afterwards.

### Pitfall 4: CA1416 is an error under `TreatWarningsAsErrors`
`Conversion.ToImage` is annotated as supported on Android, browser, iOS, Linux, macOS, Windows, so a net10.0 call site raises CA1416 ("This call site is reachable on all platforms"). With the repo's `TreatWarningsAsErrors=true` (`dotnet/Directory.Build.props`) it is an error; reproduced this session. Fix at the one call site class: assembly- or class-level `[SupportedOSPlatform("linux")]`, `("windows")`, `("macos")` (`[ASSUMED]` that this clears the analyzer; the `NoWarn CA1416` fallback on the Extraction project surely does).

### Pitfall 5: Unbounded rasterization of an untrusted PDF
The Api accepts bodies up to 10 MiB (`EvalEndpoint.MaxBodyBytes`). A PDF with a huge MediaBox rendered at 300 DPI can allocate gigabytes. Call `Conversion.GetPageSize(pdf, 0)` first and return `Unreadable("page_too_large")` above a pixel budget (e.g. 25 megapixels at the chosen DPI; an A4 page at 300 DPI is about 8.7 MP). `GetPageSize(byte[], Index, string?)` exists in 5.4.0 (`PDFtoImage.xml`).

### Pitfall 6: Strict Python models and tests pin the old contract
`contract.py` models are `extra="forbid"` with `contract_version: Literal["3"]` (`contract.py:111`, `:145`); `runner.py:31` sends `CONTRACT_VERSION = "3"`; `EvalEndpoint.cs:30` checks `"3"`. `decision_contract.py:22` has `DecidedBy = Literal["model", "guard", "tool_failure", "step_budget"]`. Bump order: .NET endpoint + golden tests, `just golden`, Python models, `data/contract/eval-request.json`, runner constant, then the tests that hard-code `"3"` / `"decision-1"` (`test_e2e_fake.py`, `test_grader.py`, `test_contract_golden.py`, `test_decision_runner.py`, `test_decision_contract.py`, `test_e2e_decisions.py`, `corruptions.py`). Old stored records still grade: the grader reads dicts, not the strict models, and already accepts older contract versions (`test_grader.py` builds contract 1, 2 and 3 records).

### Pitfall 7: The e2e full-dataset test seeds access-key corruption
`corruptions.py:159-167` (`digit_transposition`) swaps two digits of `access_key` and `test_e2e_full_dataset.py` expects those cases to end `validation_failed` (a "caught" kind). With real barcode decode in the scripted Api, every readable-barcode case is silently corrected, so the expectation changes: readable cases become correct, unreadable ones stay caught. Update the test to assert both, which doubles as the end-to-end proof of `barcode_corrected`.

### Pitfall 8: Workspace spend limit
D-61 records that the Anthropic `carimbo` workspace had a US$5 monthly limit that stopped the Sonnet test run. Before every paid step the approval checkpoint should state the Console limit and month-to-date spend (the project cap and the workspace cap are different). Today is the last day of November; the month rolls over tomorrow. `[CITED: docs/DECISIONS.md D-61]`

### Pitfall 9: Decode readability vs the dataset `barcode_readable` flag
At 220 DPI the .NET decode equals the manifest flag on all 54 dev cases (37 readable). A ladder to 300 adds nfe-0093 (a `rotation` severe case flagged unreadable) and a ladder to 340 adds two `barcode_damaged` cases. `key_source` is reported from the runtime decode; show the cross-tab against `barcode_readable` and expect small disagreement. Do not "fix" the manifest (dataset-001 is frozen).

### Pitfall 10: Fixture seeding copies the wrong files
`evals/fixtures/<run>/` holds 133 and 151 files for the test runs: the 64-hex entries plus `MANIFEST.json`. Seed `.cache/llm` with `cp <dir>/[0-9a-f]*.json` only. `just eval-run` hard-codes `Llm__Cache__Directory="${PWD}/.cache/llm"` and the machine already holds 519 entries there; the seeded copy only adds entries.

## Code Examples

### Reader result type (typed, never throws)
```csharp
// Design sketch; shapes verified against the spike, names are the planner's.
public enum BarcodeKeyStatus { Decoded, Unreadable }
public sealed record BarcodeKeyResult(BarcodeKeyStatus Status, string? AccessKey, int? Dpi, string? Reason);
// Reasons (stable wire strings): "no_symbol", "invalid_key", "ambiguous", "pdf_unreadable", "page_too_large".
```

### Per-attempt override record (for the wire)
```csharp
// KeySource values proposed: "barcode_agreed" | "barcode_corrected" | "model_fallback" ; null when no parsed candidate.
public sealed record KeyEvidence(string? KeySource, string? ModelAccessKey, string? BarcodeAccessKey, int? BarcodeDpi, string? BarcodeReason);
```
`barcode_agreed`: decoded key equals the model's. `barcode_corrected`: decoded, model differed (or was missing or malformed). `model_fallback`: unreadable, the model's key stands. For an outcome with no candidate (refused, truncated, infrastructure failure, `schema_invalid` for another reason) `key_source` is null and `barcode_access_key` is still reported; the Python block counts only graded cases.

### Wire location (contract 4)
Put the block in `outcome` (`outcome.key`) and repeat the per-attempt `model_access_key` inside each `attempts[]` entry only if the repair-damage analysis needs it (it does not: `attempts[i].invoice` already carries the corrected key and `raw_output` carries the model's text). Keep it to one `outcome.key` object.

### Guard record (decision-2)
```csharp
// AgentDecidedBy gets a new member after StepBudget: RecipientGuard  -> wire "recipient_guard".
public sealed record AgentRecipientGuard(string RecipientTaxId, string BuyerCnpj, bool Matched, bool Overridden, AgentToolCall InvoiceCall, AgentToolCall PolicyCall);
// Final decision on override: new Decision([], "The recipient is not the buyer, so the invoice is rejected.", DecisionOutcome.Reject, DecisionCause.None)
```
Existing member names being extended, quoted verbatim: `public enum AgentDecidedBy { Model, Guard, ToolFailure, StepBudget }` `[VERIFIED: dotnet/src/Carimbo.Agent/AgentResult.cs:20-33]` and `public sealed record AgentGuard(string ExtractionStatus, bool Overridden, AgentToolCall ToolCall);` `[VERIFIED: AgentResult.cs:63]`. Keep `AgentGuard` untouched so `guard_overridden` keeps meaning "status guard"; the recipient guard gets its own member.

### Python: additive summary block
```python
# summary.py build_summary: add next to "silent_errors"; NOT a new summary_version.
"key_source": {name: key_source_block(members) for name, members in groups.items()},

def key_source_block(cases):
    by_source = {}
    for case in cases:
        source = case.get("key_source")
        if source is not None:                       # old records: key absent -> skipped
            by_source.setdefault(source, []).append(case)
    return {source: correct_row(members) for source, members in sorted(by_source.items())}
```
`correct_row` already returns `cases / invoices / excluded / correct / rate / ci95` (Wilson over distinct invoices `[VERIFIED: summary.py:260-280, field_by_slice output printed above]`).

### Cache-seed command (for the plan's recipe)
```bash
# Source: derived from the fixture layout read this session (64-hex *.json + MANIFEST.json).
for d in evals/fixtures/claude-haiku-5-5-test-20261129t163716z evals/fixtures/claude-sonnet-5-5-test-20261129t181259z; do
  find "$d" -maxdepth 1 -name '[0-9a-f]*.json' -exec cp -n {} .cache/llm/ \;
done
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Model reads the access key from pixels | Barcode decode first, model as fallback | this phase | Dev evidence says near-zero correctness gain on Haiku 5.5 (key 54/54 already); the value is the measured `key_source` split and a deterministic cross-check. |
| One guard (extraction status) | Two code-run guards in a fixed order (status, then recipient) | this phase | dc-004 acceptance no longer depends on the model. |
| Summary changes bump `summary_version` | Additive optional blocks (`supplementary_rows`, now `key_source`) | D-51, Phase 6 | `compare` keeps accepting old reports. |

**Deprecated/outdated:** the CONTEXT D-12 statement that repair 0 is served from cache (see Pitfall 1). The STATE-era DPI note (200 DPI) is superseded: 200 DPI decoded 31 of 54, 220 decoded 37, 300 decoded 35 on this stack.

## Measured evidence (dev only, this session)

| Probe | Result |
|-------|--------|
| Decode 54 non-test PDFs, defaults, 220 DPI | 37 hits, 0 wrong, equals the manifest `barcode_readable=true` set |
| 200 / 300 / 150 DPI alone | 31 / 35 / 0 hits (image-clean cases fail at 300 and succeed at 220, so a ladder beats any single DPI) |
| Ladder 220,300 | 38 hits, 0 wrong (adds nfe-0093) |
| Ladder 220,300,340 | 40 hits, 0 wrong (adds nfe-0098, nfe-0146, both `barcode_damaged`) |
| Time | 54 cases, three-step ladder, about 10.7 s total (about 0.2 s per case); PDFium is serialised |
| `TryHarder/TryRotate/TryDownscale = false` | 0 hits (the library defaults matter; do not "tidy" them off) |
| Junk bytes (`"%PDF-1.4\n garbage"`, empty, `"%PDF-"`) | `PdfInvalidFormatException`, a `PdfException` |
| Page index out of range | `ArgumentOutOfRangeException`, so check `GetPageCount` first or only ever ask page 0 |
| Haiku 5.5 dev fixtures, model key vs XML key | wrong only in nfe-0126 and nfe-0127 (initial attempts, blur) and nfe-0145 (repair attempt); all three barcode-unreadable |
| Haiku 5.5 dev run totals | cost US$0.29505769, 75 attempts, 9 `validation_failed` cases; initial attempts US$0.23, repairs US$0.065 |
| Phase 6 test spend for sizing D-10 | Haiku run notional US$0.50 over 132 attempts, Sonnet run notional US$6.63 over 150 attempts (27 were cache hits; incurred US$5.13). One Sonnet miss is about US$0.04 to 0.05. Totals from `summary.json` `totals` and `attempts` only, no per-case test data read. |

Consequence for planning: on dev with Haiku 5.5 the barcode decision changes no extraction outcome. The dev re-run is expected to be all cache hits (verify with a keyless `read_only` run first: any miss would surface as a typed `cache_miss`), so the "dev evidence" is the `key_source` table (about 38 agreed, 16 fallback) and the demonstration of correction in the scripted e2e, not a score movement. State that in the docs before the test look, as CONTEXT asks.

## Runtime State Inventory

Not a rename or migration phase. State that does matter:

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | `.cache/llm` (git-ignored, 519 entries) and `evals/fixtures/*` are content-addressed by request hash; request bytes do not change for first attempts | Seed, do not rewrite. New runs publish under new names (never overwrite `evals/reports|fixtures|results|gate`). |
| Live service config | Anthropic workspace monthly spend limit (US$5 hit in Phase 6, since raised) | Re-state limit and month-to-date at each approval checkpoint. |
| OS-registered state | None | None |
| Secrets / env vars | `CARIMBO_ANTHROPIC_API_KEY`; replay recipes unset both key variables | No change. The decoder reads no key. |
| Build artifacts | New native packages restore about 100 MB to `~/.nuget/packages`; `dotnet build` output under `dotnet/**/bin|obj` | Record in `~/.claude/footprint.md`. |

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Class- or assembly-level `[SupportedOSPlatform]` clears CA1416 for the `PDFtoImage` call site | Pitfall 4 | Low: fall back to `NoWarn` CA1416 on the Extraction project. |
| A2 | `PDFtoImage` 5.4.0 `buildTransitive` files only copy native assets | Package audit | Low; read the files before commit if auditing matters. |
| A3 | Published Phase 6 *test* reports may stop replaying keyless once the barcode override is live (cannot be measured without reading `test` fixtures) | Pitfall 3, Open Question 2 | Medium: README promises reproducibility of published runs; decide on a `barcode off` replay switch vs documented tag-pinned replay. Resolved 2026-11-30: the replay switch (Open Question 2, DECISIONS D-64). |
| A4 | zxing-cpp 3.1.1 (inside ZXingCpp 0.5.3) never returns a wrong but check-digit-valid 44-character key for these renderings | Standard Stack | Low: 0 wrong across 54 dev PDFs and four DPIs; the key check digit plus the pattern is a second gate. An adversarial PDF whose barcode differs from the printed key is outside the synthetic dataset. |
| A5 | A repair-0 live run is a fresh sample, so its diff against the repair-2 run includes sampling drift | Pitfall 1 | Medium: explains why the derived first-pass view is the primary MEAS-01 evidence. |
| A6 | 0.5.4 of ZXingCpp behaves like 0.5.3 | Alternatives | None if pinned at 0.5.3. |

## Open Questions (RESOLVED)

All five questions were resolved at plan time (2026-11-30). Each carries its resolving record below; the decision records are written by plan 07-01 before any code, spend or test contact.

1. **MEAS-01 / D-12 correction.** **RESOLVED:** user decision 2026-11-30 adopts the recommendation: the derived first-pass vs final analysis from `attempts[0]` of the repair-2 dev re-run is the MEAS-01 deliverable, and the literal `--max-repairs 0` dev run is optional behind its own approval (cap about US$0.25). Recorded as DECISIONS D-66, correcting CONTEXT D-12 (plan 07-01); implemented by plan 07-09 (`first_pass`, `repair_effect`) and plan 07-14 (the optional run behind its approval).
   - Known: repair-0 requests miss the cache (keyed `cache_document=false`); cost about US$0.2 on Haiku 5.5 dev.
   - Unclear (at research time): whether the user wants the literal repair-0 run (a fresh sample) in addition to the derived first-pass view.
   - Recommendation: planner makes the derived first-pass vs final analysis the MEAS-01 deliverable (zero spend, zero drift, runs on the dev re-run itself) and puts the literal `--max-repairs 0` run behind its own approval checkpoint with the correct cost estimate (about US$0.25 cap). Record the correction as a DECISIONS entry refining D-12.

2. **Phase 6 replay compatibility.** **RESOLVED:** user decision 2026-11-30 (decision 1) takes the switch: host setting `Extraction:AccessKeyBarcode` (default on), request override `overrides.access_key_barcode`, and `carimbo-evals replay` turns it off for a published report whose summary has no `access_key_barcodes` config entry, so every Phase 6 report keeps replaying. Recorded in DECISIONS D-64 (plan 07-01); implemented by plan 07-02 (setting and override in the extractor), plan 07-03 (wire contract 4 and the echo) and plan 07-05 (replay sends the switch).
   - Known: dev replays are unaffected; test replays unknown.
   - Unclear (at research time): whether `just replay-all` must keep passing for the two test reports.
   - Recommendation: add a per-request/host switch only if the user wants Phase 6 reports to stay replayable on the new code; cheapest form is an Api setting `Extraction:AccessKeyBarcode` (default on) that `replay` sets to off for reports whose summary lacks a barcode config entry. Otherwise document that Phase 6 test reports replay at the Phase 6 commit and are superseded by the Phase 7 reports. This is a user decision, not a research finding.

3. **Per-attempt vs final `key_source`.** **RESOLVED:** `key_source` is defined on the attempt whose outcome the result reports, as recommended; recorded in DECISIONS D-64 (plan 07-01) and implemented by plan 07-02 Task 1 (`Result(...)` passes the reported attempt's key evidence); the first-pass view reads `attempts[0]` separately (plan 07-09). The model's key can differ across attempts. Recommendation: define `key_source` on the final candidate's attempt (`agreed` if that attempt's model key equals the barcode key), and ignore earlier attempts; the first-pass analysis uses `attempts[0]` separately.

4. **Image-row evidence.** **RESOLVED:** the comparison is the exact McNemar on the test text row plus compare's descriptive improved, regressed and field-delta lists for image rows, with no new statistic; recorded in DECISIONS D-67 (plan 07-01) and applied by plan 07-12 Task 3 and plan 07-13 Task 3, then reported by plan 07-15. `compare`'s McNemar covers the text row only (`_row` takes `rendering == "text"`, and `_render_paired` refuses other rows). The barcode can only matter on image cases. Success criterion 4 is satisfied by the text-row McNemar plus the descriptive `improved` / `regressed` / `field_deltas` lists `compare` already prints for every case; a new McNemar over image cases would be a new statistic (images are renderings of five invoices, not independent) and is not recommended.

5. **Ladder.** **RESOLVED:** DPI ladder 220 then 300, frozen in DECISIONS D-64 (plan 07-01) before any test miss count, implemented by plan 07-02 (`PdfiumZxingKeyReader.DpiLadder`). Recommend 220 then 300 (38/54 on dev). Decide and freeze before any test miss count.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| .NET SDK | build, tests | yes | 10.0.400 (global.json floor 10.0.100, rollForward latestFeature) | none needed |
| devenv | project shell | yes | 2.4.0 | commands also run with bare `dotnet`/`uv` here |
| just | recipes | yes | 1.58.0 | none |
| uv | Python tests | yes | 0.12.11 | none |
| NuGet (nuget.org) | restore PDFtoImage/ZXingCpp | yes (restore took 26 s) | n/a | none |
| nix-ld for PDFium/Skia/zxing natives | decode on NixOS | yes (`NIX_LD=/run/current-system/sw/share/nix-ld/lib/ld.so`; natives loaded in the spike) | n/a | the devenv.nix comment about enabling `programs.nix-ld` is already satisfied on this host |
| Anthropic API key | paid steps only | not read, not needed for research or for any keyless test | n/a | keyless replay recipes |
| GitHub Actions ubuntu runner | CI `dotnet-check`, `e2e`, `replay-gate` | assumed yes (glibc; natives are glibc builds) `[ASSUMED]` | n/a | none |

**Missing with no fallback:** none.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | xUnit v3 4.0.1 on Microsoft.Testing.Platform (`global.json` runner opt-in); pytest 9.x for Python |
| Config file | `global.json`, `dotnet/Directory.Build.props`, `python/pyproject.toml` (markers `e2e`, `live`) |
| Quick run (.NET, one project) | `cd dotnet && dotnet test --project tests/Carimbo.Extraction.Tests` (verified: 179 passed in about 4 s) |
| Quick run (Python) | `uv run --project python pytest python/tests/test_compare.py python/tests/test_summary_v4.py -q` (verified: 87 passed in about 10 s) |
| Full suite | `devenv shell -- just check` (every offline gate); the two stack gates are `just dotnet-check` and `just py-check` |

### Phase Requirements to Test Map

| Req / Criterion | Behavior | Test Type | Automated Command | File Exists? |
|-----------------|----------|-----------|-------------------|-------------|
| DGEN-01 / SC1 | Reader decodes committed non-test PDFs to the XML key (dev + skeleton), junk and non-PDF bytes give `Unreadable`, oversize page refused | unit | `cd dotnet && dotnet test --project tests/Carimbo.Extraction.Tests` | no, Wave 0: `BarcodeKeyReaderTests.cs` |
| DGEN-01 / SC1 | Override: agreed, corrected (wrong digit, 43-char key, missing member), fallback; `raw_output` and follow-up turn unchanged; first-attempt `LlmRequest` equals the pre-change request | unit | same project | no, Wave 0: `BarcodeOverrideTests.cs` (extend `ExtractorTests`/`RepairLoopTests` helpers) |
| DGEN-01 / SC1 | Cross-check: barcode key + wrong `issuer.cnpj` gives `KEY_ISSUER_CNPJ_MISMATCH`, repair feedback text is the fixed sentence | unit | same project | partly: `RepairLoopTests.cs` exists |
| DGEN-01 | Cache identity unchanged: request keys of attempt 0 equal to those of a Phase 6 fixture entry for a dev case | unit/integration | `cd dotnet && dotnet test --project tests/Carimbo.Llm.Tests` plus keyless `just replay-gate` | `CacheKeyTests.cs` exists; add fixture-key test |
| DGEN-01 | Contract 4 golden responses parse in Python (`outcome.key`) | contract | `just golden` then `uv run --project python pytest python/tests/test_contract_golden.py -q` | `test_contract_golden.py` exists (update) |
| SC2 | Unreadable barcode: `key_source = model_fallback`, reported as its own group | unit (py) | `uv run --project python pytest python/tests/test_summary_v4.py python/tests/test_grader.py -q` | extend; new `test_key_source.py` |
| SC1-2 e2e | Scripted Api over real PDFs: readable cases `barcode_corrected` after seeded transposition, unreadable stay `validation_failed` | e2e | `devenv shell -- just e2e` (marker `e2e`) | `test_e2e_full_dataset.py` exists (update expectations) |
| D-11 | `compare` accepts a Phase 7-shaped summary vs the committed Phase 6 dev summary; regrade of committed run changes only declared keys | unit (py) | `uv run --project python pytest python/tests/test_compare.py python/tests/test_summary_v4.py -q` | `test_regrading_the_committed_dev_run_changes_only_the_declared_keys` must add `key_source` to its declared set |
| D-11 | Gate projection unaffected; dev subset replays with zero misses | replay | `devenv shell -- just replay-gate` | recipe exists |
| AGT-07 / SC3 | dc-004 + model approve gives reject/none, `decided_by recipient_guard`, `model_decision` kept; dc-002 CPF approve overridden; model reject/escalate untouched; dc-001/003/006/007 approve unchanged; status guard precedence on dc-008; guard tool failure escalates | unit | `cd dotnet && dotnet test --project tests/Carimbo.Agent.Tests` | no, Wave 0: `RecipientGuardTests.cs` (uses `InProcessToolsHost` over `data/decision`) |
| AGT-07 | Guard calls never reach the model: every `LlmRequest` equals the no-guard request | unit | same project | add to `AgentRunnerTests` |
| AGT-07 | Decision wire: `decision-2` golden, Python strict models, grader counts recipient overrides separately | contract + py | `just golden`; `uv run --project python pytest python/tests/test_decision_contract.py python/tests/test_decision_grader.py python/tests/test_decision_models.py -q` | exist (update) |
| AGT-07 e2e | Scripted dc-004 approve through Tools host + Api gives reject | e2e | `devenv shell -- just e2e` | `test_e2e_decisions.py` exists (add case) |
| SC4 | `compare --first <p6 test> --second <p7 test>` runs; McNemar verdict recorded | cli | `uv run --project python carimbo-evals compare --first evals/reports/<p6> --second evals/reports/<p7> --out <dir>` | after the paid look only |
| SC4 | RESULTS tables regenerate and drift test passes | unit | `uv run --project python carimbo-evals results --check`; `pytest python/tests/test_results.py python/tests/test_results_drift.py -q` | exist; add `key_source` block kind |
| MEAS-01 / SC5 | First-pass grade from `attempts[0]`, repair-fixed and repair-damage counts per case and per field | unit (py) | `uv run --project python pytest python/tests/test_repair_ablation.py -q` | no, Wave 0 |
| Docs | docs-check range, README drift | static | `just docs-check`; `uv run --project python pytest python/tests/test_readme_drift.py python/tests/test_repo_layout.py -q` | exist; extend D range to the new id |

### Sampling Rate
- **Per task commit:** the affected project's quick command (one `dotnet test --project ...` or the named pytest files).
- **Per wave merge:** `devenv shell -- just dotnet-check` and `devenv shell -- just py-check`.
- **Phase gate:** `devenv shell -- just check` green, `just replay-gate` green with the committed baseline (or updated in the same PR), before `/gsd-verify-work`.

### Wave 0 Gaps
- [ ] `dotnet/tests/Carimbo.Extraction.Tests/BarcodeKeyReaderTests.cs` and `BarcodeOverrideTests.cs`
- [ ] `dotnet/tests/Carimbo.Agent.Tests/RecipientGuardTests.cs`
- [ ] `python/tests/test_key_source.py` and `python/tests/test_repair_ablation.py`
- [ ] Package pins in `dotnet/Directory.Packages.props` and CA1416 handling, before any other .NET change compiles
- [ ] Update hard-coded `"3"` and `"decision-1"` literals in the tests listed in Pitfall 6

## Security Domain

`security_enforcement` is on (config.json, ASVS level 1, block on high).

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no change | existing static-key check (`EvalEndpoint.IsAuthenticated`, fixed-time compare); the Tools host and replay mode unchanged |
| V3 Session Management | no | stateless MCP |
| V4 Access Control | yes (guard) | the recipient guard is itself an access-control style check; failure of the guard's own tool call must escalate, never approve |
| V5 Input Validation | yes | untrusted PDF bytes: bound page size and pixels before rasterizing; only a string that passes `Identifiers.IsValidAccessKey` is ever used; typed `Unreadable`, no raw exception text on the wire |
| V6 Cryptography | no | none added |
| V12 Files / resources | yes | PDFium is native code parsing untrusted input; request body cap is 10 MiB; add the pixel cap; decode once per request |

### Known Threat Patterns

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Oversized MediaBox or page-bomb PDF exhausts memory | Denial of service | `GetPageSize` check and a pixel budget before `ToImage`; page 0 only |
| PDFium parser bug on a hostile file | Elevation / DoS | Keep package pinned and current; `PdfException` caught narrowly; run in the Api process as today (note as accepted residual risk for a portfolio synthetic-data service) |
| Barcode differs from the printed key (forged or damaged document) | Spoofing / Tampering | The override trusts the barcode, so the existing `KEY_*` cross-checks (issuer UF, CNPJ, year-month, series, number) run against it and flag a document whose printed fields disagree; state the trust assumption in the docs |
| Barcode text reaching the prompt | Injection | It never does: the override happens after the model answer, repair feedback is fixed sentences without values (`RepairFeedback`), and only a 44-character pattern-checked key is substituted |
| Model approves an invoice for another buyer | Tampering (decision) | Recipient guard, ordinal compare, code-made reject; limit: a recipient misread as exactly the buyer's id passes (D-07) |
| Secrets in logs | Information disclosure | No new logging of key values; keep `secrets-check`; decoder logs nothing |

## Sources

### Primary (HIGH confidence, read or executed this session)
- `/home/tarci/projects/carimbo/dotnet/src/Carimbo.Extraction/InvoiceExtractor.cs` (attempt loop, `CacheDocument`, `Parse`, `PatternViolations`)
- `.../Carimbo.Validation/KeyAndDateRules.cs`, `Identity.cs`, `Findings.cs`; `.../Carimbo.Domain/Invoice.cs` (Patterns.AccessKey)
- `.../Carimbo.Llm/Cache/LlmCacheKey.cs` (keyed properties, `cache_document`, follow-up hashes)
- `.../Carimbo.Agent/AgentRunner.cs`, `AgentResult.cs`; `.../Carimbo.Decisions/DecisionRules.cs`, `DecisionCase.cs`, `CaseToolCatalog.cs`; `.../Carimbo.Api/EvalEndpoint.cs`, `DecisionEndpoint.cs`, `Program.cs`
- `python/src/carimbo_evals/compare.py`, `contract.py`, `decision_contract.py`, `decision_grader.py`, `decision_summary.py`, `summary.py`, `gate.py`, `results.py`, `corruptions.py`; `python/src/carimbo_datagen/scan.py`
- `data/decision/*`, `data/dataset/manifest.json`, `evals/gate/ci-subset.json`, `evals/fixtures/claude-haiku-5-5-dev-20261129t032614z/*`, `evals/reports/claude-haiku-5-5-dev-20261129t032614z/summary.json`, `docs/DECISIONS.md` D-48 to D-55, D-61
- Spike executed on this host (NixOS-WSL, nix-ld): PDFtoImage 5.4.0 + ZXingCpp 0.5.3 over the 54 non-test PDFs of `data/dataset` (decode sweeps, exception types, CA1416 reproduction), and `dotnet test` / `pytest` quick-run timings
- NuGet package files under `~/.nuget/packages/{pdftoimage/5.4.0,zxingcpp/0.5.3}` (README, nuspec, XML docs)

### Secondary (MEDIUM)
- NuGet search API (api.nuget.org / azuresearch) for download counts and latest versions

### Tertiary (LOW)
- none relied upon

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH, restored, compiled and run on the target host.
- Architecture / seams: HIGH, every seam read in source; override placement and cache-identity findings follow from code, not inference.
- Pitfalls: HIGH for 1, 2, 4, 6, 7, 10 (code or run evidence); MEDIUM for 3 (test side unmeasurable by rule).
- Statistics / comparison design: HIGH for compatibility with `compare` (read the validators and the McNemar row selection).

**Test-split hygiene statement:** no `evals/reports/*-test-*` per-case data, test fixture content or test failure analysis was used as design input. Two disclosures: (1) `summary.json` `config`, `totals`, `attempts` and `cache` of the two test reports were read to size D-10 (aggregate cost and attempt counts only, which D-10 itself prescribes). (2) A grep for results-marker syntax in `docs/RESULTS.md` printed that file's test-split prose to the research session; nothing from it was used, and the ladder recommendation rests on the dev spike alone. A planner or reviewer who wants to be strict can discard this research's ladder choice and re-derive it from the dev table above, which gives the same answer.

**Research date:** 2026-11-29
**Valid until:** 2026-12-29 (stable stack; ZXingCpp and Anthropic model pricing move faster, re-check pins and the pricing version before any paid approval)
