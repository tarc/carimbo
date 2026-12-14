---
phase: "10"
slug: "pipeline-findings"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-14"
---

# Phase 10 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | xUnit v3 (`xunit.v3` 4.0.1, Microsoft.Testing.Platform) for .NET; pytest (markers `e2e`, `live`) for Python |
| **Config file** | `global.json`, `python/pyproject.toml` |
| **Quick run command** | `devenv shell -- bash -c 'cd dotnet && dotnet test --project tests/Carimbo.Llm.Tests -- --filter-class Carimbo.Llm.Tests.AnthropicGatewayTests'` (.NET) / `devenv shell -- uv run --project python pytest python/tests/test_runner.py python/tests/test_decision_runner.py -q` (Python) |
| **Full suite command** | `devenv shell -- just check` |
| **Estimated runtime** | ~10 seconds quick; several minutes full |

---

## Sampling Rate

- **After every task commit:** Run the quick command matching the touched stack (.NET class filter, or the two Python runner files)
- **After every plan wave:** Run `just dotnet-check` and `just py-check`, plus `just replay-gate` after any wave that touches the .NET Api or the runner
- **Before `/gsd-verify-work`:** `just check`, `just e2e`, `just replay-all`, `just replay-gate`, `just dataset-check`, `git diff --stat v1.0` over the frozen paths (prints nothing) and the D-12 negative-amount scan, all green
- **Max feedback latency:** 60 seconds for the quick commands

---

## Per-Task Verification Map

Filled by the planner per task; the requirement-level map is in `10-RESEARCH.md` § Validation Architecture.

| Task | Req | Behavior | Test Type | Automated Command | File Exists | Status |
|------|-----|----------|-----------|-------------------|-------------|--------|
| 10-01 T1 | DEBT-08 | refused connection on every attempt is provably unbilled | unit | `devenv shell -- bash -c 'cd dotnet && dotnet test --project tests/Carimbo.Llm.Tests -- --filter-class Carimbo.Llm.Tests.AnthropicGatewayTests'` | partial (throwing step added in the task) | ⬜ pending |
| 10-01 T2 | DEBT-08, DEBT-12, DEBT-14 | attempt-sequence matrix; 408/409 kinds; span tests without sleeps | unit | `devenv shell -- bash -c 'cd dotnet && dotnet test --project tests/Carimbo.Llm.Tests'`; `devenv shell -- just dotnet-check` | partial | ⬜ pending |
| 10-02 T1 | DEBT-10 | four endpoint cases, scheme://host:port line, malformed value stops startup, loopback receiver (required, no skip; a non-deterministic receiver is a blocker) | unit | `devenv shell -- bash -c 'cd dotnet && dotnet test --project tests/Carimbo.Api.Tests -- --filter-class Carimbo.Api.Tests.TracingWiringTests'` | partial | ⬜ pending |
| 10-02 T2 | DEBT-09, DEBT-12 | host disposes created gateways, never a supplied instance | unit | `devenv shell -- bash -c 'cd dotnet && dotnet test --project tests/Carimbo.Api.Tests'`; `devenv shell -- just dotnet-check` | ❌ W0 (GatewayDisposalTests.cs created in the task) | ⬜ pending |
| 10-03 T1 | DEBT-11 | replay of an entry priced under another table reports it; two tables give `mixed:`; an unpriced-only entry under another table reports the host table (D-08 as written) | unit | `devenv shell -- bash -c 'cd dotnet && dotnet test --project tests/Carimbo.Api.Tests -- --filter-class Carimbo.Api.Tests.PricingVersionReplayTests'` | ❌ W0 (created in the task) | ⬜ pending |
| 10-03 T2 | DEBT-11 | decision endpoint follows; helper pinned; gate unchanged | unit, integration | `... --filter-class Carimbo.Llm.Tests.PricingVersionLabelTests`; `devenv shell -- just dotnet-check`; `devenv shell -- just replay-gate` | ❌ W0 (created in the task) | ⬜ pending |
| 10-04 T1 | DEBT-12 (IN-08) | unknown calls and possibly-paid harness errors charged `max(reserve, largest)`; reported total computed at close by `tally_records` (a harness error recorded before a completed 0.40 case gives 0.40 at close), dispatch on the running total; breakdown in run.json and the run line | unit | `devenv shell -- uv run --project python pytest python/tests/test_runner.py -q` | partial | ⬜ pending |
| 10-04 T2 | DEBT-08, DEBT-12 | resume seeded by `tally_records`; a fresh run and its `--resume` report equal `assumed_usd` and breakdown counts; unbilled and may-be-billed branches in runner and summary tests; --resume help | unit | `devenv shell -- uv run --project python pytest python/tests/test_runner.py python/tests/test_decision_runner.py python/tests/test_grader.py python/tests/test_decision_grader.py python/tests/test_replay.py python/tests/test_results.py -q`; `devenv shell -- just py-check` | partial | ⬜ pending |
| 10-05 T1 | DEBT-12 (IN-05) | D-12 scan run first on the unmodified tree (precondition), then AMOUNT_NEGATIVE over the 16 enumerated paths | script, unit | the D-12 scan `python3 -I -c` command (Task 1's first `<automated>`); `devenv shell -- bash -c 'cd dotnet && dotnet test --project tests/Carimbo.Validation.Tests'`; same for `Carimbo.Extraction.Tests` | ❌ W0 (NegativeAmountRuleTests.cs created in the task) | ⬜ pending |
| 10-05 T2 | DEBT-12 (IN-05, IN-09) | committed scan guard; parse messages without input | unit | `devenv shell -- bash -c 'CARIMBO_NEGSCAN_CACHE_DIR=.cache/llm uv run --project python pytest python/tests/test_negative_amounts.py -q -s -rs'`; `just dotnet-check`; `just py-check` | ❌ W0 (created in the task) | ⬜ pending |
| 10-06 T1 | DEBT-14 (IN-03) | keyless recipes refuse a malformed argument; gate green | integration | `devenv shell -- bash -c 'out=$(just replay "a;b" 2>&1) && exit 1; grep -q "does not match pattern" <<<"$out"'`; `devenv shell -- just replay-gate` | ✅ | ⬜ pending |
| 10-06 T2 | DEBT-14 (IN-03) | every recipe parameter positional and pattern-checked; guard test | unit, e2e | `devenv shell -- uv run --project python pytest python/tests/test_justfile_args.py python/tests/test_repo_layout.py -q`; `... pytest python/tests/test_e2e_live_tier.py python/tests/test_e2e_recipe_replay.py -q -m e2e` | ❌ W0 (test_justfile_args.py created in the task) | ⬜ pending |
| 10-11 T1 | DEBT-12 (IN-06) | SHA-pinned actions, just 1.58.0, pin guard; workflow-shape tests unchanged | unit | `devenv shell -- uv run --project python pytest python/tests/test_workflow_pins.py python/tests/test_repo_layout.py -q` | ❌ W0 (test_workflow_pins.py created in the task) | ⬜ pending |
| 10-11 T2 | DEBT-12 (IN-06) | `.env.example` not ignored, `.env` and `.env.local` still ignored | script | the `git check-ignore` command; `devenv shell -- just py-check`; `devenv shell -- just secrets-check` | ✅ | ⬜ pending |
| 10-07 T1 | DEBT-08 | e2e pair over HTTP: unbilled outage at US$0, may-be-billed stops on the cap | e2e | `devenv shell -- uv run --project python pytest python/tests/test_e2e_unbilled_outage.py -q -m e2e`; Api tests | ❌ W0 (created in the task) | ⬜ pending |
| 10-07 T2 | DEBT-08 | both endpoints pinned by evidence tests | unit | `devenv shell -- just dotnet-check` | partial | ⬜ pending |
| 10-08 T1 | DEBT-12 (IN-07) | remote plain-http `--base-url` refused before the key | unit | `devenv shell -- uv run --project python pytest python/tests/test_cli_inputs.py python/tests/test_replay.py python/tests/test_count_misses.py python/tests/test_runner.py python/tests/test_decision_runner.py -q` | ❌ W0 (test_cli_inputs.py created in the task) | ⬜ pending |
| 10-08 T2 | DEBT-12 (IN-07, IN-04) | anchored defaults; one schema default; contract versions tied to files | unit | `devenv shell -- uv run --project python pytest python/tests/test_cli_inputs.py python/tests/test_contract_golden.py python/tests/test_grader.py -q`; `just py-check` | partial | ⬜ pending |
| 10-09 T1 | all | D-71 content and figures; docs range D-18 to D-71 | script | the D-71 `python3 -I -c` check; `devenv shell -- just docs-check`; `test_readme_drift.py` | ✅ | ⬜ pending |
| 10-09 T2 | all | three ledgers at open 0 with commits | script | the ledger `python3 -I -c` check | ✅ | ⬜ pending |
| 10-10 T1 | all | README Phase 10 narrative, Status row In progress | unit | `devenv shell -- uv run --project python pytest python/tests/test_readme_drift.py python/tests/test_repo_layout.py -q` | ✅ | ⬜ pending |
| 10-10 T2 | all, DEBT-17 | todos completed; phase gate | gate | `just check`, `just replay-all`, `just replay-gate`, `git diff --quiet v1.0 -- data evals schema python/src/carimbo_models dotnet/src/Carimbo.Extraction/PromptCatalog.cs`, the scan with `.cache/llm` | ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

Each test file below is created by the task that first needs it (no separate Wave 0 plan):

- [ ] `python/tests/test_e2e_unbilled_outage.py` (marker `e2e`): two scripted-host runs; plan 10-07 Task 1, after the scripted host's `failure.http_attempts`
- [ ] `python/tests/test_justfile_args.py`: guard for interpolated recipe parameters and missing patterns; plan 10-06 Task 2
- [ ] `dotnet/tests/Carimbo.Api.Tests/GatewayDisposalTests.cs`: dispose-counting fake gateway; plan 10-02 Task 2
- [ ] Throwing steps in the `RecordingHandler` of `AnthropicGatewayTests.cs`; plan 10-01 Task 1
- [ ] `dotnet/tests/Carimbo.Api.Tests/PricingVersionReplayTests.cs` and `dotnet/tests/Carimbo.Llm.Tests/PricingVersionLabelTests.cs`; plan 10-03
- [ ] `dotnet/tests/Carimbo.Validation.Tests/NegativeAmountRuleTests.cs` and `python/tests/test_negative_amounts.py`; plan 10-05
- [ ] `python/tests/test_cli_inputs.py`; plan 10-08 Task 1
- [ ] `python/tests/test_workflow_pins.py`: guard for unpinned actions and setup-just without `just-version`; plan 10-11 Task 1

---

## Manual-Only Verifications

All phase behaviors have automated verification.

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 60s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
