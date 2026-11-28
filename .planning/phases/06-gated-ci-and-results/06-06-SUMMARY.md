---
phase: 06-gated-ci-and-results
plan: 06
subsystem: llm
tags: [response-cache, replay, refusal, max_tokens, D-13, D-54]
requires:
  - phase: 06-gated-ci-and-results
    provides: llm-cache-entry-3 (plan 06-01) and the D-54 decision record (plan 06-03)
provides:
  - "CachingLlmGateway stores end_turn, tool_use, refusal and max_tokens answers; stop_sequence and other stay unstored"
  - "read_only serves any entry; read_write serves only end_turn and tool_use entries and re-asks the model otherwise; refresh never overwrites a complete entry with a refusal or truncation"
  - "A refusal recorded over real HTTP replays in read_only as outcome refused, not cache_miss"
affects: [06-07 replay path, 06-13, 06-16, 06-17 recording runs, published fixtures]

actuals:
  tokens: 12150
  tasks: 2
  commits: 4
plan_head_before: 526a38b0b910d979509e2588245e12662b5dd5c3
plan_head_after: 1c4d688507000a69d87a5d59386c5502a4041ec6

tech-stack:
  added: []
  patterns:
    - "Store rule and serve rule are separate predicates (IsStorable, IsServable) so an incomplete answer is recorded for replay but never served to a new run"

key-files:
  created: []
  modified:
    - dotnet/src/Carimbo.Llm/Cache/CachingLlmGateway.cs
    - dotnet/src/Carimbo.Llm/LlmContracts.cs
    - dotnet/src/Carimbo.Llm/Cache/LlmCacheStore.cs
    - dotnet/tests/Carimbo.Llm.Tests/CachingGatewayTests.cs
    - python/tests/test_e2e_fake.py

key-decisions:
  - "No new decision record: D-54 (plan 06-03) already states the rules; the code cites it"
  - "StopSequence and Other stay unstored in every mode (flagged assumption of the plan)"

requirements-completed: [CI-04]

coverage:
  - id: D1
    description: "Refusal and max_tokens answers are stored in read_write and a read_only replay serves them with zero HTTP attempts and the recorded stop reason and detail; stop_sequence and other are never stored"
    requirement: CI-04
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Llm.Tests/CachingGatewayTests.cs#A_refusal_or_truncation_is_stored_and_a_read_only_replay_serves_it, #A_stop_sequence_or_other_answer_is_never_stored_so_these_are_not"
        status: pass
    human_judgment: false
  - id: D2
    description: "Over real HTTP a refusal recorded on the scripted host replays in read_only as refused with a cache hit, the recorded cost and zero model calls; replay totals count it as an answered attempt"
    requirement: CI-04
    verification:
      - kind: e2e
        ref: "python/tests/test_e2e_fake.py#test_a_read_only_rerun_replays_the_recorded_run_with_zero_model_calls, #test_model_prompt_version_and_repair_budget_overrides_keep_each_configuration_apart"
        status: pass
    human_judgment: false
  - id: D3
    description: "read_write over a stored refusal or truncation asks the model and overwrites it; refresh keeps a complete entry against an incomplete answer, replaces an incomplete entry, and never stores stop_sequence or other"
    requirement: CI-04
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Llm.Tests/CachingGatewayTests.cs#Read_write_over_a_stored_refusal_or_truncation_asks_the_model_and_overwrites_it, #A_refresh_that_ends_in_a_refusal_or_truncation_keeps_the_complete_entry, #A_refresh_over_a_stored_incomplete_answer_writes_the_new_incomplete_answer, #A_refresh_that_ends_the_turn_replaces_a_stored_incomplete_answer, #A_refresh_never_stores_a_stop_sequence_or_other_answer"
        status: pass
    human_judgment: false
  - id: D4
    description: "The gateway summary and the LlmCacheMode and entry-version docs state the D-54 rules; the whole solution still builds, formats and passes"
    verification:
      - kind: other
        ref: "just dotnet-check (2232 tests passed, -warnaserror, format clean); just e2e (17 passed)"
        status: pass
    human_judgment: false

duration: 15min
completed: 2026-11-28
status: complete
---

# Phase 6 Plan 06: refused and truncated answers are stored and replay exactly (D-13) Summary

**CachingLlmGateway now stores refusal and max_tokens answers (D-54) and serves them only to read_only replays, so a refused case recorded over HTTP replays as `refused` instead of `cache_miss`, while read_write still re-asks the model and refresh never degrades a complete answer.**

## Performance

- **Duration:** 15 min
- **Started:** 2026-11-28T22:51:00Z (approximate)
- **Completed:** 2026-11-28T23:07:00Z
- **Tasks:** 2
- **Files modified:** 5

## Accomplishments
- Store rule: `IsStorable` (end_turn, tool_use, refusal, max_tokens); `stop_sequence` and `other` are never stored. The entry already carried stop reason and stop detail in `llm-cache-entry-3`, so no format change was needed beyond plan 06-01.
- Serve rule: `IsServable` (end_turn, tool_use). `read_only` serves any entry; `read_write` treats a stored refusal or truncation as a miss, calls the provider and overwrites it; `refresh` writes an incomplete answer only over an absent or incomplete entry.
- `test_e2e_fake.py` now expects case-003's refusal stored (5 entries instead of 4, 10 instead of 8 after the extract-002 run), replayed as `refused` with a cache hit, the recorded cost, and replay totals of 5/5 answered attempts from the cache.
- XML docs on the class, `LlmCacheMode.ReadWrite`, `ReadOnly`, `Refresh` and the entry-version constant state the rules and cite D-54.

## Task Commits

1. **Task 1 (tracer): a refusal recorded over real HTTP replays as a refusal** - `94ceca5` (test, RED), `54ebda0` (feat, GREEN)
2. **Task 2: the serving rules for new runs and refresh, and the docs** - `75b892e` (test, RED), `1c4d688` (feat, GREEN)

No REFACTOR commit: nothing to clean up after GREEN.

**Plan metadata:** the `docs(06-06)` commit that carries this file.

## TDD Evidence

- **Task 1 RED:** `CachingGatewayTests` exited 2 with 2 failures of 47 (the Refusal and MaxTokens rows of the new store-and-replay theory: `LlmGatewayException` cache_miss at the read_only replay, the planned assertion target, since nothing was stored). The e2e module failed 2 of 7: `test_a_read_only_rerun_replays_...` and `test_model_prompt_version_...` on the new expected entry count (4 instead of 5, from the refusal not being stored). Semantic assessment: the target tests executed and failed for the intended reason; no build, load or fixture fault. The xunit v3 Microsoft.Testing.Platform output and pytest console output are not formats the `tdd-red-evidence` classifier reads, so the machine check was not run and the assessment is manual (same as plan 06-01).
- **Task 1 GREEN:** `CachingGatewayTests` 47 of 47; e2e module 7 of 7.
- **Task 2 RED:** `CachingGatewayTests` exited 2 with 2 failures of 57: both rows of `Read_write_over_a_stored_refusal_or_truncation_asks_the_model_and_overwrites_it` (the stored refusal or truncation was served to read_write, so the inner gateway was not called). The refresh tests and the stop_sequence tests passed at RED, because the Task 1 GREEN commit already carried the refresh guard (see Deviations); they stand as regression coverage for the plan's refresh behaviours.
- **Task 2 GREEN:** `Carimbo.Llm.Tests` 249 of 249; `just dotnet-check` 2232 of 2232 with `-warnaserror` and format clean; `just e2e` 17 passed.

## Files Created/Modified
- `dotnet/src/Carimbo.Llm/Cache/CachingLlmGateway.cs` - `IsStorable`, `IsServable`, the read_write serve rule, the refresh guard, class summary citing D-54
- `dotnet/src/Carimbo.Llm/LlmContracts.cs` - `LlmCacheMode.ReadWrite`, `ReadOnly` and `Refresh` docs
- `dotnet/src/Carimbo.Llm/Cache/LlmCacheStore.cs` - entry-version comment notes version 3 may hold a refusal or max_tokens answer
- `dotnet/tests/Carimbo.Llm.Tests/CachingGatewayTests.cs` - store, replay, serve and refresh tests per behaviour
- `python/tests/test_e2e_fake.py` - case-003 stored and replayed as refused; entry counts, replay cost, cache totals

## Decisions Made
- No new decision: D-54 (plan 06-03) holds the rules. The only judgement call was `stop_sequence` and `other`, which stay unstored per the plan's flagged assumption.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] The refresh guard had to land in the Task 1 GREEN commit**
- **Found during:** Task 1 (GREEN)
- **Issue:** Storing refusal and max_tokens answers in Task 1 would have made the existing `A_refresh_that_does_not_end_the_turn_keeps_the_previous_entry` fail, because refresh would overwrite a complete entry with a truncation. Task 2 owned that rule.
- **Fix:** Included the refresh guard (an incomplete answer replaces only an absent or incomplete entry) in the Task 1 GREEN commit. The Task 2 refresh tests therefore passed at their RED run and serve as regression coverage; the Task 2 RED is the read_write serving rule.
- **Files modified:** dotnet/src/Carimbo.Llm/Cache/CachingLlmGateway.cs
- **Verification:** the existing refresh test stayed green; Task 2 refresh theories pass.
- **Committed in:** `54ebda0`

**2. [Rule 3 - Blocking] Existing test and e2e assertions pinned the old rule**
- **Found during:** Task 1
- **Issue:** `Only_an_end_turn_or_tool_use_answer_is_cached_so_these_are_not` and the refusal assertions of `test_e2e_fake.py` (including the `cache_miss` replay, the 4 and 8 entry counts, the 4/4 replay cache totals, the `None` replay cost of case-003) state the rule D-13 reverses.
- **Fix:** Rewrote them as the plan lists (split into the store-and-replay theory and the stop_sequence/other theory; the e2e now expects 5 and 10 entries, `refused` on replay and 5/5 cache hits).
- **Files modified:** dotnet/tests/Carimbo.Llm.Tests/CachingGatewayTests.cs, python/tests/test_e2e_fake.py
- **Committed in:** `94ceca5`

---

**Total deviations:** 2 auto-fixed (1 bug-avoidance, 1 blocking)
**Impact on plan:** Necessary consequences of the plan's own change; no scope creep. `AnthropicGatewayTests.cs` needed no change: it states no cache store rule.

## Issues Encountered
None. No golden file moved (the goldens with refusals or truncations run with the cache off) and no live model call was made.

## Known Stubs
None.

## Threat Flags
None. T-06-51 is mitigated: read_write serves only end_turn and tool_use entries (`Read_write_over_a_stored_refusal_or_truncation_asks_the_model_and_overwrites_it`), and refresh never overwrites a complete entry with an incomplete one.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- The recording runs of plans 06-13, 06-16 and 06-17 can now come after this plan: their refused and truncated cases are stored and replay exactly.
- Plan 06-07 owns the no-provider-call guarantee of the replay path.

---
*Phase: 06-gated-ci-and-results*
*Completed: 2026-11-28*

## Self-Check: PASSED

- All five files above exist and are modified on disk.
- Commits `94ceca5`, `54ebda0`, `75b892e`, `1c4d688` are ancestors of HEAD.
- `just dotnet-check` and `just e2e` pass; no file under `data/` or `schema/` changed.
