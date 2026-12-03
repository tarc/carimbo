---
phase: 07-deterministic-checks
reviewed: 2026-12-03T00:00:00Z
depth: standard
files_reviewed: 56
files_reviewed_list:
  - dotnet/Directory.Packages.props
  - dotnet/src/Carimbo.Agent/AgentResult.cs
  - dotnet/src/Carimbo.Agent/AgentRunner.cs
  - dotnet/src/Carimbo.Api/DecisionEndpoint.cs
  - dotnet/src/Carimbo.Api/EvalEndpoint.cs
  - dotnet/src/Carimbo.Api/Program.cs
  - dotnet/src/Carimbo.Extraction/Barcode/IAccessKeyBarcodeReader.cs
  - dotnet/src/Carimbo.Extraction/Barcode/KeyEvidence.cs
  - dotnet/src/Carimbo.Extraction/Barcode/PdfiumZxingKeyReader.cs
  - dotnet/src/Carimbo.Extraction/Carimbo.Extraction.csproj
  - dotnet/src/Carimbo.Extraction/InvoiceExtractor.cs
  - dotnet/tests/Carimbo.Agent.Tests/AgentTerminalStateTests.cs
  - dotnet/tests/Carimbo.Agent.Tests/RecipientGuardTests.cs
  - dotnet/tests/Carimbo.Api.Tests/Carimbo.Api.Tests.csproj
  - dotnet/tests/Carimbo.Api.Tests/DecisionEndpointTests.cs
  - dotnet/tests/Carimbo.Api.Tests/DecisionGoldenResponseTests.cs
  - dotnet/tests/Carimbo.Api.Tests/DecisionTracingTests.cs
  - dotnet/tests/Carimbo.Api.Tests/EvalEndpointTests.cs
  - dotnet/tests/Carimbo.Api.Tests/GoldenResponseTests.cs
  - dotnet/tests/Carimbo.Extraction.Tests/BarcodeKeyReaderTests.cs
  - dotnet/tests/Carimbo.Extraction.Tests/BarcodeOverrideTests.cs
  - dotnet/tests/Carimbo.Extraction.Tests/Carimbo.Extraction.Tests.csproj
  - dotnet/tests/Carimbo.Extraction.Tests/ExtractorTests.cs
  - justfile
  - python/src/carimbo_evals/cli.py
  - python/src/carimbo_evals/compare.py
  - python/src/carimbo_evals/contract.py
  - python/src/carimbo_evals/decision_contract.py
  - python/src/carimbo_evals/decision_grader.py
  - python/src/carimbo_evals/decision_summary.py
  - python/src/carimbo_evals/grader.py
  - python/src/carimbo_evals/publish.py
  - python/src/carimbo_evals/repair_effect.py
  - python/src/carimbo_evals/replay.py
  - python/src/carimbo_evals/results.py
  - python/src/carimbo_evals/runner.py
  - python/src/carimbo_evals/summary.py
  - python/tests/test_contract_golden.py
  - python/tests/test_count_misses.py
  - python/tests/test_decision_contract.py
  - python/tests/test_decision_grader.py
  - python/tests/test_decision_runner.py
  - python/tests/test_e2e_decision_replay.py
  - python/tests/test_e2e_decisions.py
  - python/tests/test_e2e_fake.py
  - python/tests/test_e2e_full_dataset.py
  - python/tests/test_grader.py
  - python/tests/test_key_source.py
  - python/tests/test_publish.py
  - python/tests/test_repair_effect.py
  - python/tests/test_replay.py
  - python/tests/test_repo_layout.py
  - python/tests/test_results.py
  - python/tests/test_runner.py
  - python/tests/test_summary_v4.py
  - python/tests/test_tags.py
findings:
  critical: 0
  warning: 3
  info: 5
  total: 8
  necessity: 0
status: issues_found
---

# Phase 7: Code Review Report

**Reviewed:** 2026-12-03
**Depth:** standard
**Files Reviewed:** 56
**Status:** issues_found

## Summary

Reviewed the Phase 7 diff (`ed62300..HEAD`) across the .NET barcode reader, the key substitution in the extractor, the recipient guard, contract 4 / decision-2, the Python grader, summary, replay, count-misses, publish and the justfile recipes. The core mechanics hold up on tracing. The barcode reader checks its pixel budget before rendering and is NaN-safe. Key substitution handles duplicate JSON properties and non-object roots, and leaves the model's bytes untouched. The recipient guard fails closed. It can turn an approve into a reject but never produces an approve. Replay, overrides and the per-case override resume check are consistent.

No critical issues. The three warnings are a metric that is biased by how key evidence is graded, a recipient-guard failure path that discards the status-guard record, and a gate identity that does not cover the new request-shaping switch. The info items are documentation and robustness points.

Not re-reported: the `usd8` zero formatting, the `just decisions` reserve argument and the `skeleton`/`dev-split` reserve defaults.

## Warnings

### WR-01: `model_access_key_correct` is false for cases where the model gave no key at all, which biases `key_source.model_key_correct`

**File:** `python/src/carimbo_evals/grader.py:218-241` (also `python/src/carimbo_evals/summary.py:339-349`, `dotnet/src/Carimbo.Extraction/InvoiceExtractor.cs:354,364`)
**Issue:** When the barcode switch is on, the endpoint emits `outcome.key` for every outcome. That includes refused, truncated, non-JSON and infrastructure-failure outcomes, which carry `key_source: null` and `model_access_key: null`. This follows from `new KeyEvidence(null, null, barcode)` at lines 354 and 364, and from `EvalOutcome.From` emitting `Key` whenever `AccessKeyBarcode && Key is not null`.

`_key_evidence` treats any dict `key` as evidence. It computes `_same_id(key.get("model_access_key"), expected)`, and `_same_id` returns `False` for `None`. Those cases therefore get `model_access_key_correct = False`, not `None`.

`key_source_block` then counts them in `assessed` as cases where the model's key was wrong. The result is an inflated `n` and a deflated `correct` in "The model's own key correct on X of N cases that carry one" (`results._render_key_source`). The docstring says "over the cases that carry the model's own key reading", which these cases do not.

The `INFRA` fixture in `test_key_source.py` uses `key=None`, so the real endpoint shape is not exercised. The published dev run has no such case, so the defect is latent. A refusal or truncation in a test-split or Sonnet run would trigger it.

The `unassigned` docstring ("an infrastructure failure or a harness error") is also incomplete. Refused, truncated, non-JSON and schema-invalid outcomes with no source are counted there too.

**Fix:**
```python
source = key.get("key_source")
...
"model_access_key_correct": (
    _same_id(key.get("model_access_key"), truth.expected("access_key"))
    if isinstance(source, str)   # a candidate was parsed, so the model's key (or its absence) is a reading
    else None
),
```
Add a `test_key_source.py` case whose record carries `key: {key_source: None, model_access_key: None, barcode: {...}}` with status `refused`. Update the `unassigned` wording in the `key_source_block` docstring.

### WR-02: A recipient-guard tool failure drops the status guard's record, so the guard counts undercount

**File:** `dotnet/src/Carimbo.Agent/AgentRunner.cs:313-348` (via `ToolFailed`, lines 503-531)
**Issue:** The recipient guard runs after the status guard has already succeeded and produced `statusGuard`, which holds the `get_extraction_status` call. Every failure path in `RecipientGuardAsync` (the invoice call, the policy call, an unreadable recipient, an unreadable buyer) goes through `ToolFailed(...)`. `ToolFailed` hard-codes `Guard = null` and `RecipientGuard = null`.

For a case the status guard passed, the result then claims no guard ran. This has three consequences:
- `outcome.guard` is null, so `guard_overridden` is `None` in the decision grader. `summary.guard.checked` undercounts and the markdown `guard` column shows `-`.
- The status guard's tool call is in neither `steps` (the guard calls are not appended there) nor `outcome.guard`. `_guard_tool_calls` and `tool_calls.guard_total` drop it.
- The recipient guard's own `invoice_call` / `policy_call` records survive only inside `tool_failure`.

The data is correct for the escalation itself (`decided_by: tool_failure`). The recorded evidence of what ran is incomplete, and the published guard counts are wrong whenever this path occurs. `RecipientGuardTests` presumably assert the decision, not these fields.

**Fix:** Give `ToolFailed` an optional `AgentGuard? statusGuard = null` parameter and pass `statusGuard` from the four calls in `RecipientGuardAsync`:
```csharp
private AgentResult ToolFailed(AgentToolFailure failure, Decision? modelDecision, IReadOnlyList<AgentStep> steps,
    string? rawOutput, string model, string? toolsSha256, AgentGuard? statusGuard = null) =>
    new(AgentStatus.Decided, CodeDecision(...), modelDecision, AgentDecidedBy.ToolFailure,
        statusGuard, failure, null, rawOutput, steps, model, contract.PromptVersion,
        settings.MaxSteps, contract.OutputSchemaSha256, toolsSha256);
```
Add a test that asserts `Guard` is non-null when the recipient guard's `get_invoice` fails.

### WR-03: The gate's replay identity does not include the barcode switch

**File:** `python/src/carimbo_evals/gate.py:38-46` (the gap was introduced by this phase's new request-shaping option)
**Issue:** Phase 7 added `access_key_barcode` as a per-request pipeline switch. `summary.CONFIG_KEYS` and `compare.CONFIG_KEYS` now carry `access_key_barcodes`, and `replay.build_overrides` rebuilds it from the published summary. `gate.IDENTITY_CONFIG_KEYS` still lists only the older keys.

The gate promises an exact baseline: "identity, case set and every integer metric". A replay whose switch differs from the baseline's source run is not reported as an identity difference. It passes whenever the integer scores happen to coincide, for example for cases where the barcode changes nothing. A baseline recorded barcode-off could then silently be satisfied by a barcode-on replay.

Ordinary operation is self-consistent, because `build_overrides` takes the switch from the published summary. The identity check exists precisely to catch drift, though, and `compare` already treats this key as a difference.

**Fix:** Add `"access_key_barcodes"` to `IDENTITY_CONFIG_KEYS`. Bump `gate-baseline-1` only if existing baselines must be rewritten. A baseline with the key absent would need `[]` on both sides, which `summary_identity` already normalises. Add a `test_gate.py` case where the replay summary has `access_key_barcodes: ["true"]` against a baseline with `[]` or `["false"]`.

## Info

### IN-01: README still names the decision contract `decision-1`

**File:** `README.md:49`
**Issue:** The endpoint, `decision_contract.py`, `runner.DECISION_CONTRACT_VERSION` and `data/contract/decision-request.json` all moved to `decision-2`. The README bullet "Decision eval contract (decision-1)" is stale. `test_readme_drift.py` does not catch it.
**Fix:** Update the heading to `decision-2` and mention the `recipient_guard` block, or word it as "the decision contract".

### IN-02: `count-misses` can print case ids on refusal, contrary to the "no case id" promise

**File:** `python/src/carimbo_evals/replay.py:435` surfaced by `python/src/carimbo_evals/cli.py` `count_misses_command` (the `refused: {exc}` path)
**Issue:** The command and D-67 state that it prints no case id. A selection with a case missing from `--cases` raises `ReplayRefusal("no case files in ... for: <ids>")`. The CLI echoes that verbatim to stderr. The ids are not sensitive data, but this breaks the stated invariant for a held-out report.
**Fix:** For `count-misses`, either catch the missing-case refusal and print only the count of missing cases, or document that refusals may name ids.

### IN-03: `count_misses` refuses a mixed-switch report although it overwrites the switch

**File:** `python/src/carimbo_evals/replay.py:167-168, 829-830`
**Issue:** `count_misses` calls `build_overrides`, which calls `_recorded_barcode_switch`. That raises `ReplayRefusal` when `config.access_key_barcodes` has more than one value, for example `["false","true"]` from a full dataset run that used `--test-split-barcode-off`. The next line then sets `overrides["access_key_barcode"] = True` unconditionally, so the recorded value is never needed.
**Fix:** Let `build_overrides` take `rebuild_barcode: bool = True`, or have `count_misses` pass `{**run_json, "overrides": {**recorded, "access_key_barcode": True}}` so the `is None` branch is skipped.

### IN-04: `justfile` empty-array expansions under `set -u` fail on bash older than 4.4, and the model regex runs after interpolation

**File:** `justfile` (`_decisions-run`: `"${model_args[@]}"`; `_with-replay-api`: `"${tools_env[@]}"`)
**Issue:**
- Both arrays are empty in the default path. On bash 3.2 (macOS `/usr/bin/env bash` without devenv or Nix bash) and 4.0-4.3, `"${arr[@]}"` of an empty array under `set -u` aborts with "unbound variable". Linux CI and the Nix shell are unaffected. The project states that it must work for an external reviewer.
- The `model` argument is validated with `[[ ... =~ ^[A-Za-z0-9._-]+$ ]]`, but `model="{{ model }}"` is textually interpolated by just before bash runs. A value containing `"` or `;` is executed before the check, so the regex does not protect anything. This is local-only (the caller already controls the shell), the same as the existing unquoted `{{ max_cost }}`. Do not rely on the check as a sanitiser.

**Fix:** Use the portable form `${model_args[@]+"${model_args[@]}"}` and `${tools_env[@]+"${tools_env[@]}"}`. Pass `model` and `reserve` as environment variables, or through `$1`/`$2` of a `[positional-arguments]` recipe, as `_with-replay-api` already does for `fixtures`.

### IN-05: `PdfiumZxingKeyReader.DecodeCode128` can dereference a null bitmap, which would escape the "never throws for document content" contract

**File:** `dotnet/src/Carimbo.Extraction/Barcode/PdfiumZxingKeyReader.cs:114-117`
**Issue:** `SKBitmap.Copy(SKColorType)` returns `null` when the conversion or allocation fails. `using var gray = bitmap.Copy(...)` followed by `gray.GetPixels()` would then throw `NullReferenceException`. `Read` catches only `PdfException`, so the exception would surface as a 500 for a hostile or oversized page that squeaks under the pixel budget. A 25 MP page needs about 100 MB for BGRA plus 25 MB for the gray copy per concurrent request.

The `ImageView` also assumes a tight row stride and does not pass `gray.RowBytes`. Skia allocates tight Gray8 rows today, so this is harmless, but it is implicit.

**Fix:**
```csharp
using var gray = bitmap.Copy(SKColorType.Gray8)
    ?? throw new PdfException("The page could not be converted to gray.");   // or return [] and let the ladder move on
var view = new ImageView(gray.GetPixels(), gray.Info.Width, gray.Info.Height, ImageFormat.Lum, gray.RowBytes);
```
Simplest is to return an empty list, which maps to `no_symbol`.

---

_Reviewed: 2026-12-03_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
