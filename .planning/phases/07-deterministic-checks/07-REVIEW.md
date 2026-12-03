---
phase: 07-deterministic-checks
reviewed: 2026-12-03T00:00:00Z
depth: standard
files_reviewed: 4
files_reviewed_list:
  - README.md
  - justfile
  - python/src/carimbo_evals/grader.py
  - python/tests/test_repo_layout.py
findings:
  critical: 0
  warning: 1
  info: 0
  total: 1
  necessity: 0
status: issues_found
---

# Phase 7: Code Review Report

**Reviewed:** 2026-12-03
**Depth:** standard
**Files Reviewed:** 4
**Status:** issues_found

## Summary

This is an incremental re-review of the second fix round (35d9942..HEAD), limited to the changed hunks and their surroundings.

The code-side changes are correct:

- **`justfile` comment above `decisions`.** MODEL and RESERVE do reach the script as `$3` and `$4`, and the recipe's `exec` lines forward them quoted. `max_cost` and `cache_mode` are still interpolated through `{{ ... }}`. The comment is accurate, and no interpolation changed.
- **`_key_evidence` docstring.** The code returns `model_access_key_correct = None` when `key_source` is not a string, and returns all three outcome-derived members as `None` when `outcome.key` is not a dict. The new sentence matches both branches.
- **`test_repo_layout.py` parametrization.** `_skeleton-run` and `_dev-split-run` both use the portable `${replay_env[@]+"${replay_env[@]}"}` form. The bare-versus-portable count check is sound, because the portable string contains the bare form exactly once.
- **README "is complete" sentences.** Both sentences, and the date 2026-12-03, match the Status row and the ROADMAP.

One defect: the README's new review-count claim is not supported by the committed artifacts it links.

## Warnings

### WR-04: README cites "all 12 fixed" but the linked review artifacts evidence only 8 (4 in the fix report, 8 in the disposition)

**File:** `README.md:349`
**Issue:** The line says the code review ([`07-REVIEW.md`]) "found 0 critical issues, 4 warnings and 8 info findings over two rounds, and all 12 were fixed" and links `07-REVIEW-FIX.md` and `07-REVIEW-DISPOSITION.md`. Three problems follow from what is committed at HEAD:

1. `07-REVIEW-DISPOSITION.md` has `total: 8`. Round 2 reused the ids WR-01 and IN-01 to IN-03, so the disposition gate dropped round 1's rows for those four ids. Only round 2's four, plus round 1's WR-02, WR-03, IN-04 and IN-05, remain. The linked disposition therefore does not list 12 findings, while the Phase 6 precedent (9 findings, 9 rows) does reconcile with its README line.
2. `07-REVIEW-FIX.md` is the round-2 report (`iteration: 1`, 4 fixed, with commits 019e82d, d734ce5, f6e58d3 and 2fab74e). The round-1 fix report exists only in git history.
3. `07-REVIEW.md` is the file being replaced by this review. Whatever it holds, it is a single round and cannot show "4 warnings and 8 info findings over two rounds". It will not show the 12 either.

AGENTS.md says results and spend cite only committed, measured files. A reader following the links can count 8 recorded findings, not 12, and cannot find the round-1 findings for the reused ids.

**Fix:** Pick one of these two.

1. Keep the "12" and make it checkable. Restore the four dropped round-1 rows in `07-REVIEW-DISPOSITION.md` under non-colliding ids, or record them in prose in the Source cells. Otherwise add a short sentence to the README that round 1 is in the history (`ecbfc97^` and earlier, commits ca919ba and e21701e), so the 12 is reproducible.
2. Cite what the files show. Say "over two rounds the review found 0 critical issues, 4 warnings and 8 info findings; the dispositions on file record 8, because round 2 reused four ids", or drop the total and count only the dispositions on file.

If the review is re-run, expect the same id collision again. New finding ids should not reuse WR-01 or IN-01 to IN-03.

---

_Reviewed: 2026-12-03_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
