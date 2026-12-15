---
phase: 10-pipeline-findings
verified: 2026-12-15T17:00:00Z
status: passed
score: 5/5 must-haves verified
covered_files:
  - ".planning/phases/10-pipeline-findings/10-01-PLAN.md"
  - ".planning/phases/10-pipeline-findings/10-01-SUMMARY.md"
  - ".planning/phases/10-pipeline-findings/10-02-PLAN.md"
  - ".planning/phases/10-pipeline-findings/10-02-SUMMARY.md"
  - ".planning/phases/10-pipeline-findings/10-03-PLAN.md"
  - ".planning/phases/10-pipeline-findings/10-03-SUMMARY.md"
  - ".planning/phases/10-pipeline-findings/10-04-PLAN.md"
  - ".planning/phases/10-pipeline-findings/10-04-SUMMARY.md"
  - ".planning/phases/10-pipeline-findings/10-05-PLAN.md"
  - ".planning/phases/10-pipeline-findings/10-05-SUMMARY.md"
  - ".planning/phases/10-pipeline-findings/10-06-PLAN.md"
  - ".planning/phases/10-pipeline-findings/10-06-SUMMARY.md"
  - ".planning/phases/10-pipeline-findings/10-07-PLAN.md"
  - ".planning/phases/10-pipeline-findings/10-07-SUMMARY.md"
  - ".planning/phases/10-pipeline-findings/10-08-PLAN.md"
  - ".planning/phases/10-pipeline-findings/10-08-SUMMARY.md"
  - ".planning/phases/10-pipeline-findings/10-09-PLAN.md"
  - ".planning/phases/10-pipeline-findings/10-09-SUMMARY.md"
  - ".planning/phases/10-pipeline-findings/10-10-PLAN.md"
  - ".planning/phases/10-pipeline-findings/10-10-SUMMARY.md"
  - ".planning/phases/10-pipeline-findings/10-11-PLAN.md"
  - ".planning/phases/10-pipeline-findings/10-11-SUMMARY.md"
  - "README.md"
  - "docs/DECISIONS.md"
  - "dotnet/src/Carimbo.Api/DecisionEndpoint.cs"
  - "dotnet/src/Carimbo.Api/EvalEndpoint.cs"
  - "dotnet/src/Carimbo.Api/Program.cs"
  - "dotnet/src/Carimbo.Llm/AnthropicLlmGateway.cs"
  - "dotnet/src/Carimbo.Llm/LlmContracts.cs"
  - "dotnet/src/Carimbo.Llm/LlmPricing.cs"
  - "python/src/carimbo_evals/runner.py"
covered_digest: "v4:sha256:55668f988d7953909b0b827e7a3e7de09acb1afc02a74715bb8e8dec325aebb4"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 10: Pipeline findings Verification Report

**Phase Goal:** As the person running evals, I want an outage to surface as failures rather than a cost-cap stop, the host to dispose the gateway it creates, and traces and replays to name the endpoint and the pricing version actually used, so that the spend and provenance a run reports stay true.
**Verified:** 2026-12-15
**Status:** passed
**Re-verification:** No, initial verification

## Goal Achievement

### How criterion 1 was read

ROADMAP criterion 1 says a may-be-billed failure "still charges the reserve (D-62)". Plan 10-04 implements `max(reserve_usd, largest)` (CONTEXT D-04), where the reserve is the floor of the bound, and `docs/DECISIONS.md` D-71 records that the ROADMAP wording is read through D-04. I judged the criterion on that reading: a may-be-billed failure is charged at least the reserve and never less, which is the conservative intent of the criterion. `tally_records` (`python/src/carimbo_evals/runner.py:484`) charges `max(reserve_usd, largest)` per unknown call or possibly-paid harness error, so the reserve is a lower bound in every case. The ROADMAP text is untouched, and the reading is recorded in D-71 with the user's 2026-12-14 confirmation. I count this as satisfied, not as a deviation.

### Observable Truths

| #   | Truth | Status | Evidence |
| --- | ----- | ------ | -------- |
| 1 | Unbilled outage: runner charges US$0, reports infrastructure failures, no `cost_cap` stop; a may-be-billed failure still charges the bound (floor = reserve); runner and summary tests cover both branches | VERIFIED | `LlmHttpAttempt.ProvablyUnbilled` and `LlmGatewayException.ProvablyUnbilled` (`LlmContracts.cs:347-396`): true only when evidence is non-empty and every attempt was `NotSent` or got a 4xx other than 408/499. `AttemptCountingHandler` (`AnthropicLlmGateway.cs:640-667`) marks `NotSent` only for four connect-phase `HttpRequestError` values. `IncurredCost.Of` (`EvalEndpoint.cs:757`) returns 0 for a provably unbilled failure; `DecisionEndpoint.cs:318` passes the same fact. Runner: `_read_completed` treats `"0.00000000"` as a known zero (not unpriced), `tally_records` charges the bound. Tests: `test_runner.py` 706/728, `test_decision_runner.py` 590/610, `test_grader.py:1358` and `test_decision_grader.py:744`, plus the .NET attempt-sequence matrix in `AnthropicGatewayTests` (120/120 pass). Over HTTP: `python/tests/test_e2e_unbilled_outage.py` 2 passed (run by me): never-sent outage gives spent 0, assumed 0, `stopped_reason` null, all three cases `infrastructure_failure` at `"0.00000000"`; never-sent then maybe-sent stops on `cost_cap` after two cases with assumed 0.10. |
| 2 | Disposing the Api host disposes the gateway the cost-accounting decorator created, never a test-supplied instance; a test shows each | VERIFIED | `DecorateGateway` (`Program.cs:422-470`) re-registers the original under keyed `carimbo:inner-gateway` with the same kind and lifetime, so the container owns factory/type registrations and not an `ImplementationInstance`. `GatewayDisposalTests` (3 tests, run by me, 3/3 pass): factory-registered disposed once, type-registered disposed once, supplied instance never disposed. |
| 3 | Export switch and startup line follow the endpoint the exporter uses, `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` first, in all four cases; line shows only scheme, host, port | VERIFIED | `ResolveTraceEndpoint` (`Program.cs:241`) checks the traces variable first, then the generic one, validates every set variable (absolute http/https with host, error names the variable and not the value); the exporter is added when either resolves and `options.Endpoint` is assigned when the traces variable wins. Startup line is `scheme://host:port (from VARIABLE)`. `TracingWiringTests`: neither, traces only, generic only, both, whitespace traces value, userinfo/path/query stripped, IPv6 brackets, malformed values (theory), and two loopback-receiver tests proving spans actually reach the receiver named by the line. All pass in the 2553-test .NET run. |
| 4 | A replay whose attempts were priced under an older table reports that version, with a marker when attempts differ; `just replay-all` and `just replay-gate` still match | VERIFIED | `LlmPricingVersions.Label` (`LlmPricing.cs:139`) takes the distinct versions of priced answered attempts (cache hits included), returns one as is, several as `mixed:a,b` sorted ordinally, host version when none; used at `EvalEndpoint.cs:539` and `DecisionEndpoint.cs:216`. `PricingVersionReplayTests` (extraction and decision, single older table, mixed, unpriced-only, fresh host) and `PricingVersionLabelTests` pass. I ran `just replay-gate` (exit 0, "gate: OK: 20 cases equal gate-baseline-1") and `just replay-all` (exit 0, "8 run(s), 0 did not match"). |
| 5 | Phase 1 IN-01..IN-09 and Phase 3 IN-01..IN-03 each fixed or won't-fix with reason; ledgers of Phases 1, 2, 3 read `open: 0` | VERIFIED | `01-REVIEW-DISPOSITION.md` `open: 0` of 17 (IN-01..IN-09 all `fixed` with plan and commit); `02-REVIEW-DISPOSITION.md` `open: 0` of 15 (WR-04, WR-05 fixed); `03-REVIEW-DISPOSITION.md` `open: 0` of 8 (WR-02, WR-04, IN-01, IN-02, IN-03 fixed). Every cited short sha resolves with `git cat-file` (none missing). Six folded todos are in `.planning/todos/completed/`. The one file still in `todos/pending` is Phase 3.1, which belongs to Phase 11. |

**Score:** 5/5 truths verified (0 present, behavior-unverified). The state-transition and cleanup invariants (disposal, outage cost) each have a passing behavioral test, so none rests on symbol presence.

### Frozen evidence and gates (re-run by me)

| Check | Result |
| ----- | ------ |
| `git diff --quiet v1.0 -- data evals schema python/src/carimbo_models dotnet/src/Carimbo.Extraction/PromptCatalog.cs` | exit 0, frozen paths byte-identical to `v1.0` |
| `just dotnet-check` | build 0 warnings, format clean, 2553 of 2553 tests pass |
| `just py-check` | 3990 passed, 1 skipped, 42 deselected (e2e/live), exit 0 |
| `just replay-gate` | exit 0, 20 cases equal `gate-baseline-1` |
| `just replay-all` | exit 0, 8 runs, 0 mismatches |
| `just docs-check` | `docs ok` (range D-18 to D-71 agrees in justfile, AGENTS.md and README.md) |
| e2e `test_e2e_unbilled_outage.py` | 2 passed |
| Live paid recipe | none run (US$0) |

### Required Artifacts

| Artifact | Expected | Status | Details |
| -------- | -------- | ------ | ------- |
| `dotnet/src/Carimbo.Llm/LlmContracts.cs` | per-attempt evidence type and `ProvablyUnbilled` | VERIFIED | Substantive, used by gateway, extractor, agent, both endpoints. `NotConfigured` removed. |
| `dotnet/src/Carimbo.Llm/AnthropicLlmGateway.cs` | handler records every attempt; 408 to Timeout, 409 to ServerError | VERIFIED | `KindOf` arms present; handler classification as described. |
| `dotnet/src/Carimbo.Llm/LlmPricing.cs` | `LlmPricingVersions.Label` | VERIFIED | Wired at both endpoints. |
| `dotnet/src/Carimbo.Api/Program.cs` | keyed re-registration, `ResolveTraceEndpoint` | VERIFIED | Wired in `CreateApp` (lines 177, 206). |
| `python/src/carimbo_evals/runner.py` | `tally_records`, assumed breakdown | VERIFIED | Used by close and by `--resume`; `assumed_harness_errors` and `assumed_unknown_calls` written to `run.json`. |
| `python/tests/test_e2e_unbilled_outage.py` | e2e pair over HTTP | VERIFIED | Passes. |
| `docs/DECISIONS.md` D-71 | decision record with documentation check | VERIFIED | Lists nine documentation pages checked and states they are silent on 529/5xx billing. |

### Key Link Verification

| From | To | Via | Status |
| ---- | -- | --- | ------ |
| `AttemptCountingHandler` | `LlmGatewayException.AttemptEvidence` | `CallState.Evidence` passed in `Classify` | WIRED |
| `InfrastructureFailure` / `AgentFailure.ProvablyUnbilled` | `IncurredCost.Of` | `EvalEndpoint.cs:650`, `DecisionEndpoint.cs:318` | WIRED |
| `IncurredCost.Of` `"0.00000000"` | runner `_read_completed` / `tally_records` | wire `incurred_cost_usd` | WIRED (proved over HTTP by the e2e pair) |
| `DecorateGateway` keyed inner | DI container disposal | `AddKeyed*` with original lifetime | WIRED |
| `ResolveTraceEndpoint` | `AddOtlpExporter` and startup line | `RegisterTracing` | WIRED |
| `LlmPricingVersions.Label` | `effective.pricing_version` | both endpoints | WIRED |

### Requirements Coverage

| Requirement | Source Plans | Description | Status | Evidence |
| ----------- | ------------ | ----------- | ------ | -------- |
| DEBT-08 | 10-01, 10-04, 10-07, 10-09, 10-10 | Unbilled outage at US$0, may-be-billed keeps the reserve (bound) | SATISFIED | Truth 1 |
| DEBT-09 | 10-02, 10-09, 10-10 | Host disposes the gateway it created | SATISFIED | Truth 2 |
| DEBT-10 | 10-02, 10-09, 10-10 | OTLP switch and line follow the exporter's endpoint, redacted | SATISFIED | Truth 3 |
| DEBT-11 | 10-03 | Replay reports the pricing version that priced it | SATISFIED | Truth 4 |
| DEBT-12 | 10-01, 10-02, 10-04, 10-05, 10-06, 10-08, 10-11 | Phase 1 IN-01..IN-09 closed | SATISFIED | Truth 5, `01-REVIEW-DISPOSITION.md` |
| DEBT-14 | 10-01, 10-06 | Phase 3 IN-01..IN-03 closed | SATISFIED | Truth 5, `03-REVIEW-DISPOSITION.md` |

All six phase requirement IDs appear in at least one plan's `requirements`. REQUIREMENTS.md maps no further ID to Phase 10 (DEBT-13 is Phase 8), so there are no orphaned requirements.

### Anti-Patterns Found

No debt marker (`TBD`/`FIXME`/`XXX`) was introduced by the phase that the build or tests surface, and no stub or hollow wiring turned up in the paths above. The code review (`10-REVIEW.md`) reports 0 critical, 2 warnings and 2 info, all recorded open in `10-REVIEW-DISPOSITION.md`. I judged each against the phase must-haves.

| Finding | Severity | Defeats a must-have? | Assessment |
| ------- | -------- | -------------------- | ---------- |
| WR-01: default case directories are absolute (`paths.py`), so a run started without `--cases` writes an absolute `cases_dir` into `run.json` | Warning | No | The directory is a true value and is not used by grading or the score projection (`grader.py` takes `cases_dir` as a parameter). All 8 published runs and the recipes pass `--cases` explicitly, so frozen evidence is unaffected (frozen-path diff is empty). It is a provenance hygiene problem for a future `publish` of a default-path run, not a goal failure. Recommend fixing in Phase 11 or a quick task. |
| WR-02: `ci.yml` jobs have no `timeout-minutes` | Warning | No | CI hardening outside the five criteria. Recommend a quick task; job names must stay `dotnet`, `python`, `contract`. |
| IN-01: close-time `spent + assumed` can exceed the cap with `stopped_reason` null | Info | No | Intentional and documented in D-71 (dispatch reads the running total, the reported total is computed at close). Criterion 1 only requires that the cap stop fire for may-be-billed failures, which the e2e pair shows. |
| IN-02: handler `NotSent` classification tested for `ConnectionError` only | Info | No | The review verified the four-value list on .NET 10 by running a probe. The remaining coverage is thin but the behavior holds. |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------ |
| Unbilled and may-be-billed outage over HTTP | `pytest python/tests/test_e2e_unbilled_outage.py -m e2e` | 2 passed | PASS |
| Gateway disposal | `dotnet test --project tests/Carimbo.Api.Tests --filter-class "*GatewayDisposalTests"` | 3/3 | PASS |
| Attempt-sequence matrix | `dotnet test --project tests/Carimbo.Llm.Tests --filter-class "*AnthropicGatewayTests"` | 120/120 | PASS |
| Gate baseline | `just replay-gate` | OK, 20 cases | PASS |
| All published runs | `just replay-all` | 8 match, 0 mismatch | PASS |

### README check against D-71 (the plan 10-10 human-check, done textually)

The README Phase 10 section (lines 126-139) and the "Not measured yet" bullet (line 410) were read against D-71. D-71 states that nine Anthropic documentation pages were checked on 2026-12-14 and are silent on billing a 529 or 5xx from the synchronous Messages API, so those statuses stay unknown and are charged the bound. The README says the same: "A 529, a 5xx, a 408, a 499, a timeout or a failure with no status stays unknown ... because Anthropic's documentation says nothing about billing them", and "Whether Anthropic bills a 529 or a 5xx response from the Messages API is not documented ... the free-4xx rule is a reasoned decision, not a documented one." It does not claim that the documentation says 5xx is unbilled, and it states that the 4xx rule is reasoned rather than documented. It cites US$0 spend for Phase 10. The check passes.

One consequence is worth stating plainly, not as a gap: a provider-side 529 or 5xx outage (as opposed to a connection or DNS outage, or a 4xx) still ends a run on `cost_cap`. That is the documented, user-confirmed decision (D-02 and D-71) and criterion 1 only requires the never-reached-the-provider and the 4xx branches, so it does not fail the phase.

### Re-fingerprint

Re-fingerprinted on 2026-12-15 after the phase-completion README edit (line 7, the Phase 10 Status row, and the `- Phase 10:` Verification bullet). I read the README diff against this report, D-71, 10-REVIEW.md, 10-VALIDATION.md and 10-SECURITY.md: it is accurate, the verdict is unchanged, and `covered_digest` was regenerated over the same 31 covered files. One inconsistency was found outside the README: `10-VALIDATION.md` frontmatter reads `nyquist_compliant: false` while its body checklist and approval line say it was set to true (see the report to the coordinator); it does not affect any must-have.

### Human Verification Required

None. Plan 10-10's human-check on the README wording was performed above.

### Remaining step before `/gsd-ship` (not a gap)

Per AGENTS.md and the ROADMAP phase-end note, the phase-completion commit still has to mark Phase 10 Complete in ROADMAP, set the README Status row (line 23) from `In progress` to `Complete (YYYY-MM-DD)`, and add a `- Phase 10:` Verification bullet linking this file. README line 7 ("is in progress until its verification") should change in the same commit. `python/tests/test_readme_drift.py` will fail `just check` until those mechanical parts hold, which is the intended guard.

### Gaps Summary

No gaps. All five roadmap criteria hold in the code and were exercised by tests that pass in this session. The frozen evidence is byte-identical to `v1.0`, replay-all and replay-gate match, and no paid call was made. Two review warnings are noted and do not defeat a must-have.

---

_Verified: 2026-12-15_
_Verifier: Claude (gsd-verifier)_
