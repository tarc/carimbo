---
phase: 10-pipeline-findings
verified: 2026-12-16T03:10:00Z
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
  - "python/src/carimbo_evals/cli.py"
  - "python/src/carimbo_evals/paths.py"
  - "python/src/carimbo_evals/runner.py"
covered_digest: "v4:sha256:517c356ec5ff73593737eb5abd3479c61ccea0e3f8005bcd8c9a7349fff986ab"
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
**Re-verification:** Yes. The previous report (8f3a1bb) went stale because covered files changed after it: the code-review fix commits 6432162 (WR-01, `paths.recorded_dir`), d92317a (WR-02, `timeout-minutes` on `ci.yml`), 0ea7822 (IN-01, cost-cap wording in `cli.py` and README), e4ac06d (IN-02, never-sent classification tested for all four connection errors) and 5c6977d (README records the four findings as fixed). Every must-have was re-checked against HEAD (de2c32a), and the fingerprint was recomputed with the CLI over the covered files, now including `cli.py`, `paths.py` and `ci.yml`.

## Goal Achievement

### How criterion 1 was read

ROADMAP criterion 1 says a may-be-billed failure "still charges the reserve (D-62)". Plan 10-04 implements `max(reserve_usd, largest)` (CONTEXT D-04), where the reserve is the floor of the bound, and `docs/DECISIONS.md` D-71 records that the ROADMAP wording is read through D-04 (user confirmation 2026-12-14). `tally_records` (`python/src/carimbo_evals/runner.py:485`) charges at least the reserve for every unknown call or possibly-paid harness error, never less. I count the criterion as satisfied, not as a deviation. The ROADMAP text is untouched.

### Observable Truths

| #   | Truth | Status | Evidence |
| --- | ----- | ------ | -------- |
| 1 | Unbilled outage: runner charges US$0, reports infrastructure failures, no `cost_cap` stop; a may-be-billed failure still charges the bound (floor = reserve); runner and summary tests cover both branches | VERIFIED | `LlmHttpAttempt.ProvablyUnbilled` and `LlmGatewayException.ProvablyUnbilled` (`LlmContracts.cs:347-396`): true only with non-empty evidence and every attempt unbilled; an empty list is never proof. `AttemptCountingHandler` marks `NotSent` only for the four connect-phase errors. `IncurredCost.Of` returns `"0.00000000"` for a provably unbilled failure at both endpoints. Runner: `tally_records` (`runner.py:485`) charges `max(reserve, largest)` for unknowns and possibly-paid harness errors. Re-run by me on HEAD: `test_e2e_unbilled_outage.py` + `test_runner.py` + `test_decision_runner.py` = 224 passed (includes both e2e pair over HTTP: never-sent outage gives spent 0, assumed 0, `stopped_reason` null; never-sent then maybe-sent stops on `cost_cap`). .NET `AnthropicGatewayTests` = 129 passed (was 120 before the IN-02 fix added the four-error matrix). |
| 2 | Disposing the Api host disposes the gateway the cost-accounting decorator created, never a test-supplied instance; a test shows each | VERIFIED | `Program.cs:36` keyed `carimbo:inner-gateway`; `DecorateGateway` re-registers the original under that key with the same kind and lifetime. Re-run by me: `GatewayDisposalTests` 3 of 3 passed (factory-registered disposed once, type-registered disposed once, supplied instance never disposed). |
| 3 | Export switch and startup line follow the endpoint the exporter uses, `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` first, in all four cases; line shows only scheme, host, port | VERIFIED | `ResolveTraceEndpoint` (`Program.cs:241`), called at `Program.cs:206`: traces variable first, then the generic one, malformed values stop startup naming the variable, not the value; line is `scheme://host:port (from VARIABLE)`. `TracingWiringTests` cover neither, traces only, generic only, both, whitespace, userinfo/path/query stripped, IPv6, malformed, and loopback-receiver tests. All passed in the orchestrator's `just check` on HEAD (2562 .NET tests). |
| 4 | A replay priced under an older table reports that version, with a marker when attempts differ; `just replay-all` and `just replay-gate` still match | VERIFIED | `LlmPricingVersions.Label` is wired at `EvalEndpoint.cs:539` and `DecisionEndpoint.cs:216`. `PricingVersionReplayTests` and `PricingVersionLabelTests` pass in `just check`. Re-run by me: `just replay-gate` exit 0 ("gate: OK: 20 cases equal gate-baseline-1"), `just replay-all` exit 0 ("8 run(s), 0 did not match"). |
| 5 | Phase 1 IN-01..IN-09 and Phase 3 IN-01..IN-03 each fixed or won't-fix with reason; ledgers of Phases 1, 2, 3 read `open: 0` | VERIFIED | Ledger frontmatter `open: 0` re-read for phases 01, 02 and 03 (`01-REVIEW-DISPOSITION.md`, `02-REVIEW-DISPOSITION.md`, `03-REVIEW-DISPOSITION.md`). The six folded todos are completed; the one file left in `.planning/todos/pending` is Phase 3.1 (`2026-12-03-phase-3-1-open-review-info-findings-in-01-to-in-18.md`), which belongs to Phase 11. |

**Score:** 5/5 truths verified (0 present, behavior-unverified). The state-transition and cleanup invariants (gateway disposal, outage cost) each have a passing behavioral test, so neither rests on symbol presence.

### Changes since the previous report, judged against the must-haves

| Commit | Change | Effect on a must-have |
| ------ | ------ | --------------------- |
| 6432162 (WR-01) | `paths.recorded_dir` makes `run.json` record `cases_dir` relative to the repo root (`runner.py:328,340`); test added in `test_runner.py` | Removes the provenance-hygiene warning I recorded last time. No score or replay effect: `replay-all` and `replay-gate` still match, frozen paths unchanged. |
| d92317a (WR-02) | `timeout-minutes: 30` on the three `ci.yml` jobs | None on the five criteria. Job names unchanged. |
| 0ea7822 (IN-01) | `--max-cost-usd` help and README Reserve bullet say the reported total is computed at close | Documentation of intended behavior (D-71); criterion 1 unaffected. |
| e4ac06d (IN-02) | .NET tests for all four never-sent errors, the errors that must not count, and a refused-then-timeout sequence (+9 tests) | Strengthens criterion 1 evidence; passes (129 of 129). |
| 5c6977d | README records the four findings as fixed | Accurate against the ledger, except the count wording noted as IN-03 below. |

### Required Artifacts

| Artifact | Expected | Status | Details |
| -------- | -------- | ------ | ------- |
| `dotnet/src/Carimbo.Llm/LlmContracts.cs` | per-attempt evidence type and `ProvablyUnbilled` | VERIFIED | Substantive and used by gateway, extractor, agent and both endpoints. |
| `dotnet/src/Carimbo.Llm/AnthropicLlmGateway.cs` | handler records every attempt; 408 to Timeout, 409 to ServerError | VERIFIED | Wired; tested by the 129-test matrix. |
| `dotnet/src/Carimbo.Llm/LlmPricing.cs` | `LlmPricingVersions.Label` | VERIFIED | Wired at both endpoints. |
| `dotnet/src/Carimbo.Api/Program.cs` | keyed re-registration, `ResolveTraceEndpoint` | VERIFIED | Wired in `CreateApp`. |
| `python/src/carimbo_evals/runner.py` | `tally_records`, assumed breakdown, `recorded_dir` use | VERIFIED | Used at close and by `--resume`. |
| `python/src/carimbo_evals/paths.py` | `recorded_dir` | VERIFIED | Imported by `runner.py` and used by both `RunSpec`s. |
| `python/tests/test_e2e_unbilled_outage.py` | e2e pair over HTTP | VERIFIED | Passes on HEAD. |
| `docs/DECISIONS.md` D-71 | decision record with documentation check | VERIFIED | Present; docs range D-18 to D-71 agrees (`docs ok` in `just check`). |

### Key Link Verification

| From | To | Via | Status |
| ---- | -- | --- | ------ |
| `AttemptCountingHandler` | `LlmGatewayException.AttemptEvidence` | per-call evidence passed in `Classify` | WIRED |
| `ProvablyUnbilled` | `IncurredCost.Of` | `EvalEndpoint.cs`, `DecisionEndpoint.cs` | WIRED |
| `IncurredCost.Of` `"0.00000000"` | runner `_read_completed` / `tally_records` | wire `incurred_cost_usd` | WIRED (shown over HTTP by the e2e pair) |
| `DecorateGateway` keyed inner | DI container disposal | `AddKeyed*` with original lifetime | WIRED |
| `ResolveTraceEndpoint` | `AddOtlpExporter` and startup line | `RegisterTracing` | WIRED |
| `LlmPricingVersions.Label` | `effective.pricing_version` | both endpoints | WIRED |
| `paths.recorded_dir` | `run.json` `cases_dir` | `RunSpec.cases_dir` lambdas | WIRED |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| -------- | ------------- | ------ | ------------------ | ------ |
| Runner spend and assumed totals | `incurred_cost_usd` per case | .NET endpoint response (`IncurredCost.Of`), proved over HTTP by the e2e pair | Yes | FLOWING |
| Reported pricing version | `effective.pricing_version` | `LlmPricingVersions.Label` over cached answered attempts | Yes | FLOWING |

### Behavioral Spot-Checks (re-run by me on HEAD)

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------ |
| Outage cost paths, runner and e2e over HTTP | `pytest python/tests/test_e2e_unbilled_outage.py test_runner.py test_decision_runner.py` | 224 passed | PASS |
| Gateway disposal | `dotnet test --project tests/Carimbo.Api.Tests --filter-class "*GatewayDisposalTests"` | 3 of 3 | PASS |
| Attempt-sequence matrix | `dotnet test --project tests/Carimbo.Llm.Tests --filter-class "*AnthropicGatewayTests"` | 129 of 129 | PASS |
| Gate baseline | `just replay-gate` | OK, 20 cases equal baseline | PASS |
| All published runs | `just replay-all` | 8 runs, 0 mismatches | PASS |
| Frozen evidence | `git diff --quiet v1.0 -- data evals schema python/src/carimbo_models dotnet/src/Carimbo.Extraction/PromptCatalog.cs` | exit 0 | PASS |
| Full offline gate (orchestrator, not re-run by me) | `just check` | exit 0; 2562 .NET, 3992 pytest passed / 1 skipped, 42 e2e passed, schema, datagen, dataset, decision-cases checks, docs ok, secrets ok | PASS (relied on) |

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

All six IDs are declared by at least one plan and are marked complete in REQUIREMENTS.md (lines 27-30, 34, 36, and the traceability table). REQUIREMENTS.md maps no other ID to Phase 10 (DEBT-13 is Phase 8), so there are no orphaned requirements.

### Anti-Patterns Found

No `TBD`, `FIXME` or `XXX` marker in the covered source files or README. No stub or hollow wiring in the paths above.

Code review round 1 (4 findings: WR-01, WR-02, IN-01, IN-02) is fully fixed. Round 2 (`10-REVIEW.md`, 0 critical, 0 warning, 3 info) leaves 3 info findings open in `10-REVIEW-DISPOSITION.md` (4 fixed, 3 open of 7). I judged each against the must-haves:

| Finding | Severity | Defeats a must-have? | Assessment |
| ------- | -------- | -------------------- | ---------- |
| IN-03: README (line 396) cites round-1 review counts ("0 critical, 2 warnings, 2 info, all 4 fixed") while `10-REVIEW.md` now holds round 2 (0, 0, 3) | Info | No | Documentation drift in a narrative sentence; the 4 fixes it names are real and match the ledger. No criterion depends on it. Advisory: reword in a quick task or at ship. |
| IN-04: `DECISION_SPEC.cases_dir` (repo-relative) has no test | Info | No | The extraction spec has a test; the decision spec uses the same `recorded_dir` helper and the same pattern. Provenance hygiene only, not a roadmap criterion. |
| IN-05: the new gateway theory comment overstates what it pins, one case duplicates an existing test | Info | No | Comment accuracy and a redundant case; the 129 tests pass and the matrix still covers the behavior. |

### Human Verification Required

None. The README-against-D-71 wording check from plan 10-10 was performed in the previous report, and the README lines it covered (Reserve bullet, "Not measured yet") were not weakened by 0ea7822 or 5c6977d: they still say the documentation is silent on 529/5xx billing and that the free-4xx rule is reasoned, not documented. The consequence stays as documented in D-02 and D-71: a provider-side 529 or 5xx outage still ends a run on `cost_cap`, and criterion 1 requires only the never-reached-the-provider and 4xx branches.

### Gaps Summary

No gaps. All five roadmap criteria hold on HEAD and are exercised by tests that pass in this session. Frozen evidence equals `v1.0`, `replay-all` and `replay-gate` match, no paid call was made (US$0), and the review-fix commits introduced no regression. Three open info findings are advisory.

---

_Verified: 2026-12-16_
_Verifier: Claude (gsd-verifier)_
