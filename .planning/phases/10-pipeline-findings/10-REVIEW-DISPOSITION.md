---
phase: 10
review: 10-REVIEW.md
titles: json
findings:
  - id: IN-03
    severity: info
    disposition: fixed
    title: "README cites `10-REVIEW.md` counts that this review round replaces"
  - id: IN-04
    severity: info
    disposition: fixed
    title: "The decision spec's repo-relative `cases_dir` has no test"
  - id: IN-05
    severity: info
    disposition: fixed
    title: "The new gateway theory overstates what it pins, and one case duplicates an existing test"
  - id: WR-01
    severity: warning
    disposition: fixed
    title: "Default case directories make `run.json` record an absolute machine path"
  - id: WR-02
    severity: warning
    disposition: fixed
    title: "`ci.yml` jobs have no `timeout-minutes`"
  - id: IN-01
    severity: info
    disposition: fixed
    title: "Reported `spent_usd + assumed_usd` can exceed `max_cost_usd` with `stopped_reason` null"
  - id: IN-02
    severity: info
    disposition: fixed
    title: "The handler's pre-send classification is tested for `ConnectionError` only"
open: 0
total: 7
recorded: 2026-12-16T16:31:17.379Z
---

# Phase 10: Code Review Disposition

| Finding | Severity | Disposition | Source |
|---------|----------|-------------|--------|
| IN-03 | info | fixed | 10-REVIEW-FIX.md (not in the current review) |
| IN-04 | info | fixed | 10-REVIEW-FIX.md (not in the current review) |
| IN-05 | info | fixed | 10-REVIEW-FIX.md (not in the current review) |
| WR-01 | warning | fixed | 10-REVIEW-FIX.md (not in the current review) |
| WR-02 | warning | fixed | 10-REVIEW-FIX.md (not in the current review) |
| IN-01 | info | fixed | 10-REVIEW-FIX.md (not in the current review) |
| IN-02 | info | fixed | 10-REVIEW-FIX.md (not in the current review) |

Dispositions: `open` (recorded, not yet triaged), `fixed`, `skipped`, `deferred`.
Set `deferred` by hand and put the reason in the Source cell; both are preserved. A `|` in the reason is kept as prose and escaped on the next run.
Re-running the gate keeps every row it can. A row the current review no longer reports is kept and its Source cell flagged, so a finding does not leave this record silently. ONE exception: when a finding id is REUSED by a different finding, the earlier decision cannot keep a row — the id is taken — and it is dropped. A RECORDED decision (anything but `open`) is named on the console when that happens; a row still at `open` is replaced silently, because `open` records no decision to lose.
