---
status: complete
phase: 08-grader-and-test-findings
source: [08-VERIFICATION.md]
started: 2026-12-11T00:00:00Z
updated: 2026-12-11T13:12:42.296Z
---

## Current Test

[testing complete]

## Tests

### 1. README Phase 8 narrative accuracy (08-09 Task 2 human-check, end-of-phase harvest)
expected: README.md `### Grader and test findings (Phase 8)` (lines 105-114) and the Phase 8 bullet under `### Verification and UAT` (line 368) claim no agreement with .NET beyond what the tests pin, state the remaining oversized-amount difference, cite the regrade figures as recorded in 08-07-SUMMARY.md, state the printed-text claim as 08-03's D-07 outcome allows, and the ledger counts match the four ledgers.
result: issue
reported: "Follow your recommendation: the opening sentence of the Phase 8 section (README.md line 107) overclaims; it says the grader now rejects what the .NET extractor rejects without qualification, and should name the oversized-amount exception (an amount beyond the .NET decimal range), which the README states only at line 381"
severity: minor

## Summary

total: 1
passed: 0
issues: 1
pending: 0
skipped: 0
blocked: 0

## Gaps

- gap_id: G-08-1
  truth: "README.md's Phase 8 section claims no agreement with .NET beyond what the tests pin and states the remaining oversized-amount difference"
  status: failed
  reason: "User reported: the opening sentence of the Phase 8 section (README.md line 107) overclaims; it says the grader now rejects what the .NET extractor rejects without qualification, and should name the oversized-amount exception (an amount beyond the .NET decimal range), which the README states only at line 381"
  severity: minor
  test: 1
  artifacts: []
  missing: []
