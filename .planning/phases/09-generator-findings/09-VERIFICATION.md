---
phase: 09-generator-findings
verified: 2026-12-14T16:00:00Z
status: human_needed
score: 5/5 must-haves verified
covered_files:
  - ".planning/phases/09-generator-findings/09-01-PLAN.md"
  - ".planning/phases/09-generator-findings/09-01-SUMMARY.md"
  - ".planning/phases/09-generator-findings/09-02-PLAN.md"
  - ".planning/phases/09-generator-findings/09-02-SUMMARY.md"
  - ".planning/phases/09-generator-findings/09-03-PLAN.md"
  - ".planning/phases/09-generator-findings/09-03-SUMMARY.md"
  - ".planning/phases/09-generator-findings/09-04-PLAN.md"
  - ".planning/phases/09-generator-findings/09-04-SUMMARY.md"
  - ".planning/phases/09-generator-findings/09-05-PLAN.md"
  - ".planning/phases/09-generator-findings/09-05-SUMMARY.md"
  - ".planning/phases/09-generator-findings/09-06-PLAN.md"
  - ".planning/phases/09-generator-findings/09-06-SUMMARY.md"
  - "docs/DANFE-MAPPING.md"
  - "docs/DECISIONS.md"
  - "python/src/carimbo_datagen/cli.py"
  - "python/src/carimbo_datagen/common.py"
  - "python/src/carimbo_datagen/dataset.py"
  - "python/src/carimbo_datagen/dataset_spec.py"
  - "python/src/carimbo_datagen/quota.py"
  - "python/src/carimbo_datagen/scan.py"
  - "python/src/carimbo_datagen/spec.py"
  - "python/tests/test_datagen_imports.py"
  - "python/tests/test_dataset_tags.py"
  - "python/tests/test_recipient_name_guard.py"
covered_digest: "v4:sha256:21fce9b313dcbab2f00e500001e2b0f67f413611a8d61348d192b0e758572c31"
behavior_unverified: 0
overrides_applied: 0
advisory:
  - finding: "WR-01 (09-REVIEW.md): ensure_recipient_name tests only for ' - ', so a name ending in ' -' would still be cut by the stub rule"
    category: other
    reason: "Latent: every generated name ends with the synthetic marker or LTDA suffix (spec.py _NAME_SUFFIX, _PERSON_SUFFIX), and all 3 + 154 committed names pass. Success criterion 1 says 'contains  - ', which the guard enforces. Recommend fixing in a follow-up or closing with a reason in 09-REVIEW-DISPOSITION.md."
    evidence_status: "reviewer reasoning confirmed by reading spec.py:378-388; no failing test"
human_verification:
  - test: "Read README.md `### Generator findings (Phase 9)`, the Phase 9 spend line, the two updated review-state sentences under `### Verification and UAT` and the new `### Not measured yet` bullet."
    expected: "Every figure matches D-70 or a plan summary; the prose claims no more isolation than the test shows (numpy and Pillow still load), does not call blur severe hard but readable, names IN-04 as closed won't-fix with its reason, and the ledger states match the two ledgers."
    why_human: "Accuracy of narrative claims against the evidence; no test reads the prose. Harvested from 09-06-PLAN.md Task 2 verify/human-check (human_verify_mode: end-of-phase). Note 09-REVIEW IN-01 (8 'twin renderings' vs 5 rendering values) and IN-02 (README says IN-06/IN-07 'fixed', D-70 says closed by notes) are wording points a reader should weigh during this read."
---

# Phase 9: Generator findings Verification Report

**Phase Goal:** As a reviewer, I want the data generator's open findings settled so that its names, tags and comments say what the code does, while `just datagen-check` and `just dataset-check` still reproduce the skeleton and dataset-001 byte for byte.
**Verified:** 2026-12-14T16:00:00Z
**Status:** human_needed
**Re-verification:** No, initial verification

## Goal Achievement

### Observable Truths (ROADMAP success criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | The generator cannot produce a recipient name containing ` - `; a test asserts no skeleton or dataset name contains it; `docs/DANFE-MAPPING.md` records the limit; `extract-003` unchanged | VERIFIED | `spec.ensure_recipient_name` (spec.py:378) raises on `STUB_SEPARATOR in name`; called at spec.py:497 (`build_case_spec`) and dataset_spec.py:246 (`build_dataset_spec`, after the last name rewrite). `python/tests/test_recipient_name_guard.py` scans all committed skeleton and dataset `dest/xNome` (parametrized), tests refusal naming the case, boundary acceptances, and both builders refusing via monkeypatch. DANFE-MAPPING.md line 83 states the limit under the recipient-name bullet and explains why it is not fixed (`extract-003` frozen, D-70). `git diff v1.0 -- prompts` empty; PromptCatalog.cs equal to v1.0. Tests ran: pass. Caveat: see Advisory WR-01 |
| 2 | A twin's `barcode_unreadable` tag is set or cleared from its own `barcode_readable` flag; a test with an unreadable base and a readable twin shows it | VERIFIED | `dataset._twin_tags` drops `text_layer` and `barcode_unreadable` from the base's tags; `_with_barcode_tag` sets or clears from the case's own flag; `_entry` applies it (dataset.py:89-104, 304). `test_dataset_tags.py` has the unreadable-base/readable-twin test, the reverse, and a 2x2 `_entry` matrix over incoming tag and flag. Tests pass. |
| 3 | `build` and `check` run without importing pypdfium2, zxing-cpp or reportlab, as a test shows, and the cli.py docstring says only what holds | VERIFIED | `common.py` holds `DATASET_SEED` and the shared helpers; dataset.py imports nothing from cli. `test_datagen_imports.py` runs `check` and `build` in a fresh interpreter, asserts none of the three in `sys.modules`, and has a positive control (importing `carimbo_datagen.dataset` loads all three). cli.py docstring claims exactly that and notes numpy and Pillow load via fpdf2. Tests pass (108 passed over the Phase 9 test modules). |
| 4 | Phase 4 IN-01 to IN-08 each fixed or closed won't-fix with reason in `04-REVIEW-DISPOSITION.md`; ledger reads `open: 0` | VERIFIED | `04-REVIEW-DISPOSITION.md` frontmatter `open: 0, total: 12`; IN-01, 02, 03, 05, 06, 07, 08 `fixed` with commit or D-70 in Source, IN-04 `skipped` with reason (capping the discount would change nfe-0087 and dataset-001 bytes, DEBT-17). WR-03 and WR-04 also fixed. IN-01 exit 2 on generation ValueError at cli.py:163-165 and 186-188 with tests asserting `exit_code == 2` (test_dataset_check.py:106, 121). Phase 2 WR-02 closed in `02-REVIEW-DISPOSITION.md`. `just docs-check` prints `docs ok` (D-70 present). |
| 5 | `just datagen-check` and `just dataset-check` pass; `data/skeleton` and `data/dataset` byte-identical to `v1.0` | VERIFIED | Ran both: `ok: data/skeleton matches a regeneration from seed 20261004`, `ok: data/dataset matches a regeneration from seed 20261022`. `git diff --quiet v1.0 -- data evals schema python/src/carimbo_models dotnet/src/Carimbo.Extraction/PromptCatalog.cs` exits 0. |

**Score:** 5/5 truths verified (0 behavior-unverified, 0 overrides)

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `python/src/carimbo_datagen/common.py` | light shared module | VERIFIED | holds DATASET_SEED, file/PDF helpers, package lists; no scan-stack import (import test proves) |
| `python/src/carimbo_datagen/spec.py` `ensure_recipient_name` | guard | VERIFIED | substantive, wired in both builders |
| `python/src/carimbo_datagen/dataset.py` `_twin_tags`, `_with_barcode_tag` | tag derivation | VERIFIED | wired in `build_dataset_files` and `_entry` |
| `python/src/carimbo_datagen/scan.py` `_pinned_pdf_state` | pinned global state restore | VERIFIED | restores `SOURCE_DATE_EPOCH` and `useA85`; single-thread assumption documented |
| `python/tests/test_datagen_imports.py`, `test_recipient_name_guard.py`, `test_dataset_tags.py` | guard tests | VERIFIED | run and pass; positive control present |
| `docs/DECISIONS.md` D-70, `docs/DANFE-MAPPING.md` limit | records | VERIFIED | `just docs-check` ok |

### Key Link Verification

| From | To | Via | Status |
|------|----|-----|--------|
| `build_case_spec` / `build_dataset_spec` | `ensure_recipient_name` | direct call | WIRED |
| `_entry` | `_with_barcode_tag` | direct call, tags sorted into manifest | WIRED |
| `dataset.py` | `common.py` | imports (no cli import found by grep) | WIRED |
| `cli.py` | `dataset` module | imported inside command bodies only | WIRED (import test) |

### Data-Flow Trace (Level 4)

Not applicable: generator code with no rendered dynamic UI; the byte-identity gates (`datagen-check`, `dataset-check`) are the data-flow evidence and pass.

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Skeleton regenerates identically | `just datagen-check` | ok | PASS |
| Dataset regenerates identically | `just dataset-check` | ok | PASS |
| Frozen evidence equals v1.0 | `git diff --quiet v1.0 -- data evals schema python/src/carimbo_models .../PromptCatalog.cs` | exit 0 | PASS |
| Phase 9 test modules (imports, guard, tags, scan, dataset-check, readme drift) | `uv run --project python pytest ...` | 108 passed | PASS |
| Docs gate | `just docs-check` | `docs ok` | PASS |

`just check` and `just replay-gate` were not rerun: they passed at 3839321 per plan 09-06 and only `.planning/` files changed since (the orchestrator's statement; the working tree is clean). No paid or live recipe was run and no key was read.

### Probe Execution

Step 7c: no probe scripts declared by this phase. SKIPPED.

### Requirements Coverage

| Requirement | Source Plan(s) | Description | Status | Evidence |
|-------------|----------------|-------------|--------|----------|
| DEBT-05 | 09-02, 09-05, 09-06 | recipient names never contain ` - `, test, DANFE-MAPPING limit | SATISFIED | truth 1; REQUIREMENTS.md `[x]`, traceability row Complete |
| DEBT-06 | 09-03, 09-05, 09-06 | twin `barcode_unreadable` follows own flag | SATISFIED | truth 2 |
| DEBT-07 | 09-01, 09-05, 09-06 | skeleton commands do not load the scan stack, or docstring honest | SATISFIED | truth 3 (both: isolation proven and docstring honest) |
| DEBT-16 | 09-01, 09-03, 09-04, 09-05, 09-06 | Phase 4 info findings fixed or closed with reason | SATISFIED | truth 4 |

All four phase requirement IDs appear in PLAN frontmatter and REQUIREMENTS.md; no orphaned requirement mapped to Phase 9. DEBT-17 (dataset-001 bytes frozen) is the constraint honoured by truth 5, mapped to another phase.

### Anti-Patterns Found

None blocking. No TBD/FIXME/XXX debt markers needed for this phase's changed files (no gap reported by review). Review findings:

| Finding | Severity | Weighed against success criteria |
|---------|----------|----------------------------------|
| WR-01 `ensure_recipient_name` accepts a trailing ` -` | Warning (advisory) | Does not defeat criterion 1 as written (` - ` is what is tested and forbidden; all committed names pass; every generated name ends in a fixed suffix, so unreachable today). A guard narrower than its rationale; the fix is small and untested edge `"ACME -"` is unprotected. Recommend triage before ship. |
| IN-01 "8 twin renderings" wording in D-70/README | Info | Wording only; the figures match the manifest. Does not affect criterion 4 (D-70 closes IN-06 by a note whose numbers are correct). |
| IN-02 README says IN-06/IN-07 "fixed" vs D-70 "closed by notes" | Info | Verb mismatch only; ledger `open: 0` either way. |
| IN-03 import test also asserts exit code 0 | Info | Couples isolation test to skeleton drift; does not weaken the isolation proof. |

`09-REVIEW-DISPOSITION.md` lists all four as `open`; they are phase-level review findings, not Phase 4 ledger items, and none blocks the success criteria. They should be triaged (fixed or skipped with reasons) before `/gsd-ship`, since the disposition ledger otherwise ships at `open: 4`.

### Human Verification Required

#### 1. README Phase 9 prose accuracy

**Test:** Read README.md `### Generator findings (Phase 9)`, the Phase 9 spend line, the two updated review-state sentences under `### Verification and UAT` and the new `### Not measured yet` bullet.
**Expected:** Every figure matches D-70 or a plan summary; the prose claims no more isolation than the test shows (numpy and Pillow still load), does not call blur severe hard but readable, names IN-04 as closed won't-fix with its reason, and the ledger states match the two ledgers.
**Why human:** Accuracy of narrative claims against the evidence; no test reads the prose. Weigh review IN-01 and IN-02 wording points during the read.

Expected and not a gap: README's Phase 9 Status row stays `In progress` and the `- Phase 9:` Verification bullet is absent until after this verification (AGENTS.md rule; `test_readme_drift.py` status_drift holds).

### Gaps Summary

No gaps. All five roadmap success criteria are verified against the codebase by running the byte-identity gates, the Phase 9 tests and the docs gate, and by reading the guard, tag and import code. Status is `human_needed` solely for the harvested README prose check. Advisory: triage WR-01 and the three info findings in `09-REVIEW-DISPOSITION.md` before shipping.

---

_Verified: 2026-12-14T16:00:00Z_
_Verifier: Claude (gsd-verifier)_
