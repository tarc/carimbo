---
phase: 07-deterministic-checks
plan: 02
subsystem: extraction
tags: [barcode, pdfium, zxing-cpp, access-key, key-source, repair-loop, cache-identity]

requires:
  - phase: 07-deterministic-checks
    provides: D-64 (barcode design, frozen), D-66 (cache_document stays keyed)
provides:
  - PdfiumZxingKeyReader (PDFtoImage 5.4.0 + ZXingCpp 0.5.3), ladder 220 then 300 DPI, 25,000,000-pixel budget, five typed reasons
  - IAccessKeyBarcodeReader, BarcodeKeyResult, BarcodeKeyStatus, BarcodeReasons, KeyEvidence, KeySources
  - InvoiceExtractor decodes once per request and substitutes the barcode key into each model answer before strict parsing
  - ExtractionSettings.AccessKeyBarcode, ExtractionOverrides.AccessKeyBarcode, ExtractionAttempt.Key, ExtractionResult.AccessKeyBarcode and .Key
affects: [07-03, 07-04, 07-05, 07-09, 07-12, 07-13]

actuals:
  tokens: 16000
  tasks: 3
  commits: 5

plan_head_before: 3cd3ba19348cd1b77a107622de61e6413f2259d1
plan_head_after: 45dba947c47d3a93c41f095e694be84007161f27

tech-stack:
  added: [PDFtoImage 5.4.0, ZXingCpp 0.5.3]
  patterns:
    - "Optional trailing constructor dependency (IAccessKeyBarcodeReader? keyReader = null) so existing call sites keep compiling"
    - "Substitute into the model JSON node before the strict parse; RawOutput and follow-up turns stay the model's own bytes"
    - "Internal decode-seam constructor, visible to the test assembly only, to produce reasons a real PDF cannot"

key-files:
  created:
    - dotnet/src/Carimbo.Extraction/Barcode/IAccessKeyBarcodeReader.cs
    - dotnet/src/Carimbo.Extraction/Barcode/PdfiumZxingKeyReader.cs
    - dotnet/src/Carimbo.Extraction/Barcode/KeyEvidence.cs
    - dotnet/tests/Carimbo.Extraction.Tests/BarcodeKeyReaderTests.cs
    - dotnet/tests/Carimbo.Extraction.Tests/BarcodeOverrideTests.cs
  modified:
    - dotnet/Directory.Packages.props
    - dotnet/src/Carimbo.Extraction/Carimbo.Extraction.csproj
    - dotnet/src/Carimbo.Extraction/InvoiceExtractor.cs
    - dotnet/tests/Carimbo.Extraction.Tests/Carimbo.Extraction.Tests.csproj
    - dotnet/tests/Carimbo.Extraction.Tests/ExtractorTests.cs

key-decisions:
  - "CA1416 is suppressed with a project-scoped NoWarn in Carimbo.Extraction: class-level SupportedOSPlatform propagates the warning to every caller (RESEARCH A1 disproved)"
  - "A duplicate access_key member raises ArgumentException from JsonNode (lazily, on first member access); it is caught narrowly and the answer goes to the strict parse unchanged with no key source"
  - "ModelAccessKey is recorded for barcode_agreed as well, so a reader can always see the model's own reading"

requirements-completed: [DGEN-01]

coverage:
  - id: D1
    description: "With the barcode on, a transposed model key on readable dev PDF nfe-0002 ends success with the XML key, key_source barcode_corrected, the model's key kept, Dpi 220, one gateway request"
    requirement: "DGEN-01"
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Extraction.Tests/BarcodeOverrideTests.cs#A_transposed_model_key_on_a_readable_dev_pdf_is_replaced_by_the_barcode_key"
        status: pass
    human_judgment: false
  - id: D2
    description: "Reader decodes every readable dev PDF to its XML key (37 at 220 DPI, 1 more at 300) and no dev or skeleton PDF decodes to another key"
    requirement: "DGEN-01"
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Extraction.Tests/BarcodeKeyReaderTests.cs#Every_dev_case_the_manifest_calls_readable_decodes_to_its_xml_key"
        status: pass
      - kind: unit
        ref: "dotnet/tests/Carimbo.Extraction.Tests/BarcodeKeyReaderTests.cs#No_dev_or_skeleton_pdf_decodes_to_a_key_other_than_its_xml_key"
        status: pass
    human_judgment: false
  - id: D3
    description: "Each of the five unreadable reasons is the Reason of a Read result; the reader never throws for document content"
    requirement: "DGEN-01"
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Extraction.Tests/BarcodeKeyReaderTests.cs (pdf_unreadable, page_too_large, no_symbol, invalid_key, ambiguous tests)"
        status: pass
    human_judgment: false
  - id: D4
    description: "A 43-character or missing model key succeeds because the key is substituted before strict parsing; an unreadable barcode falls back to the model's key with the reason recorded"
    requirement: "DGEN-01"
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Extraction.Tests/BarcodeOverrideTests.cs#A_43_character_model_key_succeeds_because_the_key_is_substituted_before_strict_parsing"
        status: pass
      - kind: unit
        ref: "dotnet/tests/Carimbo.Extraction.Tests/BarcodeOverrideTests.cs#An_unreadable_barcode_leaves_the_model_key_in_place_with_the_reason_recorded"
        status: pass
    human_judgment: false
  - id: D5
    description: "Cache identity: requests are equal with no reader, a reader and the switch off; RawOutput and follow-up assistant turns are the model's bytes; one Read per request"
    requirement: "DGEN-01"
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Extraction.Tests/BarcodeOverrideTests.cs#Every_request_is_equal_with_no_reader_with_a_reader_and_with_the_switch_off"
        status: pass
      - kind: unit
        ref: "dotnet/tests/Carimbo.Extraction.Tests/BarcodeOverrideTests.cs#Raw_output_and_the_follow_up_assistant_turns_are_the_model_text_byte_for_byte"
        status: pass
    human_judgment: false
  - id: D6
    description: "A correct barcode key with a wrong issuer.cnpj stays validation_failed with KEY_ISSUER_CNPJ_MISMATCH, the repair feedback is the unchanged fixed sentence and issuer.cnpj is never overwritten"
    requirement: "DGEN-01"
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Extraction.Tests/BarcodeOverrideTests.cs#A_correct_barcode_key_with_a_wrong_issuer_cnpj_is_validation_failed_and_the_cnpj_is_never_overwritten"
        status: pass
    human_judgment: false
  - id: D7
    description: "Whenever the barcode decodes, the invoice the extractor returns carries exactly the barcode key (invariant); the setting and request override switch behave as specified"
    requirement: "DGEN-01"
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Extraction.Tests/BarcodeOverrideTests.cs#Whenever_the_barcode_decodes_the_returned_invoice_carries_exactly_the_barcode_key"
        status: pass
      - kind: other
        ref: "devenv shell -- just dotnet-check (2346 tests passed)"
        status: pass
    human_judgment: false

duration: 10min
completed: 2026-11-30
status: complete
---

# Phase 7 Plan 02: the barcode key replaces a misread model key inside the extractor

**The extractor now decodes page 1 of the DANFE once per request (PDFium + zxing-cpp, 220 then 300 DPI), substitutes a check-digit-valid barcode key into each model answer before strict parsing while keeping the model's own reading, and leaves every request, raw output and follow-up turn byte-identical so Phase 6 cache hits survive.**

## Performance

- **Duration:** about 10 min (the start time was not captured at launch; taken from the 07-01 completion at 17:33Z)
- **Started:** 2026-11-30T17:33:00Z (approximate)
- **Completed:** 2026-11-30T17:43:18Z
- **Tasks:** 3
- **Files modified:** 10 (5 created, 5 modified)

## Accomplishments

- `PdfiumZxingKeyReader`: page count, page size and the 25,000,000-pixel budget are checked before every render (page index 0 only); `ChooseKey` decodes exactly one distinct valid key, calls more than one `ambiguous`, and moves down the ladder on none; only `PDFtoImage.Exceptions.PdfException` is caught; only the five fixed reason strings leave the reader.
- `InvoiceExtractor` substitutes the key in the model's JSON node before `Parse`, so a 43-character key or a missing `access_key` member ends success instead of `schema_invalid`. `KeySource` is `barcode_agreed`, `barcode_corrected` or `model_fallback`; `model_access_key` is always kept. `Result.Key` is the reported attempt's evidence, the spent schema-invalid branch included.
- The first-attempt `LlmRequest` (and every later one) is equal with no reader, a reader with the switch on, and the switch off; `CacheDocument = maxRepairs > 0` is untouched.
- Decode results over the committed dev cases: **37 decoded at 220 DPI, 1 more at 300 DPI (38 of 54)**; the 37 are exactly the manifest's `barcode_readable` cases; none of the 54 dev or 3 skeleton PDFs decoded to another key.
- `just dotnet-check`: build with warnings as errors, format, 2346 .NET tests, all green (extraction project 221: the 179 existing plus 14 reader tests and 28 override tests).

## Task Commits

1. **Task 1 (tracer): a transposed model key on dev PDF nfe-0002 comes back as the barcode key** - `fbc85f0` (feat)
2. **Task 2 (TDD): the reader's typed reasons and pixel budget** - RED `6b85c84` (test), GREEN `ca9e70d` (feat)
3. **Task 3 (TDD): substitution edge cases, the switch, the repair cross-check and cache identity** - RED `3336151` (test), GREEN `45dba94` (fix)

**Plan metadata:** the docs commit that follows this SUMMARY (STATE.md, ROADMAP.md).

## Package audit (acceptance record)

- **PDFtoImage `buildTransitive`:** the package ships a single file, `buildTransitive/net9.0-browser1.0/PDFtoImage.props`, which sets the property `PDFiumUseSystemLibjpeg` to `true` for the `net9.0-browser1.0` target only. It copies no native assets and runs no script; for net10.0 it does not apply. RESEARCH A2 is confirmed.
- **Resolved transitive packages** (`dotnet list ... --include-transitive`): SkiaSharp 4.150.1 and `SkiaSharp.NativeAssets.{Linux.NoDependencies,macOS,Win32}` 4.150.1; `bblanchon.PDFium.{Linux,macOS,Win32}` 152.0.7961. No `ZXing.Net.Bindings` package in `Directory.Packages.props` or `Carimbo.Extraction.csproj` (grep count 0 for both).

## Files Created/Modified

- `dotnet/src/Carimbo.Extraction/Barcode/IAccessKeyBarcodeReader.cs` - the reader interface, `BarcodeKeyResult`, `BarcodeKeyStatus`, `BarcodeReasons`.
- `dotnet/src/Carimbo.Extraction/Barcode/PdfiumZxingKeyReader.cs` - the PDFtoImage and ZXingCpp reader, `DpiLadder`, `MaxPixels`, `ChooseKey`, internal decode-seam constructor.
- `dotnet/src/Carimbo.Extraction/Barcode/KeyEvidence.cs` - `KeyEvidence` and `KeySources`.
- `dotnet/src/Carimbo.Extraction/InvoiceExtractor.cs` - settings and override switch, intake decode, `SubstituteKey`, `Key` on attempts and result.
- `dotnet/src/Carimbo.Extraction/Carimbo.Extraction.csproj`, `dotnet/Directory.Packages.props` - package pins, `InternalsVisibleTo`, project-scoped `NoWarn CA1416`.
- `dotnet/tests/Carimbo.Extraction.Tests/` - `BarcodeKeyReaderTests.cs`, `BarcodeOverrideTests.cs`, the `Carimbo.GroundTruth` reference, the updated pinned `ExtractionOverrides` list.

## Decisions Made

See `key-decisions`. The design itself is D-64 (plan 07-01).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Class-level SupportedOSPlatform does not clear CA1416; project-scoped NoWarn used**
- **Found during:** Task 1
- **Issue:** The planned attributes on `PdfiumZxingKeyReader` moved the CA1416 error to every caller (the tracer test failed to build). RESEARCH assumption A1 was wrong.
- **Fix:** Removed the attributes and added `<NoWarn>$(NoWarn);CA1416</NoWarn>` to `Carimbo.Extraction.csproj` only, with the XML comment the plan asked for (RESEARCH Pitfall 4). This is the plan's own named fallback.
- **Files modified:** `dotnet/src/Carimbo.Extraction/Carimbo.Extraction.csproj`, `dotnet/src/Carimbo.Extraction/Barcode/PdfiumZxingKeyReader.cs`
- **Verification:** `just dotnet-check` exits 0 with warnings as errors.
- **Committed in:** `fbc85f0`

**2. [Rule 1 - Bug] A duplicate `access_key` member raised ArgumentException out of ExtractAsync**
- **Found during:** Task 3 (the duplicate-member test, RED in `3336151`)
- **Issue:** .NET 10's `JsonNode.Parse` accepts the text but throws `ArgumentException` ("An item with the same key has already been added") on the first member access, which the narrow `JsonException` catch missed.
- **Fix:** Caught `ArgumentException` narrowly around the node handling; the answer goes to the strict parse unchanged with no key source claimed.
- **Files modified:** `dotnet/src/Carimbo.Extraction/InvoiceExtractor.cs`
- **Verification:** the duplicate-member test passes; the extraction project's 221 tests and `just dotnet-check` pass.
- **Committed in:** `45dba94`

---

**Total deviations:** 2 auto-fixed (1 blocking, 1 bug).
**Impact on plan:** Both necessary; no scope change. Small additions beyond the file list: a `TestRepo` path helper (internal, in `BarcodeOverrideTests.cs`) shared by both new test classes.

## TDD Gate Compliance

- **Task 2 RED (`6b85c84`):** with `ChooseKey` and the seam constructor as compile-only stubs, 10 of 14 target tests failed on their planned assertions (`ChooseKey` null, the reason mismatches `page_too_large` -> `no_symbol`, `invalid_key` and `ambiguous` -> `Decoded`) or with `PdfInvalidFormatException` for junk bytes (the planned behavior is "never throws"); the 4 that passed exercise the real decode already working from the tracer. `gsd_run check tdd-red-evidence` supports TAP, JUnit, swift-testing, unittest and `go test` reports, none of which the xUnit v3 Microsoft.Testing.Platform console output is, so no classifier verdict exists; the semantic assessment is the one above: every failure is the planned assertion on the planned behavior, no build, discovery or fixture failure.
- **Task 2 GREEN (`ca9e70d`):** all 14 pass.
- **Task 3 RED (`3336151`):** 27 of 28 tests were green on arrival because the tracer already implemented the substitution; this is expected, not a wrong test (each asserts a behavior the plan lists). The one RED is the duplicate-member test, which exposed the `ArgumentException` gap. **GREEN (`45dba94`)** fixes it. No REFACTOR commit.

## Issues Encountered

- `TestContext.Current.SendDiagnosticMessage` is not surfaced by `dotnet test` on Microsoft.Testing.Platform in this setup, so the per-DPI decode counts were read once from a temporary `Assert.Fail` message (reverted before commit): `decoded=38 readable=37 by=220:37,300:1`. The permanent test asserts at least 37 decoded and at least 37 readable.
- Plan 07-06 builds the same solution in wave 1; this run was sequential on the one working tree, so no concurrent build occurred.

## Known Stubs

None. (Task 2's stubs lived only in the RED commit `6b85c84` and are replaced in `ca9e70d`.)

## Threat Flags

None beyond the plan's register. T-07-03 (page budget before render), T-07-05 (KEY_* cross-checks run on the substituted key, tested), T-07-06 (requests, raw output and follow-up turns compared), T-07-07 (only the five reason strings leave the reader) and T-07-48 (the decode seam is `internal`, `InternalsVisibleTo` Carimbo.Extraction.Tests only) are mitigated and tested.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

Plan 07-03 can wire `PdfiumZxingKeyReader` into the Api composition and add the `key` block and `access_key_barcode` echo to eval contract 4; `ExtractionResult.Key` and `ExtractionResult.AccessKeyBarcode` are the values to serialize. The build footprint (about 4.1 GB of bin/obj, natives copied into every referencing project) is recorded in `~/.claude/footprint.md`.

## Self-Check: PASSED

- FOUND: all five created files and the five modified files on disk
- FOUND: commits fbc85f0, 6b85c84, ca9e70d, 3336151, 45dba94 on gsd/phase-07-deterministic-checks
- PASSED: acceptance greps (package pins 1/1, ZXing.Net.Bindings 0, `catch (Exception` 0, `PdfException` 1, `internal PdfiumZxingKeyReader(` 1, `InternalsVisibleTo` 1, five BarcodeReasons constants, `"AccessKeyBarcode", "CacheMode"` 1, `CacheDocument = maxRepairs > 0` 1), all three task verifies and `just dotnet-check`
