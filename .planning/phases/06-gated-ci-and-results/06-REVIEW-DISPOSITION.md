---
phase: 06
review: 06-REVIEW.md
titles: json
findings:
  - id: WR-06
    severity: warning
    disposition: fixed
    title: "A 4xx that ends a retried call is booked as free, although an earlier attempt of the same call may have been billed"
  - id: IN-01
    severity: info
    disposition: fixed
    title: "The replay grader falls back to tolerance 0.01 where the grader's default is 0.00"
  - id: IN-02
    severity: info
    disposition: fixed
    title: "`figure_problems` can report the wrong line, or raise `IndexError`, when a document holds a non-LF line separator"
  - id: IN-03
    severity: info
    disposition: fixed
    title: "Gate and replay entry points read summary members that the shape check does not cover"
  - id: WR-01
    severity: warning
    disposition: fixed
    title: "Known D-61 gap: an attempt that reached the model is left out of `spent_usd` when its case ends as `infrastructure_failure`"
  - id: WR-02
    severity: warning
    disposition: fixed
    title: "Failures that provably were not billed are charged the full reserve, which tripped a false cost-cap stop"
  - id: WR-03
    severity: warning
    disposition: fixed
    title: "The live workflow offers Sonnet 5.5, which cannot complete the 20-case subset under the US$0.25 ceiling"
  - id: WR-04
    severity: warning
    disposition: fixed
    title: "`live-ci` swallows a grading failure and can exit 0 with no summary"
  - id: WR-05
    severity: warning
    disposition: fixed
    title: "The model probe's budget undercounts billed calls that did not return a response"
open: 0
total: 9
recorded: 2026-11-29T22:00:42.899Z
---

# Phase 06: Code Review Disposition

| Finding | Severity | Disposition | Source |
|---------|----------|-------------|--------|
| WR-06 | warning | fixed | 06-REVIEW-FIX.md |
| IN-01 | info | fixed | 06-REVIEW-FIX.md |
| IN-02 | info | fixed | 06-REVIEW-FIX.md |
| IN-03 | info | fixed | 06-REVIEW-FIX.md |
| WR-01 | warning | fixed | 06-REVIEW-FIX.md (not in the current review) |
| WR-02 | warning | fixed | 06-REVIEW-FIX.md (not in the current review) |
| WR-03 | warning | fixed | 06-REVIEW-FIX.md (not in the current review) |
| WR-04 | warning | fixed | 06-REVIEW-FIX.md (not in the current review) |
| WR-05 | warning | fixed | 06-REVIEW-FIX.md (not in the current review) |

Dispositions: `open` (recorded, not yet triaged), `fixed`, `skipped`, `deferred`.
Set `deferred` by hand and put the reason in the Source cell; both are preserved. A `|` in the reason is kept as prose and escaped on the next run.
Re-running the gate keeps every row it can. A row the current review no longer reports is kept and its Source cell flagged, so a finding does not leave this record silently. ONE exception: when a finding id is REUSED by a different finding, the earlier decision cannot keep a row — the id is taken — and it is dropped. A RECORDED decision (anything but `open`) is named on the console when that happens; a row still at `open` is replaced silently, because `open` records no decision to lose.
