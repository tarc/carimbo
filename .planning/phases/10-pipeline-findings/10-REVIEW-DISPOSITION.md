---
phase: 10
review: 10-REVIEW.md
titles: json
findings:
  - id: WR-01
    severity: warning
    disposition: open
    title: "Default case directories make `run.json` record an absolute machine path"
  - id: WR-02
    severity: warning
    disposition: open
    title: "`ci.yml` jobs have no `timeout-minutes`"
  - id: IN-01
    severity: info
    disposition: open
    title: "Reported `spent_usd + assumed_usd` can exceed `max_cost_usd` with `stopped_reason` null"
  - id: IN-02
    severity: info
    disposition: open
    title: "The handler's pre-send classification is tested for `ConnectionError` only"
open: 4
total: 4
recorded: 2026-12-15T16:17:44.192Z
---

# Phase 10: Code Review Disposition

| Finding | Severity | Disposition | Source |
|---------|----------|-------------|--------|
| WR-01 | warning | open | - |
| WR-02 | warning | open | - |
| IN-01 | info | open | - |
| IN-02 | info | open | - |

Dispositions: `open` (recorded, not yet triaged), `fixed`, `skipped`, `deferred`.
Set `deferred` by hand and put the reason in the Source cell; both are preserved. A `|` in the reason is kept as prose and escaped on the next run.
Re-running the gate keeps every row it can. A row the current review no longer reports is kept and its Source cell flagged, so a finding does not leave this record silently. ONE exception: when a finding id is REUSED by a different finding, the earlier decision cannot keep a row — the id is taken — and it is dropped. A RECORDED decision (anything but `open`) is named on the console when that happens; a row still at `open` is replaced silently, because `open` records no decision to lose.
