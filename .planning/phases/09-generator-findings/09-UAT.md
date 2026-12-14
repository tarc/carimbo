---
status: diagnosed
phase: 09-generator-findings
source: [09-VERIFICATION.md]
started: 2026-12-14T16:10:00Z
updated: 2026-12-14T13:20:08.469Z
---

## Current Test

[testing complete]

## Tests

### 1. Read README.md `### Generator findings (Phase 9)`, the Phase 9 spend line, the two updated review-state sentences under `### Verification and UAT` and the new `### Not measured yet` bullet.
expected: Every figure matches D-70 or a plan summary; the prose claims no more isolation than the test shows (numpy and Pillow still load), does not call blur severe hard but readable, names IN-04 as closed won't-fix with its reason, and the ledger states match the two ledgers.
result: issue
reported: "A and B are issues"
severity: minor
note: "A = '7 of the 8 twin renderings' (README.md:123, docs/DECISIONS.md:1648) while the manifest's `rendering` field has 5 values; the 8 units are rendering and severity slices (09-REVIEW IN-01). B = README.md:384 calls IN-06 and IN-07 'fixed' while README.md:123 and D-70 say 'closed by notes' (09-REVIEW IN-02). Every figure, the isolation claim, the blur claim, IN-04 and both ledger counts were checked and match."

## Summary

total: 1
passed: 0
issues: 1
pending: 0
skipped: 0
blocked: 0

## Gaps

- gap_id: G-09-1
  truth: "The README Phase 9 prose and D-70 describe the evidence in terms a reader can check against the manifest and the ledgers, and the README gives one account of how Phase 4 IN-06 and IN-07 were closed"
  status: failed
  reason: "User reported: A and B are issues (A: '7 of the 8 twin renderings' miscounts the manifest's 5 renderings; B: README Phase 4 bullet says IN-06 and IN-07 are 'fixed', the Phase 9 section and D-70 say 'closed by notes')"
  severity: minor
  test: 1
  root_cause: "A: D-70's IN-06 bullet and the README Phase 9 bullet that copies it call the 8 rendering-and-severity slices 'twin renderings', but `data/dataset/manifest.json` `rendering` takes 5 values (image_clean, rotation, blur, low_dpi, barcode_damaged), and rotation is not constant across its two severities. B: plan 09-06 rewrote the README Phase 4 Verification bullet by range ('IN-01 to IN-03 and IN-05 to IN-08 (Phase 9) are fixed'), following the 04 ledger's `fixed` disposition, while the Phase 9 section, written from D-70, says IN-06 and IN-07 are closed by notes. Both were found by the phase code review as 09-REVIEW IN-01 and IN-02, still open in 09-REVIEW-DISPOSITION.md."
  artifacts:
    - path: "docs/DECISIONS.md"
      issue: "line 1648, D-70 IN-06 bullet: '7 of the 8 twin renderings'"
    - path: "README.md"
      issue: "line 123, Phase 9 'Phase 4 info findings' bullet: '7 of the 8 twin renderings'"
    - path: "README.md"
      issue: "line 384, Phase 4 Verification bullet: 'IN-01 to IN-03 and IN-05 to IN-08 (Phase 9) are fixed'"
    - path: ".planning/phases/09-generator-findings/09-REVIEW-DISPOSITION.md"
      issue: "IN-01 and IN-02 open"
  missing:
    - "Say '7 of the 8 rendering and severity slices' (or equivalent) in D-70's IN-06 bullet and in README.md:123; D-70 was recorded in this phase and is not yet on main, so whether to edit it in place or add a superseding note is the planner's call under the 'superseding entries' convention"
    - "Rewrite the README.md:384 sentence to: IN-01 to IN-03, IN-05 and IN-08 are fixed, IN-06 and IN-07 are closed by notes in D-70, IN-04 is closed won't-fix; keep the 04 ledger's open 0 claim"
    - "Mark 09-REVIEW IN-01 and IN-02 fixed in 09-REVIEW-DISPOSITION.md with the fixing commits"
    - "Keep `just check` green (test_readme_drift, `just docs-check`); no committed data, eval or schema byte may move"
  debug_session: ""
