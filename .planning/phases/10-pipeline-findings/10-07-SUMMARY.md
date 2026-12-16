---
phase: 10-pipeline-findings
plan: 07
subsystem: cost-accounting
tags: [incurred-cost, cost-cap, scripted-host, e2e, dotnet, pytest]

requires:
  - phase: 10-pipeline-findings
    provides: "10-01 LlmGatewayException.AttemptEvidence and ProvablyUnbilled; 10-04 the order-independent tally with assumed_unknown_calls"
provides:
  - IncurredCost.Of(response, failureKind, provablyUnbilled) in EvalEndpoint.cs, shared by extraction attempts and decision steps
  - InfrastructureFailure.ProvablyUnbilled and AgentFailure.ProvablyUnbilled (replace HttpAttempts; not on the wire)
  - failure.http_attempts scripting in the scripted host
  - python/tests/test_e2e_unbilled_outage.py, the e2e pair over HTTP
affects: [10-09 documentation of D-01 and D-03]

plan_head_before: d88ab16931f388c4c35745e83280b428db25ef8f
plan_head_after: c670fd8b35ed6e0a52ad3a72afbe976d34c53087

actuals:
  tokens: 12000
  tasks: 2
  commits: 3

tech-stack:
  added: []
  patterns:
    - "The cost rule keys on one bool fact from the gateway; kind and last status stay labels"
    - "A scripted failure takes optional per-attempt evidence; without it the failure behaves as before"

key-files:
  created:
    - python/tests/test_e2e_unbilled_outage.py
  modified:
    - dotnet/tests/Carimbo.ScriptedHost/Program.cs
    - dotnet/src/Carimbo.Extraction/InvoiceExtractor.cs
    - dotnet/src/Carimbo.Api/EvalEndpoint.cs
    - dotnet/src/Carimbo.Api/DecisionEndpoint.cs
    - dotnet/src/Carimbo.Agent/AgentResult.cs
    - dotnet/src/Carimbo.Agent/AgentRunner.cs
    - dotnet/tests/Carimbo.Api.Tests/EvalEndpointTests.cs
    - dotnet/tests/Carimbo.Api.Tests/DecisionEndpointTests.cs

key-decisions:
  - "IncurredCost.Of returns 0 for a cache miss or a ProvablyUnbilled failure and null for every other failure; the kind and the last status no longer decide cost (D-01, D-03, D-16)"
  - "InfrastructureFailure and AgentFailure carry a bool, never the evidence list, so AgentTerminalStateTests equality assertions hold and nothing new is on the wire (D-03)"
  - "Task 1 bridged the decision path through LlmGatewayException.ProvablyUnbilledByStatus; Task 2 removed the bridge"

requirements-completed: [DEBT-08]

coverage:
  - id: D1
    description: "A scripted outage where no attempt was sent runs all three skeleton cases to infrastructure_failure at incurred_cost_usd 0.00000000, spent and assumed 0, without a cost_cap stop"
    requirement: DEBT-08
    verification:
      - kind: e2e
        ref: "python/tests/test_e2e_unbilled_outage.py#test_an_outage_where_no_attempt_was_sent_costs_nothing_and_runs_every_case"
        status: pass
    human_judgment: false
  - id: D2
    description: "A may-be-billed outage (not_sent, maybe_sent) still stops on cost_cap after exactly two dispatched cases with assumed_unknown_calls 2 and assumed 0.10"
    requirement: DEBT-08
    verification:
      - kind: e2e
        ref: "python/tests/test_e2e_unbilled_outage.py#test_an_outage_that_may_have_been_billed_still_stops_on_the_cost_cap"
        status: pass
    human_judgment: false
  - id: D3
    description: "Both endpoints read the evidence-based rule: [not sent x3] and [not sent, 400] free, [429, 500], [not sent, maybe sent] and an empty list unknown, every earlier value unchanged"
    requirement: DEBT-08
    verification:
      - kind: unit
        ref: "dotnet/tests/Carimbo.Api.Tests/EvalEndpointTests.cs#A_failure_is_free_only_when_the_evidence_shows_every_attempt_unbilled"
        status: pass
      - kind: unit
        ref: "dotnet/tests/Carimbo.Api.Tests/DecisionEndpointTests.cs#A_step_failure_is_free_only_when_the_evidence_shows_every_attempt_unbilled"
        status: pass
    human_judgment: false

duration: 25min
completed: 2026-12-15
status: complete
---

# Phase 10 Plan 07: unbilled outages cost US$0 on the wire and in a run Summary

**`incurred_cost_usd` is now US$0 for a failure whose every HTTP attempt was provably unbilled, at both endpoints from one `ProvablyUnbilled` bool, and an outage scripted as never sent runs to completion over HTTP while a may-be-billed one still stops on the cap.**

## Commits

| Task | Commit | Message |
|------|--------|---------|
| 1 (tracer) | `21debf1` | feat(10-07): unbilled outages cost US$0, scripted per-attempt evidence over HTTP |
| 2 RED | `b042d4d` | test(10-07): evidence rows for incurred cost at both endpoints |
| 2 GREEN | `c670fd8` | feat(10-07): decision steps carry the provably-unbilled fact |

## What changed

- `IncurredCost.Of(LlmResponse?, LlmFailureKind?, bool provablyUnbilled = false)`: no response gives `0m` for a cache miss or `provablyUnbilled`, else null; the answered branch is untouched. Summaries rewritten to the D-01 wording.
- `InfrastructureFailure` and `AgentFailure` replace `int HttpAttempts` with `bool ProvablyUnbilled`, built from `ex.ProvablyUnbilled`. Only the cost rule read the old member.
- Scripted host: `failure.http_attempts` is a list of `"not_sent"`, `"maybe_sent"` or an integer status; it becomes `attemptEvidence` with `httpAttempts` set to its length. Without it the failure is built as before. An unknown element is a bad request.
- `test_e2e_unbilled_outage.py` (module-scoped host, cache off, scripts rewritten before each run; cap 0.10, reserve 0.05, concurrency 1):
  - `["not_sent" x3]`: exit 0, `stopped_reason` null, `Decimal(spent_usd) == 0`, `Decimal(assumed_usd) == 0`, three records, each `infrastructure_failure` with `incurred_cost_usd` `"0.00000000"` (response and every attempt).
  - `["not_sent", "maybe_sent"]`: exit 3, `stopped_reason` `cost_cap`, exactly two records with null incurred cost, `assumed_usd` 0.10, `assumed_unknown_calls` 2.
- Endpoint tests added (both with `attemptEvidence` thrown from the scripted gateway): `EvalEndpointTests.A_failure_is_free_only_when_the_evidence_shows_every_attempt_unbilled` (5 rows: `not_sent,not_sent,not_sent`; `not_sent,400`; `429,500`; `not_sent,maybe_sent`; empty), `DecisionEndpointTests.A_step_failure_is_free_only_when_the_evidence_shows_every_attempt_unbilled` (5 rows: `not_sent,not_sent`; `not_sent,400`; `not_sent,maybe_sent`; `429,500`; empty), and the shared `EvalEndpointTests.AttemptEvidence(spec)` helper. Every existing incurred-cost test is unchanged and passes.

## TDD (Task 2)

- **RED:** the two free rows of the decision theory (`not_sent,not_sent` and `not_sent,400`) failed with null where `"0.00000000"` was expected, because the decision path still used last status plus attempt count. The extraction rows already passed (Task 1 moved that path), so the RED is the decision half. Semantic assessment: the target tests ran and failed on the planned incurred-cost assertion, not a compile or fixture fault. The runner emits Microsoft.Testing.Platform console text, which `gsd_run check tdd-red-evidence` has no adapter for; the evidence is the console log read by hand.
- **GREEN:** `AgentFailure.ProvablyUnbilled`, built in `AgentRunner`, read by `DecisionStepBody.IncurredAmount`; Task 1's bridge removed.
- **REFACTOR:** none.

## Verification

- `just dotnet-check` exits 0 (2553 tests, none failing, formatting clean).
- `pytest python/tests/test_e2e_unbilled_outage.py -q -m e2e`: 2 passed. `ruff check`, `ruff format --check` and `pyright` on `python` are clean.
- `git diff --quiet v1.0 -- data evals schema python/src/carimbo_models dotnet/src/Carimbo.Extraction/PromptCatalog.cs` exits 0: no golden, fixture or published run moved.
- Acceptance greps: `http_attempts` in the scripted host 4, `bool ProvablyUnbilled` in InvoiceExtractor 1 and in AgentResult 1, `int httpAttempts = 1` in EvalEndpoint 0, `ProvablyUnbilledByStatus` in DecisionEndpoint 0, `attemptEvidence` in DecisionEndpointTests 1.

## Deviations from Plan

None - plan executed exactly as written. Two shape choices inside the plan's latitude: the evidence helper is a static `AttemptEvidence(string spec)` in `EvalEndpointTests` (reached from `DecisionEndpointTests` through its existing `using static`), and the e2e docstring and comments were wrapped to the project's 100-column ruff limit.

## Authentication Gates

None.

## Known Stubs

None.

## Threat Flags

None. No new endpoint, auth path or schema; T-10-23 (US$0 only from `ProvablyUnbilled` or a cache miss, pinned at both endpoints and by the may-be-billed e2e branch) and T-10-24 (no golden or published run moved) are mitigated. T-10-25 stands: the scripted evidence lives under tests and is never referenced by the Api project.

## Issues Encountered

None. The scripted host and Api processes started by the e2e test were stopped by its fixture; none were left running.

## Next Phase Readiness

Plan 10-09 can document D-01 and D-03 with the final names above. The LlmSpike probes still read `HttpStatus` and `HttpAttempts` from `LlmGatewayException`, which this plan did not touch.

## Self-Check: PASSED

- Created file `python/tests/test_e2e_unbilled_outage.py` exists; commits `21debf1`, `b042d4d`, `c670fd8` are ancestors of HEAD; `git rev-list --count` from the plan base gives 3.
- All task acceptance criteria and the plan-level verification re-run and pass (see Verification).
