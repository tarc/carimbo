---
phase: 06-gated-ci-and-results
reviewed: 2026-11-29T00:00:00Z
depth: standard
files_reviewed: 17
files_reviewed_list:
  - .github/workflows/live-eval.yml
  - justfile
  - dotnet/src/Carimbo.Api/DecisionEndpoint.cs
  - dotnet/src/Carimbo.Api/EvalEndpoint.cs
  - dotnet/tools/LlmSpike/ModelProbe.cs
  - dotnet/tools/LlmSpike/ProbeBudget.cs
  - python/src/carimbo_evals/runner.py
  - dotnet/tests/Carimbo.Api.Tests/DecisionEndpointTests.cs
  - dotnet/tests/Carimbo.Api.Tests/EvalEndpointTests.cs
  - dotnet/tests/Carimbo.Llm.Tests/Carimbo.Llm.Tests.csproj
  - dotnet/tests/Carimbo.Llm.Tests/ProbeBudgetTests.cs
  - python/tests/test_decision_runner.py
  - python/tests/test_repo_layout.py
  - python/tests/test_runner.py
  - python/src/carimbo_evals/replay.py
  - python/src/carimbo_evals/results.py
  - python/src/carimbo_evals/gate.py
findings:
  critical: 0
  warning: 1
  info: 3
  total: 4
  necessity: 0
status: issues_found
---

# Phase 6: Code Review Report

**Reviewed:** 2026-11-29
**Depth:** standard
**Files Reviewed:** 17
**Status:** issues_found

## Summary

This is an incremental review of the changes since 78a4b01: the WR-01 to WR-05 fix commits (f5d0efa, 3acf718, 150597c, 7da3bf3, a1fd97c) and 9b24e82, which keeps 408 and 499 failures unknown. I read the diffs in full and the surrounding source of each changed file, traced `IncurredCost.Of` to its two callers (extraction attempts and decision steps), and checked the gateway's status and retry behaviour. I ran the offline Python tests for the runner, the decision runner and the repo layout: 222 passed. I did not run the .NET tests. I ran no paid recipe, read no key and made no GitHub write call.

All five original warnings are fixed correctly and I found no regression in them:
- WR-01: `account` in `runner.py` now sums each call's known incurred cost into spend and charges the reserve once per call with an unknown cost, at least once per case. `_calls` reads `attempts` and then `steps`, so extraction and decision responses are both covered. A contract-2 record without the `incurred_cost_usd` key and a known case-level value are accounted as before.
- WR-02: the status pattern in `IncurredCost.Of` (`>= 400 and < 500 and not 408 and not 499`) is correct, and both the extraction and the decision paths pass `HttpStatus`. The 408 and 499 carve-out of 9b24e82 is consistent across the doc comments, D-62 and the tests.
- WR-03: Sonnet 5.5 is gone from the workflow choice, the `live-ci` allow-list and the `_live-ci-run` case, and a layout test pins that.
- WR-04: `grade_rc` is kept and the recipe exits 1 on a grading failure or a missing `summary.json` after the job summary is written.
- WR-05: `ProbeBudget.Failed` has the right precedence: `is not (>= 400 and < 500) or 408 or 499` means "not a 4xx, or 408, or 499", so a null status is assumed.

I found one new warning: the free-4xx rule ignores retries inside one call (WR-06). The three info findings from the previous review (IN-01 to IN-03) are in files outside this scope. I re-checked each against the current source and all three still apply, so they are carried forward unchanged below.

I made no necessity findings.

## Warnings

### WR-06: A 4xx that ends a retried call is booked as free, although an earlier attempt of the same call may have been billed

**File:** `dotnet/src/Carimbo.Api/EvalEndpoint.cs:699-704` (`IncurredCost.Of`), `dotnet/src/Carimbo.Llm/AnthropicLlmGateway.cs:101-104`, `dotnet/src/Carimbo.Llm/LlmContracts.cs:336-346`
**Issue:** D-62 treats a known 4xx status as proof that nothing was billed, because the provider rejects the request before it generates anything. It keeps 408 and 499 unknown because the provider may already have processed the request. That reasoning holds for one HTTP attempt, but a gateway call is up to `1 + MaxRetries` HTTP attempts. The Api host defaults `MaxRetries` to 2 (`Program.cs:26`), and the SDK retries 408, 409, 429, 5xx, timeouts and connection errors. `LlmGatewayException` carries only the status of the last attempt. It does not carry the attempt count, although `CallState.Attempts` exists and is passed to `Map` on success (`AnthropicLlmGateway.cs:95`).

Take a call whose first attempt times out or gets a 5xx or 408, and whose retry then gets a 429 or a 400. The final failure is a 4xx, so `IncurredCost.Of` returns `0m`, and the attempt that may have been billed is dropped from `incurred_cost_usd`. This is the same class of undercount that D-62 fixes for WR-01, and it is reachable through ordinary overload followed by rate limiting. The cap then understates assumed spend. It is bounded by one reserve per such case, and the published runs are unaffected, so I classify it as a warning.

**Fix:** Carry the number of HTTP attempts on the exception and treat a 4xx as free only when it was the only attempt:
```csharp
// LlmGatewayException: add `int httpAttempts = 1` and `public int HttpAttempts { get; } = httpAttempts;`
// AnthropicLlmGateway.Classify: pass state.Attempts when constructing the exception for AnthropicApiException.
// IncurredCost.Of: add `int? httpAttempts` and require it.
return failureKind == LlmFailureKind.CacheMiss
    || (httpAttempts is 1 or null && httpStatus is >= 400 and < 500 and not 408 and not 499)
    ? 0m : null;
```
Pass `failure.HttpAttempts` (the wire `EvalFailure` would need the field, or the value is computed at the point where `LlmGatewayException` is mapped). Add a test where a scripted gateway reports a 500 attempt followed by a final 429 and the attempt stays unknown. If the wire contract should not change, take the more conservative route: treat a 4xx as free only when the exception reports exactly one attempt, and record the rule in D-62.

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
