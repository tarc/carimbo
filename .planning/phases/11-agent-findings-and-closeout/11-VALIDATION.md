---
phase: "11"
slug: "agent-findings-and-closeout"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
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
| (filled from the plans) | | | DEBT-15 / DEBT-17 / DEBT-18 | | | | | | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

See `11-RESEARCH.md` § Validation Architecture for the per-requirement command map.

---

## Wave 0 Requirements

- [ ] `dotnet/tests/Shared/{Repo,Leaks,Scripts,InProcessToolsHost}.cs` and the csproj links (D-01, D-03)
- [ ] `AgentToolboxFaultTests.cs`: `expectedTools` for `FaultServer`, a surrogate-error tool, the tool-set gate tests (IN-06, IN-02)
- [ ] `Wire.EnumName` agreement tests (IN-04)
- [ ] `dotnet/tools/DecisionCases/DecisionDirectory.cs` and `DecisionDirectoryTests`, linked into `Carimbo.Decisions.Tests` (IN-05)
- [ ] `dotnet/tools/LlmSpike/ProbeInterruption.cs` and `ProbeInterruptionTests`, linked into `Carimbo.Llm.Tests` (IN-03)
- [ ] Python: D-05 pin test, `labelled_not_run` and unknown-status tests, case-id pattern and duplicate tests, recipe-tail test; edits to `test_decision_runner.py` (5400 → 9000) and `test_decision_grader.py` (committed-run counts comparison)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| No live-eval workflow run after the `v1.0` tag | DEBT-17 | Reads GitHub state, not the tree | `GH_TOKEN=$GITHUB_TOKEN gh run list --workflow live-eval.yml` and record the output in `11-VERIFICATION.md` |
| README narrative and v1.1 totals counted from the five ledgers | DEBT-18 | Prose content; only its mechanical parts are covered by `test_readme_drift.py` | Re-count fixed and won't-fix ids from the five ledgers and compare with README |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 60s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
