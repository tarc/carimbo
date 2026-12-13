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

Seeded per requirement from RESEARCH.md; the planner's task IDs replace the `9-xx` placeholders.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 9-xx | tbd | tbd | DEBT-07 | T-9-01 | `check` on `data/skeleton` in a fresh interpreter exits 0 with no pypdfium2, zxingcpp or reportlab in `sys.modules`; positive control loads them | subprocess | `devenv shell -- uv run --project python pytest python/tests/test_datagen_imports.py -q` | ❌ W0 | ⬜ pending |
| 9-xx | tbd | tbd | DEBT-16 (IN-01) | — | `dataset-check` turns `ValueError` into `error:` and exit 2 | unit | `devenv shell -- uv run --project python pytest python/tests/test_dataset_check.py -q` | ✅ (add test) | ⬜ pending |
| 9-xx | tbd | tbd | DEBT-16 (IN-02) | T-9-01 | `dataset.py` imports nothing from `cli`; `_ST_CODES` defined once; manifests byte-identical | gate | `devenv shell -- just datagen-check && devenv shell -- just dataset-check` | ✅ | ⬜ pending |
| 9-xx | tbd | tbd | DEBT-05 | T-9-02 | no committed `dest/xNome` contains ` - `; guard raises `ValueError` naming the case id | unit | `devenv shell -- uv run --project python pytest python/tests/test_recipient_name_guard.py python/tests/test_danfe_labels.py -q` | ❌ W0 | ⬜ pending |
| 9-xx | tbd | tbd | DEBT-06 | — | unreadable base + readable twin leaves the twin untagged; reverse case tagged | unit | `devenv shell -- uv run --project python pytest python/tests/test_dataset_tags.py python/tests/test_dataset_manifest.py -q` | ❌ W0 | ⬜ pending |
| 9-xx | tbd | tbd | DEBT-16 (IN-05, IN-08) | — | `rl_config.useA85` and `SOURCE_DATE_EPOCH` restored after a normal and a raising write | unit | `devenv shell -- uv run --project python pytest python/tests/test_scan.py -q` | ✅ (add tests) | ⬜ pending |
| 9-xx | tbd | tbd | DEBT-16 (IN-03, IN-04, IN-06, IN-07) | — | D-70 present; docs-check range reaches D-70 in justfile, AGENTS.md, README.md | docs | `devenv shell -- just docs-check && devenv shell -- uv run --project python pytest python/tests/test_readme_drift.py -q` | ✅ | ⬜ pending |
| 9-xx | tbd | tbd | DEBT-16 (ledger) | T-9-03 | `04-REVIEW-DISPOSITION.md` reads `open: 0`; `02-REVIEW-DISPOSITION.md` WR-02 closed | grep | `grep -x 'open: 0' .planning/phases/04-synthetic-dataset/04-REVIEW-DISPOSITION.md` | ✅ | ⬜ pending |
| 9-xx | tbd | tbd | criterion 5 | T-9-01 | `data/skeleton` and `data/dataset` byte-identical to `v1.0` | gate | `devenv shell -- just datagen-check && devenv shell -- just dataset-check && git diff --exit-code v1.0 -- data/skeleton data/dataset` | ✅ | ⬜ pending |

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
