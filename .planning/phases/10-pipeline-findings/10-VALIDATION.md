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

| Req | Behavior | Test Type | Automated Command | File Exists | Status |
|-----|----------|-----------|-------------------|-------------|--------|
| DEBT-08 | handler attempt sequences → 0 or null | unit | `cd dotnet && dotnet test --project tests/Carimbo.Llm.Tests -- --filter-class Carimbo.Llm.Tests.AnthropicGatewayTests` | partial | ⬜ pending |
| DEBT-08 | endpoints report `"0.00000000"` for unbilled, null otherwise | unit | `cd dotnet && dotnet test --project tests/Carimbo.Api.Tests` | partial | ⬜ pending |
| DEBT-08 / IN-08 | runner and summaries: unbilled at 0 with no `cost_cap`; may-be-billed charges `max(reserve, largest)`; `run.json` breakdown; readers tolerate absence | unit | `uv run --project python pytest python/tests/test_runner.py python/tests/test_decision_runner.py python/tests/test_replay.py -q` | partial | ⬜ pending |
| DEBT-08 | e2e pair through the scripted host | e2e | `uv run --project python pytest python/tests/test_e2e_outage.py -q -m e2e` | ❌ W0 | ⬜ pending |
| DEBT-09 | host disposes the created gateway, never a supplied instance | unit | `cd dotnet && dotnet test --project tests/Carimbo.Api.Tests -- --filter-class Carimbo.Api.Tests.GatewayDisposalTests` | ❌ W0 | ⬜ pending |
| DEBT-10 | four endpoint cases; malformed value stops startup without echoing it | unit | `cd dotnet && dotnet test --project tests/Carimbo.Api.Tests -- --filter-class Carimbo.Api.Tests.TracingWiringTests` | partial | ⬜ pending |
| DEBT-11 | other-table entry reports its version; two tables report `mixed:` | unit | `cd dotnet && dotnet test --project tests/Carimbo.Api.Tests` | ❌ W0 | ⬜ pending |
| DEBT-11 | published replays and gate unchanged | integration | `just replay-all` and `just replay-gate` | ✅ | ⬜ pending |
| DEBT-12 | IN-05 rule, IN-09 messages, IN-01/02 mapping | unit | `cd dotnet && dotnet test` | partial | ⬜ pending |
| DEBT-12 | IN-07 refusal and anchored defaults; IN-04 constant | unit | `uv run --project python pytest python/tests -q` | partial | ⬜ pending |
| DEBT-14 | justfile argument guard; TracingGatewayTests without `Task.Delay` | unit | `uv run --project python pytest python/tests/test_justfile_args.py -q` / `TracingGatewayTests` filter | ❌ W0 | ⬜ pending |
| DEBT-17 | frozen evidence byte-identical | git | `git diff --stat v1.0 -- data/dataset evals/reports evals/results evals/fixtures evals/gate` | ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `python/tests/test_e2e_outage.py` (marker `e2e`): two scripted-host runs; ScriptedHost `failure` evidence first
- [ ] `python/tests/test_justfile_args.py`: guard for unquoted `{{ param }}` in shell lines
- [ ] `dotnet/tests/Carimbo.Api.Tests/GatewayDisposalTests.cs`: dispose-counting fake gateway
- [ ] Throwing steps in the `RecordingHandler` of `AnthropicGatewayTests.cs`
- [ ] Pricing-label test class (cache entry seeded with another table's `Cost`)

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
