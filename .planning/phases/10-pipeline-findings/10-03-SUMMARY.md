---
phase: 10-pipeline-findings
plan: 03
subsystem: llm-provenance
tags: [pricing, replay, provenance, dotnet, xunit]

requires:
  - phase: 03-replayable-runs
    provides: the response cache whose entries store each attempt's cost and pricing version (Phase 3 WR-04)
provides:
  - LlmPricingVersions.Label and MixedPrefix, the one helper both endpoints use
  - effective.pricing_version naming the table that priced the answered attempts, mixed:a,b when they differ
  - PricingVersionReplayTests (7) and PricingVersionLabelTests (7)
affects: [later plans reading effective.pricing_version, compare output]

plan_head_before: faf1c664b44b405143097a2973d7cb372f018a35
plan_head_after: e9c960ea72c925fafe84fa62bb3957153ed28811

actuals:
  tokens: 5200
  tasks: 2
  commits: 2

tech-stack:
  added: []
  patterns:
    - "Provenance fields are derived from what the attempts stored (a cache hit carries the cost it was priced under), with the host's current value only as a fallback"

key-files:
  created:
    - dotnet/tests/Carimbo.Api.Tests/PricingVersionReplayTests.cs
    - dotnet/tests/Carimbo.Llm.Tests/PricingVersionLabelTests.cs
  modified:
    - dotnet/src/Carimbo.Llm/LlmPricing.cs
    - dotnet/src/Carimbo.Api/EvalEndpoint.cs
    - dotnet/src/Carimbo.Api/DecisionEndpoint.cs

key-decisions:
  - "Only priced answered attempts (Cost.AmountUsd non-null, PricingVersion non-empty) enter the label; an unpriced answer names the table that failed to price it, so it counts for nothing and the host version is reported when no attempt was priced (CONTEXT D-08 as written, user decision 2026-12-14)"
  - "The label stays a string: one version as is, several as mixed: plus the distinct versions sorted ordinally and joined by a comma without spaces; no contract bump, no Python change (D-07, D-09)"
  - "The helper is public static in Carimbo.Llm because Carimbo.Api is another assembly and Carimbo.Llm has no InternalsVisibleTo"

requirements-completed: [DEBT-11]

coverage:
  - id: D1
    description: "A replayed extraction priced under another table reports that table; a case priced under two tables reports mixed:<older>,<current>; a fresh host with no cache reports the current table"
    requirement: DEBT-11
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Api.Tests/PricingVersionReplayTests.cs (A_replayed_extraction_priced_under_another_table_reports_that_table, A_case_whose_attempts_were_priced_under_two_tables_reports_the_mixed_value, A_fresh_host_without_a_cache_reports_the_current_table)"
        status: pass
    human_judgment: false
  - id: D2
    description: "The same holds for a decision step, and an unpriced-only replay under another table reports the host's table on both endpoints"
    requirement: DEBT-11
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Api.Tests/PricingVersionReplayTests.cs (A_replayed_decision_priced_under_another_table_reports_that_table, A_decision_whose_steps_were_priced_under_two_tables_reports_the_mixed_value, A_replayed_unpriced_only_entry_under_another_table_reports_the_host_table, A_replayed_unpriced_only_decision_under_another_table_reports_the_host_table)"
        status: pass
    human_judgment: false
  - id: D3
    description: "The helper's rules are pinned: host fallback, repeated version, ordinal sorted distinct mixed value, unpriced and empty versions do not count"
    requirement: DEBT-11
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Llm.Tests/PricingVersionLabelTests.cs (7 tests)"
        status: pass
    human_judgment: false
  - id: D4
    description: "The published fixtures still replay to the gate baseline and no golden response, fixture, report or gate file moved"
    requirement: DEBT-11
    verification:
      - kind: command
        ref: "just replay-gate prints 'gate: OK: 20 cases equal gate-baseline-1'; git diff --quiet a637094 -- data/contract evals exits 0"
        status: pass
    human_judgment: false

duration: 25min
completed: 2026-12-15
status: complete
---

# Phase 10 Plan 03: replays name the pricing version that priced them Summary

**effective.pricing_version on both endpoints now comes from the stored cost of the priced answered attempts (cache hits included), as one version or `mixed:a,b`, falling back to the host's current table only when no attempt was priced.**

## Performance

- **Duration:** about 25 min
- **Completed:** 2026-12-15
- **Tasks:** 2 (one tracer, one TDD)
- **Files modified:** 5 (2 created)

## Commits

| Task | Commit | Message |
|------|--------|---------|
| 1 (tracer) | `7a83d81` | feat(10-03): label an extraction response with the pricing tables that priced its attempts |
| 2 | `e9c960e` | feat(10-03): label a decision response with the pricing tables that priced its steps |

## Verification

- `PricingVersionReplayTests`: 7 passed. `PricingVersionLabelTests`: 7 passed.
- `just dotnet-check`: 2512 tests, 0 failed (warnings as errors, format verified).
- `just replay-gate`: `gate: OK: 20 cases equal gate-baseline-1` (`gate: declared exclusions: 0`).
- `git diff --quiet a637094 -- data/contract evals` exits 0.

## TDD (Task 2)

- **RED:** with `DecisionEndpoint.cs` reverted to pass the host version, `A_replayed_decision_priced_under_another_table_reports_that_table` and `A_decision_whose_steps_were_priced_under_two_tables_reports_the_mixed_value` failed (2 failed, 5 passed), on the planned assertions; the unpriced-only decision test passes both ways as the guard it is. The runner output is Microsoft.Testing.Platform console text, so `gsd_run check tdd-red-evidence` was not run and the evidence is the console log read by hand. RED and GREEN went into one commit (`e9c960e`) because the endpoint change had already been made when the tests were written; the RED was shown by temporarily reverting that one file.
- **GREEN:** `DecisionResponse.From` passes `LlmPricingVersions.Label(answered, pricingVersion)`; all 14 new tests pass.
- **REFACTOR:** none.

## Deviations from Plan

None - plan executed exactly as written. The two-table tests tell the entries apart by their stored content (the wrong first answer for extraction, the empty-text tool-use step for decisions) rather than by cache key.

## Known Stubs

None.

## Threat Flags

None. The label reads cost fields the cache already stored; no new endpoint, auth path or file access.

## Flagged assumption carried over

A version string containing a comma would make `mixed:` ambiguous when split. Versions are `anthropic-YYYY-MM-DD` and no reader splits the value today.

## Self-Check: PASSED

- FOUND: dotnet/tests/Carimbo.Api.Tests/PricingVersionReplayTests.cs, dotnet/tests/Carimbo.Llm.Tests/PricingVersionLabelTests.cs
- FOUND commits: 7a83d81, e9c960e
