---
phase: "8"
slug: "grader-and-test-findings"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-08"
---

# Phase 8 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.1.1 (Python, markers `e2e`/`live` deselected by default); xUnit v3 4.0.1 on Microsoft.Testing.Platform (.NET) |
| **Config file** | `python/pyproject.toml`; `global.json` (MTP runner opt-in) |
| **Quick run command** | `devenv shell -- uv run --project python pytest python/tests/<file>.py -q` or `devenv shell -- bash -c 'cd dotnet && dotnet test --project tests/<Project> --filter-method "*<Name>*"'` |
| **Full suite command** | `devenv shell -- just check` |
| **Estimated runtime** | quick ~5–30 seconds; full several minutes |

---

## Sampling Rate

- **After every task commit:** Run the task's quick command (one Python file or one .NET project filter)
- **After every plan wave:** Run `devenv shell -- just py-check` and `devenv shell -- bash -c 'cd dotnet && dotnet test'`, plus `devenv shell -- just schema-check` after any `Wire.cs` task
- **Before `/gsd-verify-work`:** `just check`, `just replay-gate`, `just replay-all` and the D-02 regrade (RESEARCH.md appendix) must be green, and `git diff --stat origin/main` must show no change under `data/dataset`, `evals/reports`, `evals/results`, `evals/fixtures`, `evals/gate/ci-subset.json`, `schema/`, `python/src/carimbo_models/` or `dotnet/src/Carimbo.Extraction/PromptCatalog.cs`
- **Max feedback latency:** 60 seconds for quick commands

---

## Per-Task Verification Map

Requirement-level map from RESEARCH.md § Validation Architecture; task IDs are filled in by the planner.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| TBD | TBD | TBD | DEBT-01 | — | trailing-newline access key/CNPJ and `2026-02-30` are schema-invalid under jsonschema and pydantic | unit | `uv run --project python pytest python/tests/test_grader.py -q -k "newline or impossible_date"` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | DEBT-02 | — | totals walk fails on dropped/renamed VALOR DO ICMS, BASE DE CÁLCULO DO ICMS, DESCONTO | unit + negative | `uv run --project python pytest python/tests/test_danfe_labels.py -q` | ✅ extend | ⬜ pending |
| TBD | TBD | TBD | DEBT-03 | — | every graded field printed per row / next to its label; negatives fail | unit + negative | `uv run --project python pytest python/tests/test_dataset_text_equals_xml.py -q` | ✅ extend | ⬜ pending |
| TBD | TBD | TBD | DEBT-04 | — | every D-12 off-loopback port form and `network_mode: host` fail; committed compose passes | unit + parametrized negative | `uv run --project python pytest python/tests/test_repo_layout.py -q -k compose` | ✅ extend | ⬜ pending |
| TBD | TBD | TBD | DEBT-13 | — | IN-01..IN-08 each pinned by a test (see RESEARCH.md map) | unit | Python `test_danfe_labels.py`, `test_grader.py`; .NET Domain/Extraction/Api/Validation test projects | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `python/pyproject.toml` + `python/uv.lock` — `pyyaml==6.0.3` direct dev dependency (after the human-verify checkpoint)
- [ ] New tests: `test_grader.py` (3), `test_danfe_labels.py` (walk, negatives, IN-01, IN-03), `test_dataset_text_equals_xml.py` (extended + negatives), `test_repo_layout.py` (compose + negatives), .NET Domain/Extraction/Api/Validation tests

No new framework or fixture file is needed; all fixtures are committed data.

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| No published schema-validity verdict moves | DEBT-01 (D-02) | `replay.score_projection` omits `schema_validity`; the regrade is a scripted verification, not a committed test | Run the RESEARCH.md appendix regrade script; record per-run flip counts in `08-VERIFICATION.md` |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 60s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
