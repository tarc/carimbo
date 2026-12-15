---
phase: 03
review: 03-REVIEW.md
titles: json
findings:
  - id: IN-01
    severity: info
    disposition: fixed
    title: "Sleep used to order spans in a unit test"
  - id: IN-02
    severity: info
    disposition: fixed
    title: "D-31 attribute list was not annotated as refined"
  - id: WR-01
    severity: warning
    disposition: fixed
    title: "A cache entry with a JSON `null` in a required member is read as a hit (confirms T-03-01 residual)"
  - id: WR-02
    severity: warning
    disposition: fixed
    title: "Exporter switch and startup log read only `OTEL_EXPORTER_OTLP_ENDPOINT`, but the exporter honours the traces-specific variable (confirms T-03-18 residual)"
  - id: WR-03
    severity: warning
    disposition: fixed
    title: "The compose loopback test checks only quoted short-syntax ports (confirms T-03-06 residual)"
  - id: WR-04
    severity: warning
    disposition: fixed
    title: "A cache replay is labelled with the current pricing version while its costs come from the pricing version stored in the entry"
  - id: WR-05
    severity: warning
    disposition: fixed
    title: "`summary.md` under-reports spend when an attempt's incurred cost is unknown"
  - id: IN-03
    severity: info
    disposition: fixed
    title: "`justfile` interpolates recipe arguments unquoted into bash"
open: 0
total: 8
recorded: 2026-10-15T10:41:52.354Z
---

# Phase 03: Code Review Disposition

| Finding | Severity | Disposition | Source |
|---------|----------|-------------|--------|
| IN-01 | info | fixed | plan 10-01 (e76923d) |
| IN-02 | info | fixed | D-31 stamp, plan 10-09 (e684815) |
| WR-01 | warning | fixed | quick 261203-upp (884b43c) (not in the current review) |
| WR-02 | warning | fixed | plan 10-02 (a4eeb82); premise corrected in D-71 (not in the current review) |
| WR-03 | warning | fixed | plan 08-04 (33f9b0d, 9105af6) (not in the current review) |
| WR-04 | warning | fixed | plan 10-03 (7a83d81, e9c960e) (not in the current review) |
| WR-05 | warning | fixed | quick 261203-upp (01b2511) (not in the current review) |
| IN-03 | info | fixed | plan 10-06 (9d6aa85, f9765c7) (not in the current review) |

Dispositions: `open` (recorded, not yet triaged), `fixed`, `skipped`, `deferred`.
Set `deferred` by hand and put the reason in the Source cell; both are preserved. A `|` in the reason is kept as prose and escaped on the next run.
Re-running the gate keeps every row it can. A row the current review no longer reports is kept and its Source cell flagged, so a finding does not leave this record silently. ONE exception: when a finding id is REUSED by a different finding, the earlier decision cannot keep a row — the id is taken — and it is dropped. A RECORDED decision (anything but `open`) is named on the console when that happens; a row still at `open` is replaced silently, because `open` records no decision to lose.
