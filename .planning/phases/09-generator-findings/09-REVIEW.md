---
phase: 09-generator-findings
reviewed: 2026-12-14T00:00:00Z
depth: standard
files_reviewed: 2
files_reviewed_list:
  - README.md
  - docs/DECISIONS.md
findings:
  critical: 0
  warning: 0
  info: 1
  total: 1
  necessity: 0
status: issues_found
---

# Phase 9: Code Review Report (round 2, incremental)

**Reviewed:** 2026-12-14
**Depth:** standard
**Files Reviewed:** 2
**Status:** issues_found

## Summary

Incremental re-review of the plan 09-07 hunks (`d713a3d..HEAD`) in `README.md` (line 123 and the Phase 4 bullet at line 384) and `docs/DECISIONS.md` (D-70: the reading-guide bullet and the IN-06 bullet). Every data claim in the changed sentences was checked against the committed files.

Verified against `data/dataset/manifest.json` (154 cases):
- 90 cases have `rendering: "text"` and all 90 have `barcode_readable: true`. The other 64 are twins, and each twin has `base_case != case_id`.
- Among the 64 twins, `rendering` takes exactly 5 values: `barcode_damaged`, `blur`, `image_clean`, `low_dpi`, `rotation`. Blur, low_dpi and rotation each have `mild` and `severe` slices. `image_clean` and `barcode_damaged` have `severity: null`. That is 8 rendering and severity slices of 8 twins each.
- `barcode_readable` is true in all 8 twins of image_clean and rotation mild. It is false in all 8 twins of blur mild, blur severe, low_dpi mild, low_dpi severe and barcode_damaged. It is split 4 true and 4 false in rotation severe. So "constant in 7 of the 8 slices" and "4 of 8 twins readable" are exact.

Verified IN-07 figures against the committed summaries: Haiku 5.5 test has blur mild 1/5 and blur severe 0/5, and Sonnet 5.5 test has 4/5 and 2/5. These match the README line 123 and D-70, and the JSON pointers resolve.

The IN-06/IN-07 disposition is consistent across README line 123, README line 384, D-70 and `04-REVIEW-DISPOSITION.md`. The ledger has IN-06 and IN-07 as fixed (D-70, plan 09-05), IN-04 as skipped (won't fix) and open 0. The README Phase 4 bullet lists the same fixed set as D-70 (WR-03, WR-04, IN-01 to IN-03, IN-05 and IN-08). The old wording "7 of the 8 twin renderings" no longer appears in either file. No correctness or factual defect was found in the changed text.

## Info

### IN-04: New D-70 sentence cites plan 09-07 without a commit sha

**File:** `docs/DECISIONS.md:1641`
**Issue:** The reading-guide bullet of D-70 states "Commits are cited as `plan 09-0N (sha)`", and every other plan reference in the record follows that form. The added sentence ("plan 09-07 corrected the IN-06 bullet below ... (09-REVIEW IN-01)") names the plan but gives no sha, so the correction cannot be traced to a commit from the record. The commit is already recorded in `09-REVIEW-DISPOSITION.md` as `392bd76` for IN-01. This is a convention slip only, and no figure is affected.
**Fix:** Add the sha in the stated form, for example "plan 09-07 (392bd76) corrected the IN-06 bullet below ...". Confirm the sha is the commit that changed the D-70 text, since `1192c36` is the later ledger-marking commit.

---

_Reviewed: 2026-12-14_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
