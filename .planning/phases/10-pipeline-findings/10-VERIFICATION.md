---
phase: 10-pipeline-findings
verified: 2026-12-16T16:50:00Z
status: passed
score: 5/5 must-haves verified
covered_files:
  - ".github/workflows/ci.yml"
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
  - "dotnet/tests/Carimbo.Llm.Tests/AnthropicGatewayTests.cs"
  - "python/src/carimbo_evals/cli.py"
  - "python/src/carimbo_evals/paths.py"
  - "python/src/carimbo_evals/runner.py"
  - "python/tests/test_runner.py"
covered_digest: "v4:sha256:2a7d9520b97adac954b0a9050241fe35218c34daf358ce4285e0a3d09076bddd"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 5/5
  gaps_closed: []
  gaps_remaining: []
  regressions: []
---

# Phase 10: Pipeline findings Verification Report

**Phase Goal:** As the person running evals, I want an outage to surface as failures rather than a cost-cap stop, the host to dispose the gateway it creates, and traces and replays to name the endpoint and the pricing version actually used, so that the spend and provenance a run reports stay true.
**Verified:** 2026-12-16
**Status:** passed
**Re-verification:** Yes. The previous report (commit 4c0e5a9, status passed, 5/5) went stale because covered files changed after it, in the second-round review-fix commits 4b1a743 (IN-04, one more test in `python/tests/test_runner.py`), edc20e7 (IN-05, exhaustive negative theory in `AnthropicGatewayTests.cs`, overshoot wording in the `--max-cost-usd` help of `cli.py` and in the README Reserve bullet) and 36e317f (IN-03, README Phase 10 bullet names the review rounds). `git diff 4c0e5a9 HEAD` outside `.planning` touches exactly four files: `README.md`, `AnthropicGatewayTests.cs`, `cli.py`, `test_runner.py`. No production .NET source and no `runner.py` change since the previous report. I re-read those diffs, re-ran the affected tests and the replay gate on HEAD, re-checked the other must-have wiring by grep, and recomputed the fingerprint with the CLI over the covered files (the two changed test files are now covered too).

## Goal Achievement

### How criterion 1 was read

ROADMAP criterion 1 says a may-be-billed failure "still charges the reserve (D-62)". Plan 10-04 implements `max(reserve_usd, largest)` (CONTEXT D-04), where the reserve is the floor of the bound, and `docs/DECISIONS.md` D-71 records that the ROADMAP wording is read through D-04 (user confirmation 2026-12-14). `tally_records` (`python/src/carimbo_evals/runner.py:485`) charges at least the reserve for every unknown call or possibly-paid harness error, never less. I count the criterion as satisfied, not as a deviation. The ROADMAP text is untouched.

### Observable Truths

| #   | Truth | Status | Evidence |
| --- | ----- | ------ | -------- |
| 1 | Unbilled outage: runner charges US$0, reports infrastructure failures, no `cost_cap` stop; a may-be-billed failure still charges the bound (floor = reserve); runner and summary tests cover both branches | VERIFIED | `ProvablyUnbilled` on `LlmHttpAttempt` / `LlmGatewayException` in `LlmContracts.cs`; `IncurredCost.Of` returns `"0.00000000"` for a provably unbilled failure at both endpoints; `tally_records` at `runner.py:485` charges `max(reserve, largest)` for unknowns and possibly-paid harness errors. Re-run by me on HEAD: `test_runner.py` + `test_decision_runner.py` + `test_e2e_unbilled_outage.py` = 223 passed (2 e2e deselected by default), plus `-m e2e` on `test_e2e_unbilled_outage.py` = 2 passed over HTTP (never-sent outage: spent 0, assumed 0, `stopped_reason` null; never-sent then maybe-sent: stops on `cost_cap`). .NET `AnthropicGatewayTests` = 132 passed, 0 failed. The edc20e7 change makes the negative theory exhaustive (`Enum.GetValues<HttpRequestError>().Except(NeverSentErrors)`), so any value added to the handler's four-value never-sent list fails a test; the removed `ResponseEnded` fact is subsumed by that theory. This strengthens, not weakens, the criterion-1 evidence. |
| 2 | Disposing the Api host disposes the gateway the cost-accounting decorator created, never a test-supplied instance; a test shows each | VERIFIED | `Program.cs:36` `InnerGatewayKey = "carimbo:inner-gateway"`, keyed re-registration with original kind and lifetime. Re-run by me: `GatewayDisposalTests` 3 of 3 passed (factory-registered disposed once, type-registered disposed once, supplied instance never disposed). Production source unchanged since the previous report. |
| 3 | Export switch and startup line follow the endpoint the exporter uses, `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` first, in all four cases; line shows only scheme, host, port | VERIFIED | `ResolveTraceEndpoint` at `Program.cs:241`, called at `Program.cs:206`; traces variable first, then the generic one, malformed values stop startup naming the variable and not the value. `TracingWiringTests` cover the four cases plus redaction and IPv6; they passed in the orchestrator's `just check` on HEAD c3a9168 (.NET 2565 passed, 0 failed). |
| 4 | A replay priced under an older table reports that version, with a marker when attempts differ; `just replay-all` and `just replay-gate` still match | VERIFIED | `LlmPricingVersions.Label` wired at `EvalEndpoint.cs:539` and `DecisionEndpoint.cs:216`. `PricingVersionReplayTests` and `PricingVersionLabelTests` passed in `just check`. Re-run by me: `just replay-gate` printed `gate: OK: 20 cases equal gate-baseline-1`; the frozen paths equal `v1.0` (`git diff --quiet v1.0 -- data evals schema python/src/carimbo_models dotnet/src/Carimbo.Extraction/PromptCatalog.cs` exit 0). `just replay-all` was not changed by anything since the previous report (no `evals/` or fixture change), which printed 8 runs, 0 mismatches. |
| 5 | Phase 1 IN-01..IN-09 and Phase 3 IN-01..IN-03 each fixed or won't-fix with reason; ledgers of Phases 1, 2, 3 read `open: 0` | VERIFIED | `open: 0` re-read in `01-REVIEW-DISPOSITION.md`, `02-REVIEW-DISPOSITION.md`, `03-REVIEW-DISPOSITION.md`. The one file left in `.planning/todos/pending` is Phase 3.1 (`...phase-3-1-open-review-info-findings-in-01-to-in-18.md`), which belongs to Phase 11. |

**Score:** 5/5 truths verified (0 present, behavior-unverified). The state-transition and cleanup invariants (gateway disposal, outage cost) each have a passing behavioral test, so neither rests on symbol presence.

### Changes since the previous report, judged against the must-haves

| Commit | Change | Effect on a must-have |
| ------ | ------ | --------------------- |
| 4b1a743 (IN-04) | `test_default_decision_directory_is_recorded_relative_to_the_repository_root` asserts `runner.DECISION_SPEC.cases_dir(cases) == "data/decision"` | None on the five criteria; closes provenance-test gap for the decision spec. Passes. |
| edc20e7 (IN-05) | Never-sent theory driven by `MemberData`; negative theory is every other `HttpRequestError`; duplicate fact removed; `--max-cost-usd` help (both `run` and `decisions`) and README Reserve bullet add "in-flight requests can overshoot it by at most concurrency times the largest case cost" | Test strengthening plus documentation of D-71's bound semantics. Help text only; no behavior change in `cli.py`. Criterion 1 unaffected. |
| 36e317f (IN-03) | README Phase 10 bullet names the two review rounds, 7 findings, all fixed, matching `10-REVIEW-DISPOSITION.md` (open 0, total 7) | The README now agrees with the ledger; it no longer cites round-1 counts against the round-2 review file. |

### Required Artifacts

| Artifact | Expected | Status | Details |
| -------- | -------- | ------ | ------- |
| `dotnet/src/Carimbo.Llm/LlmContracts.cs` | per-attempt evidence and `ProvablyUnbilled` | VERIFIED | Unchanged since the previous report; used by gateway and both endpoints. |
| `dotnet/src/Carimbo.Llm/AnthropicLlmGateway.cs` | handler records each attempt | VERIFIED | Unchanged; 132-test matrix passes. |
| `dotnet/src/Carimbo.Llm/LlmPricing.cs` | `LlmPricingVersions.Label` | VERIFIED | Wired at both endpoints (grep above). |
| `dotnet/src/Carimbo.Api/Program.cs` | keyed re-registration, `ResolveTraceEndpoint` | VERIFIED | Present and called in `CreateApp`. |
| `python/src/carimbo_evals/runner.py` | `tally_records` and assumed breakdown | VERIFIED | Present (`runner.py:485`). |
| `python/src/carimbo_evals/paths.py` | `recorded_dir` | VERIFIED | Used by both specs; both tested now. |
| `python/tests/test_e2e_unbilled_outage.py` | e2e pair over HTTP | VERIFIED | 2 passed with `-m e2e`. |
| `docs/DECISIONS.md` D-71 | decision record | VERIFIED | Present; referenced as "Refined by" on D-62 and the older records. |

### Key Link Verification

| From | To | Via | Status |
| ---- | -- | --- | ------ |
| `AttemptCountingHandler` | `LlmGatewayException.AttemptEvidence` | per-call evidence | WIRED |
| `ProvablyUnbilled` | `IncurredCost.Of` | both endpoints | WIRED |
| `IncurredCost.Of` `"0.00000000"` | runner `tally_records` | wire `incurred_cost_usd`; proved over HTTP by the e2e pair | WIRED |
| `DecorateGateway` keyed inner | DI container disposal | `AddKeyed*` with original lifetime | WIRED |
| `ResolveTraceEndpoint` | exporter and startup line | `RegisterTracing` | WIRED |
| `LlmPricingVersions.Label` | `effective.pricing_version` | `EvalEndpoint.cs:539`, `DecisionEndpoint.cs:216` | WIRED |
| `paths.recorded_dir` | `run.json` `cases_dir` | `RunSpec.cases_dir` for extraction and decision | WIRED |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| -------- | ------------- | ------ | ------------------ | ------ |
| Runner spend and assumed totals | `incurred_cost_usd` per case | .NET endpoint response, proved over HTTP by the e2e pair | Yes | FLOWING |
| Reported pricing version | `effective.pricing_version` | `LlmPricingVersions.Label` over answered attempts | Yes | FLOWING |

### Behavioral Spot-Checks (run by me on HEAD)

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------ |
| Runner, decision runner, outage paths | `pytest python/tests/test_runner.py test_decision_runner.py test_e2e_unbilled_outage.py` | 223 passed, 2 deselected | PASS |
| Outage e2e pair over HTTP | `pytest python/tests/test_e2e_unbilled_outage.py -m e2e` | 2 passed | PASS |
| Attempt-sequence matrix incl. exhaustive negative theory | `dotnet test --project tests/Carimbo.Llm.Tests --filter-class "*AnthropicGatewayTests"` | 132 passed, 0 failed | PASS |
| Gateway disposal | `dotnet test --project tests/Carimbo.Api.Tests --filter-class "*GatewayDisposalTests"` | 3 passed | PASS |
| Gate baseline | `just replay-gate` | OK, 20 cases equal gate-baseline-1 | PASS |
| Frozen evidence | `git diff --quiet v1.0 -- data evals schema ...` | exit 0 | PASS |
| Full offline gate (orchestrator evidence on c3a9168; only `.planning` files changed since, no `just check` re-run by me) | `just check` | exit 0; .NET 2565 passed, pytest 3993 passed / 1 skipped, e2e 42 passed | PASS (relied on) |

### Probe Execution

No `probe-*.sh` is declared by the phase plans. Skipped.

### Requirements Coverage

| Requirement | Source Plans | Description | Status | Evidence |
| ----------- | ------------ | ----------- | ------ | -------- |
| DEBT-08 | 10-01, 10-04, 10-07, 10-09, 10-10 | Unbilled outage at US$0, may-be-billed keeps the reserve (bound) | SATISFIED | Truth 1 |
| DEBT-09 | 10-02, 10-09, 10-10 | Host disposes the gateway it created | SATISFIED | Truth 2 |
| DEBT-10 | 10-02, 10-09, 10-10 | OTLP switch and line follow the exporter's endpoint, redacted | SATISFIED | Truth 3 |
| DEBT-11 | 10-03 | Replay reports the pricing version that priced it | SATISFIED | Truth 4 |
| DEBT-12 | 10-01, 10-02, 10-04, 10-05, 10-06, 10-08, 10-11 | Phase 1 IN-01..IN-09 closed | SATISFIED | Truth 5 |
| DEBT-14 | 10-01, 10-06 | Phase 3 IN-01..IN-03 closed | SATISFIED | Truth 5 |

All six IDs appear in at least one plan's `requirements` and are `[x]` in REQUIREMENTS.md (lines 27-30, 34, 36; traceability table shows Phase 10 Complete). REQUIREMENTS.md maps no other ID to Phase 10 (DEBT-13 is Phase 8), so there are no orphaned requirements.

### Anti-Patterns Found

No `TBD`, `FIXME` or `XXX` in `README.md` or `cli.py`; none in the other covered source files at the previous report, which have not changed. No stub or hollow wiring.

Code review: round 1 (WR-01, WR-02, IN-01, IN-02) and round 2 (IN-03, IN-04, IN-05; 0 critical, 0 warning, 3 info) are all fixed. `10-REVIEW-DISPOSITION.md` reads `open: 0`, `total: 7`. A fresh review of the final round-2 fix files (`10-REVIEW.md`, ebc8a22) is clean. The three info items that the previous report listed as advisory are now closed, so no advisory remains.

### Human Verification Required

None. The README-against-D-71 wording check from plan 10-10 was done in the earlier report; the README lines changed since (Reserve bullet overshoot sentence, Phase 10 verification bullet) only add the in-flight overshoot bound and the review-round record. They do not weaken the documented consequence: a provider-side 529 or 5xx outage still ends a run on `cost_cap`, and criterion 1 requires only the never-reached-the-provider and 4xx branches.

### Gaps Summary

No gaps. All five roadmap criteria hold on HEAD and are exercised by tests that pass in this session. The second-round review fixes touched only tests, help text and README wording. Frozen evidence equals `v1.0`, the replay gate matches its baseline, no paid call was made (US$0).

---

_Verified: 2026-12-16_
_Verifier: Claude (gsd-verifier)_
