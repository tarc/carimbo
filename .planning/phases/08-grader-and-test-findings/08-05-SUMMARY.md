---
phase: 08-grader-and-test-findings
plan: 05
subsystem: domain
tags: [system-text-json, wire-format, strict-parsing, enums, xunit]
status: complete

requires:
  - phase: 02
    provides: Wire.Options, the strict enum converter and the null-leaf and no-echo guard tests
provides:
  - "Wire.Options rejects a repeated JSON property (AllowDuplicateProperties = false)"
  - "Wire.EnumNames and StrictEnumJsonConverter.CreateConverter fail fast on [Flags] and aliased enums"
  - "an exact 28-leaf null walk and a no-echo assertion over the whole tax_id_kind spelling matrix"
affects: [08-08 ledgers (IN-05, IN-07, IN-08)]

actuals:
  tokens: 3500
  tasks: 2
  commits: 2

plan_head_before: 88fefd1f3bba75f59d99d675e3357158af3e255e
plan_head_after: d25db6dcf0737014f23cc21e503dd1047ea766a6

tech-stack:
  added: []
  patterns:
    - "validate a converter's target shape in CreateConverter, before Activator.CreateInstance, so the exception is not wrapped in TargetInvocationException"
    - "a shared TheoryData spelling matrix drives both the rejection and the no-echo Theories"

key-files:
  created: []
  modified:
    - dotnet/src/Carimbo.Domain/Wire.cs
    - dotnet/tests/Carimbo.Domain.Tests/DomainTests.cs
    - dotnet/tests/Carimbo.Extraction.Tests/BarcodeOverrideTests.cs
    - dotnet/tests/Carimbo.Validation.Tests/NeverThrowsTests.cs

key-decisions:
  - "Duplicate-property tests use two different valid wire names (cnpj, cpf), so only the duplicate rule can reject the text; an invalid spelling would be rejected by the enum converter anyway and the test would not pin the rule"
  - "The no-echo assertion excludes only the empty string and the text 0, measured by running the Theory with no exclusions"

requirements-completed: []

coverage:
  - id: D1
    description: "A repeated JSON property is rejected at the parse boundary and the extractor reports schema_invalid (IN-07)"
    requirement: "DEBT-13"
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Domain.Tests/DomainTests.cs#Strict_parsing_rejects_a_duplicate_property"
        status: pass
      - kind: unit
        ref: "dotnet/tests/Carimbo.Extraction.Tests/BarcodeOverrideTests.cs#A_duplicate_access_key_member_never_raises_out_of_the_extractor"
        status: pass
    human_judgment: false
  - id: D2
    description: "[Flags] and aliased enums throw InvalidOperationException from EnumNames and from the converter (IN-05)"
    requirement: "DEBT-13"
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Domain.Tests/DomainTests.cs#An_aliased_enum_fails_fast"
        status: pass
      - kind: unit
        ref: "dotnet/tests/Carimbo.Domain.Tests/DomainTests.cs#A_flags_enum_fails_fast"
        status: pass
    human_judgment: false
  - id: D3
    description: "The null-leaf walk asserts exactly 28 leaves and the no-echo test covers the spelling matrix (IN-08, Domain and Validation parts)"
    requirement: "DEBT-13"
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Validation.Tests/NeverThrowsTests.cs#Nulls_at_every_string_and_list_leaf_never_throw_and_yield_only_NULL_VALUE_at_exactly_that_path"
        status: pass
      - kind: unit
        ref: "dotnet/tests/Carimbo.Domain.Tests/DomainTests.cs#The_enum_parse_error_names_the_json_path_and_never_echoes_the_value"
        status: pass
    human_judgment: false
---

# Phase 8 Plan 05: the parse boundary rejects duplicate properties and unsupported enum shapes Summary

`Wire.Options` now refuses a repeated JSON property (`AllowDuplicateProperties = false`), `Wire.EnumNames` and the strict enum converter stop at once on `[Flags]` and aliased enums, and the null-leaf and no-echo guard tests lost their slack, with the exported schemas byte-identical to v1.0.

## Commits

| Task | Commit | What |
|------|--------|------|
| 1 (tracer) | `964e025` | IN-07: `AllowDuplicateProperties = false`, doc comment names repeated members, `Strict_parsing_rejects_a_duplicate_property` (both orders), duplicate top-level `access_key` in both orders, `SchemaInvalid` assertion in the extractor test |
| 2 | `d25db6d` | IN-05: `InvalidOperationException` guards in `EnumNames`, `_ = Wire.EnumNames(typeToConvert);` in `CreateConverter`, `An_aliased_enum_fails_fast`, `A_flags_enum_fails_fast`. IN-08: `Assert.Equal(28, checkedLeaves)` with derivation, shared `TaxIdKindSpellings` data and a no-echo Theory over it |

Plan 08-08 cites `964e025` for IN-07 and `d25db6d` for IN-05 and IN-08 (the Domain and Validation parts).

## Results

- Leaf count the null walk asserts: **28** (22 string leaves other than `Ie` plus 6 list positions); the run agreed with the derivation, so no deviation.
- No-echo exclusions, measured by running the Theory with no exclusions (exactly three cases failed): the empty string (a substring of every message) and the text `0`, bare or quoted (it matches the zero line number and byte position in the message). The other digit spellings (`1`, `7`, `-1`, quoted `1`) did not collide and are asserted.
- `just dotnet-check` passes (2442 tests, warnings as errors, format clean); `just schema-check` passes; `git diff v1.0 -- schema python/src/carimbo_models` is empty.
- The duplicate tests were mutation-checked: with `AllowDuplicateProperties = true` the Domain duplicate tests and the extractor `SchemaInvalid` assertion fail.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] First draft of the duplicate-property Theory did not pin the rule**
- **Found during:** Task 1 (mutation check)
- **Issue:** the draft repeated `tax_id_kind` with the invalid value `passport`, which the strict enum converter rejects whether or not duplicates are allowed, so the Theory passed with the rule switched off.
- **Fix:** both occurrences are now valid wire names (`cnpj` and `cpf`); only the duplicate rule can reject the text. Mutation check repeated and the tests now fail without the rule.
- **Files modified:** dotnet/tests/Carimbo.Domain.Tests/DomainTests.cs
- **Commit:** 964e025

**Total deviations:** 1 auto-fixed (a test written too weak, caught before commit). **Impact:** none on scope.

## Known Stubs

None.

## Threat Flags

None. T-08-10, T-08-11 and T-08-12 are mitigated as planned.

## Requirements

DEBT-13 is shared with plans 08-06, 08-08 and 08-09 and stays open; this plan did not tick it.

## Self-Check: PASSED

- Wire.cs, DomainTests.cs, BarcodeOverrideTests.cs and NeverThrowsTests.cs exist and carry the changes (acceptance greps: `AllowDuplicateProperties = false` 1, `FlagsAttribute` 1, `_ = Wire.EnumNames(typeToConvert);` 1, `Assert.Equal(28, checkedLeaves)` 1, `checkedLeaves >= 25` 0).
- Commits `964e025` and `d25db6d` are on gsd/phase-08-grader-and-test-findings; `git rev-list --count 88fefd1..HEAD` is 2.
