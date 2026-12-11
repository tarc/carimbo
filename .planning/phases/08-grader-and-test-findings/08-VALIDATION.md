---
phase: "8"
slug: "grader-and-test-findings"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: validated
nyquist_compliant: true
wave_0_complete: true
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

Task IDs are `{plan}-T{n}`; commands run from the repo root, prefixed with `devenv shell --` as in each plan.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 08-01-T1 | 08-01 | 1 | DEBT-01 | T-08-01 | trailing-newline access key is schema-invalid under jsonschema and pydantic; strict validator (full-match pattern, date format) | unit (tracer) | `uv run --project python pytest python/tests/test_grader.py python/tests/test_dataset_ground_truth.py python/tests/test_tax_groups.py -q` | ✅ extend | ✅ green |
| 08-01-T2 | 08-01 | 1 | DEBT-01, DEBT-13 (IN-04) | T-08-02 | CNPJ newline, `2026-02-30`, duplicate keys in both orders invalid; `2028-02-29` valid; committed case ids match `CASE_ID_RE`; honest e2e comment | unit + e2e | `uv run --project python pytest python/tests/test_grader.py -q -k "newline or impossible_date or leap_day or duplicate_json_key or committed_case_id"` | ✅ extend | ✅ green |
| 08-02-T1 | 08-02 | 1 | DEBT-02 | T-08-04 | positional totals walk with each label's own value passes on the skeleton | unit (tracer) | `uv run --project python pytest python/tests/test_danfe_labels.py -q` | ✅ extend | ✅ green |
| 08-02-T2 | 08-02 | 1 | DEBT-02 | T-08-04 | drop or rename of VALOR DO ICMS, BASE DE CÁLCULO DO ICMS, DESCONTO, a wrong amount and a missing block each fail | negative | `uv run --project python pytest python/tests/test_danfe_labels.py -q -k "totals_walk"` | ✅ extend | ✅ green |
| 08-02-T3 | 08-02 | 1 | DEBT-13 (IN-01, IN-03) | T-08-05 | prompt `field (LABEL)` pairs equal `_TOTALS_LABELS`; tpAmb 1 render prints the name, nothing written under data/ | unit | `uv run --project python pytest python/tests/test_danfe_labels.py -q` | ✅ extend | ✅ green |
| 08-03-T1 | 08-03 | 1 | DEBT-03 | T-08-06 | every item proven on its own row (region equality plus line starts) in 90 text cases | unit (tracer) | `uv run --project python pytest python/tests/test_dataset_text_equals_xml.py -q` | ✅ extend | ✅ green |
| 08-03-T2 | 08-03 | 1 | DEBT-03 | T-08-06 | the 13 header field paths, totals next to labels, installments; 19 negatives: one per header path plus the null IE form, a total, an installment, a repeated unit and quantity and a unit price | unit + negative | `uv run --project python pytest python/tests/test_dataset_text_equals_xml.py -q -k "printed_problems_names_the_field"` (19 passed) and the per-path collect gate in 08-03-PLAN.md Task 2 (prints `header negatives: 13 of 13`) | ✅ extend | ✅ green |
| 08-03-T3 | 08-03 | 1 | DEBT-03 | T-08-07 | D-07 checkpoint (no trigger recorded, or the human's decision) | checkpoint | `grep -cE "^## D-07 (check\|decision)" .planning/phases/08-grader-and-test-findings/08-03-SUMMARY.md` | n/a | ✅ green |
| 08-04-T1 | 08-04 | 2 | DEBT-04 | T-08-08 | committed compose.yaml parsed and every published port checked | unit (tracer) | `uv run --project python pytest python/tests/test_repo_layout.py -q -k compose` | ✅ extend | ✅ green |
| 08-04-T2 | 08-04 | 2 | DEBT-04 | T-08-SC | pyyaml 6.0.3 confirmed by the human before the lock change | checkpoint (package gate) | `grep -c "^## Package check" .planning/phases/08-grader-and-test-findings/08-04-SUMMARY.md` | n/a | ✅ green |
| 08-04-T3 | 08-04 | 2 | DEBT-04 | T-08-08, T-08-09 | every D-12 form fails, loopback forms pass, two-line lock diff | unit + parametrized negative | `uv run --project python pytest python/tests/test_repo_layout.py -q -k compose` | ✅ extend | ✅ green |
| 08-05-T1 | 08-05 | 1 | DEBT-13 (IN-07) | T-08-10 | duplicate property rejected by `Wire.Options` and schema_invalid at the extractor; schemas unchanged | unit (tracer) | `bash -c 'cd dotnet && dotnet test --project tests/Carimbo.Domain.Tests -- --filter-class Carimbo.Domain.Tests.DomainTests'` and `just schema-check` | ✅ extend | ✅ green |
| 08-05-T2 | 08-05 | 1 | DEBT-13 (IN-05, IN-08) | T-08-11, T-08-12 | aliased and flags enums throw `InvalidOperationException`; leaf count pinned at 28 with its derivation; no-echo over the matrix | unit | `bash -c 'cd dotnet && dotnet test --project tests/Carimbo.Domain.Tests'` and `just dotnet-check` | ✅ extend | ✅ green |
| 08-06-T1 | 08-06 | 1 | DEBT-13 (IN-04) | T-08-13 | blank `Extraction:Model` stops startup naming the key | unit (tracer) | `bash -c 'cd dotnet && dotnet test --project tests/Carimbo.Api.Tests -- --filter-class Carimbo.Api.Tests.EvalEndpointTests'` | ✅ extend | ✅ green |
| 08-06-T2 | 08-06 | 1 | DEBT-13 (IN-02, IN-06, IN-08) | T-08-14, T-08-15 | version-keyed pins with completeness; NULL_VALUE sentence pinned; extractor no-echo loop; prompts unchanged | unit | `bash -c 'cd dotnet && dotnet test --project tests/Carimbo.Extraction.Tests'` and `just dotnet-check` | ✅ extend | ✅ green |
| 08-07-T1 | 08-07 | 3 | DEBT-01 | T-08-18 | regrade driver compares one results run and one rebuilt report | scripted (tracer) | `python3 -I .planning/phases/08-grader-and-test-findings/regrade-schema-flags.py --scratch "$S" --only skeleton-20261015T091111Z --only claude-haiku-5-5-dev-20261203t123038z` | ❌ created in task | ✅ green |
| 08-07-T2 | 08-07 | 3 | DEBT-01 | T-08-16, T-08-17 | all 14 published runs regraded with both graders; replay gates match; no evals/ byte changed | scripted + recipes | `just replay-gate`, `just replay-all`, `git diff --quiet v1.0 -- evals data/dataset` | ✅ | ✅ green |
| 08-07-T3 | 08-07 | 3 | DEBT-01 | T-08-16 | D-03 checkpoint (no difference, or the human's decision) | checkpoint | `grep -cE "^## D-03 (check\|decision)" .planning/phases/08-grader-and-test-findings/08-07-SUMMARY.md` | n/a | ✅ green |
| 08-08-T1 | 08-08 | 4 | DEBT-01, DEBT-13 (D-04) | T-08-20 | D-69 recorded; docs-check range D-18 to D-69 in four places | docs gate | `just docs-check` and `uv run --project python pytest python/tests/test_readme_drift.py python/tests/test_repo_layout.py -q` | ✅ | ✅ green |
| 08-08-T2 | 08-08 | 4 | DEBT-01..04, DEBT-13 | T-08-19 | eleven ledger rows closed with commits; open counts 9/3/5/10 | scripted check | inline ledger check in 08-08-PLAN.md Task 2 (prints `ledgers ok`) | n/a | ✅ green |
| 08-09-T1 | 08-09 | 5 | all | T-08-21 | README Phase 8 narrative, spend and review states; Status row `In progress` mirroring the ROADMAP row's `In Progress`, no Phase 8 verification bullet | docs gate (tracer) | `uv run --project python pytest python/tests/test_readme_drift.py python/tests/test_repo_layout.py -q` and the ROADMAP-row grep in 08-09-PLAN.md Task 1 | ✅ | ✅ green |
| 08-09-T2 | 08-09 | 5 | all | T-08-22 | five todos completed and unlinked from Pending Todos (11 remain); phase gate green; frozen paths equal v1.0; README prose human-check (harvested at end of phase) | scripted check + full + human-check | inline Pending Todos check in 08-09-PLAN.md Task 2, `just check`, `just replay-gate`, `git diff --quiet v1.0 -- data/dataset evals schema python/src/carimbo_models dotnet/src/Carimbo.Extraction/PromptCatalog.cs dotnet/src/Carimbo.Extraction/RepairFeedback.cs` | ✅ | ✅ green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] `python/pyproject.toml` + `python/uv.lock` — `pyyaml==6.0.3` direct dev dependency (after the human-verify checkpoint)
- [x] New tests: `test_grader.py` (3), `test_danfe_labels.py` (walk, negatives, IN-01, IN-03), `test_dataset_text_equals_xml.py` (extended + negatives), `test_repo_layout.py` (compose + negatives), .NET Domain/Extraction/Api/Validation tests

No new framework or fixture file is needed; all fixtures are committed data.

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| No published schema-validity verdict moves | DEBT-01 (D-02) | `replay.score_projection` omits `schema_validity`; the regrade is a scripted verification, not a committed test | Run `.planning/phases/08-grader-and-test-findings/regrade-schema-flags.py` (committed by plan 08-07; full command in 08-09-PLAN.md `<verification>`) with `--old-src` pointing at a worktree of the pre-phase commit; copy the per-run and final `regrade:` lines and the D-03 outcome from 08-07-SUMMARY.md into `08-VERIFICATION.md` |
| README Phase 8 narrative is accurate | all | prose accuracy against evidence | `<human-check>` in 08-09 Task 2 (an `auto` task, so the verifier harvests it at end of phase under `human_verify_mode: end-of-phase`; the Task 1 tracer carries automated checks only) |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 60s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** validated 2026-12-09 (validate-phase, State A: every per-task command re-run green on 5fb52f6; manual-only rows unchanged)

**Re-validated:** 2026-12-10 on 484f34e, after the code-review fixes (WR-01, WR-02, IN-01 to IN-04) changed `grader.py`, four Python test files and `DomainTests.cs`. `just check` exit 0 (.NET 2452 passed, 0 failed; pytest 3821 passed, 40 deselected; e2e 40 passed); the 08-03-T2 negatives still 19 passed; `test_grader.py` 165 passed. The D-02 manual-only regrade re-run against a merge-base worktree with the post-WR-01 grader prints `regrade: runs=14 cases=682 published_diff=3 old_diff=0`, identical to 08-07 (the three skeleton-20261008T001300Z cases accepted at D-03), so WR-01 moved no published schema verdict.

**Re-validated:** 2026-12-11 on 8a0055a, after the round-2 review fixes (IN-05, IN-06, IN-07 and the int32 pin in `DomainTests.cs`) changed `grader.py`, `test_grader.py`, `test_dataset_text_equals_xml.py`, `test_e2e_fake.py` and `DomainTests.cs`. Re-run green: 08-01-T1 files 1151 passed; `test_dataset_text_equals_xml.py` 116 passed, the 08-03-T2 negatives 19 passed; `test_e2e_fake.py -m e2e` 7 passed; `Carimbo.Domain.Tests` 196 passed, 0 failed. The D-02 manual-only regrade re-run against a merge-base worktree with the post-IN-06 grader prints `regrade: runs=14 cases=682 published_diff=3 old_diff=0` (exit 1, the three skeleton-20261008T001300Z cases accepted at D-03), identical to 08-07, so IN-06's int32 bound on the pydantic flag moved no published schema verdict.

## Validation Audit 2026-12-09

| Metric | Count |
|---|---|
| Gaps found | 0 |
| Resolved | 0 |
| Escalated | 0 |
