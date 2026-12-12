---
phase: 08-grader-and-test-findings
plan: 06
subsystem: api
tags: [startup-validation, prompt-pins, repair-feedback, xunit]
status: complete

requires:
  - phase: 02
    provides: ExtractionSettings, PromptCatalog, RepairFeedback and the prompt-pin and no-echo tests
provides:
  - "Api startup refuses an empty or whitespace Extraction:Model, naming the key (IN-04 Api half)"
  - "version-keyed PinnedPromptSha256 dictionary with a key-set completeness test (IN-02)"
  - "exact NULL_VALUE repair sentence pinned with no value echoed (IN-06)"
  - "tax_id_kind schema-invalid test covers the whole spelling matrix with a no-echo assertion (IN-08 extractor part)"
affects: [08-08 ledgers (IN-02, IN-04, IN-06, IN-08)]

actuals:
  tokens: 4000
  tasks: 2
  commits: 2

plan_head_before: 50facd88c7444f531ebb9baebc3a6c9dfccabd47
plan_head_after: b24b9b382865ea18480fb60ecabd1efeacd89676

tech-stack:
  added: []
  patterns:
    - "one pin dictionary keyed by prompt version, completeness checked as a set comparison against the catalog plus the repair version"

key-files:
  created: []
  modified:
    - dotnet/src/Carimbo.Api/Program.cs
    - dotnet/tests/Carimbo.Api.Tests/EvalEndpointTests.cs
    - dotnet/tests/Carimbo.Extraction.Tests/ExtractorTests.cs
    - dotnet/tests/Carimbo.Extraction.Tests/RepairLoopTests.cs

key-decisions:
  - "Only a non-blank check on Extraction:Model, no pricing-table check, because existing tests run unpriced models (RESEARCH A4)"
  - "The pin dictionary cannot stop an edited hash under an existing version (a test sees no history); the limit is stated in a comment and the edit is a one-line reviewable diff"

requirements-completed: []

coverage:
  - id: D1
    description: "A blank or whitespace Extraction:Model stops Api startup with a message naming the key; an absent key still starts (IN-04)"
    requirement: "DEBT-13"
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Api.Tests/EvalEndpointTests.cs#An_out_of_range_extraction_setting_stops_startup_naming_the_key"
        status: pass
    human_judgment: false
  - id: D2
    description: "Prompt pins are keyed by version and complete against the catalog plus the repair version (IN-02)"
    requirement: "DEBT-13"
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Extraction.Tests/ExtractorTests.cs#Every_prompt_version_has_exactly_one_pin"
        status: pass
      - kind: unit
        ref: "dotnet/tests/Carimbo.Extraction.Tests/ExtractorTests.cs#The_prompt_texts_are_pinned_to_their_versions"
        status: pass
    human_judgment: false
  - id: D3
    description: "The NULL_VALUE repair sentence is pinned exactly and echoes no value (IN-06)"
    requirement: "DEBT-13"
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Extraction.Tests/RepairLoopTests.cs#The_null_value_rule_has_its_fixed_sentence_and_echoes_no_value"
        status: pass
    human_judgment: false
  - id: D4
    description: "The extractor's tax_id_kind no-echo assertion covers the spelling matrix (IN-08 extractor part)"
    requirement: "DEBT-13"
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Extraction.Tests/ExtractorTests.cs#A_tax_id_kind_that_is_not_an_exact_wire_name_is_schema_invalid"
        status: pass
    human_judgment: false
---

# Phase 8 Plan 06: startup, prompt-pin and repair-feedback findings Summary

The Api now refuses to start with a blank `Extraction:Model`, the prompt pins are one version-keyed dictionary with a completeness test, the NULL_VALUE repair sentence is pinned, and the extractor's no-echo check covers the tax_id_kind spelling matrix, with PromptCatalog.cs, RepairFeedback.cs and every prompt hash byte-identical to v1.0.

## Commits

| Task | Commit | What |
|------|--------|------|
| 1 (tracer) | `37137fe` | IN-04 Api half: `Extraction:Model must not be blank.` check after the MaxTokens check; two `InlineData("Extraction:Model", ...)` rows (empty and whitespace) in the startup Theory |
| 2 | `b24b9b3` | IN-02: `PinnedPromptSha256` dictionary (`extract-002`, `extract-003`, `repair-001`, hashes unchanged), `Every_prompt_version_has_exactly_one_pin`, catalog test loops `PromptCatalog.Versions`. IN-06: `The_null_value_rule_has_its_fixed_sentence_and_echoes_no_value`. IN-08: eight `InlineData` spellings with a trimmed-text no-echo assertion |

Plan 08-08 cites `37137fe` for IN-04 and `b24b9b3` for IN-02, IN-06 and IN-08 (the extractor part).

## Results

- Tracer gate: the two new Theory rows failed before the Program.cs change (2 of 5 filtered cases) and the whole `EvalEndpointTests` class passed after it (212 tests).
- The no-echo assertion for string spellings uses `OrdinalIgnoreCase`, stricter than the plan's trimmed-text check; all seven string spellings passed, so no spelling needed an exclusion. The numeric `0` keeps only the path assertion (its error carries byte positions).
- `git diff --quiet v1.0 -- dotnet/src/Carimbo.Extraction/PromptCatalog.cs dotnet/src/Carimbo.Extraction/RepairFeedback.cs` exits 0, so prompts, hashes and repair cache keys did not move.
- `just dotnet-check` passes (2452 tests, warnings as errors, format clean).
- Acceptance greps: `Extraction:Model must not be blank` 1, `InlineData("Extraction:Model"` 2, `PinnedPromptSha256` 10, old `private const string PinnedExtractPromptSha256` 0, extract-003 hash 1, repair-001 hash 1, `RuleIds.NULL_VALUE` in RepairLoopTests 1.
- Not mutation-checked: the completeness test and the NULL_VALUE test were not run against a deliberately broken pin set or sentence.

## Deviations from Plan

None - plan executed exactly as written.

## Known Stubs

None.

## Threat Flags

None. T-08-13, T-08-14 and T-08-15 are mitigated as planned; T-08-14 keeps the stated residual (an edited hash value is visible only in review).

## Requirements

DEBT-13 is shared with plans 08-05, 08-08 and 08-09 and stays open; this plan did not tick it.

## Self-Check: PASSED

- Program.cs, EvalEndpointTests.cs, ExtractorTests.cs and RepairLoopTests.cs exist and carry the changes (greps above).
- Commits `37137fe` and `b24b9b3` are on gsd/phase-08-grader-and-test-findings; `git rev-list --count 50facd8..HEAD` is 2.
