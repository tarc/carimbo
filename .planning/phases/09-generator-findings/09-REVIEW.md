---
phase: 09-generator-findings
reviewed: 2026-12-14T00:00:00Z
depth: standard
files_reviewed: 23
files_reviewed_list:
  - AGENTS.md
  - docs/DANFE-MAPPING.md
  - docs/DECISIONS.md
  - justfile
  - python/src/carimbo_datagen/cli.py
  - python/src/carimbo_datagen/common.py
  - python/src/carimbo_datagen/dataset.py
  - python/src/carimbo_datagen/dataset_spec.py
  - python/src/carimbo_datagen/quota.py
  - python/src/carimbo_datagen/scan.py
  - python/src/carimbo_datagen/spec.py
  - python/tests/test_danfe_labels.py
  - python/tests/test_datagen_imports.py
  - python/tests/test_dataset_check.py
  - python/tests/test_dataset_ground_truth.py
  - python/tests/test_dataset_manifest.py
  - python/tests/test_dataset_spec.py
  - python/tests/test_dataset_tags.py
  - python/tests/test_ground_truth.py
  - python/tests/test_recipient_name_guard.py
  - python/tests/test_scan.py
  - python/tests/test_synthetic_only.py
  - README.md
findings:
  critical: 0
  warning: 1
  info: 3
  total: 4
  necessity: 1
status: issues_found
---

# Phase 9: Code Review Report

**Reviewed:** 2026-12-14
**Depth:** standard
**Files Reviewed:** 23
**Status:** issues_found

## Summary

I reviewed the Phase 9 diff (`cd58a48..HEAD`) of the generator refactor: `common.py` extraction, the lazy dataset import, the recipient-name guard, the twin tag change, the `_pinned_pdf_state` restore, and the D-70, README and DANFE-MAPPING text.

Code correctness is sound. I ran these checks:

- The nine test modules touched by the phase pass (677 tests).
- `ruff check` and `pyright` are clean.
- No stale reference remains to the removed `cli._expected`, `cli._sha256`, `quota.DATASET_SEED`, `dataset._ST_CODES` or `_pinned_source_date_epoch`.
- `git diff v1.0 -- data evals prompts` is empty, so the byte-identity claim holds.
- Every commit sha cited in D-70 exists.
- The D-70 figures match the committed files: `barcode_readable` per slice in `data/dataset/manifest.json`, the blur slices in both `summary.json` files, and `barcode_unreadable` present exactly when the flag is false (all 154 cases).

What remains is one guard that is narrower than its stated contract, and three documentation and test-design inaccuracies. None changes a committed byte or a published score.

## Warnings

### WR-01: `ensure_recipient_name` accepts a name that still breaks the stub rule (trailing ` -`)

**File:** `python/src/carimbo_datagen/spec.py:378-388`
**Issue:** The guard's contract is that a drawn name must not be cut short by the receipt-stub rule ("the text after DESTINATARIO: up to the ` - ` that starts the address"). It tests only `" - " in name`. A name that ends with ` -` passes. The stub then reads `DESTINATARIO: ACME - - <address>`, and the first ` - ` falls right after `ACME`, so the extracted name is `ACME` while the ground truth is `ACME -`. This is the same truncation the guard was written to prevent.

`test_the_guard_accepts_names_without_the_separator` covers `"-"`, `"ACME -COMERCIO LTDA"` and `"ACME- COMERCIO LTDA"`, but not a trailing ` -`, so the gap is untested.

Reachability today is nil, because every generated name ends with the synthetic marker or `LTDA` (`_NAME_SUFFIX` and `_PERSON_SUFFIX` are appended after truncation). This is a latent defect in a guard that DANFE-MAPPING.md and D-70 present as the dataset's protection, not a live bug.

**Fix:** Test the name as it appears on the stub, with the separator that follows it:
```python
if STUB_SEPARATOR in name or (name + STUB_SEPARATOR).find(STUB_SEPARATOR) != len(name):
    raise ValueError(...)
```
Equivalent and simpler: `if STUB_SEPARATOR in name or name.endswith(STUB_SEPARATOR.rstrip())`. Add `"ACME -"` to the refused cases in `test_the_guard_refuses_the_separator_and_names_the_case`.

## Info

### IN-01: D-70 and README call 8 slices "twin renderings"; the manifest has 5 renderings

**File:** `docs/DECISIONS.md:1648` (and `README.md`, Phase 9 section, "Phase 4 info findings" bullet)
**Issue:** The text says `barcode_readable` "is constant in 7 of the 8 twin renderings". The data supports the counts: 7 of the 8 rendering-and-severity slices are constant, and only rotation severe varies (4 of 8 readable). But the manifest's `rendering` field takes only 5 values (`image_clean`, `rotation`, `blur`, `low_dpi`, `barcode_damaged`). The 8 units are rendering/severity slices, so "renderings" is a wrong term for them, and `rotation` as a rendering is not constant, since its mild and severe slices differ. A reader who checks the manifest by the `rendering` field will find 5 groups, one of them (rotation) mixed.
**Fix:** Say "7 of the 8 rendering and severity slices" in both places, or list the slices, as the sentence after it already does.

### IN-02: README Phase 4 bullet says IN-06 and IN-07 are "fixed"; D-70 closes them by note

**File:** `README.md` (Verification and UAT, Phase 4 bullet)
**Issue:** The bullet reads "WR-03, WR-04, IN-01 to IN-03 and IN-05 to IN-08 (Phase 9) are fixed". D-70 and the README's own Phase 9 section say IN-01, IN-02, IN-03, IN-05 and IN-08 are fixed, while IN-06 and IN-07 are "closed by notes" and IN-04 is won't-fix. Two accounts of the same ledger differ. The ledger reads open 0 either way, so the numbers do not conflict, only the verb.
**Fix:** Write "IN-01 to IN-03, IN-05 and IN-08 are fixed, IN-06 and IN-07 are closed by notes in D-70, IN-04 is closed won't-fix".

### IN-03: The import-isolation test also asserts the committed skeleton is current

**File:** `python/tests/test_datagen_imports.py:60-69`
**Issue:** `test_a_skeleton_command_loads_no_twin_only_package[check]` runs `check --dir data/skeleton` and asserts `exit_code == 0`. That makes an import-isolation test fail on any unrelated skeleton drift (a dependency bump, an interpreter difference). The failure then reads as an import regression, while `just datagen-check` already owns drift. The `build` variant has the same coupling, because a failing build also fails the exit-code assertion before the import assertion runs.

**Category:** necessity (judgment, not provable from the repo): the exit-code assertion guards only against a probe that did not run the command, and the `modules` probe is reached only if the program ran.

**Fix:** Assert only the module list, and tolerate exit 0 or 1 for `check` (both mean generation finished). Or keep the `== 0` assertion and name the failure in its message: `assert report["exit_code"] == 0, "skeleton drift or a generation error, see just datagen-check"`.

---

_Reviewed: 2026-12-14_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
