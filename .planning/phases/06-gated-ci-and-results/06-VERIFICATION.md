---
phase: 06-gated-ci-and-results
verified: 2026-11-29T23:00:00Z
status: human_needed
score: 4/4 must-haves verified
covered_files:
  - .github/workflows/ci.yml
  - .github/workflows/live-eval.yml
  - .planning/phases/06-gated-ci-and-results/06-01-PLAN.md
  - .planning/phases/06-gated-ci-and-results/06-01-SUMMARY.md
  - .planning/phases/06-gated-ci-and-results/06-02-PLAN.md
  - .planning/phases/06-gated-ci-and-results/06-02-SUMMARY.md
  - .planning/phases/06-gated-ci-and-results/06-03-PLAN.md
  - .planning/phases/06-gated-ci-and-results/06-03-SUMMARY.md
  - .planning/phases/06-gated-ci-and-results/06-04-PLAN.md
  - .planning/phases/06-gated-ci-and-results/06-04-SUMMARY.md
  - .planning/phases/06-gated-ci-and-results/06-05-PLAN.md
  - .planning/phases/06-gated-ci-and-results/06-05-SUMMARY.md
  - .planning/phases/06-gated-ci-and-results/06-06-PLAN.md
  - .planning/phases/06-gated-ci-and-results/06-06-SUMMARY.md
  - .planning/phases/06-gated-ci-and-results/06-07-PLAN.md
  - .planning/phases/06-gated-ci-and-results/06-07-SUMMARY.md
  - .planning/phases/06-gated-ci-and-results/06-08-PLAN.md
  - .planning/phases/06-gated-ci-and-results/06-08-SUMMARY.md
  - .planning/phases/06-gated-ci-and-results/06-09-PLAN.md
  - .planning/phases/06-gated-ci-and-results/06-09-SUMMARY.md
  - .planning/phases/06-gated-ci-and-results/06-10-PLAN.md
  - .planning/phases/06-gated-ci-and-results/06-10-SUMMARY.md
  - .planning/phases/06-gated-ci-and-results/06-11-PLAN.md
  - .planning/phases/06-gated-ci-and-results/06-11-SUMMARY.md
  - .planning/phases/06-gated-ci-and-results/06-12-PLAN.md
  - .planning/phases/06-gated-ci-and-results/06-12-SUMMARY.md
  - .planning/phases/06-gated-ci-and-results/06-13-PLAN.md
  - .planning/phases/06-gated-ci-and-results/06-13-SUMMARY.md
  - .planning/phases/06-gated-ci-and-results/06-14-PLAN.md
  - .planning/phases/06-gated-ci-and-results/06-14-SUMMARY.md
  - .planning/phases/06-gated-ci-and-results/06-15-PLAN.md
  - .planning/phases/06-gated-ci-and-results/06-15-SUMMARY.md
  - .planning/phases/06-gated-ci-and-results/06-16-PLAN.md
  - .planning/phases/06-gated-ci-and-results/06-16-SUMMARY.md
  - .planning/phases/06-gated-ci-and-results/06-17-PLAN.md
  - .planning/phases/06-gated-ci-and-results/06-17-SUMMARY.md
  - .planning/phases/06-gated-ci-and-results/06-18-PLAN.md
  - .planning/phases/06-gated-ci-and-results/06-18-SUMMARY.md
  - .planning/phases/06-gated-ci-and-results/06-19-PLAN.md
  - .planning/phases/06-gated-ci-and-results/06-19-SUMMARY.md
  - .planning/phases/06-gated-ci-and-results/06-20-PLAN.md
  - .planning/phases/06-gated-ci-and-results/06-20-SUMMARY.md
  - .planning/phases/06-gated-ci-and-results/06-21-PLAN.md
  - .planning/phases/06-gated-ci-and-results/06-21-SUMMARY.md
  - docs/RESULTS.md
  - dotnet/src/Carimbo.Api/DecisionEndpoint.cs
  - dotnet/src/Carimbo.Api/EvalEndpoint.cs
  - evals/gate/ci-subset.json
  - evals/reports/claude-haiku-5-5-dev-20261129t032614z/summary.json
  - evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json
  - evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json
  - justfile
  - python/src/carimbo_evals/gate.py
  - python/src/carimbo_evals/publish.py
  - python/src/carimbo_evals/replay.py
  - python/src/carimbo_evals/results.py
  - python/src/carimbo_evals/runner.py
covered_digest: "v4:sha256:6d8542bbc0c97997564c46e11d5f5c3d5d0f1efd05086226e09925fbaabc0d9d"
behavior_unverified: 0
overrides_applied: 0
human_verification:
  - test: "Push the phase branch and read the first CI run of the `contract` job, including the `just replay-gate` step"
    expected: "All three jobs (dotnet, python, contract) are green on the pushed branch; `just replay-gate` prints `gate: OK: 20 cases equal gate-baseline-1` with no provider secret in the environment. A fork PR (or a PR from a branch with no repository secrets) behaves the same."
    why_human: "The step was proven locally with both provider-key variables unset (CI-02), but the first run on GitHub's runners can only exist after the branch is pushed. It is a GitHub-side fact."
  - test: "After the PR merges, dispatch `Live eval` from the Actions tab with `max_cost_usd` 0.01 on claude-haiku-5-5, approve the `live-eval` environment, then read the run"
    expected: "The job stops at its budget: it fails with the cost-cap message, exit 3, and the job summary shows the INCOMPLETE line. Record the run id in UAT."
    why_human: "A workflow can be dispatched only from the default branch, and the run spends real money against the dedicated workspace key. The budget abort is proven offline against the scripted host (`test_the_live_tier_stops_at_its_budget_with_exit_3_and_an_incomplete_summary`), not against GitHub."
  - test: "Dispatch `Live eval` once more with the default `max_cost_usd` 0.25 on claude-haiku-5-5"
    expected: "The 20 CI-subset dev cases complete within the cap; the job summary shows the run summary and the compare text against the published Haiku 5.5 dev run, and the `live-run` artifact is attached. Record the run id in UAT."
    why_human: "Same reason: it needs the merged workflow, the maintainer's environment approval and a paid call."
---

# Phase 6: Gated CI and Results Verification Report

**Phase Goal:** As a reviewer, I want to see every PR gated on eval quality at no cost and reproduce the published two-model results table without an API key, so that the project's quality claims rest on evidence I can check myself.
**Verified:** 2026-11-29
**Status:** human_needed
**Re-verification:** Yes, after code review fixes (commits f5d0efa through b26e8e3). The earlier report had no `gaps:` section, so every must-have was re-checked in full against the current code at HEAD 7abd648.

The phase goal is achieved in the codebase, and the review fixes did not regress it. All four ROADMAP success criteria hold against evidence I ran myself, and all six requirements are satisfied. No truth failed and no gap was found. The status is `human_needed` only because three GitHub-side checks cannot exist before the branch is pushed and merged (listed above, and held in `06-UAT.md`). All nine code review findings are now dispositioned `fixed`.

## What changed since the earlier report

The review fixes touched `.github/workflows/live-eval.yml` (Haiku 5.5 is the only model offered, D-63), `justfile` (`live-ci` allow-list; a grading failure or a missing summary now exits 1), `gate.py` and `replay.py` (malformed summary members refused with exit 2; replay regrades at the grader's default tolerance), `results.py` (offending line quoted with the same separator the drift check counts), `runner.py` (billed attempts of an infrastructure-failed case counted in `spent_usd`) and the Api endpoints (a provably unbilled single-attempt 4xx books zero, anything after a retry stays unknown). I re-read each of these against the success criteria and re-ran the evidence below. The warnings that the earlier report listed as open (WR-01 to WR-05) are closed, and the new ones from the incremental review (WR-06, IN-01 to IN-03) are closed too.

## Goal Achievement

### Observable Truths (ROADMAP success criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | Every PR, fork PRs included, replays the eval CI subset from committed cache fixtures with no secrets, and fails when any grader falls below its configured threshold | VERIFIED | `.github/workflows/ci.yml`: plain `pull_request` trigger, `permissions: contents: read`, no `secrets.` reference, `contract` job runs `just replay-gate`. I ran `env -u CARIMBO_ANTHROPIC_API_KEY -u ANTHROPIC_API_KEY just replay-gate` at HEAD: the Api logged replay mode, 20 of 20 cases replayed from `evals/fixtures`, `spent=0.00000000`, `harness_errors=0`, every case `incurred=0.00000000`, and the run ended `gate: OK: 20 cases equal gate-baseline-1`. The gate is an exact baseline, not a per-grader threshold (D-55, recorded in REQUIREMENTS.md CI-02): any counted difference fails, with no waiver path. `test_gate.py` covers cache miss, identity, metric, flipped case, improvement and (new) malformed-summary refusal. The GitHub-side first run is a human item. |
| 2 | A live eval tier runs only for same-repo changes or manual dispatch, and aborts when it exceeds its budget | VERIFIED (GitHub run pending) | `.github/workflows/live-eval.yml` is `workflow_dispatch` only, in environment `live-eval`, with `contents: read`, and the key and inputs only in the `env:` of one step that runs `just live-ci`. `just live-ci` validates the model (Haiku 5.5 only) and the cap (decimal, above 0, at most 0.25) before any key lookup, and `_live-ci-run` fixes split `dev`, `--ci-subset` and cache `off`, so the held-out split cannot be selected. The reserve of 0.03 per call fits 20 cases under the cap. Step 10 now exits non-zero for a cost-cap stop (3), harness errors, a grading failure or a missing summary, never for scores. Budget abort: `test_e2e_live_tier.py` (budget stop with exit 3 and an incomplete summary) passes in my e2e run (18 passed across the three replay and live-tier e2e files). Layout tests (`test_repo_layout.py`) enforce the workflow and recipe properties, including no `|| true` on the grade line. |
| 3 | Each published run commits `summary.json` and a compact per-case score table under `evals/reports/`; raw JSONL stays out of git. A reviewer without an API key can replay the published run from committed fixtures and get the same scores | VERIFIED | Three runs under `evals/reports/` (Haiku 5.5 dev, Haiku 5.5 test, Sonnet 5.5 test), each with `summary.json`, `scores.csv`, `run.json`, `summary.md`; `git ls-files evals/reports evals/fixtures` lists no `.jsonl`. I ran `just replay-all` with both provider keys unset at HEAD: each run printed `model gateway: replay-only (no provider key is read)` and matched (54, 100 and 100 cases, `spent=0.00000000`, `harness_errors=0`), final line `replay-all: 3 run(s), 0 did not match`. `git status` was clean afterwards. |
| 4 | A results table compares two models with n, confidence intervals, cost per correct invoice and p95 latency. A written failure analysis explains the main failure categories using the taxonomy | VERIFIED | `docs/RESULTS.md` headline table (Haiku 5.5 and Sonnet 5.5, 100-case test split) carries cases, invoices, correct, rate, 95% interval, cost per correct invoice, p95 latency and silent-error counts per row; an exact McNemar paired verdict (inconclusive, p 1/8); slices; per-field accuracy; and a `## Failure analysis` section per model that reads the `failure-tags-1` taxonomy (digit_substitution, text_near_miss, untagged), the image-row confound, the wrap hazard and what is not measured. I ran `carimbo-evals results --check docs/RESULTS.md --check README.md`: exit 0 (every table is regenerated from, and every figure anchored to, a committed `summary.json`). I spot-checked the committed summaries independently with node: Haiku text 56 of 60, interval [0.8407, 0.9738]; Sonnet text 60 of 60, interval [0.9398, 1]; both match the table. |

**Score:** 4/4 truths verified (0 behavior-unverified). The budget-abort truth is behavior-dependent and has a passing behavioral test.

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `.github/workflows/ci.yml` | Fork-safe PR gate | VERIFIED | Wired: `contract` job runs `just replay-gate`. |
| `.github/workflows/live-eval.yml` | Dispatch-only live tier | VERIFIED | Wired to `just live-ci`; environment `live-eval`; Haiku 5.5 the only option. |
| `justfile` recipes `replay`, `replay-all`, `replay-gate`, `live-ci`, `eval-run` | Keyless replay and capped live recipes | VERIFIED | Replay recipes ran green with both key variables unset; `live-ci` reads the key only inside `_with-provider-key`, after input validation. |
| `evals/gate/ci-subset.json` | Exact baseline over 20 dev cases | VERIFIED | Consumed by `gate check`; `gate: OK` on a clean replay; also the source of the `live-ci` compare baseline. |
| `evals/reports/*` (3 runs) and `evals/fixtures/*` | Published runs and replay fixtures | VERIFIED | Replay matches all three. |
| `docs/RESULTS.md` | Two-model table and failure analysis | VERIFIED | Drift lint passes. |
| `python/src/carimbo_evals/{gate,replay,publish,results,runner}.py` | Gate, replay, publish, results, runner | VERIFIED | Substantive, wired to the CLI and recipes, covered by passing tests. |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `ci.yml` contract job | `just replay-gate` | `run:` step | WIRED | Present in the job's step list. |
| `just replay-gate` | replay-only Api, `carimbo-evals gate check` | `_with-replay-api` | WIRED | Log shows `model gateway: replay-only (no provider key is read)`. |
| `live-eval.yml` | `just live-ci` | env-only step | WIRED | No `${{` in any `run:` line. |
| `docs/RESULTS.md` tables | committed `summary.json` | `carimbo-evals results --check` | WIRED | Run in `just py-check` and by me. |
| published report | `evals/fixtures/<run>` | `MANIFEST` hashes, `just replay` | WIRED | `replay-all` matches. |

### Data-Flow Trace (Level 4)

| Artifact | Data | Source | Real data | Status |
|----------|------|--------|-----------|--------|
| `docs/RESULTS.md` tables and figures | per-model rates, intervals, costs | committed `summary.json` and `run.json`, regenerated by `results --write` | Yes (recorded live runs) | FLOWING |
| Gate baseline | per-case grades | recorded cache entries replayed through the real Api and grader | Yes | FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Keyless PR gate | `env -u CARIMBO_ANTHROPIC_API_KEY -u ANTHROPIC_API_KEY devenv shell -- just replay-gate` | `gate: OK: 20 cases equal gate-baseline-1` | PASS |
| Reviewer reproduces all published runs | same env, `just replay-all` | `3 run(s), 0 did not match` | PASS |
| Results and README derived from committed files | `carimbo-evals results --check docs/RESULTS.md --check README.md` | exit 0 | PASS |
| Gate, replay, publish, results, README drift and layout tests | `pytest test_gate test_results test_results_drift test_publish test_replay test_readme_drift test_repo_layout` | 321 passed | PASS |
| Live tier budget abort and replay e2e | `pytest test_e2e_live_tier test_e2e_replay test_e2e_recipe_replay -m e2e` | 18 passed | PASS |
| Full offline regression (orchestrator, HEAD 7abd648) | `just check` | exit 0: .NET build, format and tests failed 0; pytest 3608 passed; e2e 35 passed; schema, datagen, dataset, decision-cases, docs and secrets checks ok | PASS (relied on) |

I ran no paid recipe, read no key and made no GitHub write call.

### Probe Execution

No `probe-*.sh` scripts are declared or present. Not applicable.

### Requirements Coverage

Every requirement ID in the phase's PLAN frontmatter (EVAL-09, CI-02, CI-03, CI-04, RES-01, RES-02) is one of the six the ROADMAP lists, and REQUIREMENTS.md maps no other ID to Phase 6, so there are no orphaned requirements.

| Requirement | Description | Status | Evidence |
|-------------|-------------|--------|----------|
| EVAL-09 | `summary.json` and a per-case score table committed per published run under `evals/reports/`; raw JSONL not committed | SATISFIED | Three report directories with `summary.json` and `scores.csv`; no JSONL under `evals/reports` or `evals/fixtures`. |
| CI-02 | PRs run the CI subset in cache-replay mode from committed fixtures with no secrets, failing below the gate (D-55: exact baseline) | SATISFIED (first GitHub run is a human item) | `ci.yml` plus the `replay-gate` run above. The exact baseline replaces per-grader thresholds, and REQUIREMENTS.md records that refinement. |
| CI-03 | Live tier only for same-repo changes or manual dispatch, with a budget abort | SATISFIED (real dispatch is a human item) | Dispatch-only workflow, environment gate, offline budget-abort proof. |
| CI-04 | Cache fixtures for the published run committed so a reviewer can replay with no API key | SATISFIED | `replay-all` over three fixture sets with keys unset. |
| RES-01 | Results table of two models with n, intervals, cost per correct invoice and p95 latency | SATISFIED | `docs/RESULTS.md` headline table. |
| RES-02 | Written failure analysis using the taxonomy | SATISFIED | `docs/RESULTS.md` Failure analysis section. |

### Code Review Findings (06-REVIEW-DISPOSITION.md)

Nine findings, all `fixed`, `open: 0`. I confirmed the fix commits exist in `git log` (f5d0efa, 3acf718, 150597c, 7da3bf3, a1fd97c, 4cc5247, 5b066a3, 616da8f, b26e8e3) and that the behaviors that bear on the success criteria hold in the current code: the live workflow offers Haiku 5.5 only (WR-03), `live-ci` keeps `grade_rc` and exits 1 on a grading failure or a missing summary (WR-04), and gate and replay refuse malformed summaries (IN-03). The published runs were not regenerated (nothing under `evals/reports`, `evals/fixtures`, `evals/gate` changed in the fix commits), and `docs/RESULTS.md` and the README disclose the US$0.1386 difference between the notional and recorded Sonnet totals, which the runner now counts from here on (D-62).

The two billing-rule fixes (WR-01/WR-06 attempt-level accounting, WR-02 free provider-rejected 4xx) are marked "requires human verification" in `06-REVIEW-FIX.md`. They affect only the live tier's cost-cap arithmetic, are covered by new .NET and Python tests that pass in `just check`, and do not touch a success criterion. They are advisory for the maintainer's first live dispatch (UAT items 2 and 3 exercise them).

### Anti-Patterns Found

No `TBD`, `FIXME` or `XXX` marker in the workflow, justfile, `gate.py`, `replay.py`, `results.py`, `publish.py` or `docs/RESULTS.md`. No stub among the files traced. `06-SECURITY.md` records `threats_open: 0`.

### Human Verification Required

See the `human_verification` frontmatter; the same three items are in `06-UAT.md`, all `pending`: the first CI run of the `contract` job on the pushed branch, and the two manual `Live eval` dispatches (US$0.01 then US$0.25). None is a gap.

### Post-verification bookkeeping (not gaps)

AGENTS.md says that before `/gsd-ship` the README Status row for Phase 6 reads `Complete (YYYY-MM-DD)` and a `- Phase 6:` bullet in Verification and UAT links this file. At verification time the README intro still says Phase 6 "is awaiting verification", the Phase 6 Status row is not yet written, and the ROADMAP list marks Phase 6 `[ ]` (REQUIREMENTS.md already marks the six IDs Complete). These are written after verification and are not gaps in the deliverables, but `test_readme_drift.py` will fail once the ROADMAP marks Phase 6 complete until the README is updated, and `/gsd-ship` should not run before that.

### Gaps Summary

No gaps. The goal holds at HEAD 7abd648: a reviewer with no API key can run `just replay-gate` and `just replay-all` and reproduce the PR gate and the three published runs exactly, and `docs/RESULTS.md` is mechanically bound to the committed summaries. The review fixes strengthened the live tier (single model, grading failures now fail the job, cost accounting counts billed attempts) without changing any published number.

---

_Verified: 2026-11-29_
_Verifier: Claude (gsd-verifier)_
