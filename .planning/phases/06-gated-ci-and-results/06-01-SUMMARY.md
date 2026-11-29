---
phase: 06-gated-ci-and-results
plan: 01
subsystem: llm
tags: [effort, response-cache, cache-key, anthropic-sdk, output_config]
requires:
  - phase: 03-extraction-core
    provides: llm-cache-key-1 recipe, llm-cache-entry-1 format, ILlmGateway and the Anthropic adapter
  - phase: 05-decision-agent
    provides: llm-cache-key-2 recipe and llm-cache-entry-2 format
provides:
  - "LlmEffort enum and LlmEfforts wire helper (TryParse, ToWire)"
  - "LlmRequest.Effort sent as output_config.effort only when set"
  - "llm-cache-key-3 and llm-cache-key-4 recipes that add effort without moving any recorded key"
  - "llm-cache-entry-3 with key_fields.effort; entries 1 and 2 still read with effort null"
affects: [06-02 eval endpoint effort exposure and golden regeneration, published two-model fixtures]

actuals:
  tokens: 10350
  tasks: 2
  commits: 4
plan_head_before: c992d7643232ada02858d73fce70645d56308c60
plan_head_after: 87f32ab74918cf894a89e8c94de25c3fdf807b23

tech-stack:
  added: []
  patterns:
    - "Versioned cache-key recipes: a new optional member switches the version only when set, so recorded keys never move"
    - "Entry-version ladder in LlmCacheStore: one write version, older versions read with defaults"

key-files:
  created: []
  modified:
    - dotnet/src/Carimbo.Llm/LlmContracts.cs
    - dotnet/src/Carimbo.Llm/AnthropicLlmGateway.cs
    - dotnet/src/Carimbo.Llm/Cache/LlmCacheKey.cs
    - dotnet/src/Carimbo.Llm/Cache/LlmCacheStore.cs
    - dotnet/tests/Carimbo.Llm.Tests/AnthropicGatewayTests.cs
    - dotnet/tests/Carimbo.Llm.Tests/CacheKeyTests.cs
    - dotnet/tests/Carimbo.Llm.Tests/CachingGatewayTests.cs
    - dotnet/tests/Carimbo.Extraction.Tests/ExtractorTests.cs

key-decisions:
  - "Effort is a version switch, not a new always-present key member: an unset effort leaves llm-cache-key-1 and llm-cache-key-2 byte-identical (D-07, D-37 precedent)"
  - "The SDK Effort type maps one to one (Low, Medium, High, Xhigh, Max), so no fallback switch on wire strings was needed"
  - "Entry version 3 reads effort only from version 3 files; versions 1 and 2 always read effort null"

requirements-completed: [RES-01, CI-04]

coverage:
  - id: D1
    description: "An LlmRequest with Effort reaches the provider as output_config.effort next to output_config.format; no effort member when unset"
    requirement: RES-01
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Llm.Tests/AnthropicGatewayTests.cs#A_request_with_an_effort_sends_it_as_output_config_effort_next_to_the_format, #A_request_without_an_effort_sends_no_effort_member, #Each_effort_level_reaches_the_body_under_its_wire_name"
        status: pass
    human_judgment: false
  - id: D2
    description: "Effort is part of the response-cache key through llm-cache-key-3 and llm-cache-key-4 with Python-hashlib-pinned vectors; every older vector is unchanged"
    requirement: CI-04
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Llm.Tests/CacheKeyTests.cs#A_legacy_shaped_request_with_an_effort_uses_the_v3_recipe_with_effort_after_max_tokens, #A_tool_conversation_request_with_an_effort_uses_the_v4_recipe_with_effort_after_max_tokens, #A_request_with_no_effort_keeps_both_older_recipes_unchanged, #Every_public_request_property_is_either_keyed_or_explicitly_excluded"
        status: pass
    human_judgment: false
  - id: D3
    description: "Entries are written as llm-cache-entry-3 with key_fields.effort; llm-cache-entry-1 and llm-cache-entry-2 files still read with effort null; a replay at another effort is a miss"
    requirement: CI-04
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Llm.Tests/CachingGatewayTests.cs#A_stored_entry_records_the_effort_that_produced_it, #An_entry_written_in_the_llm_cache_entry_2_format_is_still_a_hit_with_its_blocks, #A_replay_never_serves_an_answer_recorded_at_another_effort"
        status: pass
    human_judgment: false
  - id: D4
    description: "No observable eval-contract change: just dotnet-check passes and no file under data/contract or schema moved"
    verification:
      - kind: other
        ref: "just dotnet-check (2204 tests passed, build -warnaserror, format clean); git diff --stat shows no data or schema path"
        status: pass
    human_judgment: false

duration: 7min
completed: 2026-11-28
status: complete
---

# Phase 6 Plan 01: effort in the model request, the provider body and the cache key Summary

**LlmRequest.Effort now reaches the Anthropic API as `output_config.effort` and keys the response cache through new `llm-cache-key-3` / `llm-cache-key-4` recipes, with every recorded key and every `llm-cache-entry-1/2` file untouched.**

## Performance

- **Duration:** 7 min
- **Started:** 2026-11-28T21:51:52Z
- **Completed:** 2026-11-28T21:58:17Z
- **Tasks:** 2
- **Files modified:** 8

## Accomplishments
- `LlmEffort` (Low, Medium, High, XHigh, Max) and `LlmEfforts.TryParse/ToWire` with exact ordinal wire names low, medium, high, xhigh, max; `LlmRequest.Effort` is an optional init property.
- The Anthropic gateway sets `OutputConfig.Effort` only inside a branch on `request.Effort`, so an unset effort serialises no `effort` member. The class comment names effort as the one optional `output_config` member.
- `LlmCacheKey` writes `llm-cache-key-3` (legacy shape) or `llm-cache-key-4` (tool-conversation shape) with an `effort` string right after `max_tokens` only when effort is set; `Effort` is in `KeyedProperties`. An unset effort leaves both older recipes byte for byte as before (every existing pinned vector is unchanged; the diff of CacheKeyTests removes no line).
- `LlmCacheStore` writes `llm-cache-entry-3` with `key_fields.effort` (null when unset) and reads versions 1, 2 and 3; versions 1 and 2 read with `Effort` null. New constant `BlocksEntryVersion = "llm-cache-entry-2"`.

## Task Commits

1. **Task 1 (tracer): effort reaches output_config.effort** - `88ef63c` (test, RED), `4b90e5f` (feat, GREEN)
2. **Task 2: effort in the cache key and entry version 3** - `60fec4c` (test, RED), `87f32ab` (feat, GREEN)

No REFACTOR commit: nothing to clean up after GREEN.

**Plan metadata:** the `docs(06-01)` commit that carries this file.

## TDD Evidence

- **Task 1 RED:** `dotnet test --project tests/Carimbo.Llm.Tests -- --filter-class ...AnthropicGatewayTests` exited 2 with 11 failures of 95: the five per-level body tests and the one single-level body test failed because `output_config` had no `effort` member (null reference on `["effort"]`, the planned assertion target), and the five `TryParse` accept cases failed because the stub parsed nothing. The reject cases and the no-effort guard passed by design (regression guards). Semantic assessment: the target tests executed and failed for the intended reason (feature absent); no build, load or fixture fault. The stubs (`LlmEffort`, `LlmRequest.Effort`, a `LlmEfforts` that returns false or throws) were added so the tests compiled; a compile error would have been INVALID_RED. The suite's report format (xunit v3 on Microsoft.Testing.Platform console output) is not one the `tdd-red-evidence` classifier reads, so the machine check was not run and the assessment above is the manual one.
- **Task 1 GREEN:** same filter, exit 0, 95 of 95.
- **Task 2 RED:** full `Carimbo.Llm.Tests` exited 2 with 14 failures of 237: the v3/v4 canonical JSON and hex tests, the differ-only-in-effort test, the two new Variants rows, the keyed-or-excluded property test, the three `key_fields.effort` rows, the replay-at-another-effort test, and the four existing entry-version assertions that now expect `llm-cache-entry-3`. The two new old-format read tests passed by design. Version constants and `LlmCacheKeyFields.Effort` existed as stubs so the code compiled. Semantic assessment: all failures are on the planned assertions.
- **Task 2 GREEN:** `Carimbo.Llm.Tests` 237 of 237; `just dotnet-check` 2204 of 2204 with `-warnaserror` and format clean.
- New vectors were computed with Python `hashlib` over the canonical JSON built from the existing pinned constants (the script first re-verified the three existing pinned keys): llm-cache-key-3 with effort medium `563df9b2...4fd3`, llm-cache-key-4 with effort high `81f8914d...cfc6`.

## Files Created/Modified
- `dotnet/src/Carimbo.Llm/LlmContracts.cs` - `LlmEffort`, `LlmEfforts`, `LlmRequest.Effort`
- `dotnet/src/Carimbo.Llm/AnthropicLlmGateway.cs` - maps `LlmEffort` to the SDK `Effort` only when set; class comment updated
- `dotnet/src/Carimbo.Llm/Cache/LlmCacheKey.cs` - effort recipes `llm-cache-key-3` and `llm-cache-key-4`, `WriteEffort`, `Effort` in `KeyedProperties`
- `dotnet/src/Carimbo.Llm/Cache/LlmCacheStore.cs` - `LlmCacheKeyFields.Effort`, entry v3 writer, three-version reader, `BlocksEntryVersion`
- `dotnet/tests/Carimbo.Llm.Tests/AnthropicGatewayTests.cs` - body and parse tests for effort
- `dotnet/tests/Carimbo.Llm.Tests/CacheKeyTests.cs` - new pinned vectors, differ-only-in-effort, unchanged-when-unset
- `dotnet/tests/Carimbo.Llm.Tests/CachingGatewayTests.cs` - entry v3 written, v1 and v2 still read, replay at another effort misses
- `dotnet/tests/Carimbo.Extraction.Tests/ExtractorTests.cs` - provider-request property pin lists `Effort`

## Decisions Made
- Effort switches the key version instead of being an always-present member, the only way to keep every recorded `llm-cache-key-1` and `llm-cache-key-2` key unchanged (D-37 precedent), so published fixtures stay valid.
- The reader takes `effort` from version 3 files only; an older file never claims an effort it did not record.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Existing tests pinned the old entry version and the old LlmRequest property set**
- **Found during:** Task 2 (GREEN verification, `just dotnet-check`)
- **Issue:** Bumping the written entry version to `llm-cache-entry-3` and adding `LlmRequest.Effort` broke tests outside the plan's `files_modified`: four `CachingGatewayTests` assertions and fixtures that pinned `llm-cache-entry-2` as the written version (RED commit), and `ExtractorTests.Provider_request_type_has_no_member_that_could_carry_eval_metadata`, which pins the exact `LlmRequest` property list.
- **Fix:** Updated the written-version assertions and the corruption fixture to `llm-cache-entry-3` (and added v2 and v1 read tests plus effort-recording tests) in `CachingGatewayTests.cs`; added `Effort` to the property pin and its comment in `ExtractorTests.cs`. Effort is request identity, not case metadata, so the test's intent holds.
- **Files modified:** dotnet/tests/Carimbo.Llm.Tests/CachingGatewayTests.cs, dotnet/tests/Carimbo.Extraction.Tests/ExtractorTests.cs
- **Verification:** `just dotnet-check` passes, 2204 tests.
- **Committed in:** `60fec4c` (CachingGatewayTests), `87f32ab` (ExtractorTests)

---

**Total deviations:** 1 auto-fixed (1 blocking)
**Impact on plan:** Necessary consequences of the planned version bump and new request property; no scope creep, no pinned digest changed.

## Issues Encountered
None. The SDK `Effort` member names (`Low`, `Medium`, `High`, `Xhigh`, `Max`) compiled on the first try, so the plan's fallback switch on wire strings was not needed (flagged assumption A3 resolved).

## Known Stubs
None. The RED-phase stubs (`LlmEfforts` returning false, `KeyFields.Effort` not filled) were replaced in the GREEN commits.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Plan 06-02 can expose effort on the eval endpoint and the Extraction and Agent request builders (their requests still carry `Effort = null`) and regenerate the goldens; the cache key and entry format are ready and will not need another bump for effort.
- No live model call was made and no provider key was touched.

---
*Phase: 06-gated-ci-and-results*
*Completed: 2026-11-28*

## Self-Check: PASSED

- All eight files above exist and are modified on disk.
- Commits `88ef63c`, `4b90e5f`, `60fec4c`, `87f32ab` are ancestors of HEAD.
- `just dotnet-check` passes; no file under `data/` or `schema/` changed.
