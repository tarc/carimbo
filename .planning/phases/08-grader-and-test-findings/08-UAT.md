---
status: complete
phase: 08-grader-and-test-findings
source: [08-VERIFICATION.md]
started: 2026-12-11T00:00:00Z
updated: 2026-12-11T21:22:44.143Z
---

## Current Test

[testing complete]

## Tests

### 1. README Phase 8 narrative accuracy (08-09 Task 2 human-check, end-of-phase harvest)
expected: README.md `### Grader and test findings (Phase 8)` (lines 105-114) and the Phase 8 bullet under `### Verification and UAT` (line 368) claim no agreement with .NET beyond what the tests pin, state the remaining oversized-amount difference, cite the regrade figures as recorded in 08-07-SUMMARY.md, state the printed-text claim as 08-03's D-07 outcome allows, and the ledger counts match the four ledgers.
result: issue
reported: "Follow your recommendation: the opening sentence of the Phase 8 section (README.md line 107) overclaims; it says the grader now rejects what the .NET extractor rejects without qualification, and should name the oversized-amount exception (an amount beyond the .NET decimal range), which the README states only at line 381"
severity: minor

### 2. Re-test of UAT test 1 for G-08-1 (08-10 Task 2 human-check): read README.md `### Grader and test findings (Phase 8)` from its opening paragraph to the end of its bullets, then the first bullet of `### Not measured yet`
expected: The opening sentence no longer claims parity without qualification. It claims agreement only for the inputs the first bullet lists, names the difference D-69 records (an amount beyond the .NET `decimal` range, schema-valid to the grader and `schema_invalid` in .NET) and points at the Not measured yet bullet, which still states it. The rest of the section reads as it did when UAT checked it, apart from the verification sentence that closes the opening paragraph.
result: pass

### 3. Read README.md `### Grader and test findings (Phase 8)` and the two updated review-state sentences under `### Verification and UAT` (08-09 Task 2 human-check, harvested; UAT test 1, which found G-08-1 and is now re-read after the fix)
expected: The prose claims no agreement with .NET beyond what the tests pin, states the remaining oversized-amount difference, cites the regrade figures as recorded in 08-07-SUMMARY.md, states the printed-text claim as 08-03's D-07 outcome allows, and the ledger counts match the four ledgers.
result: pass

## Summary

total: 3
passed: 2
issues: 1
pending: 0
skipped: 0
blocked: 0

## Gaps

- gap_id: G-08-1
  truth: "README.md's Phase 8 section claims no agreement with .NET beyond what the tests pin and states the remaining oversized-amount difference"
  status: resolved
  resolved_by: 08-10-PLAN.md
  resolved_at: 2026-12-11
  reason: "User reported: the opening sentence of the Phase 8 section (README.md line 107) overclaims; it says the grader now rejects what the .NET extractor rejects without qualification, and should name the oversized-amount exception (an amount beyond the .NET decimal range), which the README states only at line 381"
  severity: minor
  test: 1
  root_cause: "README.md line 107 (opening sentence of `### Grader and test findings (Phase 8)`) summarizes D-69's goal ('the grader's schema verdict now rejects what the .NET extractor rejects') as an achieved, unqualified fact. D-69's own amendment (docs/DECISIONS.md line 1620) names the oversized amount as the one known remaining difference, and README states it only at line 381 under the not-measured list, so the Phase 8 section read on its own overclaims parity. The 08-09 README task placed the difference at line 381 but did not qualify the summary sentence."
  artifacts:
    - path: "README.md"
      issue: "line 107 claims the grader rejects what .NET rejects without naming the oversized-amount exception"
  missing:
    - "Qualify the README.md line 107 sentence to name the one known exception (an amount beyond the .NET decimal range, which the grader accepts and .NET reports schema_invalid) and point at the existing line-381 bullet; change nothing else. docs/DECISIONS.md is not touched (D-69 already states the exception in its amendment). python/tests/test_readme_drift.py and just check must stay green."
  debug_session: ""
