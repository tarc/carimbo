---
phase: 06-gated-ci-and-results
fixed_at: 2026-11-29T22:40:00Z
review_path: .planning/phases/06-gated-ci-and-results/06-REVIEW.md
iteration: 1
findings_in_scope: 9
fixed: 9
skipped: 0
status: all_fixed
---

# Phase 6: Code Review Fix Report

**Fixed at:** 2026-11-29T22:40:00Z
**Source review:** .planning/phases/06-gated-ci-and-results/06-REVIEW.md
**Iteration:** 1

**Summary:**
- Findings in scope: 9 (WR-01 to WR-05 from the first review, WR-06 and IN-01 to IN-03 from the incremental review; the scope is `all`)
- Fixed: 9
- Skipped: 0

All edits, commits and verification ran in the main checkout on branch `gsd/phase-06-gated-ci-and-results` (no separate worktree was created), so the numbers below are reproducible from that tree. The second pass (WR-06, IN-01 to IN-03) was verified after its last commit (b26e8e3):

- `just check`: exit 0 (dotnet build with warnings as errors, format check, 2304 .NET tests; Python ruff, pyright and 3608 tests plus 35 e2e; schema, datagen, dataset and decision-case checks; docs-check; secrets-check).
- `env -u CARIMBO_ANTHROPIC_API_KEY -u ANTHROPIC_API_KEY just replay-all`: exit 0, "3 run(s), 0 did not match".
- `env -u ... just replay-gate`: exit 0, "gate: OK: 20 cases equal gate-baseline-1".
- `carimbo-evals results --check docs/RESULTS.md --check README.md`: exit 0.
- `just golden` was run after the WR-06 change: no golden file changed (the wire contract is unchanged; the attempt count is carried on the exception and the in-process outcome records, not on the wire).
- Nothing under `evals/reports`, `evals/fixtures`, `evals/gate` or `evals/results` was edited or regenerated; `git status` is clean after the replays.
- No paid recipe, live call or GitHub write was made, and no provider key was read.

New decision records were added in the first pass so the changes are recorded as superseding entries: D-62 (attempt-level cost accounting, refines D-29 and D-61) and D-63 (the live tier offers Haiku 5.5 only, refines D-57). The docs-check range moved from D-61 to D-63 in `justfile`, `README.md` and `AGENTS.md`. The README sentence that called the D-61 spend gap "a known runner defect, left for a later phase" now says the runner counts such an attempt from now on and the published runs are not recomputed; every figure anchor in it is unchanged. The second pass adds one sentence to D-62 (the single-attempt condition of WR-06) and no new record.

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

### WR-06: A 4xx that ends a retried call is booked as free, although an earlier attempt of the same call may have been billed

**Files modified:** `dotnet/src/Carimbo.Llm/LlmContracts.cs`, `dotnet/src/Carimbo.Llm/AnthropicLlmGateway.cs`, `dotnet/src/Carimbo.Extraction/InvoiceExtractor.cs`, `dotnet/src/Carimbo.Agent/AgentResult.cs`, `dotnet/src/Carimbo.Agent/AgentRunner.cs`, `dotnet/src/Carimbo.Api/EvalEndpoint.cs`, `dotnet/src/Carimbo.Api/DecisionEndpoint.cs`, `dotnet/tools/LlmSpike/ProbeBudget.cs`, `dotnet/tools/LlmSpike/ModelProbe.cs`, `dotnet/tests/Carimbo.Llm.Tests/AnthropicGatewayTests.cs`, `dotnet/tests/Carimbo.Llm.Tests/ProbeBudgetTests.cs`, `dotnet/tests/Carimbo.Api.Tests/EvalEndpointTests.cs`, `dotnet/tests/Carimbo.Api.Tests/DecisionEndpointTests.cs`, `docs/DECISIONS.md`
**Commit:** 4cc5247
**Status:** fixed: requires human verification (billing rule)
**Applied fix:** `LlmGatewayException` carries `HttpAttempts` (default 1), which `AnthropicLlmGateway.Classify` sets from the call's attempt counter for every failure it maps. `ExtractionOutcome.InfrastructureFailure` and `AgentFailure` carry it as a trailing optional member (default 1), set where the gateway exception is caught; it is not on the wire, so the golden responses did not change (`just golden` left no diff). `IncurredCost.Of` takes `httpAttempts` and returns 0 for a known 4xx other than 408 and 499 only when the call made exactly one attempt; after a retry the incurred cost is unknown and the runner charges the reserve. The 408 and 499 rule is unchanged. The model probe's `ProbeBudget.Failed` applies the same condition and `ModelProbe` passes the attempt count. Tests: the gateway reports 2 attempts for a 529 then a 400 and 1 for a lone 400; at the extraction endpoint a 400 and a 429 after a retry stay null (and the total stays null), at the decision endpoint a step 429 after a retry stays null, and the probe budget charges the reserve for a 400 and a 429 after a retry; the existing single-attempt tests still show a free 4xx. D-62 gains one sentence stating the single-attempt condition; no new decision record.

### IN-01: The replay grader falls back to tolerance 0.01 where the grader's default is 0.00

**Files modified:** `python/src/carimbo_evals/replay.py`, `python/tests/test_replay.py`
**Commit:** 5b066a3
**Applied fix:** The fallback is now `grader.DEFAULT_TOLERANCE` instead of the literal `"0.01"`, so a published summary without a `tolerance` is regraded at the tolerance the grader itself defaults to. A test removes `tolerance` from a published summary and checks, through a spy on `grade_run`, that the replay grades at `Decimal("0.00")`. `just replay-all` still matches (3 runs, 0 did not match).

### IN-02: `figure_problems` can report the wrong line, or raise `IndexError`, when a document holds a non-LF line separator

**Files modified:** `python/src/carimbo_evals/results.py`, `python/tests/test_results_drift.py`
**Commit:** b26e8e3
**Applied fix:** The offending line is quoted with `text.split("\n")[line - 1]`, the same separator `_line_of` counts, instead of `str.splitlines`. A test covers each of `\r`, `\x0b`, `\x0c`, `\x1c`, `\x1d`, `\x1e`, `\x85`, U+2028 and U+2029 before the offending line and checks that the problem names line 2 and quotes the right text. The wrong quoted line was reproduced by that test; the `IndexError` named in the title could not be produced, because `splitlines` yields at least as many pieces as `split("\n")` and so the index never runs past the end. The fix removes the mismatch either way.

### IN-03: Gate and replay entry points read summary members that the shape check does not cover

**Files modified:** `python/src/carimbo_evals/replay.py`, `python/src/carimbo_evals/gate.py`, `python/tests/test_gate.py`, `python/tests/test_replay.py`
**Commit:** 616da8f
**Applied fix:** `replay.projection_shape_problem` checks that `headline`, `field_accuracy`, `items`, `silent_errors` and `failure_tags` are objects when present and not null, and that `failure_tags.counts` is too. `gate._summary_problem` (so `read_summary`, `check_baseline`, `update_baseline` and `init_baseline`) calls it and raises `GateRefusal`, exit 2. The replay reads a published summary through a new `read_published_summary` that raises `ReplayRefusal` before any request and before `--out` is touched, for both `replay_report` and `replay_baseline`. Members that are absent or null are still accepted, as for a summary graded before they existed. Tests: six malformed shapes refused by `check_baseline`, `update_baseline`, `init_baseline` and `read_summary`; the same six through `carimbo-evals gate check` with exit 2, a message and no traceback; an older summary without those members still projects and checks; and three malformed shapes in a published summary refused by `replay` with exit 2, no request and no `--out` directory.

---

_Fixed: 2026-11-29T22:40:00Z_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 1_
