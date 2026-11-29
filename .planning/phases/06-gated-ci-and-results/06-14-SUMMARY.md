---
phase: 06-gated-ci-and-results
plan: 14
subsystem: ci
tags: [replay, gate, baseline, ci, keyless, haiku-5-5]
status: complete
requires:
  - phase: 06-gated-ci-and-results
    provides: "06-13 published Haiku 5.5 dev report and fixtures; 06-09 gate and replay recipes"
provides:
  - "evals/gate/ci-subset.json: the committed gate-baseline-1 over the 20 CI-subset cases of the Haiku 5.5 dev run, 0 declared exclusions"
  - "the contract job of ci.yml runs `just replay-gate` once, after `just e2e`"
  - "layout test that pins the step's position and the three job names"
affects: [06-19, 06-21, ci-gate, ship]
plan_head_before: d007a60d2e64a67d117309ceb9e09efb19a39214
plan_head_after: eeafa8a08ae954273a9c42bb074e8e783aa468a1
commits: 1
actuals:
  tokens: 6000
  tasks: 2
  commits: 1
requirements-completed: [CI-02]
key-files:
  created:
    - evals/gate/ci-subset.json
  modified:
    - .github/workflows/ci.yml
    - python/tests/test_repo_layout.py
key-decisions:
  - "The gate step is a step of the existing contract job (RESEARCH A4), so no job is added and the ruleset's required check names dotnet, python and contract are unchanged"
  - "Zero declared exclusions: MANIFEST cases_without_answer is empty, so every one of the 20 CI-subset cases replays from a recorded answer"
duration: about 10 min (04:48 UTC replay start to 04:56 UTC commit; includes a 4 min `just check`)
completed: 2026-11-29
---

# Phase 6 Plan 14: the published dev run replays keyless, and the PR gate goes live Summary

**The published Haiku 5.5 dev run replays keyless to the same 54-case projection, and every PR now replays the 20-case CI subset against the committed `gate-baseline-1` through a `just replay-gate` step in the `contract` job, with no secret and no declared exclusion.**

## Task 1 (tracer): keyless replay of the published dev run

DEV_REPORT is `claude-haiku-5-5-dev-20261129t032614z` (the lowercased stamp, per the 06-13 deviation). The not-applicable exit did not apply: 06-13-SUMMARY.md records no `stop` and the report exists.

- Replay 1, both provider-key variables unset (`env -u CARIMBO_ANTHROPIC_API_KEY -u ANTHROPIC_API_KEY just replay DEV_REPORT`): exit 0 in 7 s. Match line: `replay matches claude-haiku-5-5-dev-20261129t032614z: 54 cases`; 54 completed, 0 harness errors, spent 0.00000000, every case `hits=N/N`.
- Replay 2, `CARIMBO_ANTHROPIC_API_KEY=not-a-provider-key` set (a non-key string): exit 0 in 7 s, the same match line, and the log holds `model gateway: replay-only`, so the key variable changed nothing.
- Tracer gate: the verify passed on both runs, so expansion continued (`Tracer verified end-to-end`). No file changed; the replay runs land in the git-ignored `evals/runs/`.

## Task 2: the baseline and the CI step

- `carimbo-evals gate init --report evals/reports/DEV_REPORT --fixtures evals/fixtures/DEV_REPORT --cases data/dataset --baseline evals/gate/ci-subset.json` wrote the baseline (20 cases, 0 declared exclusions, metrics null), then `just replay-gate update` filled the metrics from a complete replay. Nothing was edited by hand.
- Declared exclusions: none. MANIFEST `cases_without_answer` is `[]` (06-13), so there is no CI-subset case without a recorded answer to declare and no reason to record.
- Baseline content: `baseline_version` `gate-baseline-1`, `source` `evals/reports/claude-haiku-5-5-dev-20261129t032614z`, `fixtures` `evals/fixtures/claude-haiku-5-5-dev-20261129t032614z`, 20 cases, metrics non-null: dev text 11 of 12 correct, dev image 2 of 8 cases (3 invoices), pooled 13 of 20; 381 of 381 item rows matched; 3 silent errors, 0 payment-related.
- `just replay-gate` with both key variables unset: exit 0, prints `gate: declared exclusions: 0` (line 30 of the output, inside the first 40 lines) and ends `gate: OK: 20 cases equal gate-baseline-1`.
- ci.yml: `- run: just replay-gate` added to `contract` right after `- run: just e2e`; no job, no secret, no `pull_request_target`, no path filter. `grep -c "run: just replay-gate"` prints 1.
- test_repo_layout.py: `test_contract_job_runs_the_replay_gate_once_after_e2e` asserts the step appears exactly once, after `just e2e`, only in the contract job, and that the job names are dotnet, python, contract. 21 layout tests pass (including the existing fork-safe and bare-just-recipe tests).
- Offline gate: `just check` exit 0 (dotnet-check, py-check, schema-check, datagen-check, dataset-check, decision-cases-check, e2e 28 passed, docs-check `docs ok`, secrets-check `secrets ok`) on the tree with the three edits.
- Task commit: `eeafa8a` feat(06-14).

## Human check (pending, verified at ship)

On the next CI run of the phase branch (the fork-safe `pull_request` trigger), the `contract` job must run `just replay-gate` and be green. No run exists yet: the branch has not been pushed since this commit. Run id: not available at execution time; record it at `/gsd-ship`. CI-02 is marked complete on the strength of the local keyless gate and the layout test; this CI observation is the remaining evidence.

## Deviations from Plan

None - plan executed exactly as written. One note: the `devenv shell --` wrapper in the plan's commands was not used because dotnet, uv and just were already on PATH in this session, and an ad-hoc devenv run would have left an unrecorded `.devenv/` GC root; the commands were otherwise run as written.

## Known Stubs

None.

## Threat Flags

None. T-06-32: ci.yml has no `secrets.` and no `pull_request_target` (the existing layout test passes). T-06-33: the baseline was written only by `gate init` and `just replay-gate update`. T-06-34: there are no exclusions, and the count prints on every gate run. T-06-SC: no package was added.

## Self-Check: PASSED

- FOUND: evals/gate/ci-subset.json, .github/workflows/ci.yml, python/tests/test_repo_layout.py.
- FOUND: commit eeafa8a is an ancestor of HEAD.
- Acceptance criteria re-run: baseline has `gate-baseline-1`, non-null metrics, source evals/reports/DEV_REPORT and an empty exclusions list; ci.yml runs `just replay-gate` once after `just e2e` and has no `secrets.`; test_repo_layout.py passes.
- Requirement CI-04 stays unchecked: `requirements.ready-ids` reports it blocked because a later plan in this phase declares it. CI-02 was ready and is marked.
