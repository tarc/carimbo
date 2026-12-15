---
phase: 10-pipeline-findings
reviewed: 2026-12-15T00:00:00Z
depth: standard
files_reviewed: 50
files_reviewed_list:
  - AGENTS.md
  - docs/DECISIONS.md
  - dotnet/src/Carimbo.Agent/AgentResult.cs
  - dotnet/src/Carimbo.Agent/AgentRunner.cs
  - dotnet/src/Carimbo.Api/DecisionEndpoint.cs
  - dotnet/src/Carimbo.Api/EvalEndpoint.cs
  - dotnet/src/Carimbo.Api/Program.cs
  - dotnet/src/Carimbo.Domain/Wire.cs
  - dotnet/src/Carimbo.Extraction/InvoiceExtractor.cs
  - dotnet/src/Carimbo.Extraction/RepairFeedback.cs
  - dotnet/src/Carimbo.Llm/AnthropicLlmGateway.cs
  - dotnet/src/Carimbo.Llm/LlmContracts.cs
  - dotnet/src/Carimbo.Llm/LlmPricing.cs
  - dotnet/src/Carimbo.Validation/Findings.cs
  - dotnet/src/Carimbo.Validation/InvoiceValidator.cs
  - dotnet/src/Carimbo.Validation/NegativeAmountRules.cs
  - dotnet/tests/Carimbo.Api.Tests/DecisionEndpointTests.cs
  - dotnet/tests/Carimbo.Api.Tests/EvalEndpointTests.cs
  - dotnet/tests/Carimbo.Api.Tests/GatewayDisposalTests.cs
  - dotnet/tests/Carimbo.Api.Tests/PricingVersionReplayTests.cs
  - dotnet/tests/Carimbo.Api.Tests/TracingWiringTests.cs
  - dotnet/tests/Carimbo.Domain.Tests/DomainTests.cs
  - dotnet/tests/Carimbo.Llm.Tests/AnthropicGatewayTests.cs
  - dotnet/tests/Carimbo.Llm.Tests/PricingVersionLabelTests.cs
  - dotnet/tests/Carimbo.Llm.Tests/TracingGatewayTests.cs
  - dotnet/tests/Carimbo.ScriptedHost/Program.cs
  - dotnet/tests/Carimbo.Validation.Tests/NegativeAmountRuleTests.cs
  - dotnet/tests/Carimbo.Validation.Tests/VectorTests.cs
  - .github/workflows/ci.yml
  - .github/workflows/live-eval.yml
  - .gitignore
  - justfile
  - python/src/carimbo_evals/cli.py
  - python/src/carimbo_evals/grader.py
  - python/src/carimbo_evals/paths.py
  - python/src/carimbo_evals/runner.py
  - python/tests/test_cli_inputs.py
  - python/tests/test_contract_golden.py
  - python/tests/test_count_misses.py
  - python/tests/test_decision_grader.py
  - python/tests/test_decision_runner.py
  - python/tests/test_e2e_unbilled_outage.py
  - python/tests/test_grader.py
  - python/tests/test_justfile_args.py
  - python/tests/test_negative_amounts.py
  - python/tests/test_replay.py
  - python/tests/test_repo_layout.py
  - python/tests/test_runner.py
  - python/tests/test_workflow_pins.py
  - README.md
findings:
  critical: 0
  warning: 2
  info: 2
  total: 4
  necessity: 0
status: issues_found
---

# Phase 10: Code Review Report

**Reviewed:** 2026-12-15T00:00:00Z
**Depth:** standard
**Files Reviewed:** 50
**Status:** issues_found

## Summary

Reviewed the Phase 10 diff against `c01c13bc`: the per-attempt billing evidence (gateway handler, `LlmGatewayException`, `IncurredCost`), the order-independent `assumed_usd` tally in the runner, the OTLP endpoint resolution, the keyed gateway re-registration, the pricing-version label, the `AMOUNT_NEGATIVE` rule, the `--base-url` refusal, the anchored default paths, the justfile argument patterns, the SHA-pinned workflows, and the D-71 record and README text.

No blocker found. Three claims were checked by running them instead of trusting the code or the record:

- The `NotSent` classification in `AttemptCountingHandler` holds on .NET 10. A probe (scratch project, not in the repo) showed a server that closes or resets after reading the request surfaces as `ResponseEnded`, a reset during a 60 MB body write surfaces as `Unknown`, and a cleartext HTTP/2 abort surfaces as `InvalidResponse`. None of them is one of the four "while connecting" errors, so none can be mislabelled as unbilled.
- All five action SHAs in `ci.yml` and `live-eval.yml` resolve to the tags in their comments (GitHub API).
- `urlsplit` and `httpx2.URL` agree on the host for authority-confusion URLs (`http://evil.com\@localhost`, `#@`, `?@`), so `_require_local_or_https` has no parser differential.

What remains is a provenance regression introduced by D-14, a CI hardening gap, a reporting inconsistency that the record documents but does not guard, and a test coverage gap on the new handler.

## Warnings

### WR-01: Default case directories make `run.json` record an absolute machine path

**File:** `python/src/carimbo_evals/paths.py:12-16`, `python/src/carimbo_evals/runner.py:327,339,786`
**Issue:** D-14 anchored `SKELETON_DIR`, `DATASET_DIR` and `DECISION_DIR` to the repository root as absolute paths. The runner writes `spec.cases_dir(cases)` (`str(cases[0].pdf_path.parent)`, or the decision equivalent) into `run.json` as `cases_dir`. With the old relative defaults that value was `data/skeleton`. With the new defaults, a run started without `--cases` records, for example, `/home/<user>/projects/carimbo/data/skeleton`. I reproduced it: `EXTRACTION_SPEC.cases_dir(discover_cases(SKELETON_DIR))` prints the absolute path.

The committed evidence is unaffected today (all 8 published `run.json` files read `data/dataset` or `data/decision`, because the justfile recipes pass `--cases` explicitly). But `publish_run` copies `run.json` into `evals/reports/NAME`, so a run started from the CLI default and then published puts a developer's home directory path into frozen, committed evidence and makes the field differ by checkout location. The rest of the phase is careful about byte stability, and this is the one place the D-14 change leaks into an output. The `paths.py` docstring says only the `evals/` roots stay relative on purpose; it does not mention that the recorded value changed.
**Fix:** Record the case directory relative to the repository root when it lies under it, and keep the absolute path for a directory outside it:

```python
def _recorded_dir(path: Path) -> str:
    try:
        return path.resolve().relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return str(path)
```

and use it in the two `RunSpec.cases_dir` lambdas (`runner.py:327`, `:339`), keeping `str(tmp_path / "decision")` working for the existing test through the `ValueError` branch. Add a test that a default-path run writes `data/skeleton`.

### WR-02: `ci.yml` jobs have no `timeout-minutes`

**File:** `.github/workflows/ci.yml:24,38,55`
**Issue:** The three required jobs (`dotnet`, `python`, `contract`) run `dotnet test`, the e2e suite (which starts two .NET processes and polls with a 180 s startup timeout) and replay recipes with no job-level `timeout-minutes`. A hung child process (a scripted host that never answers, a stuck `dotnet build`) holds the runner for the 6 hour default and blocks the required `main` ruleset checks. `live-eval.yml` already sets `timeout-minutes: 60`, so the pattern exists in the repo. This phase edited every step of this file for pinning but left the gap.
**Fix:** Add a bound per job, sized from observed runtimes, for example:

```yaml
  dotnet:
    runs-on: ubuntu-latest
    timeout-minutes: 30
```

and the same on `python` and `contract`. Job names must stay unchanged (the ruleset requires `dotnet`, `python`, `contract`).

## Info

### IN-01: Reported `spent_usd + assumed_usd` can exceed `max_cost_usd` with `stopped_reason` null

**File:** `python/src/carimbo_evals/runner.py:853,870-885` (`run_cases`), `python/src/carimbo_evals/runner.py:495-532` (`tally_records`)
**Issue:** By D-04 and the user's 2026-12-14 reading, dispatch and the cap stop read the running `assumed` (bound at the time each record was seen), while the reported `assumed_usd` is recomputed at close with the final `largest`. The two can disagree in a way a reader of `run.json` will take for a cap breach. Example: cap 1.00, reserve 0.25, two cases, concurrency 1. Case 1 completes with an unknown cost (assumed 0.25). Dispatch check for case 2: 0 + 0.25 + 0.25 is within the cap. Case 2 completes at 0.70 known. The run ends with `stopped_reason: null`, `spent_usd: 0.70`, and a close-time `assumed_usd` of `max(0.25, 0.70) * 1 = 0.70`, a reported 1.40 against a 1.00 cap. The docstrings and D-71 state this on purpose, so it is not a defect in the logic. The gap is that nothing in the output tells a consumer which total the cap was enforced against, and `compare` or a human summing `spent + assumed` will see a violation that did not happen at dispatch.
**Fix:** Either write the dispatch-time running total next to the close-time one (for example `assumed_at_dispatch_usd`, new runs only, tolerated absent like the two breakdown keys) or add one sentence to the `--max-cost-usd` help and to README stating that the cap is enforced on the running total and that the reported `assumed_usd` is a close-time upper bound that can exceed it.

### IN-02: The handler's pre-send classification is tested for `ConnectionError` only

**File:** `dotnet/tests/Carimbo.Llm.Tests/AnthropicGatewayTests.cs:541-560` (new tests), `dotnet/src/Carimbo.Llm/AnthropicLlmGateway.cs:640-646`
**Issue:** `AttemptCountingHandler` marks an attempt `NotSent` for four `HttpRequestError` values, and the cost rule (and D-71) depend on that list being exactly right: a value wrongly in the list turns a possibly billed call into a free one, a value wrongly missing keeps the old over-charge. The new matrix constructs only `HttpRequestError.ConnectionError` (via `Refused()`) and `ResponseEnded`. `NameResolutionError`, `SecureConnectionError` and `ProxyTunnelError` have no test (grep over `dotnet/tests` finds none), so removing or mistyping any of them keeps the suite green. There is also no sequence test that mixes a `NotSent` attempt with a `MaybeSent` one (a refused first attempt, then a timeout), which is the case that D-01 says must give null.
**Fix:** Parameterize the refused-connection test over the four error values (expect `NotSent`, `ProvablyUnbilled` true) and add a negative theory over `Unknown`, `ResponseEnded`, `InvalidResponse` and `HttpProtocolError` (expect `MaybeSent`, false). Add one test with `Throw: Refused()` followed by a `TaskCanceledException(new TimeoutException())` step asserting `ProvablyUnbilled` is false.

---

_Reviewed: 2026-12-15T00:00:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
