---
status: testing
phase: 06-gated-ci-and-results
source: [06-VERIFICATION.md]
started: 2026-11-29T20:30:00Z
updated: 2026-11-29T20:30:00Z
---

## Current Test

number: 1
name: Push the phase branch and read the first CI run of the `contract` job, including the `just replay-gate` step
expected: |
  All three jobs (dotnet, python, contract) are green on the pushed branch; `just replay-gate` prints `gate: OK: 20 cases equal gate-baseline-1` with no provider secret in the environment. A fork PR (or a PR from a branch with no repository secrets) behaves the same.
awaiting: user response

## Tests

### 1. Push the phase branch and read the first CI run of the `contract` job, including the `just replay-gate` step
expected: All three jobs (dotnet, python, contract) are green on the pushed branch; `just replay-gate` prints `gate: OK: 20 cases equal gate-baseline-1` with no provider secret in the environment. A fork PR (or a PR from a branch with no repository secrets) behaves the same.
result: [pending]

### 2. After the PR merges, dispatch `Live eval` from the Actions tab with `max_cost_usd` 0.01 on claude-haiku-5-5, approve the `live-eval` environment, then read the run
expected: The job stops at its budget: it fails with the cost-cap message, exit 3, and the job summary shows the INCOMPLETE line. Record the run id in UAT.
result: [pending]

### 3. Dispatch `Live eval` once more with the default `max_cost_usd` 0.25 on claude-haiku-5-5
expected: The 20 CI-subset dev cases complete within the cap; the job summary shows the run summary and the compare text against the published Haiku 5.5 dev run, and the `live-run` artifact is attached. Record the run id in UAT.
result: [pending]

## Summary

total: 3
passed: 0
issues: 0
pending: 3
skipped: 0
blocked: 0

## Gaps
