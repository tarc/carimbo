---
phase: 02
review: 02-REVIEW.md
titles: json
findings:
  - id: WR-01
    severity: warning
    disposition: fixed
    title: "Two of the totals-label assertions cannot fail, so the \"labels stay honest\" guard is weaker than advertised"
  - id: WR-02
    severity: warning
    disposition: fixed
    title: "The recipient-name rule (\"up to the ` - ` that starts the address\") is ambiguous for names containing ` - `, and no test covers it"
  - id: IN-01
    severity: info
    disposition: fixed
    title: "The label table is duplicated in C# and Python with no cross-check"
  - id: IN-02
    severity: info
    disposition: fixed
    title: "The prompt pin does not enforce \"text change implies version bump\""
  - id: IN-03
    severity: info
    disposition: fixed
    title: "The production (`tpAmb` 1) branch of the recipient-name rule is asserted but untested"
  - id: WR-03
    severity: warning
    disposition: fixed
    title: "The runner's 900 s read timeout cannot cover the configured repair chain (carried forward, open)"
  - id: WR-04
    severity: warning
    disposition: fixed
    title: "Infrastructure failures with no answered attempt are counted as \"unpriced\" and consume cost-cap reserve (carried forward, open)"
  - id: WR-05
    severity: warning
    disposition: fixed
    title: "The cost-accounting decorator never disposes the inner gateway (carried forward, open)"
  - id: WR-06
    severity: warning
    disposition: fixed
    title: "`schema-check` cannot detect new or staged artifacts (carried forward, open)"
  - id: IN-04
    severity: info
    disposition: fixed
    title: "Case ids from `cases.jsonl` are joined into a path without validation (carried forward, open)"
  - id: IN-05
    severity: info
    disposition: fixed
    title: "The enum name table has latent hazards for aliased and flags enums (new)"
  - id: IN-06
    severity: info
    disposition: fixed
    title: "The `NULL_VALUE` repair sentence is unreachable through the extractor and untested (new)"
  - id: IN-07
    severity: info
    disposition: fixed
    title: "`Wire.Options` still accepts duplicate JSON properties, so \"accepts only what the schema allows\" is overstated (new)"
  - id: IN-08
    severity: info
    disposition: fixed
    title: "The exhaustive null-leaf test has a loose sanity bound (new)"
  - id: CR-01
    severity: critical
    disposition: fixed
    title: "A `null` element in `items` or `installments` passes parsing and crashes the validator, so the endpoint returns 500"
open: 0
total: 15
recorded: 2026-10-08T23:50:59.170Z
---

# Phase 02: Code Review Disposition

| Finding | Severity | Disposition | Source |
|---------|----------|-------------|--------|
| WR-01 | warning | fixed | plan 08-02 (84b366f, c9e10f9) |
| WR-02 | warning | fixed | plan 09-02 (b859ed9, 0e3500e) |
| IN-01 | info | fixed | plan 08-02 (11b8244) |
| IN-02 | info | fixed | plan 08-06 (b24b9b3) |
| IN-03 | info | fixed | plan 08-02 (11b8244) |
| WR-03 | warning | fixed | plan 03-06 (f99158c) (not in the current review) |
| WR-04 | warning | fixed | plan 10-01 (6b74210), plan 10-04 (bc1c72d), plan 10-07 (21debf1, c670fd8) (not in the current review) |
| WR-05 | warning | fixed | plan 10-02 (c991734, fe42287) (not in the current review) |
| WR-06 | warning | fixed | quick 261203-upp (21c4a29) (not in the current review) |
| IN-04 | info | fixed | Phase 5 IN-05 (f3a5007) grader half; plan 08-06 (37137fe) Api half; plan 08-01 (2a686f1) committed-ids test (not in the current review) |
| IN-05 | info | fixed | plan 08-05 (d25db6d) (not in the current review) |
| IN-06 | info | fixed | plan 08-06 (b24b9b3); asymmetry recorded in D-69 (not in the current review) |
| IN-07 | info | fixed | plan 08-05 (964e025) (not in the current review) |
| IN-08 | info | fixed | plan 08-05 (d25db6d) Domain and Validation parts; plan 08-06 (b24b9b3) extractor part (not in the current review) |
| CR-01 | critical | fixed | plan 02-11 (644a23d, 4d40ce9); re-review 2026-10-08 confirms resolved (not in the current review) |

Dispositions: `open` (recorded, not yet triaged), `fixed`, `skipped`, `deferred`.
Set `deferred` by hand and put the reason in the Source cell; both are preserved. A `|` in the reason is kept as prose and escaped on the next run.
Re-running the gate keeps every row it can. A row the current review no longer reports is kept and its Source cell flagged, so a finding does not leave this record silently. ONE exception: when a finding id is REUSED by a different finding, the earlier decision cannot keep a row — the id is taken — and it is dropped. A RECORDED decision (anything but `open`) is named on the console when that happens; a row still at `open` is replaced silently, because `open` records no decision to lose.
