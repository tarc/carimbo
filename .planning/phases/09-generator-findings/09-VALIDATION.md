---
phase: "9"
slug: "generator-findings"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-13"
---

# Phase 9 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.1.1 (plus pyright 1.1.414 and ruff 0.16.10 in `just py-check`) |
| **Config file** | `python/pyproject.toml` (`[tool.pytest.ini_options]`, markers `e2e` and `live` deselected by default) |
| **Quick run command** | `devenv shell -- uv run --project python pytest python/tests/<file> -q` |
| **Full suite command** | `devenv shell -- just py-check`; phase gate `devenv shell -- just check` |
| **Estimated runtime** | quick ~15 s per file group; `just datagen-check` ~5 s; `just dataset-check` ~63 s; `just py-check` several minutes |

---

## Sampling Rate

- **After every task commit:** Run the touched test file(s) with the quick command; `just datagen-check` after any change to `cli.py`, `common.py`, `spec.py` or the DANFE path.
- **After every plan wave:** Run `devenv shell -- just py-check`, plus `just datagen-check` and `just dataset-check` after any plan that touches `dataset.py`, `dataset_spec.py`, `quota.py`, `scan.py` or `common.py`.
- **Before `/gsd-verify-work`:** `devenv shell -- just check` must be green, and `git diff --exit-code v1.0 -- data/skeleton data/dataset` must be empty.
- **Max feedback latency:** 70 seconds (the dataset byte gate)

---

## Per-Task Verification Map

Task IDs are `{plan}-T{n}`; commands run from the repo root, prefixed with `devenv shell --` as in each plan.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 09-01-T1 | 09-01 | 1 | DEBT-07 | T-9-01, T-9-04 | `check` on `data/skeleton` and `build` into a temp dir, each in a fresh interpreter, exit 0 with no pypdfium2, zxingcpp or reportlab in `sys.modules`; positive control loads them; `DATASET_SEED` read from `common.py` | subprocess (tracer) | `uv run --project python pytest python/tests/test_datagen_imports.py -q` and `just datagen-check` | ❌ W0 (created in task) | ⬜ pending |
| 09-01-T2 | 09-01 | 1 | DEBT-16 (IN-01) | T-9-01 | `dataset-check` and `check` turn a generation `ValueError` into `error:` and exit 2 | unit | `uv run --project python pytest python/tests/test_dataset_check.py -q` and `just dataset-check` | ✅ (add tests) | ⬜ pending |
| 09-02-T1 | 09-02 | 1 | DEBT-05 | T-9-02, T-9-05 | no committed `dest/xNome` contains ` - `; the guard raises `ValueError` naming the case id; boundary, empty and encoding edges; the skeleton builder refuses | unit (tracer) | `uv run --project python pytest python/tests/test_recipient_name_guard.py -q` and `just datagen-check` | ❌ W0 (created in task) | ⬜ pending |
| 09-02-T2 | 09-02 | 1 | DEBT-05 | T-9-02, T-9-13 | the dataset builder refuses; the stub test asserts `" - " not in recipient`; DANFE-MAPPING.md bullet; data and prompt unchanged | unit + gate | `uv run --project python pytest python/tests/test_recipient_name_guard.py python/tests/test_danfe_labels.py -q`, `just dataset-check`, `git diff --quiet v1.0 -- data dotnet/src/Carimbo.Extraction/PromptCatalog.cs` | ✅ | ⬜ pending |
| 09-03-T1 | 09-03 | 1 | DEBT-06 | T-9-06, T-9-14 | unreadable base + readable twin leaves the twin untagged; reverse case tagged; `_entry` sets and clears the tag from its own flag | unit (tracer) | `uv run --project python pytest python/tests/test_dataset_tags.py -q`, `uv run --project python pytest python/tests/test_dataset_manifest.py -q -k barcode_unreadable`, `just dataset-check` | ❌ W0 (created in task) | ⬜ pending |
| 09-03-T2 | 09-03 | 1 | DEBT-16 (IN-05, IN-07, IN-08) | T-9-07, T-9-14 | `rl_config.useA85` and `SOURCE_DATE_EPOCH` restored after a normal and a raising write; a cleared variable does not raise on restore; D-41 and D-70 pointer | unit | `uv run --project python pytest python/tests/test_scan.py -q` and `just dataset-check` | ✅ (add tests) | ⬜ pending |
| 09-04-T1 | 09-04 | 2 | DEBT-16 (IN-02) | T-9-15 | shared helpers in `common.py`; `dataset.py` imports nothing from `cli`; manifests' generator blocks byte-identical | gate (tracer) | `uv run --project python pytest python/tests/test_dataset_check.py python/tests/test_ground_truth.py python/tests/test_dataset_ground_truth.py python/tests/test_datagen_imports.py python/tests/test_datagen_out_dir.py python/tests/test_dataset_tags.py -q`, `just datagen-check`, `just dataset-check` | ✅ | ⬜ pending |
| 09-04-T2 | 09-04 | 2 | DEBT-16 (IN-02, IN-03) | T-9-08, T-9-15 | `ST_CODES` defined once as the ordered tuple; `_length_tag` from `SHORT_MAX_ITEMS` and `MEDIUM_MAX_ITEMS` (adjacency, empty edges); QUOTA comment as two comments | unit + gate | `uv run --project python pytest python/tests/test_dataset_tags.py python/tests/test_dataset_spec.py python/tests/test_dataset_manifest.py -q` and `just dataset-check` | ✅ | ⬜ pending |
| 09-05-T1 | 09-05 | 3 | DEBT-16 (IN-04, IN-06, IN-07), all | T-9-09, T-9-10 | D-70 present with every figure read from the committed files; docs-check range reaches D-70 in justfile, AGENTS.md, README.md | docs gate (tracer) | inline figure check in 09-05-PLAN.md Task 1 (prints `d-70 figures ok`), `just docs-check`, `uv run --project python pytest python/tests/test_readme_drift.py -q` | ✅ | ⬜ pending |
| 09-05-T2 | 09-05 | 3 | DEBT-05, DEBT-06, DEBT-07, DEBT-16 (ledger) | T-9-03 | `04-REVIEW-DISPOSITION.md` reads `open: 0` (IN-04 `skipped` with its reason); `02-REVIEW-DISPOSITION.md` WR-02 closed, `open: 2` | scripted check | inline ledger check in 09-05-PLAN.md Task 2 (prints `ledgers ok`) | n/a | ⬜ pending |
| 09-06-T1 | 09-06 | 4 | all | T-9-11 | README Phase 9 narrative, spend and review states; Status row `In progress`, no Phase 9 verification bullet | docs gate (tracer) | `uv run --project python pytest python/tests/test_readme_drift.py python/tests/test_repo_layout.py -q` and the ROADMAP-row grep in 09-06-PLAN.md Task 1 | ✅ | ⬜ pending |
| 09-06-T2 | 09-06 | 4 | all, criterion 5 | T-9-12, T-9-16 | four todos completed and unlinked (7 remain); phase gate green; frozen paths equal v1.0; README prose human-check (harvested at end of phase) | scripted check + full + human-check | inline Pending Todos check in 09-06-PLAN.md Task 2, `just check`, `just replay-gate`, `git diff --quiet v1.0 -- data evals schema python/src/carimbo_models dotnet/src/Carimbo.Extraction/PromptCatalog.cs` | ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `python/tests/test_datagen_imports.py` — DEBT-07 subprocess isolation plus positive control
- [ ] `python/tests/test_recipient_name_guard.py` — DEBT-05 committed-names scan plus negative guard tests
- [ ] `python/tests/test_dataset_tags.py` (or additions to `test_dataset_manifest.py`) — DEBT-06 unreadable base and readable twin
- [ ] Additions to `python/tests/test_dataset_check.py` (IN-01) and `python/tests/test_scan.py` (IN-05, IN-08)

No framework install needed.

---

## Manual-Only Verifications

All phase behaviors have automated verification.

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 70s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
