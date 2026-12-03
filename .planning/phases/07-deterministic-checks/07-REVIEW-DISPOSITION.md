---
phase: 07
review: 07-REVIEW.md
titles: json
findings:
  - id: WR-01
    severity: warning
    disposition: fixed
    title: "`model_access_key_correct` is false for cases where the model gave no key at all, which biases `key_source.model_key_correct`"
  - id: WR-02
    severity: warning
    disposition: fixed
    title: "A recipient-guard tool failure drops the status guard's record, so the guard counts undercount"
  - id: WR-03
    severity: warning
    disposition: fixed
    title: "The gate's replay identity does not include the barcode switch"
  - id: IN-01
    severity: info
    disposition: open
    title: "README still names the decision contract `decision-1`"
  - id: IN-02
    severity: info
    disposition: open
    title: "`count-misses` can print case ids on refusal, contrary to the \"no case id\" promise"
  - id: IN-03
    severity: info
    disposition: open
    title: "`count_misses` refuses a mixed-switch report although it overwrites the switch"
  - id: IN-04
    severity: info
    disposition: open
    title: "`justfile` empty-array expansions under `set -u` fail on bash older than 4.4, and the model regex runs after interpolation"
  - id: IN-05
    severity: info
    disposition: open
    title: "`PdfiumZxingKeyReader.DecodeCode128` can dereference a null bitmap, which would escape the \"never throws for document content\" contract"
open: 5
total: 8
recorded: 2026-12-03T19:50:30.878Z
---

# Phase 07: Code Review Disposition

| Finding | Severity | Disposition | Source |
|---------|----------|-------------|--------|
| WR-01 | warning | fixed | 07-REVIEW-FIX.md |
| WR-02 | warning | fixed | 07-REVIEW-FIX.md |
| WR-03 | warning | fixed | 07-REVIEW-FIX.md |
| IN-01 | info | open | - |
| IN-02 | info | open | - |
| IN-03 | info | open | - |
| IN-04 | info | open | - |
| IN-05 | info | open | - |

Dispositions: `open` (recorded, not yet triaged), `fixed`, `skipped`, `deferred`.
Set `deferred` by hand and put the reason in the Source cell; both are preserved. A `|` in the reason is kept as prose and escaped on the next run.
Re-running the gate keeps every row it can. A row the current review no longer reports is kept and its Source cell flagged, so a finding does not leave this record silently. ONE exception: when a finding id is REUSED by a different finding, the earlier decision cannot keep a row — the id is taken — and it is dropped. A RECORDED decision (anything but `open`) is named on the console when that happens; a row still at `open` is replaced silently, because `open` records no decision to lose.
