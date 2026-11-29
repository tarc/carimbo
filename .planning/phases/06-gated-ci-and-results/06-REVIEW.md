---
phase: 06-gated-ci-and-results
reviewed: 2026-11-29T00:00:00Z
depth: standard
files_reviewed: 49
files_reviewed_list:
  - .github/workflows/ci.yml
  - .github/workflows/live-eval.yml
  - justfile
  - dotnet/src/Carimbo.Api/EvalEndpoint.cs
  - dotnet/src/Carimbo.Api/Program.cs
  - dotnet/src/Carimbo.Extraction/InvoiceExtractor.cs
  - dotnet/src/Carimbo.Llm/AnthropicLlmGateway.cs
  - dotnet/src/Carimbo.Llm/Cache/CachingLlmGateway.cs
  - dotnet/src/Carimbo.Llm/Cache/LlmCacheKey.cs
  - dotnet/src/Carimbo.Llm/Cache/LlmCacheStore.cs
  - dotnet/src/Carimbo.Llm/LlmContracts.cs
  - dotnet/src/Carimbo.Llm/ReplayOnlyLlmGateway.cs
  - dotnet/src/Carimbo.Llm/pricing.json
  - dotnet/tools/LlmSpike/ModelProbe.cs
  - dotnet/tools/LlmSpike/Program.cs
  - python/src/carimbo_evals/cli.py
  - python/src/carimbo_evals/compare.py
  - python/src/carimbo_evals/contract.py
  - python/src/carimbo_evals/gate.py
  - python/src/carimbo_evals/grader.py
  - python/src/carimbo_evals/publish.py
  - python/src/carimbo_evals/replay.py
  - python/src/carimbo_evals/results.py
  - python/src/carimbo_evals/runner.py
  - python/src/carimbo_evals/summary.py
  - dotnet/tests/Carimbo.Api.Tests/EvalEndpointTests.cs
  - dotnet/tests/Carimbo.Api.Tests/ReplayModeTests.cs
  - dotnet/tests/Carimbo.Extraction.Tests/ExtractorTests.cs
  - dotnet/tests/Carimbo.Llm.Tests/AnthropicGatewayTests.cs
  - dotnet/tests/Carimbo.Llm.Tests/CacheKeyTests.cs
  - dotnet/tests/Carimbo.Llm.Tests/CachingGatewayTests.cs
  - dotnet/tests/Carimbo.Llm.Tests/PricingTests.cs
  - python/tests/test_compare.py
  - python/tests/test_contract_golden.py
  - python/tests/test_e2e_fake.py
  - python/tests/test_e2e_live_tier.py
  - python/tests/test_e2e_recipe_replay.py
  - python/tests/test_e2e_replay.py
  - python/tests/test_gate.py
  - python/tests/test_grader.py
  - python/tests/test_publish.py
  - python/tests/test_readme_drift.py
  - python/tests/test_replay.py
  - python/tests/test_repo_layout.py
  - python/tests/test_results.py
  - python/tests/test_results_drift.py
  - python/tests/test_runner.py
  - python/tests/test_summary_v4.py
findings:
  critical: 0
  warning: 5
  info: 3
  total: 8
  necessity: 0
status: issues_found
---

# Phase 6: Code Review Report

**Reviewed:** 2026-11-29
**Depth:** standard
**Files Reviewed:** 49
**Status:** issues_found

## Summary

I reviewed the Phase 6 source, recipe and workflow changes in full and read the test files only for reliability. The areas were the replay host (`Llm:Replay`, `ReplayOnlyLlmGateway`, the locked cache mode), the effort and max_tokens overrides and their cache-key identity, the response-cache refusal and truncation storage rules (D-54), the publish, replay, gate and results modules, the `live-ci` and replay recipes, and both workflows. I also ran the offline Python tests for gate, replay, publish, results, runner, summary and compare: 390 passed. I ran no paid recipe, read no key and made no GitHub write call.

The replay barrier holds. The host is fail-closed: a replay host registers no provider client and rejects a host-registered gateway. It requires an existing cache directory and read_only mode, and `CheckCacheMode` refuses any other mode on both the eval and decision routes. The gate is equality-only, with no waiver path. Source paths for results blocks are confined to `evals/results` and `evals/reports` after `resolve()`. The live workflow passes inputs through `env:` and the recipe validates them before the key lookup. I found no security vulnerability and no data-corruption defect.

The five warnings below are accounting and CI-behaviour defects:
- the known D-61 spend gap (WR-01);
- a related reserve over-charge that produced the false cost-cap stop (WR-02);
- a Sonnet option in the live workflow that cannot finish under the allowed cap (WR-03);
- a swallowed grading failure in `live-ci` (WR-04);
- an undercounted probe budget (WR-05).

I made no necessity findings; no necessity count is reported beyond 0.

## Warnings

### WR-01: Known D-61 gap: an attempt that reached the model is left out of `spent_usd` when its case ends as `infrastructure_failure`

**File:** `python/src/carimbo_evals/runner.py:587-597` (cause on the Python side), `dotnet/src/Carimbo.Api/EvalEndpoint.cs:505-508` and `:604-609`, `:694-699` (where the case-level value becomes null)
**Issue:** Confirmed. `EvalResponse.From` sets the case-level `incurred_cost_usd` to null as soon as any attempt's incurred amount is null (lines 505-508). `IncurredCost.Of` returns null for every failed attempt except a cache miss (lines 694-699), so a failed repair attempt turns the whole case's incurred cost to null. This holds even when an earlier attempt of the same case was answered and priced.

In `account` (runner.py:587-597), `incurred_cost_usd` is present but null. The branch `cost is None` then does `unpriced += 1; assumed += reserve_usd` and never touches `spent`. The attempt-level `attempts[].incurred_cost_usd` values, which hold the paid amount, are never read.

Observed instance: nfe-0036's first attempt cost US$0.13862650 and is in `notional_usd` (the case `cost_usd` is summed over answered attempts) but not in `spent_usd`.

The cap is still conservative, because the reserve is charged as assumed spend. The reported `spent_usd` and the "spent" figures in `run.json` and the CLI line are understated, so any total built from them is too low.

**Fix:** When the case-level value is null, sum the known attempt-level amounts into `spent` and charge the reserve once only for attempts whose amount is null.
```python
def account(record):
    response = record.get("response") if isinstance(record.get("response"), dict) else {}
    ...
    case_cost = parse_cost(response["incurred_cost_usd"]) if "incurred_cost_usd" in response else parse_cost(response.get("cost_usd"))
    if case_cost is not None:
        spent += case_cost; largest = max(largest, case_cost); return
    attempts = response.get("attempts") if isinstance(response.get("attempts"), list) else []
    unknown = 0
    for attempt in attempts:
        amount = parse_cost(attempt.get("incurred_cost_usd")) if isinstance(attempt, dict) else None
        if amount is None:
            unknown += 1
        else:
            spent += amount; largest = max(largest, amount)
    unpriced += 1
    assumed += reserve_usd * max(unknown, 1)
```
Alternatively, have the endpoint return the sum of the known attempt amounts plus a separate `incurred_unknown_attempts` count.

### WR-02: Failures that provably were not billed are charged the full reserve, which tripped a false cost-cap stop

**File:** `dotnet/src/Carimbo.Api/EvalEndpoint.cs:694-699` (`IncurredCost.Of`), `python/src/carimbo_evals/runner.py:587-597`
**Issue:** `IncurredCost.Of` returns null (unknown, "may or may not have been billed") for every failed call except a cache miss. That includes a failure with a known HTTP 4xx status (400, 401, 403, 404, 429). The provider rejects such a request before any generation, so it cannot be billed.

In `account` a null incurred cost becomes `assumed += reserve_usd`. D-61 records the consequence. The Sonnet 5.5 test run hit the workspace spend limit, and 37 cases each failed with an HTTP 400 and zero tokens. Each was booked at the US$0.18 reserve, 6.66 in all. That tripped the US$7.90 cap and stopped the run with `cost_cap`, although `spent_usd` was 1.37. D-61 lists only the `spent_usd` gap as the known defect and says no runner code changed. The over-charge cause is still in the tree, and `live-ci` has the same exposure with a cap of US$0.25 and a reserve of US$0.03 to US$0.18. A billing outage ends in exit 3 `cost_cap` instead of reporting infrastructure failures.

**Fix:** Treat a failure with `HttpStatus` in 400..499 (the attempts already carry `Failure.HttpStatus`) as incurred 0 in `IncurredCost.Of`. Pass the kind and status instead of the kind alone:
```csharp
public static decimal? Of(LlmResponse? response, LlmFailureKind? failureKind, int? httpStatus = null)
{
    if (response is null)
        return failureKind == LlmFailureKind.CacheMiss || httpStatus is >= 400 and < 500 ? 0m : null;
    ...
}
```
Keep 5xx, timeouts and connection errors null (conservative). Add a runner test where many HTTP 400 infrastructure failures do not stop a run at the cap.

### WR-03: The live workflow offers Sonnet 5.5, which cannot complete the 20-case subset under the US$0.25 ceiling

**File:** `.github/workflows/live-eval.yml:12-19`, `justfile:493-502` and `:563-565`
**Issue:** `model` is a choice of `claude-haiku-5-5` and `claude-sonnet-5-5`, and `max_cost_usd` is capped at 0.25 by the recipe. For Sonnet the reserve is US$0.18. The runner dispatches a case only while `spent + assumed + max(reserve, largest) <= cap`.
- Case 1 dispatches (0.18 <= 0.25).
- After roughly 0.07 of spend the next dispatch fails the check, so the run stops after about two to four of the 20 cases.
- The stop reports `stopped_reason=cost_cap`, and `live-ci` exits 3 (step 10 returns `run_rc`).

Evidence from the repo's own numbers: the Sonnet 5.5 test run cost US$6.63 for 100 cases (about US$0.066 per case), so 20 cases would cost about US$1.3, and Haiku 5.5 dev cost US$0.295 for 54 cases. The Sonnet option can only produce a failed job with a partial summary, which contradicts D-57's "reports scores".

**Fix:** Either remove `claude-sonnet-5-5` from the choice and the recipe's `case`, or give the Sonnet option a smaller case selection or a documented higher ceiling. Do not offer an input that is structurally unable to finish. If it stays, document that a Sonnet dispatch always ends in a cost-cap stop.

### WR-04: `live-ci` swallows a grading failure and can exit 0 with no summary

**File:** `justfile:566-569` and `:595-606`
**Issue:** The grade step is `carimbo-evals grade ... || true`. If grading fails after a clean run (`run_rc` 0), `summary.json` is missing. Step 8 writes "no summary.json to compare", and step 10 skips the infrastructure count because the file is absent. The recipe exits 0, and the job summary says only "No summary was written." The tier is documented to fail on infrastructure failures, harness errors and a host that does not start, so a green result with no scores is wrong.

**Fix:** Keep the grade exit code and fail on it, after the summary and compare output have been written:
```bash
grade_rc=0
if [ -f "${run_dir}/cases.jsonl" ]; then
  uv run --project python carimbo-evals grade --run "${run_dir}" --cases data/dataset || grade_rc=$?
fi
...
if [ "${run_rc}" -eq 0 ] && [ "${grade_rc}" -ne 0 ]; then exit "${grade_rc}"; fi
```
Also exit non-zero when `run_rc` is 0 and `summary.json` is absent.

### WR-05: The model probe's budget undercounts billed calls that did not return a response

**File:** `dotnet/tools/LlmSpike/ModelProbe.cs:236-247` (and `:237`)
**Issue:** `Spent` is increased only for calls that returned a response. A call that failed with a read timeout, a connection drop or a 5xx may already have been billed, and it is recorded with cost 0. A response whose model is unpriced contributes `Cost?.AmountUsd ?? 0m`, so it is also counted as free. The budget check (`Spent + CallReserveUsd > budget`) then proceeds as if nothing were spent, so a probe against a flaky network can exceed the US$0.25 cap in AGENTS.md. This is the same failure class as WR-01 and WR-02: a failure counted as zero spend.

**Fix:** For any failure other than a definite pre-generation 4xx, add `CallReserveUsd` to a separate `Assumed` total and include it in the budget check. Count a null cost on an answered call the same way. Print both totals in the Spend section.

## Info

### IN-01: The replay grader falls back to tolerance 0.01 where the grader's default is 0.00

**File:** `python/src/carimbo_evals/replay.py:385`
**Issue:** `_money(str(summary.get("tolerance", "0.01")))` re-grades a replay with 0.01 when the published summary has no `tolerance`, but `grader.DEFAULT_TOLERANCE` is `Decimal("0.00")`. `compare.load_summary` rejects such a summary, but `replay_report` and `replay_baseline` read the file with `read_json_object` and never shape-check it. A published summary without a tolerance would be replayed at a different tolerance from the one it was graded with, and the difference would then be reported as score drift. A magic default that differs from the project default is a bug waiting to happen.
**Fix:** Refuse with `ReplayRefusal` when `tolerance` is missing, or import `DEFAULT_TOLERANCE` instead of a literal.

### IN-02: `figure_problems` can report the wrong line, or raise `IndexError`, when a document holds a non-LF line separator

**File:** `python/src/carimbo_evals/results.py:820-821`
**Issue:** `_line_of` counts `"\n"`, but `shown = text.splitlines()[line - 1]` also splits on `\r`, `\x0b`, `\x0c`, `\x1c` to `\x1e`, `\x85`, U+2028 and U+2029. A document containing one of these before the offending line shows the wrong text, and one near the end can raise `IndexError`, so `results --check` crashes with a traceback instead of listing the problem.
**Fix:** Use `text.split("\n")[line - 1]`.

### IN-03: Gate and replay entry points read summary members that the shape check does not cover

**File:** `python/src/carimbo_evals/gate.py:97-108`, `python/src/carimbo_evals/replay.py:238-263`
**Issue:** `_summary_problem` verifies only `cases`, `counts`, `dataset` and `config`. `score_projection` then calls `.items()` on `headline`, `field_accuracy`, `items`, `silent_errors` and `failure_tags` via `or {}`, which does not protect against a non-dict value such as a list. A hand-edited or foreign summary therefore produces an `AttributeError` traceback (exit 1, which the CI step would read as a gate difference) instead of a `GateRefusal` with exit 2 and a message. `gate.read_summary` is the entry point for `gate check` and `gate update`.
**Fix:** Make `_summary_problem` check that each projected section is a dict, or catch `AttributeError` and `TypeError` in `check_baseline` and `update_baseline` and raise `GateRefusal`.

---

_Reviewed: 2026-11-29_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
