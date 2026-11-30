---
phase: 07-deterministic-checks
plan: 06
subsystem: agent
tags: [recipient-guard, agent-runner, fail-closed, decision-labels, tracing]

requires:
  - phase: 03.1-decision-agent
    provides: the status guard, RunToolAsync, ToolFailed, CodeDecision and the in-process Tools host test support
  - phase: 07-deterministic-checks
    provides: D-04 and D-05 (guard scope and precedence), D-07 (the guard's accepted limit), D-65 (decision record named by the code)
provides:
  - AgentDecidedBy.RecipientGuard and AgentRecipientGuard(RecipientTaxId, BuyerCnpj, Matched, Overridden, InvoiceCall, PolicyCall)
  - AgentResult.RecipientGuard (trailing, optional)
  - the recipient guard in AgentRunner, after the status guard, on an approve that stands, comparing recipient.tax_id with buyer_cnpj exactly as rule 2 of DecisionRules.Label
  - RecipientGuardTests (46 cases) and the 7-span dc-001 trace assertion
affects: [07-07, 07-12, 07-13, 07-14]

actuals:
  tokens: 9250
  tasks: 2
  commits: 3

plan_head_before: 7e9b1ffafcab960dbdb757fdd34670972bfc211e
plan_head_after: 9638e7f738fb980d0c829e1e9e6df74de6ed4bfa

tech-stack:
  added: []
  patterns:
    - "Guard reads its own facts through the same toolbox (source guard) and its results never join the conversation"
    - "Fail closed: a failed or unreadable guard call is a tool_failed escalate, never the model's approve"
    - "RewritingToolbox test double decorates the real in-process toolbox to rewrite or fail one tool's result"

key-files:
  created:
    - dotnet/tests/Carimbo.Agent.Tests/RecipientGuardTests.cs
  modified:
    - dotnet/src/Carimbo.Agent/AgentResult.cs
    - dotnet/src/Carimbo.Agent/AgentRunner.cs
    - dotnet/tests/Carimbo.Agent.Tests/AgentTerminalStateTests.cs
    - dotnet/tests/Carimbo.Api.Tests/DecisionTracingTests.cs

key-decisions:
  - "get_policy takes no argument (CaseToolCatalog.GetPolicy, TakesCaseId), so the guard calls it with {}"
  - "On a recipient match the model's approve stands with DecidedBy Model and the AgentRecipientGuard record still attached (Matched true, Overridden false)"
  - "A tool failure of the recipient guard attaches no AgentGuard (ToolFailed builds Guard null), as for a status guard failure"

patterns-established:
  - "A decided-by value per deterministic override, each with its own record next to the model's kept decision"

requirements-completed: [AGT-07]

coverage:
  - id: D1
    description: "dc-004 (recipient 69979991000100) approved by the scripted model ends reject / none, decided_by RecipientGuard, the model's approve kept, with the guard record and two model requests"
    requirement: "AGT-07"
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Agent.Tests/RecipientGuardTests.cs#Dc004_approved_by_the_model_is_rejected_by_the_recipient_guard"
        status: pass
    human_judgment: false
  - id: D2
    description: "dc-002 with a CPF recipient is overridden to reject; a reject or escalate on dc-002 or dc-004 stands with no guard call; dc-001/003/006/007 with their own labels are unchanged; dc-008 stays with the status guard"
    requirement: "AGT-07"
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Agent.Tests/RecipientGuardTests.cs#Dc002_with_a_cpf_recipient_approved_by_the_model_is_rejected_and_the_cpf_is_kept_in_the_record"
        status: pass
      - kind: unit
        ref: "dotnet/tests/Carimbo.Agent.Tests/RecipientGuardTests.cs#A_reject_or_escalate_on_another_recipient_stands_and_the_guard_makes_no_call"
        status: pass
      - kind: unit
        ref: "dotnet/tests/Carimbo.Agent.Tests/RecipientGuardTests.cs#A_case_answered_with_its_own_label_is_unchanged"
        status: pass
      - kind: unit
        ref: "dotnet/tests/Carimbo.Agent.Tests/RecipientGuardTests.cs#Dc008_approved_by_the_model_is_escalated_by_the_status_guard_and_the_recipient_guard_does_not_run"
        status: pass
    human_judgment: false
  - id: D3
    description: "A failed or unreadable get_invoice or get_policy guard call escalates tool_failed / ToolFailure and never approves"
    requirement: "AGT-07"
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Agent.Tests/RecipientGuardTests.cs#A_failed_get_policy_guard_call_escalates_with_tool_failed_and_never_approves"
        status: pass
      - kind: unit
        ref: "dotnet/tests/Carimbo.Agent.Tests/RecipientGuardTests.cs#A_get_invoice_result_without_a_readable_recipient_tax_id_is_an_invalid_result"
        status: pass
      - kind: unit
        ref: "dotnet/tests/Carimbo.Agent.Tests/RecipientGuardTests.cs#A_get_policy_result_without_a_readable_buyer_is_an_invalid_result"
        status: pass
    human_judgment: false
  - id: D4
    description: "Boundary and precision: one character apart overrides, equal does not; no trimming or case folding; for all 8 cases the guard's verdict on an approve equals DecisionRules.Label rule 2"
    requirement: "AGT-07"
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Agent.Tests/RecipientGuardTests.cs#A_buyer_one_character_from_the_recipient_overrides_and_an_equal_buyer_does_not"
        status: pass
      - kind: unit
        ref: "dotnet/tests/Carimbo.Agent.Tests/RecipientGuardTests.cs#The_guards_verdict_on_an_approve_equals_the_labelling_rules_verdict"
        status: pass
    human_judgment: false
  - id: D5
    description: "The guard's calls never reach the model: two scripted requests per case, the second carrying exactly the four model-call results; dc-001 trace has 7 execute_tool spans (4 model, 3 guard)"
    requirement: "AGT-07"
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Agent.Tests/RecipientGuardTests.cs#The_guards_calls_never_reach_the_model"
        status: pass
      - kind: integration
        ref: "dotnet/tests/Carimbo.Api.Tests/DecisionTracingTests.cs (dc-001 approve span assertions) via just dotnet-check"
        status: pass
    human_judgment: false
  - id: D6
    description: "The accepted residual (D-07): a recipient misread as exactly the buyer's id is out of the guard's reach"
    requirement: "AGT-07"
    verification: []
    human_judgment: true
    rationale: "By construction the guard compares what the extraction says with the policy; whether that residual is acceptable and stated in D-65, README and RESULTS is a documentation judgement for plans 07-12 to 07-14."

duration: 4min
completed: 2026-11-30
status: complete
---

# Phase 7 Plan 06: code rejects an approve for an invoice addressed to another company Summary

**An approve for an invoice whose extracted recipient is not the buyer is replaced by reject / none in AgentRunner (rule 2's ordinal comparison, fail closed), with the model's approve and a full guard record kept and no guard result ever sent to the model.**

## Performance

- **Duration:** 4 min
- **Started:** 2026-11-30T17:45:15Z
- **Completed:** 2026-11-30T17:48:53Z
- **Tasks:** 2
- **Files modified:** 5

## Accomplishments

- dc-004 and dc-002 (CPF) approved by a scripted model come back reject / none, `decided_by RecipientGuard`, with `ModelDecision` approve, the recipient and buyer, `matched false`, `overridden true` and both guard calls recorded.
- The guard runs only after the status guard and only on an approve that stands; a reject or escalate is never touched (it makes no tool call), and dc-008 keeps the status guard's escalate with `decided_by Guard`.
- Fail closed: a failed call, a timeout or an unreadable `get_invoice` / `get_policy` result escalates with cause `tool_failed` and `decided_by ToolFailure`.
- The comparison is `string.Equals(..., StringComparison.Ordinal)`, as in `DecisionRules.Label` rule 2: tests pin one-character, whitespace and case differences, and for all 8 committed cases the guard's verdict on an approve equals the labelling rule's.
- The model sees the same two requests as before; the status guard's span set grew from 1 to 3 guard spans (7 `execute_tool` spans for a dc-001 approve).

## Task Commits

1. **Task 1 (tracer): dc-004 approved by the scripted model comes back rejected** - `4556653` (test, RED: fails on outcome Approve), `59e6f45` (feat, GREEN)
2. **Task 2: scope, precedence, failure path, boundary and model-request identity** - `9638e7f` (test)

**Plan metadata:** committed with this SUMMARY (docs: complete plan)

## TDD Gate Compliance

- Task 1: RED `4556653` failed with `Assert.Equal() Failure: Expected: Reject, Actual: Approve` (a behavioural failure, not a compile error: the new types were committed with the test). GREEN `59e6f45` passes. `gsd_run check tdd-red-evidence` cannot parse xUnit v3 MTP output, so this RED assessment is recorded by hand as in 07-02.
- Task 2: the behaviours were already satisfied by the Task 1 implementation, so its new tests passed on first run and there is no separate RED commit. To show the tests bite, the comparison was temporarily mutated to a trimmed, case-insensitive one: 4 boundary and precision tests failed; the source was restored (`git checkout`) before the commit.

## Files Created/Modified

- `dotnet/src/Carimbo.Agent/AgentResult.cs` - `AgentDecidedBy.RecipientGuard`, `AgentRecipientGuard`, trailing optional `AgentResult.RecipientGuard`
- `dotnet/src/Carimbo.Agent/AgentRunner.cs` - `RecipientGuardAsync`, `ReadRecipientTaxId`, `ReadBuyerCnpj`, `CodeReject`
- `dotnet/tests/Carimbo.Agent.Tests/RecipientGuardTests.cs` - 46 test cases and the `RewritingToolbox` double
- `dotnet/tests/Carimbo.Agent.Tests/AgentTerminalStateTests.cs` - `SuccessToolbox` serves a matching recipient and buyer; the guard-call list of the case-binding test gains the two recipient guard calls
- `dotnet/tests/Carimbo.Api.Tests/DecisionTracingTests.cs` - 7 execute_tool spans: 4 model, 3 guard

## Decisions Made

- `get_policy` takes no argument, so the guard sends `{}` (the plan left this to the input schema).
- On a match the model's approve stands as `DecidedBy Model` and the `AgentRecipientGuard` record is still attached with `Matched true`, so the check is visible even when it changed nothing.
- No change to `decision-labels-1`, the decision cases, the decision schema or the agent prompt (the plan's measurement-integrity prohibition); `data/decision` and the golden decision responses are untouched and `just dotnet-check` passes.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Two existing tests asserted the pre-guard behaviour**
- **Found during:** Task 2 (full Agent test project run)
- **Issue:** `AgentTerminalStateTests.Model_decision_with_a_cause_its_outcome_does_not_allow_is_schema_invalid(Approve, None)` used a toolbox that answered `{}` for `get_invoice` and `get_policy`, so the new guard (correctly) failed closed and the test saw no `Guard`; `The_case_binding_lets_the_run_s_own_case_and_get_policy_through_and_never_checks_the_guard` listed the toolbox calls without the two recipient guard calls.
- **Fix:** `SuccessToolbox` now returns a matching recipient and buyer; the call list gains `get_invoice`, `get_policy`. Their intent is unchanged.
- **Files modified:** `dotnet/tests/Carimbo.Agent.Tests/AgentTerminalStateTests.cs`
- **Verification:** Agent project 123 of 123, `just dotnet-check` 2392 of 2392
- **Committed in:** `9638e7f`

---

**Total deviations:** 1 auto-fixed (1 bug in test support, caused by this task's change)
**Impact on plan:** None on scope; the plan's file list named DecisionTracingTests only, and this adds AgentTerminalStateTests.

## Issues Encountered

None. A first test build missed `using Carimbo.Llm;` in the new test file; fixed before the commit.

## Known Stubs

None.

## Threat Flags

None. No new endpoint, auth path or schema; the guard reuses the existing read-only tools. T-07-16 and T-07-17 are mitigated (override and fail-closed tests); T-07-18 is accepted per D-07 and stated in the code comment and D-65, to be repeated in README and RESULTS by later plans.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Plan 07-07 can add `decided_by recipient_guard` and the `recipient_guard` record to the decision wire contract (decision-2); until then `DecisionEndpoint` already snake-cases the new enum value generically, and the committed golden decision responses are unchanged because no committed scripted run approves another recipient.
- The accepted residual (D-07) still has to be stated in D-65, README and RESULTS.
- AGT-07 is left unticked in REQUIREMENTS.md; verification does that.

## Self-Check: PASSED

- Files exist: AgentResult.cs, AgentRunner.cs, RecipientGuardTests.cs, AgentTerminalStateTests.cs, DecisionTracingTests.cs (checked below).
- Commits `4556653`, `59e6f45`, `9638e7f` are ancestors of HEAD.
- Acceptance: `grep -c RecipientGuard AgentResult.cs` = 3 (>= 2); `grep -c CaseToolCatalog.GetPolicy AgentRunner.cs` = 3 (>= 1); `grep -c 'Equal(7, toolSpans.Length)' DecisionTracingTests.cs` = 1 (>= 1); `dotnet test --project tests/Carimbo.Agent.Tests` 123 of 123; `just dotnet-check` exit 0, 2392 of 2392.

---
*Phase: 07-deterministic-checks*
*Completed: 2026-11-30*
