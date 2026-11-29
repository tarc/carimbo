---
phase: 06-gated-ci-and-results
verified: 2026-11-29T20:00:00Z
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
  - evals/gate/ci-subset.json
  - evals/reports/claude-haiku-5-5-dev-20261129t032614z/summary.json
  - evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json
  - evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json
  - justfile
  - python/src/carimbo_evals/gate.py
  - python/src/carimbo_evals/publish.py
  - python/src/carimbo_evals/replay.py
  - python/src/carimbo_evals/results.py
covered_digest: "v4:sha256:089f76755615584b84133b8e37940c81ac9354a4c06e8e2b05efafc57fc16e43"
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
**Re-verification:** No, initial verification

The phase goal is achieved in the codebase. All four ROADMAP success criteria hold against evidence I ran myself, and all six requirements are satisfied. No truth failed and no gap was found. The status is `human_needed` only because three GitHub-side checks cannot exist before the branch is pushed and merged (listed above). The eight open code review findings are judged below; none blocks a requirement.

## Goal Achievement

### Observable Truths (ROADMAP success criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | Every PR, fork PRs included, replays the eval CI subset from committed cache fixtures with no secrets, and fails when any grader falls below its configured threshold | VERIFIED | `.github/workflows/ci.yml`: plain `pull_request` trigger, `permissions: contents: read`, no `secrets.` reference, `contract` job runs `just replay-gate`. I ran `just replay-gate` with both provider-key variables unset: 20 of 20 cases replayed from `evals/fixtures`, `spent=0`, every case `hits=1/1` (or `3/3` for repaired ones), `gate: OK: 20 cases equal gate-baseline-1`. The gate is an exact baseline, not a per-grader threshold (D-55, recorded in REQUIREMENTS.md CI-02). It is stricter: any counted difference fails, with no waiver path. `test_gate.py` covers cache miss, identity, metric, flipped case and improvement all failing; 294 phase-relevant pytest tests pass. The GitHub-side first run is a human item. |
| 2 | A live eval tier runs only for same-repo changes or manual dispatch, and aborts when it exceeds its budget | VERIFIED (GitHub run pending) | `.github/workflows/live-eval.yml` is `workflow_dispatch` only, in environment `live-eval`, with `contents: read`, and the key and inputs only in the `env:` of one step that runs `just live-ci`. `just live-ci` validates model and cap (at most 0.25) before the key lookup, fixes split `dev`, `--ci-subset` and cache `off`, so the held-out split cannot be selected. Budget abort: `test_e2e_live_tier.py` (budget stop with exit 3 and an incomplete summary) passes in my e2e run (18 passed across the three replay and live-tier e2e files). Layout tests enforce the workflow properties. |
| 3 | Each published run commits `summary.json` and a compact per-case score table under `evals/reports/`; raw JSONL stays out of git. A reviewer without an API key can replay the published run from committed fixtures and get the same scores | VERIFIED | Three runs under `evals/reports/` (Haiku 5.5 dev, Haiku 5.5 test, Sonnet 5.5 test), each with `summary.json`, `scores.csv`, `run.json`, `summary.md`; `git ls-files evals/reports` shows no `.jsonl` (the only tracked JSONL files are the earlier phases' `evals/results/*/cases.jsonl`, committed verbatim before this phase). Fixtures: 76, 133 and 151 files under `evals/fixtures/<run>`. I ran `just replay-all` with the provider keys unset: `3 run(s), 0 did not match` (54, 100 and 100 cases, `spent=0.00000000`, `harness_errors=0`). |
| 4 | A results table compares two models with n, confidence intervals, cost per correct invoice and p95 latency. A written failure analysis explains the main failure categories using the taxonomy | VERIFIED | `docs/RESULTS.md` (283 lines): headline table for Haiku 5.5 and Sonnet 5.5 on the 100-case test split with cases, invoices, correct, rate, 95% interval, cost per correct invoice, p95 latency and silent-error counts; exact McNemar paired verdict (inconclusive, p 0.125); slices, per-field accuracy and a failure-tag table. The Failure analysis section reads `failure-tags-1` per model and row (digit_substitution, text_near_miss, untagged and so on), covers the image-row confound, the wrap hazard and what is not measured. I ran `carimbo-evals results --check docs/RESULTS.md`: exit 0 (every table is regenerated from, and every figure anchored to, a committed `summary.json`). I spot-checked the committed summaries: Haiku text 56 of 60, interval [0.8407, 0.9738]; Sonnet text 60 of 60, interval [0.9398, 1.0]. They match the document. |

**Score:** 4/4 truths verified (0 behavior-unverified). The budget-abort truth is behavior-dependent and has a passing behavioral test.

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `.github/workflows/ci.yml` | Fork-safe PR gate | VERIFIED | Wired: `contract` job runs `just replay-gate`. |
| `.github/workflows/live-eval.yml` | Dispatch-only live tier | VERIFIED | Wired to `just live-ci`; environment `live-eval`. |
| `justfile` recipes `replay`, `replay-all`, `replay-gate`, `live-ci`, `eval-run` | Keyless replay and capped live recipes | VERIFIED | Replay recipes run under `env -u` for both key variables and never use `_with-provider-key`; both replay recipes ran green for me. |
| `evals/gate/ci-subset.json` | Exact baseline over 20 dev cases | VERIFIED | Consumed by `gate check`; `gate: OK` on a clean replay. |
| `evals/reports/*` (3 runs) and `evals/fixtures/*` | Published runs and replay fixtures | VERIFIED | Replay matches all three. |
| `docs/RESULTS.md` | Two-model table and failure analysis | VERIFIED | Drift lint passes. |
| `python/src/carimbo_evals/{gate,replay,publish,results}.py` | Gate, replay, publish, results | VERIFIED | Substantive, wired to the CLI and recipes, covered by passing tests. |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `ci.yml` contract job | `just replay-gate` | `run:` step | WIRED | Present at the end of the job's step list. |
| `just replay-gate` | replay-only Api, `carimbo-evals gate check` | `_with-replay-api` | WIRED | Log shows `model gateway: replay-only (no provider key is read)`. |
| `live-eval.yml` | `just live-ci` | env-only step | WIRED | No `${{` in any `run:` line. |
| `docs/RESULTS.md` tables | committed `summary.json` | `carimbo-evals results --check` | WIRED | Run in `just py-check` and by me. |
| published report | `evals/fixtures/<run>` | `MANIFEST` hashes, `just replay` | WIRED | `replay-all` matches. |

### Data-Flow Trace (Level 4)

| Artifact | Data | Source | Real data | Status |
|----------|------|--------|-----------|--------|
| `docs/RESULTS.md` tables and figures | per-model rates, intervals, costs | committed `summary.json` and `run.json`, regenerated by `results --write` | Yes (recorded live runs, US$0.50 Haiku and US$6.63 Sonnet notional) | FLOWING |
| Gate baseline | per-case grades | recorded cache entries replayed through the real Api and grader | Yes | FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Keyless PR gate | `env -u CARIMBO_ANTHROPIC_API_KEY -u ANTHROPIC_API_KEY just replay-gate` | `gate: OK: 20 cases equal gate-baseline-1`, exit 0 | PASS |
| Reviewer reproduces all published runs | same env, `just replay-all` | `3 run(s), 0 did not match`, exit 0 | PASS |
| Results document is derived from committed files | `carimbo-evals results --check docs/RESULTS.md` | exit 0 | PASS |
| Gate, replay, publish, results, README drift and layout tests | `pytest test_gate test_results test_results_drift test_publish test_replay test_readme_drift test_repo_layout` | 294 passed | PASS |
| Live tier budget abort and replay e2e | `pytest test_e2e_live_tier test_e2e_replay test_e2e_recipe_replay -m e2e` | 18 passed | PASS |

I ran no paid recipe, read no key and made no GitHub write call. The orchestrator's own `just check` at HEAD (exit 0) is consistent with these results.

### Probe Execution

No `probe-*.sh` scripts are declared or present. Not applicable.

### Requirements Coverage

Every requirement ID in the phase's PLAN frontmatter is among the six the ROADMAP lists, and REQUIREMENTS.md maps no other ID to Phase 6, so there are no orphaned requirements.

| Requirement | Description | Status | Evidence |
|-------------|-------------|--------|----------|
| EVAL-09 | `summary.json` and a per-case score table committed per published run under `evals/reports/`; raw JSONL not committed | SATISFIED | Three report directories with `summary.json` and `scores.csv`; no JSONL under `evals/reports` or `evals/fixtures`. |
| CI-02 | PRs run the CI subset in cache-replay mode from committed fixtures with no secrets, failing below the gate (D-55: exact baseline) | SATISFIED (first GitHub run is a human item) | `ci.yml` plus the `replay-gate` run above. The exact baseline replaces per-grader thresholds, and REQUIREMENTS.md records that refinement. |
| CI-03 | Live tier only for same-repo changes or manual dispatch, with a budget abort | SATISFIED (real dispatch is a human item) | Dispatch-only workflow, environment gate, offline budget-abort proof. |
| CI-04 | Cache fixtures for the published run committed so a reviewer can replay with no API key | SATISFIED | `replay-all` over three fixture sets with keys unset. |
| RES-01 | Results table of two models with n, intervals, cost per correct invoice and p95 latency | SATISFIED | `docs/RESULTS.md` headline table. |
| RES-02 | Written failure analysis using the taxonomy | SATISFIED | `docs/RESULTS.md` Failure analysis section. |

### Code Review Findings (06-REVIEW-DISPOSITION.md, all `open`)

None is critical, and none blocks a requirement or a success criterion. They are reported as warnings.

| Finding | Judgment | Why it does not block |
|---------|----------|-----------------------|
| WR-01 `spent_usd` omits an answered attempt of a case that ends `infrastructure_failure` | Warning | Understates one total by US$0.1386 on the Sonnet run. The cap stays conservative. D-61, `docs/RESULTS.md` and the README all disclose it and give both totals (US$8.1056 notional, US$7.9670 recorded). The published numbers are not affected. |
| WR-02 provably unbilled HTTP 4xx failures charged the full reserve | Warning | Caused the false `cost_cap` stop of the first Sonnet attempt (D-61). It fails safe (stops early) and so cannot overspend. It could make a `live-ci` run exit 3 during a billing outage. |
| WR-03 `live-eval.yml` offers Sonnet 5.5, which cannot finish 20 cases under US$0.25 | Warning | CI-03 requires a dispatch-only tier with a budget abort. Haiku 5.5 is the default and fits (the 54-case dev run cost about US$0.295, so 20 cases cost roughly US$0.11 against a US$0.25 cap). The Sonnet option aborts at its budget, which is the specified behavior, but it is unusable. Remove it or document it in a follow-up. |
| WR-04 `live-ci` swallows a grading failure and can exit 0 with no summary | Warning | Reduces the tier's reporting value, and the tier reports scores and never gates. Fix before relying on the tier. |
| WR-05 model probe budget undercounts billed calls without a response | Warning | Affects a one-off dev tool (`just model-probe`), already run within its cap (US$0.0378). |
| IN-01 to IN-03 | Info | Edge-case robustness of replay and gate entry points on malformed or foreign summaries. The committed summaries are valid, as the passing replay shows. |

I recommend triaging WR-01 to WR-04 before the live tier is first dispatched. In particular, WR-02 and WR-04 change what a green or red `Live eval` run means.

### Anti-Patterns Found

I found no debt marker (`TBD`, `FIXME`, `XXX`) gap and no stub among the files I traced. The review reports 0 critical findings. `06-SECURITY.md` records `threats_open: 0` (79 threat rows merged from the plans, all closed).

### Human Verification Required

See the `human_verification` frontmatter. The three items are the first CI run of the `contract` job on the pushed branch, and the two manual `Live eval` dispatches (US$0.01 then US$0.25), recorded in UAT. They are the only checks left, and none of them is a gap.

### Post-verification bookkeeping (not gaps)

AGENTS.md says that before `/gsd-ship` the README Status row for Phase 6 reads `Complete (YYYY-MM-DD)` and a `- Phase 6:` bullet in Verification and UAT links this file. At verification time the README still reads `Not started` for Phase 6, has no Phase 6 verification bullet, and the ROADMAP list marks Phase 6 `[ ]`. The README intro says these are written after verification. They are not gaps in the phase's deliverables, but `test_readme_drift.py` will fail once the ROADMAP marks Phase 6 complete until the README is updated, and `/gsd-ship` should not run before that.

### Gaps Summary

No gaps. The goal holds: a reviewer with no API key can run `just replay-gate` and `just replay-all` and reproduce the PR gate and the three published runs exactly, and `docs/RESULTS.md` is mechanically bound to the committed summaries. The two departures (plan 06-21 added after the max_tokens truncation, D-59; the Sonnet test run re-run after the workspace spend limit, D-61) are recorded in the SUMMARYs and DECISIONS and are visible in the published results document.

---

_Verified: 2026-11-29_
_Verifier: Claude (gsd-verifier)_
