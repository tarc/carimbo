---
phase: 06-gated-ci-and-results
fixed_at: 2026-11-29T21:50:00Z
review_path: .planning/phases/06-gated-ci-and-results/06-REVIEW.md
iteration: 1
findings_in_scope: 5
fixed: 5
skipped: 0
status: all_fixed
---

# Phase 6: Code Review Fix Report

**Fixed at:** 2026-11-29T21:50:00Z
**Source review:** .planning/phases/06-gated-ci-and-results/06-REVIEW.md
**Iteration:** 1

**Summary:**
- Findings in scope: 5 (WR-01 to WR-05; IN-01 to IN-03 are out of scope for `critical_warning`)
- Fixed: 5
- Skipped: 0

All edits, commits and verification ran in the main checkout on branch `gsd/phase-06-gated-ci-and-results` (no separate worktree was created), so the numbers below are reproducible from that tree.

- `just check`: exit 0 (dotnet build with warnings as errors, format check, all .NET tests; Python ruff, pyright and 3580 tests plus 35 e2e; schema, datagen, dataset and decision-case checks; docs-check; secrets-check).
- `env -u CARIMBO_ANTHROPIC_API_KEY -u ANTHROPIC_API_KEY just replay-all`: exit 0, "3 run(s), 0 did not match" (the Sonnet 5.5 test run replays 100 cases and matches).
- `env -u ... just replay-gate`: exit 0, "gate: OK: 20 cases equal gate-baseline-1".
- `carimbo-evals results --check docs/RESULTS.md --check README.md`: exit 0.
- `just golden` was run after the WR-02 change: no golden file changed (the wire contract is unchanged; only the value of an attempt's `incurred_cost_usd` moves from null to `"0.00000000"` for a 4xx failure).
- Nothing under `evals/reports`, `evals/fixtures`, `evals/gate` or `evals/results` was edited or regenerated; `git status` is clean after the replays.
- No paid recipe, live call or GitHub write was made, and no provider key was read.

New decision records were added so the changes are recorded as superseding entries: D-62 (attempt-level cost accounting, refines D-29 and D-61) and D-63 (the live tier offers Haiku 5.5 only, refines D-57). The docs-check range moved from D-61 to D-63 in `justfile`, `README.md` and `AGENTS.md`. The README sentence that called the D-61 spend gap "a known runner defect, left for a later phase" now says the runner counts such an attempt from now on and the published runs are not recomputed; every figure anchor in it is unchanged.

## Fixed Issues

### WR-01: Known D-61 gap: an attempt that reached the model is left out of `spent_usd` when its case ends as `infrastructure_failure`

**Files modified:** `python/src/carimbo_evals/runner.py`, `python/tests/test_runner.py`, `python/tests/test_decision_runner.py`
**Commit:** f5d0efa
**Status:** fixed: requires human verification (accounting logic)
**Applied fix:** In `account`, when the case-level `incurred_cost_usd` key is present but null, the known per-call incurred costs (`attempts`, or `steps` for a decision response) are summed into `spent_usd` and `largest`, and the reserve is charged once per call whose own cost is null, and at least once per case. Records without an `incurred_cost_usd` key (contract 2) and records with a known case-level value are accounted exactly as before. New tests cover nfe-0036's shape (a billed attempt followed by an unknown one: spent 0.13862650, one reserve assumed), several unknown attempts, a null case cost with no call detail, decision `steps`, a known case value not being recomputed, and the cap counting the billed attempt before the next dispatch. One existing decision-runner test changed its expected `assumed_usd` from 0.50 to 1.00, because its body holds two null-cost steps per case and each now carries one reserve.

### WR-02: Failures that provably were not billed are charged the full reserve, which tripped a false cost-cap stop

**Files modified:** `dotnet/src/Carimbo.Api/EvalEndpoint.cs`, `dotnet/src/Carimbo.Api/DecisionEndpoint.cs`, `dotnet/tests/Carimbo.Api.Tests/EvalEndpointTests.cs`, `dotnet/tests/Carimbo.Api.Tests/DecisionEndpointTests.cs`, `python/tests/test_runner.py`, `docs/DECISIONS.md`, `justfile`, `README.md`, `AGENTS.md`
**Commit:** 3acf718
**Status:** fixed: requires human verification (billing rule)
**Applied fix:** `IncurredCost.Of` takes the failure's HTTP status and returns 0 for a known status from 400 to 499 when there was no response (the provider rejected the request before generating anything, so it cannot be billed). Cache misses stay free, and 5xx, timeouts, connection errors and a failure with no status stay null. Extraction attempts and decision steps both pass their failure status. Tests: a theory for 400, 401, 403 and 429 (free), a theory for 500, 529, a timeout, a network error and a 400 with no status (unknown), nfe-0036's shape at the endpoint (a billed attempt then a 400: attempt costs 0.002 and 0, total 0.002), the decision-step equivalent, and a runner test where 40 HTTP 400 infrastructure failures neither stop the run at a US$0.25 cap with a US$0.18 reserve nor assume any reserve. D-62 records the rule and its rationale; the docs-check range moves to D-62 (and D-63 after WR-03).

### WR-03: The live workflow offers Sonnet 5.5, which cannot complete the 20-case subset under the US$0.25 ceiling

**Files modified:** `.github/workflows/live-eval.yml`, `justfile`, `AGENTS.md`, `README.md`, `docs/DECISIONS.md`, `python/tests/test_repo_layout.py`
**Commit:** 150597c
**Applied fix:** The ceiling stays at US$0.25 (D-57). `claude-sonnet-5-5` is removed from the workflow's `model` choice, from the `live-ci` allow-list and from the effort and reserve `case` of `_live-ci-run`; the refusal message and the recipe comments name only `claude-haiku-5-5`. The layout test now has `LIVE_MODELS = ("claude-haiku-5-5",)` and asserts that the workflow and both recipes do not mention Sonnet. `AGENTS.md` names the single model. D-63 records the reason (reserve US$0.18, about US$0.066 a case, a dispatch would stop on `cost_cap`) and points a Sonnet comparison to `just eval-run`.

### WR-04: `live-ci` swallows a grading failure and can exit 0 with no summary

**Files modified:** `justfile`, `AGENTS.md`, `python/tests/test_repo_layout.py`
**Commit:** 7da3bf3
**Applied fix:** The grade step keeps its exit code in `grade_rc` instead of `|| true`. The summary and compare output are written as before, then step 10 exits 1 when `run_rc` is 0 and grading failed, and exits 1 when `summary.json` is missing; the infrastructure count is read unconditionally after those checks. A static layout test checks the grade line has no `|| true`, that the new guards come after the job summary is written, and the two exits. The step-10 logic was also run against a stubbed `uv` in the scratchpad: grading ok gives exit 0, grading failure gives exit 1, and a missing summary gives exit 1. `AGENTS.md` lists the two new failure causes.

### WR-05: The model probe's budget undercounts billed calls that did not return a response

**Files modified:** `dotnet/tools/LlmSpike/ModelProbe.cs`, `dotnet/tools/LlmSpike/ProbeBudget.cs`, `dotnet/tests/Carimbo.Llm.Tests/Carimbo.Llm.Tests.csproj`, `dotnet/tests/Carimbo.Llm.Tests/ProbeBudgetTests.cs`, `docs/DECISIONS.md`
**Commit:** a1fd97c
**Applied fix:** A new dependency-free `ProbeBudget` holds `Spent` and `Assumed`. A priced answer adds its cost to `Spent`; an answer from an unpriced model adds one `CallReserveUsd` to `Assumed`; a failure adds the reserve unless it has a known 4xx status (the D-62 rule). The next call is sent only while `Spent + Assumed + CallReserveUsd <= budget`, and the Spend section and the console lines print the assumed amount and the within-budget verdict over both. `ProbeBudget.cs` is compiled into `Carimbo.Llm.Tests` by a `Compile Include` link, where 11 new tests cover the rule. The probe was not run (it is a paid recipe), and the committed probe record `docs/spikes/04-haiku-55-probe.md` is not regenerated: its eight calls were all answered and priced.
