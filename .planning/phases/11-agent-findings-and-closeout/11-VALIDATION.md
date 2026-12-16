---
phase: "11"
slug: "agent-findings-and-closeout"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-12-16"
---

# Phase 11 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | xUnit v3 (`xunit.v3` 4.0.1) on Microsoft.Testing.Platform for .NET; pytest (markers `e2e`, `live`; `e2e` deselected by default) |
| **Config file** | `global.json`, `dotnet/Directory.Build.props`, `.editorconfig`, `python/pyproject.toml` |
| **Quick run command** | `devenv shell -- bash -c 'cd dotnet && dotnet test --project tests/<Project>'` or `devenv shell -- uv run --project python pytest <files> -q` |
| **Full suite command** | `devenv shell -- just check` |
| **Estimated runtime** | ~60 seconds for a quick command; `just check` takes several minutes |

---

## Sampling Rate

- **After every task commit:** Run the quick command for the touched stack (one .NET test project, or the touched pytest files)
- **After every plan wave:** Run `devenv shell -- just dotnet-check` and `devenv shell -- just py-check`; add `devenv shell -- just replay-gate` after a wave that touches the Api, the grader or the runner
- **Before `/gsd-verify-work`:** `just check`, `just e2e`, `just replay-all`, `just replay-gate`, `just dataset-check`, plus the D-10 and D-11 proof commands, all green on the final tree
- **Max feedback latency:** 60 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 11-01-T1 | 11-01 | 1 | DEBT-15 | — | — | automated | `dotnet test Carimbo.Tools.Tests` | ✅ | ✅ green |
| 11-01-T2 | 11-01 | 1 | DEBT-15 | — | — | automated | `dotnet test Carimbo.Decisions.Tests; committed-case label grep` | ✅ | ✅ green |
| 11-01-T3 | 11-01 | 1 | DEBT-15 | — | — | automated | `just dotnet-check` | ✅ | ✅ green |
| 11-02-T1 | 11-02 | 1 | DEBT-15 | — | tool-set gate | automated | `dotnet test Carimbo.Agent.Tests --filter-class AgentToolboxFaultTests` | ✅ | ✅ green |
| 11-02-T2 | 11-02 | 1 | DEBT-15 | — | surrogate-safe clip | automated | `dotnet test Carimbo.Agent.Tests; Carimbo.Tools.Tests` | ✅ | ✅ green |
| 11-03-T1 | 11-03 | 1 | DEBT-15 | — | — | automated | `WireEnumNameTests; WireEnumNameAgreementTests; DecisionGoldenResponseTests` | ✅ | ✅ green |
| 11-03-T2 | 11-03 | 1 | DEBT-15 | — | — | automated | `just golden; git diff --quiet -- data/contract; just decision-cases-check; just dotnet-check` | ✅ | ✅ green |
| 11-04-T1 | 11-04 | 1 | DEBT-15 | — | sanitised sidecar | automated | `ProbeInterruptionTests; agent-probe --dry-run` | ✅ | ✅ green |
| 11-04-T2 | 11-04 | 1 | DEBT-15 | — | — | automated | `just dotnet-check; git diff --quiet v1.0 -- docs/spikes` | ✅ | ✅ green |
| 11-05-T1 | 11-05 | 1 | DEBT-15 | — | — | automated | `AgentTerminalStateTests; AnthropicGatewayTests; DecisionTracingTests x5` | ✅ | ✅ green |
| 11-05-T2 | 11-05 | 1 | DEBT-15 | — | — | automated | `AgentPromptTests; just dotnet-check` | ✅ | ✅ green |
| 11-06-T1 | 11-06 | 1 | DEBT-15 | — | case-id check | automated | `pytest test_decision_runner.py` | ✅ | ✅ green |
| 11-06-T2 | 11-06 | 1 | DEBT-15 | — | — | automated | `pytest test_decision_models/contract/runner; just py-check` | ✅ | ✅ green |
| 11-07-T1 | 11-07 | 1 | DEBT-15 | — | — | automated | `pytest test_decision_grader.py` | ✅ | ✅ green |
| 11-07-T2 | 11-07 | 1 | DEBT-15 | — | — | automated | `pytest test_decision_grader.py test_replay.py; just py-check; just replay decisions-…` | ✅ | ✅ green |
| 11-08-T1 | 11-08 | 1 | DEBT-15 | — | exit status kept | automated | `pytest test_repo_layout.py test_justfile_args.py` | ✅ | ✅ green |
| 11-08-T2 | 11-08 | 1 | DEBT-15 | — | exit status kept | automated | `just py-check` | ✅ | ✅ green |
| 11-09-T1 | 11-09 | 2 | DEBT-15 | — | — | automated | `dotnet test Carimbo.Agent.Tests` | ✅ | ✅ green |
| 11-09-T2 | 11-09 | 2 | DEBT-15 | — | — | automated | `dotnet test Carimbo.Api.Tests; git diff --quiet -- data/contract; e2e decisions; just dotnet-check` | ✅ | ✅ green |
| 11-10-T1 | 11-10 | 2 | DEBT-15 | — | owned-files-only delete | automated | `DecisionDirectoryTests; just decision-cases-check` | ✅ | ✅ green |
| 11-10-T2 | 11-10 | 2 | DEBT-15 | — | — | automated | `just dotnet-check; just decision-cases-check` | ✅ | ✅ green |
| 11-11-T1 | 11-11 | 3 | DEBT-15 | — | — | automated | `D-72 check; just docs-check; pytest test_readme_drift.py test_repo_layout.py` | ✅ | ✅ green |
| 11-11-T2 | 11-11 | 3 | DEBT-15, DEBT-17 | — | — | automated | `3.1 ledger check; five-ledger check` | ✅ | ✅ green |
| 11-12-T1 | 11-12 | 4 | DEBT-18 | — | — | automated | `totals check; pytest test_readme_drift.py test_repo_layout.py; ROADMAP row grep` | ✅ | ✅ green |
| 11-12-T2 | 11-12 | 4 | DEBT-17, DEBT-18 | — | no live run | automated | `just check; replay-all; replay-gate; frozen-path diffs v1.0; gh run list live-eval.yml; docs/spikes diff; US$0 lines` | ✅ | ✅ green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

See `11-RESEARCH.md` § Validation Architecture for the per-requirement command map.

---

## Wave 0 Requirements

- [x] `dotnet/tests/Shared/{Repo,Leaks,Scripts,InProcessToolsHost}.cs` and the csproj links (D-01, D-03)
- [x] `AgentToolboxFaultTests.cs`: `expectedTools` for `FaultServer`, a surrogate-error tool, the tool-set gate tests (IN-06, IN-02)
- [x] `Wire.EnumName` agreement tests (IN-04)
- [x] `dotnet/tools/DecisionCases/DecisionDirectory.cs` and `DecisionDirectoryTests`, linked into `Carimbo.Decisions.Tests` (IN-05)
- [x] `dotnet/tools/LlmSpike/ProbeInterruption.cs` and `ProbeInterruptionTests`, linked into `Carimbo.Llm.Tests` (IN-03)
- [x] Python: D-05 pin test, `labelled_not_run` and unknown-status tests, case-id pattern and duplicate tests, recipe-tail test; edits to `test_decision_runner.py` (5400 → 9000) and `test_decision_grader.py` (committed-run counts comparison)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| No live-eval workflow run after the `v1.0` tag | DEBT-17 | Reads GitHub state, not the tree | `GH_TOKEN=$GITHUB_TOKEN gh run list --workflow live-eval.yml` and record the output in `11-VERIFICATION.md` |
| README narrative and v1.1 totals counted from the five ledgers | DEBT-18 | Prose content; only its mechanical parts are covered by `test_readme_drift.py` | Re-count fixed and won't-fix ids from the five ledgers and compare with README |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 60s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** approved 2026-12-16 (validate-phase audit: 25 tasks, 0 gaps; final-tree `just check`, `replay-all` and `replay-gate` green per 11-12-SUMMARY)

## Validation Audit 2026-12-16

| Metric | Count |
|---|---|
| Gaps found | 0 |
| Resolved | 0 |
| Escalated | 0 |
