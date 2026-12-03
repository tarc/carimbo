---
phase: 07
review: 07-REVIEW.md
titles: json
findings:
  - id: WR-04
    severity: warning
    disposition: fixed
    title: "README cites \"all 12 fixed\" but the linked review artifacts evidence only 8 (4 in the fix report, 8 in the disposition)"
  - id: WR-01
    severity: warning
    disposition: fixed
    title: "README still says Phase 7 \"is in progress\" in two places, contradicting the Status row set to Complete in the same commit"
  - id: IN-01
    severity: info
    disposition: fixed
    title: "IN-04 closed the injection for MODEL and RESERVE only; `max_cost` and `cache_mode` are still pasted into the same scripts before any check"
  - id: IN-02
    severity: info
    disposition: fixed
    title: "`_key_evidence` docstring still says the three outcome-derived members are `None` only without `outcome.key`"
  - id: IN-03
    severity: info
    disposition: fixed
    title: "The portable-array test pins three arrays but not the two other `replay_env` sites IN-04 changed"
  - id: WR-02
    severity: warning
    disposition: fixed
    title: "A recipient-guard tool failure drops the status guard's record, so the guard counts undercount"
  - id: WR-03
    severity: warning
    disposition: fixed
    title: "The gate's replay identity does not include the barcode switch"
  - id: IN-04
    severity: info
    disposition: fixed
    title: "`justfile` empty-array expansions under `set -u` fail on bash older than 4.4, and the model regex runs after interpolation"
  - id: IN-05
    severity: info
    disposition: fixed
    title: "`PdfiumZxingKeyReader.DecodeCode128` can dereference a null bitmap, which would escape the \"never throws for document content\" contract"
open: 0
total: 9
recorded: 2026-12-03T21:22:38.769Z
---

# Phase 07: Code Review Disposition

| Finding | Severity | Disposition | Source |
|---------|----------|-------------|--------|
| WR-04 | warning | fixed | 07-REVIEW-FIX.md |
| WR-01 | warning | fixed | 07-REVIEW-FIX.md (not in the current review) |
| IN-01 | info | fixed | 07-REVIEW-FIX.md (not in the current review) |
| IN-02 | info | fixed | 07-REVIEW-FIX.md (not in the current review) |
| IN-03 | info | fixed | 07-REVIEW-FIX.md (not in the current review) |
| WR-02 | warning | fixed | 07-REVIEW-FIX.md (not in the current review) |
| WR-03 | warning | fixed | 07-REVIEW-FIX.md (not in the current review) |
| IN-04 | info | fixed | 07-REVIEW-FIX.md (not in the current review) |
| IN-05 | info | fixed | 07-REVIEW-FIX.md (not in the current review) |

Dispositions: `open` (recorded, not yet triaged), `fixed`, `skipped`, `deferred`.
Set `deferred` by hand and put the reason in the Source cell; both are preserved. A `|` in the reason is kept as prose and escaped on the next run.
Re-running the gate keeps every row it can. A row the current review no longer reports is kept and its Source cell flagged, so a finding does not leave this record silently. ONE exception: when a finding id is REUSED by a different finding, the earlier decision cannot keep a row — the id is taken — and it is dropped. A RECORDED decision (anything but `open`) is named on the console when that happens; a row still at `open` is replaced silently, because `open` records no decision to lose.
