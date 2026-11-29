---
status: complete
phase: 06-gated-ci-and-results
source: [06-VERIFICATION.md]
started: 2026-11-29T20:30:00Z
updated: 2026-11-29T23:19:57.336Z
---

## Current Test

[testing complete]

## Tests

### 1. Push the phase branch and read the first CI run of the `contract` job, including the `just replay-gate` step
expected: All three jobs (dotnet, python, contract) are green on the pushed branch; `just replay-gate` prints `gate: OK: 20 cases equal gate-baseline-1` with no provider secret in the environment. A fork PR (or a PR from a branch with no repository secrets) behaves the same.
result: pass
evidence: "PR #12 at 624880b, run 46319733360: dotnet, python, contract all success; replay-gate step logged `model gateway: replay-only (no provider key is read)`, `completed=20 harness_errors=0 spent=0.00000000`, `gate: declared exclusions: 0`, `gate: OK: 20 cases equal gate-baseline-1`. Same-repo PR; the fork clause holds by construction (no `secrets.` in ci.yml), not exercised literally."

### 2. After the PR merges, dispatch `Live eval` from the Actions tab with `max_cost_usd` 0.01 on claude-haiku-5-5, approve the `live-eval` environment, then read the run
expected: The job stops at its budget: it fails with the cost-cap message, exit 3, and the job summary shows the INCOMPLETE line. Record the run id in UAT.
result: pass
evidence: "Run 46321129041 (workflow_dispatch on main at 0bc7d8f, live-eval environment approved): job `live` failed with `recipe live-ci failed with exit code 3`; runner line `completed=0 harness_errors=0 spent=0 ... stopped_reason=cost_cap`; job summary (pasted by the user) shows `Live eval: claude-haiku-5-5, effort medium, cap US$0.01`, `INCOMPLETE: 0 infrastructure_failure, 0 harness_error, 20 selected cases not run, stopped: cost_cap`, `US$0 incurred`, and the compare against evals/reports/claude-haiku-5-5-dev-20261129t032614z; `live-run` artifact attached (summary.md, summary.json, run.json, cases.jsonl, compare.txt)."

### 3. Dispatch `Live eval` once more with the default `max_cost_usd` 0.25 on claude-haiku-5-5
expected: The 20 CI-subset dev cases complete within the cap; the job summary shows the run summary and the compare text against the published Haiku 5.5 dev run, and the `live-run` artifact is attached. Record the run id in UAT.
result: pass
evidence: "Run 46321908752 (workflow_dispatch on main at 0bc7d8f, live-eval environment approved): job `live` success; runner line `completed=20 harness_errors=0 skipped=0 spent=0.10776439 stopped_reason=None` (cap US$0.25, cache off: 0/26 attempts from the cache); 17 success, 3 validation_failed; dev text 11/12, dev image 1/8, dev pooled 12/20; p95 model latency 57729 ms. Job summary (pasted by the user) shows `Live eval: claude-haiku-5-5, effort medium, cap US$0.25`, the run summary and the compare against evals/reports/claude-haiku-5-5-dev-20261129t032614z: 20 shared cases, exact McNemar on dev text `no change`, regressed 1 (nfe-0123), worsened 2 (nfe-0097, nfe-0127), improved 1 (nfe-0125), report only. `live-run` artifact attached (summary.md, summary.json, run.json, cases.jsonl, compare.txt)."

## Summary

total: 3
passed: 3
issues: 0
pending: 0
skipped: 0
blocked: 0

## Gaps
