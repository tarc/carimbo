---
phase: "9"
slug: "generator-findings"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: true) (#2117)
status: validated
nyquist_compliant: true
wave_0_complete: true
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
| 09-01-T1 | 09-01 | 1 | DEBT-07 | T-9-01, T-9-04 | `check` on `data/skeleton` and `build` into a temp dir, each in a fresh interpreter, exit 0 with no pypdfium2, zxingcpp or reportlab in `sys.modules`; positive control loads them; `DATASET_SEED` read from `common.py` | subprocess (tracer) | `uv run --project python pytest python/tests/test_datagen_imports.py -q` and `just datagen-check` | ✅ (created in task) | ✅ green |
| 09-01-T2 | 09-01 | 1 | DEBT-16 (IN-01) | T-9-01 | `dataset-check` and `check` turn a generation `ValueError` into `error:` and exit 2 | unit | `uv run --project python pytest python/tests/test_dataset_check.py -q` and `just dataset-check` | ✅ (add tests) | ✅ green |
| 09-02-T1 | 09-02 | 1 | DEBT-05 | T-9-02, T-9-05 | no committed `dest/xNome` contains ` - `; the guard raises `ValueError` naming the case id; boundary, empty and encoding edges; the skeleton builder refuses | unit (tracer) | `uv run --project python pytest python/tests/test_recipient_name_guard.py -q` and `just datagen-check` | ✅ (created in task) | ✅ green |
| 09-02-T2 | 09-02 | 1 | DEBT-05 | T-9-02, T-9-13 | the dataset builder refuses; the stub test asserts `" - " not in recipient`; DANFE-MAPPING.md bullet; data and prompt unchanged | unit + gate | `uv run --project python pytest python/tests/test_recipient_name_guard.py python/tests/test_danfe_labels.py -q`, `just dataset-check`, `git diff --quiet v1.0 -- data dotnet/src/Carimbo.Extraction/PromptCatalog.cs` | ✅ | ✅ green |
| 09-03-T1 | 09-03 | 1 | DEBT-06 | T-9-06, T-9-14 | unreadable base + readable twin leaves the twin untagged; reverse case tagged; `_entry` sets and clears the tag from its own flag | unit (tracer) | `uv run --project python pytest python/tests/test_dataset_tags.py -q`, `uv run --project python pytest python/tests/test_dataset_manifest.py -q -k barcode_unreadable`, `just dataset-check` | ✅ (created in task) | ✅ green |
| 09-03-T2 | 09-03 | 1 | DEBT-16 (IN-05, IN-07, IN-08) | T-9-07, T-9-14 | `rl_config.useA85` and `SOURCE_DATE_EPOCH` restored after a normal and a raising write; a cleared variable does not raise on restore; D-41 and D-70 pointer | unit | `uv run --project python pytest python/tests/test_scan.py -q` and `just dataset-check` | ✅ (add tests) | ✅ green |
| 09-04-T1 | 09-04 | 2 | DEBT-16 (IN-02) | T-9-15 | shared helpers in `common.py`; `dataset.py` imports nothing from `cli`; manifests' generator blocks byte-identical | gate (tracer) | `uv run --project python pytest python/tests/test_dataset_check.py python/tests/test_ground_truth.py python/tests/test_dataset_ground_truth.py python/tests/test_datagen_imports.py python/tests/test_datagen_out_dir.py python/tests/test_dataset_tags.py -q`, `just datagen-check`, `just dataset-check` | ✅ | ✅ green |
| 09-04-T2 | 09-04 | 2 | DEBT-16 (IN-02, IN-03) | T-9-08, T-9-15 | `ST_CODES` defined once as the ordered tuple; `_length_tag` from `SHORT_MAX_ITEMS` and `MEDIUM_MAX_ITEMS` (adjacency, empty edges); QUOTA comment as two comments | unit + gate | `uv run --project python pytest python/tests/test_dataset_tags.py python/tests/test_dataset_spec.py python/tests/test_dataset_manifest.py -q` and `just dataset-check` | ✅ | ✅ green |
| 09-05-T1 | 09-05 | 3 | DEBT-16 (IN-04, IN-06, IN-07), all | T-9-09, T-9-10 | D-70 present with every figure read from the committed files; docs-check range reaches D-70 in justfile, AGENTS.md, README.md | docs gate (tracer) | inline figure check in 09-05-PLAN.md Task 1 (prints `d-70 figures ok`), `just docs-check`, `uv run --project python pytest python/tests/test_readme_drift.py -q` | ✅ | ✅ green |
| 09-05-T2 | 09-05 | 3 | DEBT-05, DEBT-06, DEBT-07, DEBT-16 (ledger) | T-9-03 | `04-REVIEW-DISPOSITION.md` reads `open: 0` (IN-04 `skipped` with its reason); `02-REVIEW-DISPOSITION.md` WR-02 closed, `open: 2` | scripted check | inline ledger check in 09-05-PLAN.md Task 2 (prints `ledgers ok`) | n/a | ✅ green |
| 09-06-T1 | 09-06 | 4 | all | T-9-11 | README Phase 9 narrative, spend and review states; Status row `In progress`, no Phase 9 verification bullet | docs gate (tracer) | `uv run --project python pytest python/tests/test_readme_drift.py python/tests/test_repo_layout.py -q` and the ROADMAP-row grep in 09-06-PLAN.md Task 1 | ✅ | ✅ green |
| 09-06-T2 | 09-06 | 4 | all, criterion 5 | T-9-12, T-9-16 | four todos completed and unlinked (7 remain); phase gate green; frozen paths equal v1.0; README prose human-check (harvested at end of phase) | scripted check + full + human-check | inline Pending Todos check in 09-06-PLAN.md Task 2, `just check`, `just replay-gate`, `git diff --quiet v1.0 -- data evals schema python/src/carimbo_models dotnet/src/Carimbo.Extraction/PromptCatalog.cs` | ✅ | ✅ green |
| 09-07-T1 | 09-07 | 5 | DEBT-16 (G-09-1 A, 09-REVIEW IN-01) | T-9-17, T-9-18, T-9-19 | D-70 IN-06 bullet and README Phase 9 bullet count 8 rendering and severity slices; D-70 reading guide names plan 09-07 (392bd76) and says no figure changed; IN-01 ledger row cites its commit | docs gate | `uv run --project python pytest python/tests/test_readme_drift.py python/tests/test_repo_layout.py -q`, `just docs-check`, the 09-05 figure check with the corrected phrase (prints `d-70 figures ok`) | ✅ | ✅ green |
| 09-07-T2 | 09-07 | 5 | DEBT-16 (G-09-1 B, 09-REVIEW IN-02) | T-9-18, T-9-19 | README Phase 4 bullet: IN-06 and IN-07 closed by notes in D-70, IN-04 closed won't-fix; IN-02 ledger row cites its commit; frozen paths equal v1.0 | docs gate + full | `just py-check`, `just docs-check`, `git diff --quiet v1.0 -- data evals schema python/src/carimbo_models dotnet/src/Carimbo.Extraction/PromptCatalog.cs` | ✅ | ✅ green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] `python/tests/test_datagen_imports.py` — DEBT-07 subprocess isolation plus positive control
- [x] `python/tests/test_recipient_name_guard.py` — DEBT-05 committed-names scan plus negative guard tests
- [x] `python/tests/test_dataset_tags.py` (or additions to `test_dataset_manifest.py`) — DEBT-06 unreadable base and readable twin
- [x] Additions to `python/tests/test_dataset_check.py` (IN-01) and `python/tests/test_scan.py` (IN-05, IN-08)

No framework install needed.

---

## Manual-Only Verifications

All phase behaviors have automated verification.

---

## Audit Notes (validate-phase, 2026-12-14)

- Run on the tree after the phase-review fix commits (e5b0fba, 89b3d9f, c96a9d4): the 12 test files of the map pass (1829 tests), and `just datagen-check`, `just dataset-check`, `just docs-check` and `just replay-gate` (20 of 20 equal gate-baseline-1) pass; the frozen-path diff against `v1.0` is empty; the 09-05 ledger check prints `ledgers ok`; the 09-06 Pending Todos checks pass (`linked 7 present 7`).
- The 09-05 Task 1 figure check, as written in the plan, looks for the phrase "7 of the 8 twin renderings", which plan 09-07 corrected on purpose (G-09-1, 09-REVIEW IN-01). With the corrected phrase ("rendering and severity slices of the twins") it prints `d-70 figures ok`: the figure is unchanged, only the wording moved.
- The 09-07 sha checks match the exact ledger lines of `09-REVIEW-DISPOSITION.md`; the ledger builder has since appended "(not in the current review)" to the IN-01 and IN-02 Source cells after the round-2 review. The cited commits (392bd76, 07a57f8) are unchanged.
- 09-REVIEW WR-01 (fixed in e5b0fba) added the refused case `"ACME -"` to `test_recipient_name_guard.py`, extending row 09-02-T1.
- Round-3 review (WR-02 85fee13, IN-06 b7469c9, IN-05 046fb0b) moved `"-"` to the refused cases, added `"- ACME"`, and made the committed-data scan call `spec.ensure_recipient_name`, extending rows 09-02-T1 and 09-02-T2; the 85 tests of `test_recipient_name_guard.py`, `test_danfe_labels.py` and `test_readme_drift.py` pass, as do `just datagen-check` and `just dataset-check`.
- No gaps: no test was generated.

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 70s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** validated 2026-12-14

## Validation Audit 2026-12-14

| Metric | Count |
|---|---|
| Gaps found | 0 |
| Resolved | 0 |
| Escalated | 0 |
