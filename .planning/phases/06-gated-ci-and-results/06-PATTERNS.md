# Phase 6: Gated CI and Results - Pattern Map

**Mapped:** 2026-11-12
**Files analyzed:** 27 new or modified
**Analogs found:** 25 / 27 (all analog paths are git-tracked source; none is a gitignored mirror)

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|---|---|---|---|---|
| `dotnet/src/Carimbo.Llm/Cache/CachingLlmGateway.cs` (mod, D-13) | service (decorator) | request-response | itself, `TryStore` lines 50-68 | exact |
| `dotnet/src/Carimbo.Llm/Cache/LlmCacheStore.cs` (mod, entry v3) | store | file-I/O | itself (`EntryVersion` line 49, stop-reason read/write 175-176, 404-418) | exact |
| `dotnet/src/Carimbo.Llm/Cache/LlmCacheKey.cs` (mod, effort) | utility | transform | itself (`Version`/`ToolConversationVersion`, `KeyedProperties`, `WriteLegacy`/`WriteToolConversation`) | exact |
| `dotnet/src/Carimbo.Llm/LlmContracts.cs` (mod, `LlmRequest.Effort`) | model | transform | itself (`LlmRequest` lines 84-139) | exact |
| `dotnet/src/Carimbo.Llm/AnthropicLlmGateway.cs` (mod, send `OutputConfig.Effort`) | service | request-response | itself (line ~155 `OutputConfig.Format`) | exact |
| `dotnet/src/Carimbo.Llm/pricing.json` (mod) | config | transform | itself | exact |
| `dotnet/src/Carimbo.Llm/ReplayOnlyLlmGateway.cs` (new) | service | request-response | `AnthropicLlmGateway` (interface `ILlmGateway`); scripted gateway in `dotnet/tests/Carimbo.ScriptedHost` | role-match |
| `dotnet/src/Carimbo.Api/Program.cs` (mod, replay mode, `/eval/mode`) | config (composition root) | request-response | itself: `RegisterAnthropicGatewayWhenUnclaimed` 203-237, `ResolveCache` 245+ | exact |
| `dotnet/src/Carimbo.Api/EvalEndpoint.cs` (mod, `overrides.effort`, `CheckCacheMode`) | controller | request-response | itself (`CheckModel`, `CheckCacheMode`) | exact |
| `dotnet/tools/LlmSpike/*` + `docs/spikes/04-haiku-55-probe.md` (new probe) | utility (live probe) | request-response | `dotnet/tools/LlmSpike/SchemaProbe.cs`, `AgentProbe.cs` | exact |
| `dotnet/tests/Carimbo.Llm.Tests/{CacheKeyTests,CachingGatewayTests,AnthropicGatewayTests,PricingTests}.cs` (mod) + replay tests | test | request-response | same files | exact |
| `python/src/carimbo_evals/gate.py` (new) | utility | transform | `python/src/carimbo_evals/compare.py` (load, validate, refuse, render) | role-match |
| `python/src/carimbo_evals/publish.py` (new) | utility | file-I/O | `cli.py::_is_published_summary` 327-338 and `grade` command | role-match |
| `python/src/carimbo_evals/replay.py` (new) | service | request-response | `runner.py::run_cases` + `cli.py::run` | role-match |
| `python/src/carimbo_evals/results.py` (new) | utility | transform | `summary.py` (rows) + `stats.py` | role-match |
| `python/src/carimbo_evals/cli.py` (mod: `gate`, `publish`, `replay`, `results` commands) | controller (CLI) | request-response | `cli.py::compare` 386-404 | exact |
| `python/src/carimbo_evals/{contract,runner,grader,summary,compare}.py` (mod, effort, D-01 row) | model/service | transform | themselves (`contract.py` strict `extra="forbid"`, `summary.CONFIG_KEYS`, `compare.CONFIG_KEYS`) | exact |
| `python/tests/test_gate.py`, `test_publish.py`, `test_replay.py`, `test_results.py` (new) | test | transform | `python/tests/test_compare.py`, `test_summary_v4.py` | role-match |
| `python/tests/test_readme_drift.py` (mod: prose-number check, D-22) | test | transform | itself (pure functions returning problem lists) | exact |
| `python/tests/test_repo_layout.py` (mod: replay recipes, live workflow) | test | transform | itself (`_test_split_leaks`, `_recipes`, ci tests 157-177) | exact |
| `justfile` (mod: `replay-gate`, `replay`, `replay-all`, `fixtures-check`, `live-ci`, docs-check range) | config | batch | `_dev-split-run` lines 235-312, `docs-check` 76-89 | exact |
| `.github/workflows/ci.yml` (mod: one `just replay-gate` step in `contract`) | config | event-driven | itself | exact |
| `.github/workflows/live-eval.yml` (new) | config | event-driven | `.github/workflows/ci.yml` (setup steps) | role-match |
| `evals/gate/ci-subset.json` (new, machine-written) | config | transform | none (data) | no analog |
| `evals/reports/<run>/*`, `evals/fixtures/<run>/*` (new data) | data | file-I/O | `evals/results/dev-split-20261106T001800Z/` layout | role-match |
| `docs/RESULTS.md`, `docs/DECISIONS.md` (D-50+), `README.md`, `AGENTS.md` | docs | transform | existing D-46..D-49 entries; README results section | role-match |
| `.github/workflows/live-eval.yml` secret boundary / environment | config | event-driven | none | no analog |

## Pattern Assignments

### `dotnet/src/Carimbo.Llm/Cache/CachingLlmGateway.cs` (D-13)

**Analog:** itself.

**Current eligibility rule to change** (lines 50-55):
```csharp
private bool TryStore(string key, LlmRequest request, LlmResponse response)
{
    if (response.StopReason is not (LlmStopReason.EndTurn or LlmStopReason.ToolUse))
    {
        return false;
    }
```
Change: also store `Refusal` and `MaxTokens`. Hit path (lines 28-35) must add a serve rule: in `ReadOnly` serve any entry; in `ReadWrite` treat a non-EndTurn/ToolUse entry as a miss; in `Refresh` never overwrite an eligible entry with an ineligible answer. Keep the `catch (Exception ex) when (ex is IOException or UnauthorizedAccessException)` shape (lines 63-67). Update the class XML summary (lines 7-11), it states the old rule. Bump `LlmCacheStore.EntryVersion` `llm-cache-entry-2` to `-3` (line 49) and keep reading 1 and 2.

**Miss behavior to preserve for D-09/D-12** (lines 37-42):
```csharp
if (mode == LlmCacheMode.ReadOnly)
{
    throw new LlmGatewayException(
        LlmFailureKind.CacheMiss,
        $"No cache entry for key {key}; read_only makes no provider call.");
}
```

### `dotnet/src/Carimbo.Llm/Cache/LlmCacheKey.cs` (effort in key)

**Analog:** itself. Constants (lines 20-26): `Version = "llm-cache-key-1"`, `ToolConversationVersion = "llm-cache-key-2"`. Add a third version used only when `Effort != null`; `effort == null` must stay byte-identical (D-37 precedent). Add `nameof(LlmRequest.Effort)` to `KeyedProperties` (lines 28-44) or `CacheKeyTests` fails (it forces every new `LlmRequest` property to be keyed or excluded, `CacheKeyTests.cs:310-313`). Also add to `LlmCacheKeyFields.From(request)`.

### `dotnet/src/Carimbo.Api/Program.cs` (replay-only mode, D-11/D-12)

**Analog:** itself, `RegisterAnthropicGatewayWhenUnclaimed` (lines 203-237).

**Early-return seam to copy** (lines 205-214):
```csharp
if (services.Any(d => d.ServiceType == typeof(ILlmGateway) && !d.IsKeyedService))
{
    return "model gateway: host-registered";
}

var (key, source) = ProviderKey.Resolve(configuration);
if (key is null)
{
    return "model gateway: none (provider key missing)";
}
```
Add, before `ProviderKey.Resolve`, a `Llm:Replay` branch that registers `ReplayOnlyLlmGateway` (throws if reached) and returns `"model gateway: replay-only (no provider key is read)"`. Registering via the same seam means `DecorateGateway` still wraps cost accounting + cache + tracing.

**Cache config seam** (`ResolveCache`, lines 245-264): reads `Llm:Cache:Directory` / `Llm:Cache:Mode`, throws `InvalidOperationException` with a message for misconfiguration, only runs in Development or Eval. In replay mode force `ReadOnly`, require the directory to exist, and make `EvalEndpoint.CheckCacheMode` answer 400 for any `overrides.cache_mode` other than `read_only`. The start-up log is `grep -m1 'model gateway'`-ed by the recipes, keep the phrase.

### `dotnet/tools/LlmSpike/` (Haiku 5.5 probe)

**Analog:** `SchemaProbe.cs` / `AgentProbe.cs` (budgeted live probes that write a `docs/spikes/NN-*.md` with a `## Result` section via `Doc.Render(setup, records, driver.Spent, budget, dryRun)`, `WriteAtomic`, `PROBE DONE: spend ...`). Recipes: `just schema-probe` (cap US$0.25), `just agent-probe` (US$0.10) at justfile lines 124-133, both through `_with-provider-key`. Add `just model-probe` the same way and add `## Result` to the `docs-check` greps (justfile lines 83-88).

### `justfile` replay recipes (new)

**Analog:** `_dev-split-run` (lines 235-312). Copy steps 2-5 and 6-7 (ephemeral `CARIMBO_EVAL_API_KEY`, `dataset-check`, `dotnet build ... -o "${work_dir}/api"`, background Api with trap cleanup, `/healthz` wait loop of 240 x 0.5 s, `run`, `grade`). Differences, all required by D-12:

- Do NOT use `_with-provider-key` (compare line 232) and drop step 1 (lines 241-245, the key-must-exist check).
- Start the Api under `env -u CARIMBO_ANTHROPIC_API_KEY -u ANTHROPIC_API_KEY` with `Llm__Replay=true Llm__Cache__Directory="${PWD}/evals/fixtures/<run>"` instead of line 272's `.cache/llm`.
- Call `carimbo-evals replay ...` rather than `run --split dev` (lines 300-301). Selection comes from the published run's case list, so the justfile never contains `--split test` or `--allow-test-split`.
- Hazard: `test_repo_layout._test_split_leaks` scans justfile text including comments (lines 28-42): no `--allow-test-split` and no `--split <non-dev>` literal anywhere in the file, comments too. The paid `test` recipe, if any, should take a variadic pass-through argument so the flag is only typed on the command line.
- Live-tier recipe `live-ci`: same skeleton, cache mode `off`, `--max-cost-usd`, plus explicit `--reserve-usd` (runner default `DEFAULT_RESERVE_USD = 0.25` stops a US$0.25 cap after one case; `runner.py:39, 675-676`).

**docs-check range to extend** (lines 76-79):
```bash
for id in D-18 D-19 ... D-49; do
  grep -qE "^## ${id} " docs/DECISIONS.md || { echo "docs/DECISIONS.md has no '## ${id} ' heading" >&2; exit 1; }
done
```
Extend to the newest id. `test_readme_drift.docs_range_drift` also checks the README `| \`just docs-check\` |` row, AGENTS.md and the justfile (`DOCS_LOOP`, `FIRST_CHECKED_DECISION = 18`): update all four in the same plan.

### `.github/workflows/ci.yml` (replay gate step)

**Analog:** itself. Add one line to the `contract` job after `- run: just e2e`:
```yaml
      - run: just replay-gate
```
`test_ci_steps_after_setup_are_just_recipes` (test_repo_layout.py:166-177) requires every `run:` to be `just <defined recipe>`, and `test_ci_workflow_is_fork_safe_and_unfiltered` forbids `secrets.`, `paths:`, `pull_request_target`. Do not add a new job (the ruleset requires check names `dotnet`, `python`, `contract`).

### `.github/workflows/live-eval.yml` (new)

**Analog:** `ci.yml` setup block for pins: `actions/checkout@v7`, `actions/setup-dotnet@v6` with `global-json-file: global.json`, `astral-sh/setup-uv@v7` with `version-file: python/pyproject.toml`, `extractions/setup-just@v4`, plus `actions/upload-artifact@v7`. `on: workflow_dispatch` only, `permissions: contents: read`, `environment: live-eval`, inputs through `env:` only (never `${{ inputs.* }}` inside `run:`), secret exposed to the single step running `just live-ci`, `persist-credentials: false`. Add a layout test for it; the existing layout tests read only `ci.yml`, so this file is not constrained today and needs its own assertions (dispatch only, environment present, no pull_request).

### `python/src/carimbo_evals/cli.py` (new commands)

**Analog:** `compare` command (lines 386-404): thin typer command, domain exceptions caught, `typer.echo(..., err=True)` plus `raise typer.Exit(EXIT_USAGE) from exc`.
```python
@app.command()
def compare(
    first: Annotated[Path, typer.Option(help="First run directory or its summary.json.")],
    ...
) -> None:
    try:
        before, after = compare_runs.load_summary(first), compare_runs.load_summary(second)
        compare_runs.check_comparable(before, after)
        ...
    except compare_runs.CompareRefusal as exc:
        typer.echo(f"refused: {exc}", err=True)
        raise typer.Exit(EXIT_USAGE) from exc
```
Imports pattern (cli.py lines 1-37): `from carimbo_evals import compare as compare_runs`, module constants `EXIT_USAGE = 2`, `EXIT_COST_CAP = 3`, `EXIT_HARNESS_ERRORS = 4`. For `gate` use exit 0 match, 1 violations, 2 usage (per RESEARCH). Update the module docstring (lines 1-12) listing exit codes.

**Published-directory protection to extend to `evals/reports`** (lines 327-338):
```python
def _is_published_summary(target: Path) -> bool:
    parts = target.resolve().parts
    under_results = any(
        parts[i] == "evals" and parts[i + 1] == "results" for i in range(len(parts) - 1)
    )
    return under_results and (target / "summary.json").exists()
```
`publish` must refuse an existing `evals/reports/<name>`; also make `grade --out` refuse `evals/reports`.

### `python/src/carimbo_evals/gate.py`

**Analog:** `compare.py`: `CompareRefusal` exception + `_refuse(path, problem)` (line 45), `load_summary` (144), `check_comparable` (161: manifest hash, grader version, tolerance), `_wrong_by_path` (184), `_by_case` (231), `render_markdown` (402). Reuse `load_summary`/`check_comparable` for identity; project only integers per RESEARCH Code Examples ("Gate check core"). Never compare floats. Summary fields verified: `counts`, `headline.dev.*.{cases,correct}`, `field_accuracy.*.{correct,n}`, `items.overall.{matched,predicted_rows,true_rows}`, `silent_errors.overall.{silent,payment,other}`, `failure_tags.counts`, `incomplete_detail.cache_miss`, `cases[].correct`.

### `python/src/carimbo_evals/replay.py`

**Analog:** `cli.py::run` + `runner.run_cases` (reuse, do not fork). Rebuild overrides from the published summary `config` (model, prompt version, max_repairs, effort), force `cache_mode: read_only`, GET `/eval/mode` and refuse (exit 2) unless it says replay. Use the existing `API_KEY_ENV = "CARIMBO_EVAL_API_KEY"`.

### `python/tests/test_readme_drift.py` (D-22 prose-number check)

**Analog:** itself. Style: pure function returning `list[str]` of problem messages, plus a negative test feeding a drifted copy (e.g. `docs_range_drift(decisions, justfile, readme, agents)` lines 313+, `table_rows(text, header, source)` lines 33-50). Implement `prose_number_drift(text, registry)`; register the new checks in the same file so `just py-check` (hence `just check` and CI) fails on drift. README results prose cites Phase 5 figures: anchor those too.

### `python/tests/test_repo_layout.py` (modify)

**Analog:** itself. Keep `_test_split_leaks` (lines 28-42) unchanged; add assertions that replay recipes never reference `_with-provider-key`, always contain `env -u CARIMBO_ANTHROPIC_API_KEY -u ANTHROPIC_API_KEY`, the live recipe passes `--reserve-usd`, and `live-eval.yml` is dispatch-only. `_recipes()` helper parses justfile bodies.

### Dotnet tests

**Analog:** `dotnet/tests/Carimbo.Llm.Tests/CachingGatewayTests.cs` and `AnthropicGatewayTests.cs` (HttpMessageHandler test double that counts requests). Replay proof tests (a) key present in config yet resolved chain has no `AnthropicLlmGateway`; (b) unknown key returns `cache_miss` and the handler double records zero requests; (c) `read_write`/`refresh`/`off` answer 400. After the pricing change run `just golden` (pricing_version appears in `data/contract/*` and `EvalEndpointTests.cs`).

## Shared Patterns

### Provider key never in replay
**Source:** `justfile` `_dev-split-run` step 1 (lines 241-245) shows the existing check to REMOVE from replay; `Program.cs` `ProviderKey.Resolve` (line 210) is bypassed by the replay branch.
**Apply to:** `replay-gate`, `replay`, `replay-all`, and the CI `contract` step.

### Refuse, never override
**Source:** `compare.CompareRefusal` / `cli.compare` (exit 2, `refused: ...`). **Apply to:** `gate`, `replay`, `publish`: no option overrides a refusal.

### Never rewrite published artifacts
**Source:** `cli._is_published_summary` (lines 327-338). **Apply to:** `publish`, `grade`, any write under `evals/reports` and `evals/fixtures`.

### Drift check as pure function plus negative test
**Source:** `python/tests/test_readme_drift.py`. **Apply to:** prose numbers, results tables re-render diff, fixtures MANIFEST integrity, DECISIONS range.

### Entry-version bumps keep old keys valid
**Source:** `LlmCacheKey.cs` legacy vs tool-conversation recipes; `LlmCacheStore.EntryVersion`. **Apply to:** effort key and D-13 entry v3.

### Budget arithmetic
**Source:** `runner.py:39, 675-676` (`DEFAULT_RESERVE_USD = 0.25`; stop when `spent + assumed + max(reserve, largest cost) > max_cost`). **Apply to:** every recipe with a small cap (live tier, Sonnet 10-case check, `test` runs).

## No Analog Found

| File | Role | Data Flow | Reason |
|---|---|---|---|
| `evals/gate/ci-subset.json` | config | transform | Machine-written integer baseline, no committed precedent; write via `gate --update` only |
| `.github/workflows/live-eval.yml` environment/secret boundary | config | event-driven | No workflow uses secrets or environments today; follow RESEARCH Pattern 5 and the human checkpoint (D-17) |
| `evals/fixtures/<run>/MANIFEST.json` | data | file-I/O | New format (key to sha256, case ids, entry version); entries themselves are verbatim `.cache/llm/<key>.json` copies |

## Metadata

**Analog search scope:** `justfile`, `.github/workflows/`, `dotnet/src/Carimbo.Llm/Cache/`, `dotnet/src/Carimbo.Api/Program.cs`, `dotnet/tools/LlmSpike/`, `dotnet/tests/Carimbo.Llm.Tests/`, `python/src/carimbo_evals/`, `python/tests/`
**Files scanned:** about 20 (targeted reads; RESEARCH.md lines 417-555 not read, 1-416 covered all patterns and pitfalls)
**Pattern extraction date:** 2026-11-12
