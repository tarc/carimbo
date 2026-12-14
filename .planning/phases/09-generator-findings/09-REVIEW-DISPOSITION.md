---
phase: 09
review: 09-REVIEW.md
titles: json
findings:
  - id: WR-02
    severity: warning
    disposition: fixed
    title: "The guard fixes the trailing edge of the stub name but not the leading edge, and the test accepts `\"-\"`"
  - id: IN-05
    severity: info
    disposition: fixed
    title: "README and D-70 describe the guard differently, and the committed-data test checks less than the README says"
  - id: IN-06
    severity: info
    disposition: fixed
    title: "The guard's error message and docstring call the trailing case a separator \"start\" without saying it is the label side that matters"
  - id: IN-04
    severity: info
    disposition: fixed
    title: "New D-70 sentence cites plan 09-07 without a commit sha"
  - id: WR-01
    severity: warning
    disposition: fixed
    title: "`ensure_recipient_name` accepts a name that still breaks the stub rule (trailing ` -`)"
  - id: IN-01
    severity: info
    disposition: fixed
    title: "D-70 and README call 8 slices \"twin renderings\"; the manifest has 5 renderings"
  - id: IN-02
    severity: info
    disposition: fixed
    title: "README Phase 4 bullet says IN-06 and IN-07 are \"fixed\"; D-70 closes them by note"
  - id: IN-03
    severity: info
    disposition: fixed
    title: "The import-isolation test also asserts the committed skeleton is current"
open: 0
total: 8
recorded: 2026-12-14T15:55:03.473Z
---

# Phase 09: Code Review Disposition

| Finding | Severity | Disposition | Source |
|---------|----------|-------------|--------|
| WR-02 | warning | fixed | 09-REVIEW-FIX.md |
| IN-05 | info | fixed | 09-REVIEW-FIX.md |
| IN-06 | info | fixed | 09-REVIEW-FIX.md |
| IN-04 | info | fixed | 09-REVIEW-FIX.md (not in the current review) |
| WR-01 | warning | fixed | 09-REVIEW-FIX.md (not in the current review) |
| IN-01 | info | fixed | plan 09-07 (392bd76) (not in the current review) |
| IN-02 | info | fixed | plan 09-07 (07a57f8) (not in the current review) |
| IN-03 | info | fixed | 09-REVIEW-FIX.md (not in the current review) |

Dispositions: `open` (recorded, not yet triaged), `fixed`, `skipped`, `deferred`.
Set `deferred` by hand and put the reason in the Source cell; both are preserved. A `|` in the reason is kept as prose and escaped on the next run.
Re-running the gate keeps every row it can. A row the current review no longer reports is kept and its Source cell flagged, so a finding does not leave this record silently. ONE exception: when a finding id is REUSED by a different finding, the earlier decision cannot keep a row — the id is taken — and it is dropped. A RECORDED decision (anything but `open`) is named on the console when that happens; a row still at `open` is replaced silently, because `open` records no decision to lose.
