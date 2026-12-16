---
phase: 10-pipeline-findings
plan: 05
subsystem: validation
tags: [validator, repair, negative-amounts, wire-parse, python, pytest, xunit]

requires:
  - phase: 01-domain-and-data
    provides: Patterns.Money (accepts a leading minus) and the Wire parsers whose messages echoed their input (IN-05, IN-09)
provides:
  - RuleIds.AMOUNT_NEGATIVE and NegativeAmountRules.Append over 16 money field paths, appended last by InvoiceValidator.Validate
  - a fixed repair sentence for AMOUNT_NEGATIVE with no value in it
  - python/tests/test_negative_amounts.py, the D-12 scan as a committed guard (CARIMBO_NEGSCAN_CACHE_DIR for the local cache)
  - Wire.cs parse messages that repeat no input
affects: [10-09 documentation of D-11, D-12 and D-18, 10-11 phase verification and results]

plan_head_before: cf6549198137ece89a94125a9e5357517586d4e5
plan_head_after: 539f461c46b3a146f9badd6cd3d2c97b8b623823

actuals:
  tokens: 6500
  tasks: 2
  commits: 3

tech-stack:
  added: []
  patterns:
    - "A validator rule is a static internal class with Append(invoice, findings), called after the existing rules so that an invoice it does not flag keeps its findings and repair turn byte for byte"
    - "A published-evidence invariant (no negative amount in any recorded answer) is kept as a committed scan test with a negative control, not only as a one-off measurement"

key-files:
  created:
    - dotnet/src/Carimbo.Validation/NegativeAmountRules.cs
    - dotnet/tests/Carimbo.Validation.Tests/NegativeAmountRuleTests.cs
    - python/tests/test_negative_amounts.py
  modified:
    - dotnet/src/Carimbo.Validation/Findings.cs
    - dotnet/src/Carimbo.Validation/InvoiceValidator.cs
    - dotnet/src/Carimbo.Extraction/RepairFeedback.cs
    - dotnet/tests/Carimbo.Validation.Tests/VectorTests.cs
    - dotnet/src/Carimbo.Domain/Wire.cs
    - dotnet/tests/Carimbo.Domain.Tests/DomainTests.cs

key-decisions:
  - "IN-05 closes with the validator rule AMOUNT_NEGATIVE (severity error), not a schema change: Patterns.Money, the exported schemas, prompt extract-003, the repair-001 template and every cache key are untouched (D-11)"
  - "The rule runs after ArithmeticRules.Append, not between the arithmetic and installment sections as 10-PATTERNS suggested, because installments are checked inside ArithmeticRules.Append; last placement also keeps every existing finding list byte-identical"
  - "The repair turn names the rule with its own fixed sentence and reveals no value; RevealSet and the repair-001 pin are unchanged, as for NULL_VALUE in plan 08-06"
  - "Parse messages say what was expected ('The value is not ...') and never the text; the value stays in raw_output (D-18, IN-09)"

requirements-completed: [DEBT-12]

coverage:
  - id: D1
    description: "A negative money amount on any of the 16 field paths is reported as AMOUNT_NEGATIVE (error) on exactly that path; 0.00 and -0.00 raise nothing; the index comes from the element"
    requirement: DEBT-12
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Validation.Tests/NegativeAmountRuleTests.cs (A_negative_amount_on_one_path_gives_one_finding_on_that_path x16, Zero_is_not_negative, The_path_index_comes_from_the_element)"
        status: pass
    human_judgment: false
  - id: D2
    description: "AMOUNT_NEGATIVE findings come after every existing finding, in items, totals, installments order"
    requirement: DEBT-12
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Validation.Tests/NegativeAmountRuleTests.cs#Negative_amounts_come_last_in_items_totals_installments_order"
        status: pass
    human_judgment: false
  - id: D3
    description: "The repair turn has its own sentence for AMOUNT_NEGATIVE without a value; the repair-001 pin did not move"
    requirement: DEBT-12
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Extraction.Tests (RepairLoopTests, ExtractorTests): 230 passed"
        status: pass
    human_judgment: false
  - id: D4
    description: "Every committed answer (fixtures, results, contract) and the local cache carry zero negative amounts, kept as a guard with a negative control"
    requirement: DEBT-12
    verification:
      - kind: unit
        ref: "python/tests/test_negative_amounts.py"
        status: pass
    human_judgment: false
  - id: D5
    description: "No FormatException message from Money, Decimal4 or Rate parsing, in the format or the overflow branch, and no JsonException read from the wire repeats the input"
    requirement: DEBT-12
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Domain.Tests/DomainTests.cs (A_parse_failure_message_does_not_repeat_the_input, A_wire_read_failure_message_does_not_repeat_the_input)"
        status: pass
    human_judgment: false

duration: 25min
completed: 2026-12-15
status: complete
---

# Phase 10 Plan 05: negative amounts flagged, and parse errors that echo nothing Summary

**A negative money amount anywhere on a parsed invoice is now an `AMOUNT_NEGATIVE` error that drives a value-free repair sentence, after a scan of every recorded answer found none, and the six `Wire.cs` parse messages no longer repeat the model's text.**

## Performance

- **Duration:** about 25 min
- **Completed:** 2026-12-15
- **Tasks:** 2 (one tracer, one TDD)
- **Files:** 3 created, 6 modified

## Commits

| Task | Commit | Message |
|------|--------|---------|
| 1 (tracer) | `5a734c4` | feat(10-05): flag negative amounts as AMOUNT_NEGATIVE with a fixed repair sentence |
| 2 RED | `7e3c536` | test(10-05): parse failure messages must not repeat their input |
| 2 GREEN | `539f461` | feat(10-05): keep the negative-amount scan as a test and drop input text from parse errors |

## Precondition scan (D-12), run on the unmodified tree at cf65491

The `.cache/llm` of this checkout was used (the checkout is the main working tree):

```
evals/fixtures: answers=805 not_json=8 negative_values=0
evals/results: answers=405 not_json=0 negative_values=0
data/contract: answers=29 not_json=7 negative_values=0
.cache/llm: answers=663 not_json=16 negative_values=0
```

Exit 0. These are the counts D-71 and the verification can quote.

## Counts printed by the committed test (`CARIMBO_NEGSCAN_CACHE_DIR=.cache/llm`, `-s`)

```
evals/fixtures: answers=805 not_json=8 negative_values=0
evals/results: answers=405 not_json=0 negative_values=0
data/contract: answers=29 not_json=7 negative_values=0
.cache/llm: answers=663 not_json=16 negative_values=0
```

6 passed (three committed locations, the cache directory, and two controls over a temporary copy: a planted `"-12.50"` and `-3` count as 2, a clean answer with `0.00` counts 0). Without the variable the cache test skips with a reason and the other five pass.

## Names as committed

- `RuleIds.AMOUNT_NEGATIVE` (value equals name), rule count in `VectorTests` 31 to 32.
- `NegativeAmountRules.Append(Invoice, List<ValidationFinding>)`: per finding `Finding.Error(path, AMOUNT_NEGATIVE, "0.00 or more", Finding.Amount(value))`; paths per item `total`, `icms_base`, `icms_amount`, `ipi_amount`, then the 11 totals in declared order, then `installments[j].amount`. Compared with `< 0m`, so `-0.00` passes.
- Repair sentence: "This amount is negative, and no amount on this document is negative. Re-read it on the document."
- New parse message texts (Wire.cs):
  - Money: "The value is not a monetary amount with two decimal places and a '.' separator." and "The value is not a monetary amount that fits in a decimal."
  - Decimal4: "The value is not a decimal with four decimal places and a '.' separator." and "The value is not a decimal that fits in a decimal."
  - Rate: "The value is not a rate with two decimal places and a '.' separator." and "The value is not a rate that fits in a decimal."
- `python/tests/test_negative_amounts.py`: pure `scan(mode, root) -> (answers, not_json, negative_values)`; modes `cache`, `cases`, `contract`; environment variable `CARIMBO_NEGSCAN_CACHE_DIR`.

## Verification

- `devenv shell -- just dotnet-check`: warnings as errors, format and 2543 tests pass.
- `devenv shell -- just py-check`: ruff, format, pyright clean; 3887 passed, 1 skipped (the cache test when the variable is unset), 40 deselected.
- `dotnet test` of Validation (1139) and Extraction (230): pass.
- Acceptance greps: `AMOUNT_NEGATIVE` in Findings.cs 1, `NegativeAmountRules.Append` in InvoiceValidator.cs 1, `RuleIds.AMOUNT_NEGATIVE` in RepairFeedback.cs 1, the 16 enumerated paths in the new test file 16, `'{text}'` in Wire.cs 0, `CARIMBO_NEGSCAN_CACHE_DIR` in the Python test at least 1.
- `git diff --quiet cf65491 -- schema dotnet/src/Carimbo.Domain/Invoice.cs dotnet/src/Carimbo.Extraction/PromptCatalog.cs` and `git diff --quiet v1.0 -- data evals schema python/src/carimbo_models dotnet/src/Carimbo.Extraction/PromptCatalog.cs` both exit 0: no schema, pattern, prompt, published run or fixture moved.

## Deviations from Plan

None - plan executed exactly as written. Two small notes, neither a deviation: the Task 1 test used a `private static` path array behind the `TheoryData` property because `TheoryDataRow` is not indexable; and the Python test file was reflowed to the 100-column ruff limit after the first `py-check`.

## Known Stubs

None.

## Threat Flags

None: no new endpoint, auth path or file access; the rule only reads the parsed invoice, and the parse messages now carry less text, not more.

## Next

Ready for plan 10-06.

## Self-Check: PASSED

- Created files exist: NegativeAmountRules.cs, NegativeAmountRuleTests.cs, test_negative_amounts.py, this SUMMARY.
- Commits `5a734c4`, `7e3c536` and `539f461` are ancestors of HEAD; `git rev-list --count cf65491..HEAD` was 3 before this SUMMARY.
