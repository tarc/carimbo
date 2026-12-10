---
phase: 08
review: 08-REVIEW.md
titles: json
findings:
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
total: 6
recorded: 2026-12-10T14:13:13.991Z
---

# Phase 08: Code Review Disposition

| Finding | Severity | Disposition | Source |
|---------|----------|-------------|--------|
| WR-01 | warning | fixed | 08-REVIEW-FIX.md |
| WR-02 | warning | fixed | 08-REVIEW-FIX.md |
| IN-01 | info | fixed | 08-REVIEW-FIX.md |
| IN-02 | info | fixed | 08-REVIEW-FIX.md |
| IN-03 | info | fixed | 08-REVIEW-FIX.md |
| IN-04 | info | fixed | 08-REVIEW-FIX.md |

Dispositions: `open` (recorded, not yet triaged), `fixed`, `skipped`, `deferred`.
Set `deferred` by hand and put the reason in the Source cell; both are preserved. A `|` in the reason is kept as prose and escaped on the next run.
Re-running the gate keeps every row it can. A row the current review no longer reports is kept and its Source cell flagged, so a finding does not leave this record silently. ONE exception: when a finding id is REUSED by a different finding, the earlier decision cannot keep a row — the id is taken — and it is dropped. A RECORDED decision (anything but `open`) is named on the console when that happens; a row still at `open` is replaced silently, because `open` records no decision to lose.
