---
phase: 11
review: 11-REVIEW.md
titles: json
findings:
  - id: IN-08
    severity: info
    disposition: fixed
    title: "The README cites report commits for two of the three rounds while saying it cites \"each report\""
  - id: IN-06
    severity: info
    disposition: fixed
    title: "D-73 and the README Phase 11 bullet cite a `11-REVIEW.md` round that this round overwrites"
  - id: IN-07
    severity: info
    disposition: fixed
    title: "`console ?? Console.Out` is evaluated twice in `RunAsync`"
  - id: WR-05
    severity: warning
    disposition: fixed
    title: "D-72 and the README still describe `--check` and the tool-set gate as they were before WR-03 and WR-04"
  - id: IN-03
    severity: info
    disposition: fixed
    title: "The README Phase 11 bullet cites counts from a `11-REVIEW.md` that every round overwrites"
  - id: IN-04
    severity: info
    disposition: fixed
    title: "The `; duplicated:` part is appended after the lists it can be cut off by"
  - id: IN-05
    severity: info
    disposition: fixed
    title: "Small duplication introduced by the fixes"
  - id: WR-01
    severity: warning
    disposition: fixed
    title: "Tool-name clip can split a surrogate pair, the same defect IN-02 fixed for the message tail"
  - id: WR-02
    severity: warning
    disposition: fixed
    title: "The `not_read_only` message copies the host's tool name with no clip"
  - id: WR-03
    severity: warning
    disposition: fixed
    title: "The exact-set gate accepts a host that lists the same tool name twice"
  - id: WR-04
    severity: warning
    disposition: fixed
    title: "`DecisionCases --check` and write mode disagree about extra files, so the printed remedy cannot fix a kept file"
  - id: IN-01
    severity: info
    disposition: fixed
    title: "Any `OperationCanceledException` is reported as `interrupted` (exit 130), including HTTP timeouts"
  - id: IN-02
    severity: info
    disposition: fixed
    title: "A test swaps `Console.Out` process-wide"
open: 0
total: 13
recorded: 2026-12-17T19:45:05.077Z
---

# Phase 11: Code Review Disposition

| Finding | Severity | Disposition | Source |
|---------|----------|-------------|--------|
| IN-08 | info | fixed | 11-REVIEW-FIX.md |
| IN-06 | info | fixed | 11-REVIEW-FIX.md (not in the current review) |
| IN-07 | info | fixed | 11-REVIEW-FIX.md (not in the current review) |
| WR-05 | warning | fixed | 11-REVIEW-FIX.md (not in the current review) |
| IN-03 | info | fixed | 11-REVIEW-FIX.md (not in the current review) |
| IN-04 | info | fixed | 11-REVIEW-FIX.md (not in the current review) |
| IN-05 | info | fixed | 11-REVIEW-FIX.md (not in the current review) |
| WR-01 | warning | fixed | 11-REVIEW-FIX.md (not in the current review) |
| WR-02 | warning | fixed | 11-REVIEW-FIX.md (not in the current review) |
| WR-03 | warning | fixed | 11-REVIEW-FIX.md (not in the current review) |
| WR-04 | warning | fixed | 11-REVIEW-FIX.md (not in the current review) |
| IN-01 | info | fixed | 11-REVIEW-FIX.md (not in the current review) |
| IN-02 | info | fixed | 11-REVIEW-FIX.md (not in the current review) |

Dispositions: `open` (recorded, not yet triaged), `fixed`, `skipped`, `deferred`.
Set `deferred` by hand and put the reason in the Source cell; both are preserved. A `|` in the reason is kept as prose and escaped on the next run.
Re-running the gate keeps every row it can. A row the current review no longer reports is kept and its Source cell flagged, so a finding does not leave this record silently. ONE exception: when a finding id is REUSED by a different finding, the earlier decision cannot keep a row — the id is taken — and it is dropped. A RECORDED decision (anything but `open`) is named on the console when that happens; a row still at `open` is replaced silently, because `open` records no decision to lose.
