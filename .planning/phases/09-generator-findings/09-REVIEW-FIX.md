---
phase: 09-generator-findings
fixed_at: 2026-12-14T00:00:00Z
review_path: .planning/phases/09-generator-findings/09-REVIEW.md
iteration: 1
findings_in_scope: 3
fixed: 3
skipped: 0
status: all_fixed
---

# Phase 9: Code Review Fix Report

**Fixed at:** 2026-12-14
**Source review:** .planning/phases/09-generator-findings/09-REVIEW.md (round 2, IN-04) and the saved round-1 report (WR-01, IN-03)
**Iteration:** 1

**Summary:**
- Findings in scope: 3
- Fixed: 3
- Skipped: 0

## Fixed Issues

### WR-01: `ensure_recipient_name` accepts a name that still breaks the stub rule (trailing ` -`)

**Files modified:** `python/src/carimbo_datagen/spec.py`, `python/tests/test_recipient_name_guard.py`
**Commit:** e5b0fba
**Applied fix:** The guard now refuses a name that contains the stub separator or ends with it minus its trailing space (`name.endswith(STUB_SEPARATOR.rstrip())`). The docstring and the error message say both conditions. It still draws no random number. `"ACME -"` was added to the refused cases of `test_the_guard_refuses_the_separator_and_names_the_case`, and the module docstring of the test names the trailing case. `docs/DANFE-MAPPING.md` and D-70 describe the guard as refusing a name that contains the separator; that sentence is still true, so neither was changed.

### IN-03: The import-isolation test also asserts the committed skeleton is current

**Files modified:** `python/tests/test_datagen_imports.py`
**Commit:** 89b3d9f
**Applied fix:** The `exit_code == 0` assertion stays and now carries the message `"skeleton drift or a generation error, see just datagen-check"`. The module-list assertion and the positive control are unchanged.

### IN-04: New D-70 sentence cites plan 09-07 without a commit sha

**Files modified:** `docs/DECISIONS.md`
**Commit:** c96a9d4
**Applied fix:** `git show --stat 392bd76` confirmed that it changed `docs/DECISIONS.md` (the D-70 reading-guide and IN-06 bullets) and `README.md`. The sentence now reads `plan 09-07 (392bd76) corrected the IN-06 bullet below ...`. Nothing else in D-70 changed.

## Verification

Run in the isolated review-fix worktree (not the main checkout).

- `just datagen-check`: ok, data/skeleton matches a regeneration from seed 20261004.
- `just dataset-check`: ok, data/dataset matches a regeneration from seed 20261022.
- `git diff --quiet v1.0 -- data evals schema python/src/carimbo_models`: exit 0.
- `just py-check` (after all three commits): 3856 passed, 2 failed. Both failures are in `python/tests/test_readme_drift.py` (`test_status_table_matches_the_roadmap`, `test_every_complete_phase_links_its_verification`) and are the expected Phase 9 README gap: the Status row still reads `In progress` and there is no `- Phase 9:` verification bullet. README.md was not touched.

---

_Fixed: 2026-12-14_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 1_
