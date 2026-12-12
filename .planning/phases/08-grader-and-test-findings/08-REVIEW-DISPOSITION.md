---
phase: 08
review: 08-REVIEW.md
titles: json
findings:
  - id: IN-08
    severity: info
    disposition: fixed
    title: "The e2e comment lists the int32 overflow inside a sentence about differences left unfixed"
  - id: WR-03
    severity: warning
    disposition: fixed
    title: "README Phase 8 verification bullet still says the review findings are \"all open\""
  - id: IN-05
    severity: info
    disposition: fixed
    title: "The fallback message of `_installment_problems` is misleading when the departure is not at the start"
  - id: IN-06
    severity: info
    disposition: fixed
    title: "The known pydantic-versus-.NET integer difference is pinned as expected behaviour and described as unfixable, though a bound check would close it"
  - id: IN-07
    severity: info
    disposition: fixed
    title: "The grader module docstring does not mention the duplicate-key and integer rules"
  - id: WR-01
    severity: warning
    disposition: fixed
    title: "Grader jsonschema verdict still accepts integer-field values that .NET rejects, and D-69 does not list them"
  - id: WR-02
    severity: warning
    disposition: fixed
    title: "The \"invalid-last\" duplicate-key grader test passes on the pre-phase lenient grader"
  - id: IN-01
    severity: info
    disposition: fixed
    title: "The no-echo enum theory depends on digits not occurring in a message that carries line numbers and byte positions"
  - id: IN-02
    severity: info
    disposition: fixed
    title: "Installment check has no leading boundary, so a renderer that prefixes extra characters to a number passes"
  - id: IN-03
    severity: info
    disposition: fixed
    title: "The missing-block test accepts any single problem, so it cannot tell the two doctored pages apart"
  - id: IN-04
    severity: info
    disposition: fixed
    title: "README Phase 4 verification bullet has a broken sentence"
open: 0
total: 11
recorded: 2026-12-11T12:46:04.309Z
---

# Phase 08: Code Review Disposition

| Finding | Severity | Disposition | Source |
|---------|----------|-------------|--------|
| IN-08 | info | fixed | 08-REVIEW-FIX.md |
| WR-03 | warning | fixed | 08-REVIEW-FIX.md (not in the current review) |
| IN-05 | info | fixed | 08-REVIEW-FIX.md (not in the current review) |
| IN-06 | info | fixed | 08-REVIEW-FIX.md (not in the current review) |
| IN-07 | info | fixed | 08-REVIEW-FIX.md (not in the current review) |
| WR-01 | warning | fixed | 08-REVIEW-FIX.md (not in the current review) |
| WR-02 | warning | fixed | 08-REVIEW-FIX.md (not in the current review) |
| IN-01 | info | fixed | 08-REVIEW-FIX.md (not in the current review) |
| IN-02 | info | fixed | 08-REVIEW-FIX.md (not in the current review) |
| IN-03 | info | fixed | 08-REVIEW-FIX.md (not in the current review) |
| IN-04 | info | fixed | 08-REVIEW-FIX.md (not in the current review) |

Dispositions: `open` (recorded, not yet triaged), `fixed`, `skipped`, `deferred`.
Set `deferred` by hand and put the reason in the Source cell; both are preserved. A `|` in the reason is kept as prose and escaped on the next run.
Re-running the gate keeps every row it can. A row the current review no longer reports is kept and its Source cell flagged, so a finding does not leave this record silently. ONE exception: when a finding id is REUSED by a different finding, the earlier decision cannot keep a row — the id is taken — and it is dropped. A RECORDED decision (anything but `open`) is named on the console when that happens; a row still at `open` is replaced silently, because `open` records no decision to lose.
