---
phase: 06
review: 06-REVIEW.md
titles: json
findings:
  - id: WR-01
    severity: warning
    disposition: open
    title: "Known D-61 gap: an attempt that reached the model is left out of `spent_usd` when its case ends as `infrastructure_failure`"
  - id: WR-02
    severity: warning
    disposition: open
    title: "Failures that provably were not billed are charged the full reserve, which tripped a false cost-cap stop"
  - id: WR-03
    severity: warning
    disposition: open
    title: "The live workflow offers Sonnet 5.5, which cannot complete the 20-case subset under the US$0.25 ceiling"
  - id: WR-04
    severity: warning
    disposition: open
    title: "`live-ci` swallows a grading failure and can exit 0 with no summary"
  - id: WR-05
    severity: warning
    disposition: open
    title: "The model probe's budget undercounts billed calls that did not return a response"
  - id: IN-01
    severity: info
    disposition: open
    title: "The replay grader falls back to tolerance 0.01 where the grader's default is 0.00"
  - id: IN-02
    severity: info
    disposition: open
    title: "`figure_problems` can report the wrong line, or raise `IndexError`, when a document holds a non-LF line separator"
  - id: IN-03
    severity: info
    disposition: open
    title: "Gate and replay entry points read summary members that the shape check does not cover"
open: 8
total: 8
recorded: 2026-11-29T19:16:14.163Z
---

# Phase 06: Code Review Disposition

| Finding | Severity | Disposition | Source |
|---------|----------|-------------|--------|
| WR-01 | warning | open | - |
| WR-02 | warning | open | - |
| WR-03 | warning | open | - |
| WR-04 | warning | open | - |
| WR-05 | warning | open | - |
| IN-01 | info | open | - |
| IN-02 | info | open | - |
| IN-03 | info | open | - |

Dispositions: `open` (recorded, not yet triaged), `fixed`, `skipped`, `deferred`.
Set `deferred` by hand and put the reason in the Source cell; both are preserved. A `|` in the reason is kept as prose and escaped on the next run.
Re-running the gate keeps every row it can. A row the current review no longer reports is kept and its Source cell flagged, so a finding does not leave this record silently. ONE exception: when a finding id is REUSED by a different finding, the earlier decision cannot keep a row — the id is taken — and it is dropped. A RECORDED decision (anything but `open`) is named on the console when that happens; a row still at `open` is replaced silently, because `open` records no decision to lose.
