# Phase 6: Gated CI and Results - Research

**Researched:** 2026-11-12
**Domain:** Replay-based eval gating, keyless fixture replay, budgeted manual live tier, published two-model results (existing .NET 10 + Python 3.12 stack; no new libraries)
**Confidence:** HIGH on the codebase findings (files read this session), MEDIUM on provider behavior (Haiku 5.5 / Sonnet 5.5 thinking and effort, from the bundled API reference and the live pricing page; never exercised in this project, which is what the probe is for)

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### Carried forward (locked earlier, not re-discussed)
- The primary metric is the correct-invoice rate; text-layer `test` cases are the headline row and image-only `test` cases the second row (Phase 5 D-01, D-13). Case-level intervals are Wilson over distinct invoices (Phase 5 D-14).
- `compare` refuses a different manifest, grader version or tolerance, with no override, and exits 0 even with regressions (Phase 5 D-18). The gate is built here.
- The tag list is frozen at `failure-tags-1` / `grader-003` before any `test` run (DECISIONS D-48).
- `carimbo-evals run` refuses `test` cases without `--allow-test-split`, and running `test` is a human decision (D-48, D-49). D-11 below refines this for read-only replay only.
- `dataset-001` is frozen; all data is synthetic (Phase 4 D-17, DECISIONS D-14). The CI subset is the 20 dev cases in the manifest.
- Published `evals/results/` directories are verbatim copies and are never rewritten.

#### Measurement scope
- **D-01:** Keep `dataset-001`. Before the first `test` run, declare an **additive image row that excludes `recipient.name`**, beside the unchanged primary rows. Reason: the homologation notice makes `recipient.name` wrong on all 21 answered dev image cases. It does not explain the 0% dev image row (every one of those cases has at least 16 wrong values), but a stronger model could otherwise be scored 0% for this one field. — **Reversibility:** one-way — a row declared after `test` results are seen would be fitted to the holdout.
- **D-02:** **Publish the baseline first.** Phase 6 measures the pipeline as it is. Barcode-decoded access key and the dc-004 recipient check are built in a later phase. Dev evidence: 12 of the 18 failing text cases are wrong only in `access_key` and/or `issuer.cnpj`, and all 30 text cases have a readable barcode, so the dev text row could go from 12/30 to as high as 24/30.
- **D-03:** **One more `test` run is pre-declared for Phase 7 (Deterministic checks), the barcode and dc-004 phase, and that change is designed from dev evidence only.** Record this in DECISIONS with the Phase 6 results, so the second look at the holdout is declared before the first one. That phase measures the change with `compare` and McNemar. Its spend is not part of the Phase 6 cap. — **Reversibility:** one-way — a holdout look can't be un-taken, and a change designed from `test` failures would leak it.

#### Models and paid runs
- **D-04:** The published pair is **Haiku 5.5 (`claude-haiku-5-5`) vs Sonnet 5.5 (`claude-sonnet-5-5`)**. If Haiku 5.5 fails the probe, the fallback pair Haiku 4.5 vs Sonnet 5.5 (about US$13.60 by list-price scaling) does not fit D-05, so stop and ask. — **Reversibility:** one-way — paid `test` spend and holdout exposure can't be undone.
- **D-05:** A **one-time US$12 cap for Phase 6**, recorded in a new DECISIONS entry. The US$5 per-phase rule stands for other phases.
- **D-06:** Run order, with no `test` run until the steps before it pass:
  1. **Haiku 5.5 probe** (capped). It confirms PDF plus structured output and **checks thinking and effort behavior**.
  2. **Full 54-case Haiku 5.5 dev run** (estimate about US$0.25). It measures cost per case, compares like for like with Haiku 4.5, and supplies the CI fixtures.
  3. **10-case Sonnet 5.5 dev check** (estimate about US$0.90), before its `test` run, so its per-case cost is measured.
  4. **Each `test` cap is set from measured cost.** If the measured costs do not fit US$12, **stop and ask before the `test` runs**.
  5. The two `test` runs, each with a separate explicit spend approval and the typed `--allow-test-split` flag.

  Estimates scale the dev run's US$0.051 per text case and US$0.037 per image case by list price and assume the same tokens, so they are rough. The dev run already overran its estimate. — **Reversibility:** one-way — live spend.
- **D-07:** The `test` runs use **`extract-003` with repair budget 2**, the dev baseline's configuration. Effort is set explicitly, recorded and part of the cache key. **The published table states each model's thinking and effort setting.** Each model is pinned as tightly as it allows (DECISIONS D-21) with `model_returned` stored per case.

#### PR gate
- **D-08:** The gate is an **exact baseline**: gated metrics must equal a committed thresholds file. Replay is deterministic, so any change is a real code effect, and an intended change updates that file in the same PR. It checks a small per-grader set (correct-invoice count, field accuracy, item F1, status counts, silent errors, tag counts) **plus each case's correct flag**, so offsetting flips can't hide. Cost and latency are not gated.
- **D-09:** **Any cache miss fails the gate**, with a message naming the fix (re-record with a capped recipe). There is no waiver label and no skip. Consequence accepted: a fork PR that changes the prompt or schema needs a maintainer to record fixtures.
- **D-10:** CI fixtures come from the **Haiku 5.5 dev run** (D-06 step 2), on the existing 20-case subset, which resolves `nfe-0146` having no answer in the Haiku 4.5 run. If a subset case still has no cached answer, it is a declared exclusion in the thresholds file, never a manifest edit (the manifest is frozen). **Declared exclusions are counted and shown in the CI output.**

#### Replay safety
- **D-11:** A new recipe replays published runs keyless from committed fixtures, always `read_only`. A superseding DECISIONS entry lets the runner accept `test` cases without `--allow-test-split` **only** in that mode with live calls impossible; paid `test` runs still need the typed flag. The layout test is updated to match. — **Reversibility:** costly — it refines the D-49 barrier, which a layout test enforces.
- **D-12:** **Replay never passes the provider key, and a cache miss fails instead of calling the provider.** `just dev-split` and `just skeleton` currently refuse to run without a key even in `read_only`; the replay path must not need one. Tests must prove that no provider call can happen with a key present in the environment too.
- **D-13:** Fixtures also **store refused and truncated outcomes**, so replay reproduces them and the rate matches exactly (success criterion 3). This supersedes D-46's limit. **Stored refused and truncated outcomes replay in `read_only` but are not served to new `read_write` runs**, so a new run still asks the model. — **Reversibility:** costly — cache entry format and D-46 change; entry version bump.

#### Live tier
- **D-14:** The live tier runs on **manual dispatch only**.
- **D-15:** The default is the **20 dev cases on Haiku 5.5 with a US$0.25 cap**. A dispatch input can override the model or lower the cap. No workflow input can reach the `test` split. Over budget, the existing cost cap stops the run and marks it incomplete.
- **D-16:** The live tier is **report only**: it fails on budget abort or infrastructure failure, never on scores, and never blocks a merge. Scores go to the job summary and an artifact, with `compare` against the committed baseline for reading.
- **D-17:** **The key sits in a GitHub environment with the user as required reviewer, and it is a dedicated carimbo-workspace key with a Console spend limit.** This supersedes "CI uses no provider key" for this one environment; PR jobs stay secret-free. Creating the key, the Console limit and the environment are manual steps for the user, so plan them as a human checkpoint, and never print or log the value. — **Reversibility:** costly — a repository secret boundary changes.

#### Published artifacts
- **D-18:** New published runs go to `evals/reports/<run>/` as `summary.json`, `summary.md`, `run.json` and a per-case score table (CSV), with **no raw JSONL**. Existing `evals/results/` stays frozen, so README links hold.
- **D-19:** Fixtures live in `evals/fixtures/<run>/`, one directory per published run: both `test` runs and the Haiku 5.5 dev run, roughly 13 MB in total by estimate. `.cache/llm` stays git-ignored.
- **D-20:** `docs/RESULTS.md` holds the full tables, slices and the hand-written failure analysis, using the failure taxonomy, and the README shows the headline table and links to it. Table numbers are built by a tool from committed summaries.
- **D-21:** RES-01's table shows n, confidence intervals, cost per correct invoice and p95 latency. **The headline also shows silent errors split into payment and other fields, and names the image-row confound and the wrap hazard** (D-47: 31 of the 60 headline cases carry a hazard).
- **D-22:** **The docs check covers numbers in prose, not only in tables.** Every measured figure in `docs/RESULTS.md` and the README's results must trace to a committed summary, and drift fails `just check`.

### Claude's Discretion
- The thresholds file's format and name, the recipe names, and whether the replay gate is a new CI job or a step in `contract`.
- How the additive image row of D-01 is versioned, provided existing grades don't change and it is declared before the first `test` run.
- How prose numbers are marked or extracted for D-22.
- The cache entry change for D-13.
- Whether `pricing.json` entries and the default model change together. `claude-haiku-5-5` is missing from `pricing.json`, and the extractor and agent default to `claude-haiku-4-5`.
- Numbering of new DECISIONS entries (next free is D-50), and extending the `just docs-check` range.

### Deferred Ideas (OUT OF SCOPE)
- Barcode-decoded access key at intake, and the dc-004 recipient check: Phase 7 (Deterministic checks), with one pre-declared `test` run (D-03).
- Prompt iteration on `dev`: not chosen for the published runs.
- Live tier on same-repo PRs or a nightly schedule: not chosen.
- A floor on live scores: needs a noise floor (MEAS-02, v2).
- `dataset-002` without the homologation notice: not chosen.
- Repair budget 0 runs: repair ablation stays MEAS-01, v2.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| EVAL-09 | `summary.json` and a compact per-case score table are committed per published run under `evals/reports/`; raw JSONL is not committed | `publish` command (new): copies the graded `summary.json`, `summary.md`, `run.json`, writes `scores.csv` from `summary.cases`; never copies `cases.jsonl`. Section "Pattern 4". |
| CI-02 | PRs run the eval CI subset in cache-replay mode from committed fixtures with no secrets (fork-safe) and fail below configured per-grader thresholds | Replay-only Api mode (no `AnthropicLlmGateway`, no key read), `replay-gate` recipe as a step in the `contract` job, exact-baseline `gate` command. Patterns 1-3. |
| CI-03 | A live eval tier runs only for same-repo changes or manual dispatch, with a budget abort | Separate `live-eval.yml`, `workflow_dispatch` only, GitHub environment with required reviewer, `--max-cost-usd` plus an explicit small `--reserve-usd` (Pitfall 4). Pattern 5. |
| CI-04 | Cache fixtures for the published run are committed so a reviewer can replay the eval suite with no API key | `evals/fixtures/<run>/` exported from the run's own cache keys, with a hash manifest; `replay` command and recipe; D-13 cache change so refused/truncated outcomes replay. Patterns 1, 4. |
| RES-01 | First results table compares two models with n, confidence intervals, cost per correct invoice and p95 latency | `results` renderer over committed summaries (cost per correct and per-row p95 are NOT in `summary.json` today; computed from `summary.cases[]`). Pattern 6. |
| RES-02 | A written failure analysis explains the main failure categories using the taxonomy | Per-row tag counts computable from `summary.cases[].failure_tags` / `wrong`; hand-written prose in `docs/RESULTS.md` with drift-checked figures (Pattern 7). |
</phase_requirements>

## Project Constraints (from AGENTS.md / CLAUDE.md)

`CLAUDE.md` only imports `AGENTS.md`; `.claude/CLAUDE.md` is generated context. Actionable directives the plans must satisfy:

- Run everything from the repo root through `devenv shell -- <cmd>` (`jq` is not on the bare PATH). Every CI step is a `just` recipe. `[VERIFIED: .github/workflows/ci.yml, python/tests/test_repo_layout.py:169-177]`
- **Live spend only through capped recipes**, with explicit user approval first. Never print, log or echo a provider key; check presence only. The key is read from `CARIMBO_ANTHROPIC_API_KEY` then `ANTHROPIC_API_KEY`. An agent that invokes secretspec must pass `--reason`.
- Never run a live paid recipe without cache mode `read_only` unless the user has approved the spend.
- Generated files are never hand-edited: `schema/*.json`, `python/src/carimbo_models/*generated.py`, `data/skeleton/*`, `data/dataset/*`, `data/decision/*`, `data/contract/eval-responses/*`, `data/contract/decision-responses/*`. Regenerate with `just schema`, `just golden`, etc. (Effort plumbing and a pricing-version bump change the golden eval responses: run `just golden`.)
- Pin exact versions; no floating ranges. English only. LF endings (`.gitattributes`: `* text=auto eol=lf`).
- What not to use: forced `tool_choice`, assistant prefill, `Temperature`/`TopP`, Polly/Http.Resilience over the SDK retries, `UseDistributedCache` as the response cache, `FluentAssertions` 8.x, `httpx` 0.28.1 (use `httpx2`).
- Decisions go in `docs/DECISIONS.md` as superseding entries, next free id D-50; `just docs-check` hard-codes the range (`for id in D-18 ... D-49`) and `test_readme_drift.py` checks the range reaches the newest decision.
- Branching: stay on `gsd/phase-06-gated-ci-and-results`. Ship as a PR into `main`, merge commit, no squash. Last plan of the phase carries the README task (Status row `Complete (YYYY-MM-DD)`, `- Phase 6:` verification bullet, results and spend citing only committed files); plan checkers flag a plan set whose last plan lacks it.
- `python/tests/test_repo_layout.py` rejects the literal `--allow-test-split` and any `--split` value other than `dev` anywhere in the justfile text (comments included, see Pitfall 7).
- Ruleset 26113239 on `main` requires check runs named `dotnet`, `python`, `contract`. `[VERIFIED: gh api repos/tarc/carimbo/rulesets/26113239 → rule types deletion, non_fast_forward, pull_request, required_status_checks; check names per project memory main-ruleset.md]` Renaming or adding a required job needs a ruleset edit.

## Summary

Almost everything Phase 6 needs already exists as a seam; the work is wiring, three real code changes in the .NET stack, a handful of new Python modules, and a paid-run choreography that is tight against the US$12 cap. The replay machinery is sound: the response cache keys on request content only, hits return the recorded latency, usage and cost, and the Python runner and grader are deterministic offline. What is missing is (a) a way to start the Api **without ever constructing the Anthropic gateway or reading a key** (today a keyless Api maps no eval route at all), (b) cache support for refused/truncated answers, (c) an **effort** field that does not exist anywhere in the .NET request, cache key, eval contract or summary although D-07 requires it recorded and keyed, and (d) pricing entries for `claude-haiku-5-5` plus a correction of a stale Sonnet 5.5 cache-read price.

The gate is a pure-Python comparison of a replay summary against a committed baseline of **integers** (counts, per-field correct counts, item row counts, tag counts, per-case correct flags). Floats (F1, rates, intervals) are derived and must not be gated, to avoid drift. The replay recipe starts the real Api in a new replay-only mode, runs the 20 CI-subset cases with `cache_mode read_only`, grades, and then checks the baseline. It belongs as one more step in the existing `contract` job (the job already has dotnet + uv + just and runs `just e2e`), which avoids touching the required-checks ruleset. The live tier is a separate `workflow_dispatch`-only workflow with a GitHub environment; the runner's reserve logic will stop a US$0.25-capped run after about one case unless `--reserve-usd` is lowered explicitly (Pitfall 4).

The money is the main schedule risk: at the dev run's token counts, Sonnet 5.5's `test` run is about US$9.1 and the full plan lands near US$10.7 of the US$12 cap before any thinking-token overhead. Haiku 5.5 and Sonnet 5.5 both think by default; effort therefore decides whether the plan fits. The D-06 step 3 Sonnet check must be treated as the decision point for effort, not only for per-case cost.

**Primary recommendation:** Do all free, offline work first and in this order: (1) effort plumbing + pricing + cache D-13 + replay-only Api mode + DECISIONS entries declaring the image row and the Phase 7 holdout look, (2) gate/publish/replay/results tooling with tests, (3) human checkpoint for the GitHub environment and key, then (4) the paid sequence (probe, Haiku 5.5 dev, fixtures and baseline, Sonnet check, cost checkpoint, two `test` runs), and finish with RESULTS.md, failure analysis and the README task as the last plan.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Replay without key (no provider call possible) | .NET Api (composition root) | justfile (env scrub) | Only the process that builds `ILlmGateway` can make live calls structurally impossible; the recipe's `env -u` is belt and braces. |
| Cache entry format for refused/truncated (D-13) | .NET `Carimbo.Llm` (cache store + decorator) | Python grader (reads outcomes only) | The decorator decides what is stored and served; Python only sees typed outcomes. |
| Effort setting, pricing | .NET `Carimbo.Llm` / `Carimbo.Extraction` / Api endpoint | Python contract + runner (pass-through, record) | Effort changes the provider request and must be in the key; Python only forwards the override and records the echo. |
| Gate (exact baseline), publish, scores CSV, results tables, prose-number drift | Python `carimbo_evals` | justfile / CI | All read committed summaries offline; no model or Api needed. |
| PR replay job | GitHub Actions `contract` job | justfile recipe | CI is a thin caller of `just` recipes (D-14 of Phase 1). |
| Live tier + budget abort | GitHub Actions (separate workflow, environment) | runner `--max-cost-usd` | The environment is the secret boundary; the runner cap is the abort. |
| Fixture storage | Git (`evals/fixtures/<run>/`) | Python export/verify | Content-addressed JSON files; integrity by a committed hash manifest. |

## Standard Stack

No new libraries. Everything is already pinned in `Directory.Packages.props` / `python/uv.lock`.

### Core (existing, reuse)
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| `Anthropic` (NuGet) | 12.53.0 `[VERIFIED: dotnet/Directory.Packages.props:6]` | Messages API; `OutputConfig.Effort` exists `[VERIFIED: ~/.nuget/packages/anthropic/12.53.0/lib/net9.0/Anthropic.xml → "P:Anthropic.Models.Messages.OutputConfig.Effort", "T:Anthropic.Models.Messages.Effort"]` | Already the gateway SDK; effort needs no SDK bump. The exact member names of the `Effort` type were not enumerated; let the compiler confirm. |
| xUnit v3 on Microsoft.Testing.Platform | existing | .NET tests | Project standard. |
| `typer`, `httpx2`, `pytest` 9.1.1, `pandas` | existing | CLI, HTTP client, tests | Project standard. |
| `just` 1.58.0, `uv` 0.12.11, `dotnet` 10.0.400 | present in devenv `[VERIFIED: devenv shell probe this session]` | Task runner / env | CI recipes call the same recipes. |

### Supporting (new GitHub Action only)
| Action | Version | Purpose | When to Use |
|--------|---------|---------|-------------|
| `actions/upload-artifact` | v7 (latest release v7.0.2, 2026-10-07) `[VERIFIED: gh api repos/actions/upload-artifact/releases/latest]` | Keep the live tier's raw run directory as an artifact (raw JSONL stays out of git, D-20) | Live tier workflow only. Existing pins: `actions/checkout@v7`, `actions/setup-dotnet@v6`, `extractions/setup-just@v4`, `astral-sh/setup-uv@v7` `[VERIFIED: ci.yml]`. |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Step in `contract` job | New `replay` job | A new required job needs a ruleset edit (`gh api repos/tarc/carimbo/rulesets/26113239`) and otherwise is not required; a step in `contract` is gated immediately. Recommend the step. |
| Thresholds file of integers + per-case flags | Gate on rates/F1 with tolerance | Floats drift and tolerances hide real changes; D-08 says exact. |
| Replay via the real Api in replay mode | Python-side replay that reads fixture JSON and skips the Api | The Api path exercises the real extractor, validator, repair loop and cache keys (the thing being gated). A Python-only shortcut would not catch a prompt or schema change. |

**Installation:** none. **Package legitimacy:** no new Python/NuGet/npm package is introduced; the only new external reference is the first-party GitHub Action above.

## Package Legitimacy Audit

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| (none) | - | - | - | - | - | No new packages. `actions/upload-artifact` is a first-party GitHub Action (`actions/` org), verified via `gh api`. |

**Packages removed due to SLOP verdict:** none
**Packages flagged SUS:** none

## Architecture Patterns

### System Architecture Diagram

```
                           PR (fork or same repo)
                                    |
                     .github/workflows/ci.yml  (no secrets, contents: read)
                                    |
                     job `contract`  ->  just replay-gate
                                    |
   evals/gate/ci-subset.json  <-----+-----> data/dataset (PDFs, manifest.ci_subset: 20 dev cases)
     (exact baseline)               |
                                    v
        env -u CARIMBO_ANTHROPIC_API_KEY -u ANTHROPIC_API_KEY
        dotnet Carimbo.Api  (Llm__Replay=true, Llm__Cache__Directory=evals/fixtures/<haiku55-dev>)
           |   eval route mapped WITHOUT any provider key
           |   gateway = ReplayOnly (throws if reached); cache forced read_only
           v
   carimbo-evals replay --check-mode   -- GET /eval/mode must answer "replay" else refuse
           |  POST /eval/extractions {overrides: model, prompt_version, max_repairs, effort, cache_mode: read_only}
           |       -> InvoiceExtractor -> CachingLlmGateway(read_only) -> fixture hit | cache_miss
           v
   cases.jsonl (tmp) -> carimbo-evals grade -> summary.json (replay)
           v
   carimbo-evals gate --summary ... --baseline evals/gate/ci-subset.json
           |  fail: any cache_miss / incomplete / metric != baseline / any case.correct flipped
           v
   exit 0 (match) | 1 (violations, with the fix named) | 2 (usage / not replay mode)

   Published runs (maintainer, paid, once):
   evals/runs/<run>/cases.jsonl + .cache/llm  --publish-->  evals/reports/<run>/{summary.json,summary.md,run.json,scores.csv}
                                                            evals/fixtures/<run>/{<key>.json..., MANIFEST.json}
   Reviewer: just replay <run>  -> same Api replay mode -> graded -> score projection == published summary

   Live tier (maintainer, manual dispatch only):
   workflow_dispatch -> environment `live-eval` (required reviewer) -> just live-ci
        -> run 20 dev cases, cache off, --max-cost-usd (<= 0.25), --reserve-usd small
        -> summary.md + compare vs committed Haiku-5.5 dev summary -> $GITHUB_STEP_SUMMARY, artifact (raw run dir)
        -> fails only on exit 3 (cost cap) / 4 (harness errors), never on scores
```

### Recommended Project Structure
```
dotnet/src/Carimbo.Llm/            LlmRequest.Effort, cache key/entry v3, ReplayOnlyLlmGateway, pricing.json
dotnet/src/Carimbo.Api/            Program.cs replay mode, EvalEndpoint effort override + effective.effort, /eval/mode
dotnet/tools/LlmSpike/             new model probe (Haiku 5.5), writes docs/spikes/04-*.md
python/src/carimbo_evals/
  gate.py        baseline projection + check (+ --update)
  publish.py     reports/ + fixtures/ export, scores.csv, MANIFEST.json, verify
  replay.py      replay command (reads run.json/baseline, forces read_only, checks /eval/mode)
  results.py     tables + figures registry for RESULTS.md / README
evals/gate/ci-subset.json          committed exact baseline (machine-written by `gate --update`)
evals/reports/<run>/               summary.json, summary.md, run.json, scores.csv
evals/fixtures/<run>/              <64-hex>.json entries + MANIFEST.json (key -> sha256, case ids)
docs/RESULTS.md                    generated tables + hand-written analysis with anchored figures
docs/spikes/04-haiku-55-probe.md   probe result
.github/workflows/live-eval.yml    workflow_dispatch only
```

### Pattern 1: Replay-only Api mode (D-11, D-12)
**What:** A host setting (for example `Llm__Replay=true`) that (1) registers a `ReplayOnlyLlmGateway` whose `CompleteAsync` throws, **without calling `ProviderKey.Resolve` and without constructing `AnthropicLlmGateway`**; (2) forces the cache to `read_only` over `Llm__Cache__Directory` (required, must exist); (3) makes `CheckCacheMode` answer 400 for any `overrides.cache_mode` other than `read_only`; (4) exposes a tiny `GET /eval/mode` (or an additive `/healthz` member) the Python `replay` command checks before sending anything.
**Why it must be in the Api:** today a keyless Api logs `model gateway: none (provider key missing)` and the eval route stays unmapped `[VERIFIED: dotnet/src/Carimbo.Api/Program.cs:203-214, 125-126 comment]`. Registration order today: `RegisterAnthropicGatewayWhenUnclaimed` returns early if the host already registered an `ILlmGateway` (`"model gateway: host-registered"`), so the replay mode can register its own gateway through the same early-return path, which makes `DecorateGateway` wrap it with cost accounting + cache + tracing unchanged.
**Proof tests (D-12):** (a) with `CARIMBO_ANTHROPIC_API_KEY` set in the host configuration and replay on, the resolved `ILlmGateway` chain contains no `AnthropicLlmGateway` and the startup log says replay-only; (b) a request for a key not in the fixtures returns an `infrastructure_failure` of kind `cache_miss` and an `HttpMessageHandler` test double (as `AnthropicGatewayTests` uses) records zero requests; (c) `overrides.cache_mode` of `read_write`, `refresh`, `off` → 400.
**Example (shape only; names are the planner's):**
```csharp
// Source: pattern derived from dotnet/src/Carimbo.Api/Program.cs RegisterAnthropicGatewayWhenUnclaimed
if (configuration.GetValue<bool>("Llm:Replay"))
{
    services.AddSingleton<ILlmGateway>(_ => new ReplayOnlyLlmGateway()); // CompleteAsync always throws
    return "model gateway: replay-only (no provider key is read)";
}
```

### Pattern 2: Exact baseline gate (D-08, D-09, D-10)
**What:** `evals/gate/ci-subset.json`, written only by `carimbo-evals gate --update` from a replay summary, never hand-edited. Contents (all integers/strings, no floats):
- identity: `dataset.manifest_sha256`, `grader_version`, `tags_version`, `tolerance`, `config` (models_requested, prompt_versions, max_repairs, **efforts**, schema_sha256s), the sorted case-id list, `declared_exclusions` (list; empty if none).
- metrics: `counts` (status counts), `overall`/`headline.dev.{text,image,pooled}` as `{cases, correct}`, `field_accuracy` as `{field: {correct, n}}` (27 fields), items `{matched, predicted_rows, true_rows}` (F1 is derived from these integers), `silent_errors.overall` `{silent, payment, other}`, `failure_tags.counts`.
- `cases`: `{case_id: correct}` for every case.
**Check:** fail (exit 1) on any `incomplete: true`, any `incomplete_detail.cache_miss > 0` (message names the fix: re-record with the capped recipe; no waiver), any identity mismatch, any metric mismatch (print baseline vs actual per key), and any per-case `correct` flip (name the case). An improvement also fails until the baseline is updated in the same PR (D-08). Print the count of declared exclusions in every run (D-10).
**Sources of every number are fields that exist today:** `counts`, `headline.*`, `field_accuracy`, `items.*` (`matched`, `predicted_rows`, `true_rows` are present), `silent_errors.*`, `failure_tags.counts`, `incomplete_detail.cache_miss`, `cases[].correct` `[VERIFIED: summary.json of evals/results/dev-split-20261106T001800Z read this session, and python/src/carimbo_evals/summary.py:627-733]`.

### Pattern 3: `replay` command and recipes (D-11, D-12)
- `carimbo-evals replay --run-dir evals/reports/<run> --cases data/dataset --out <tmp>`: reads `run.json` (`case_ids`) and the published summary's `config` to rebuild the overrides (model, prompt version, max repairs, effort, replicate salt if any), forces `cache_mode: read_only`, checks the Api's mode endpoint says replay, then reuses `run_cases` and `grade_run`. It selects `test` cases **by the published run's case list, not by `--split`**, so the justfile never contains `--split test` or the allow flag. This is the D-11 refinement: the barrier in `run` stays untouched; the new command is allowed to include `test` cases only because it refuses to start unless the host proved replay mode.
- Recipes: `replay-gate` (CI subset vs `evals/gate/ci-subset.json`), `replay run` (one published run, then score-projection equality with `evals/reports/<run>/summary.json`), `replay-all` (every directory under `evals/reports`), `fixtures-check` (hash manifest). None goes through `_with-provider-key`; each runs the Api under `env -u CARIMBO_ANTHROPIC_API_KEY -u ANTHROPIC_API_KEY` and generates the ephemeral `CARIMBO_EVAL_API_KEY` exactly like `_dev-split-run` (that key is not a provider key) `[VERIFIED: justfile _dev-split-run]`.
- Score projection for "same scores" (success criterion 3): per case `(case_id, status, correct, [(path, tag) of wrong])`, the `headline` rows, `counts`, `silent_errors`, `failure_tags.counts`; exclude `meta.graded_at`, `run_id`, cache hit counts/modes and `incurred_cost_usd` (a replay incurs 0). Cost and latency in a replay are the recorded originals, so even `totals.cost_usd` and p95 latency should match; compare them too as informational.

### Pattern 4: Publish and fixtures (EVAL-09, CI-04, D-18, D-19)
`carimbo-evals publish --run evals/runs/<run> --name <name> --cache .cache/llm`:
1. Require a graded run (`summary.json`, `run.json`, `cases.jsonl`); refuse if `evals/reports/<name>` exists (extend the "published directories are never rewritten" rule from `evals/results` `[VERIFIED: cli.py _is_published_summary]` to `evals/reports`).
2. Copy `summary.json`, `summary.md`, `run.json`; write `scores.csv` from `summary.cases` (suggested columns: `case_id, split, rendering, base_case, status, correct, wrong_count, silent, failure_tags, attempts, cost_usd, latency_ms, model_returned, render_hazards`). Never copy `cases.jsonl`.
3. Collect the cache keys from `cases.jsonl`: each `response.attempts[].cache.key` `[VERIFIED: key present in dev-run records, e.g. attempts[0].cache.key]`; copy `<key>.json` from `.cache/llm` into `evals/fixtures/<name>/`; fail loudly for any attempt whose entry is absent (after D-13 even refused/truncated attempts have one); write `MANIFEST.json` (key, sha256, case ids, entry version).
4. `fixtures-check`: every key listed in MANIFEST exists with the recorded hash; no extra files.
Size: the 148 entries in `.cache/llm` total 3.1 MB (about 21 KB each) `[VERIFIED: du/ls]`; at about 2.45 attempts per case (125 attempts / 51 cases) a 100-case `test` run is about 250 entries ≈ 5 MB, so three fixtures sets ≈ 11-13 MB, consistent with D-19. `summary.json` for 51 cases is 850 KB `[VERIFIED: ls]`; three committed summaries add about 2.5 MB.

### Pattern 5: Live tier workflow (CI-03, D-14 to D-17)
- New file `.github/workflows/live-eval.yml` (the layout tests only read `ci.yml`, which must stay free of `secrets.` and non-`just` run steps `[VERIFIED: test_repo_layout.py:157-177]`).
- `on: workflow_dispatch` only, inputs `model` (default `claude-haiku-5-5`) and `max_cost_usd` (default `0.25`); no `pull_request`, `push` or `pull_request_target`; `permissions: contents: read`; job `environment: live-eval`.
- **Pass inputs through `env:`, never interpolate `${{ inputs.* }}` into `run:`** (script injection). The recipe validates the model against an allow-list/regex and takes `min(input, 0.25)`; there is no split input at all (the recipe hard-codes `--split dev` / the ci subset).
- Expose the secret only to the one step that runs the recipe (`env: CARIMBO_ANTHROPIC_API_KEY: ${{ secrets.CARIMBO_ANTHROPIC_API_KEY }}`); `actions/checkout` with `persist-credentials: false`.
- The recipe: cache mode `off` (a live measurement must not read fixtures), `--max-cost-usd`, an explicit `--reserve-usd` (Pitfall 4), `--concurrency` default 2, grade, `compare --first evals/reports/<haiku55-dev> --second <live>` (the dev summary has the same manifest hash and grader version, and `compare` works on shared cases `[VERIFIED: compare.py check_comparable and _by_case]`), append `summary.md` and the compare text to `$GITHUB_STEP_SUMMARY`, `upload-artifact` the run directory (raw JSONL stays out of git). Exit non-zero only on runner exit 3 (cost cap) or 4 (harness errors) `[VERIFIED: cli.py header and run()]`.
- **The file must exist on the default branch before the workflow can be dispatched** `[CITED: GitHub docs via search, "your workflow must be in the default branch"]`, so the first real live-tier dispatch is a post-merge human verification item.
- Hardening to recommend at the human checkpoint: environment deployment branches restricted to `main`, required reviewer = the user, repo setting requiring approval for fork PR workflows, key from a dedicated carimbo workspace with a Console spend limit (D-17).

### Pattern 6: Results tables (RES-01, D-20, D-21)
Build tables only from committed `evals/reports/*/summary.json` (plus `compare` for the paired test). Fields available: `headline.test.{text,image,pooled}` (`cases`, `invoices`, `correct`, `rate`, `ci95`) and `silent_errors.test` (`payment`, `other`) and `latency_ms`/`model_latency_ms` overall. **Not in `summary.json` today** (checked by grep for `per_correct`/`cost_per`: no match): cost per correct invoice and per-row p95 latency. Compute them in the results tool from `summary.cases[]` (`cost_usd`, `latency_ms`, `rendering`, `correct`) with `stats.nearest_rank`, so no grader or summary version moves. Define cost per correct invoice as notional `cost_usd` summed over the row's cases divided by the row's `correct` count; state that it uses recorded (original) costs, and show the denominator.
Required table content beyond RES-01: each model's **thinking and effort setting** (D-07), the **image-row confound** and the **additive image row excluding `recipient.name`** (D-01), silent errors split payment/other, and the **wrap hazard** note (`render_hazards`, D-47). The paired McNemar between the two models on `test` text is `carimbo-evals compare` output (`row: test text`) `[VERIFIED: compare.py _row/_verdict]`; its scope line ("case sampling only, not run-to-run model variation") must be reproduced.

### Pattern 7: Prose numbers drift check (D-22) — discretion
Recommended mechanism (design, `[ASSUMED]` as a proposal, no precedent in the repo beyond `test_readme_drift.py`): a registry in `results.py` mapping figure ids to formatted values computed from committed summaries; prose carries an invisible anchor right after the figure, for example `46.7% <!--fig:haiku55.test.text.rate-->`. A pytest check (a) resolves every anchor and compares the formatted value with the token before it, and (b) lints `docs/RESULTS.md` and the README results section for any `%`, `US$` or `ms`/`s` latency figure with no anchor and no explicit `<!--unmeasured-->` escape. Tables are rendered between `<!--results:begin-->`/`<!--results:end-->` markers and the test re-renders and diffs. Reuse the pure-function-plus-negative-test style of `test_readme_drift.py` (each check returns problem strings; tests feed a drifted copy) `[VERIFIED: python/tests/test_readme_drift.py structure]`. The existing README results prose already cites Phase 5 figures from `evals/results`; those figures should be anchored too.

### Anti-Patterns to Avoid
- **Gating on floats or intervals** (F1, rates, Wilson bounds): derive them from the integer counts instead.
- **Re-deriving the replay selection from `--split test`**: puts the forbidden literal in the justfile and widens the barrier.
- **Using `_with-provider-key` or secretspec in any replay path**: violates D-12.
- **Editing the manifest to drop a case** (frozen): use `declared_exclusions` in the baseline only.
- **Committing `.cache/llm` wholesale**: export only the keys a published run references.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Confidence intervals, p95 | New stats code | `stats.wilson`, `stats.nearest_rank`, `stats.bootstrap_intervals`, `mcnemar_exact` `[VERIFIED: stats.py]` | Already pinned and tested; same numbers as the summaries. |
| Run comparison / paired test | A second comparer | `compare.load_summary / check_comparable / compare_summaries` | Refusal rules are a locked contract. |
| Grading a replay | A replay-specific grader | `grade_run` over the replay's `cases.jsonl` | The "same scores" claim only means something with the same grader. |
| Case selection / budget abort | New runner | `run_cases` with `--max-cost-usd`, `--reserve-usd`, exit codes 3 and 4 | Resume, cap and incomplete marking are tested. |
| Cache key / file format | A parallel fixture format | `LlmCacheStore` entries as written by the cache | Keys are the contract; copying files verbatim keeps replay exact. |
| Pricing | Hard-coded prices in code | `pricing.json` + `LlmPricingTable` | Versioned; a test enforces it. |
| Secrets handling in CI | Custom masking | GitHub environment secrets + `env:` on a single step | Native required-reviewer gate. |

**Key insight:** the phase is orchestration over verified seams. The risky parts are all boundary conditions (key presence, cache semantics, budget arithmetic), not algorithms.

## Runtime State Inventory

Not a rename/refactor phase. Not applicable. (The only persistent state is `.cache/llm`, git-ignored, local; the committed fixtures are copies. Existing `.cache/llm` entries were recorded with `claude-haiku-4-5` before any D-13 change and are not reused for the published Haiku 5.5 runs because the model is part of the key.)

## Common Pitfalls

### Pitfall 1: Effort is not plumbed, keyed or recorded anywhere (D-07)
**What goes wrong:** D-07 says effort is "set explicitly, recorded and part of the cache key", but `LlmRequest` has no effort member, the cache key recipe has no effort field, the gateway sends only `OutputConfig.Format` and the class comment says "no sampling, tool-choice or thinking request fields" `[VERIFIED: dotnet/src/Carimbo.Llm/LlmContracts.cs:84-139 (LlmRequest members listed: SystemPrompt, Tools, FollowUps, CacheDocument, PromptVersion, RepairPromptVersion, ReplicateSalt, CacheMode); AnthropicLlmGateway.cs:30, 155; LlmCacheKey.cs:30-44 KeyedProperties]`. A test (`CacheKeyTests`) forces every new `LlmRequest` property to be keyed or excluded `[VERIFIED: tests/Carimbo.Llm.Tests/CacheKeyTests.cs:310-313]`.
**How to avoid:** Add `LlmRequest.Effort` (nullable), send `OutputConfig.Effort` only when set, add it to `KeyedProperties`, to `LlmCacheKeyFields`, and to the canonical JSON. **Keep every existing key valid**: write `effort` only when non-null and bump `key_version` only for those requests (the Phase 3 legacy recipe stays byte-identical for `effort == null`, as D-37 did for the tool-conversation recipe `[VERIFIED: LlmCacheKey.cs:14-17, 24, 27]`). Carry it through the eval contract: `overrides.effort` (validated allow-list low/medium/high/xhigh/max, nullable) and `effective.effort` echoed; Python `contract.py` is `extra="forbid", strict=True` `[VERIFIED: contract.py:4, 33]`, so update it, `runner.build_payload`, `grader` (record `effort` beside `max_repairs`), `summary.CONFIG_KEYS` (new `efforts`) and `compare.CONFIG_KEYS`, then `just golden`. Haiku 4.5 does not accept `effort` `[CITED: bundled claude-api skill, thinking table: "errors on Sonnet 4.5 / Haiku 4.5"]`, so null must remain the default.
**Warning signs:** `git diff data/contract/` unexpectedly empty after the change (golden not regenerated) or a Phase 3 golden key changing (legacy recipe broken).

### Pitfall 2: pricing.json is missing Haiku 5.5 and is stale for Sonnet 5.5 cache reads
**What goes wrong:** `pricing.json` (version `anthropic-2026-10-04`) has only `claude-haiku-4-5` and `claude-sonnet-5-5`; `overrides.model` must be priceable or the endpoint answers 400 `[VERIFIED: pricing.json read this session; EvalEndpoint.CheckModel summary at EvalEndpoint.cs:334-352]`. Its Sonnet 5.5 `"cache_read": "0.20"` disagrees with the live pricing page, which says cache hits on Sonnet 5.5 are 0.05x the base input price, `$0.10 / MTok` `[CITED: https://platform.claude.com/docs/en/about-claude/pricing, fetched 2026-11-12: "Claude Sonnet 5.5 | $2 / MTok | $2.50 / MTok | $4 / MTok | $0.10 / MTok"]` (the bundled skill, cached 2026-10-06, said 0.20). The effect on the plan: tiny (about US$0.05 on a 51-case run) but it is a wrong number in a published table.
**How to avoid:** add `claude-haiku-5-5` with `input 0.10, cache_write_5m 0.125, cache_write_1h 0.20, cache_read 0.01, output 0.50` `[CITED: pricing page, "Claude Haiku 5.5 (for prompts up to 100,000 tokens)"]`; set Sonnet 5.5 `cache_read` to `0.10`; bump `pricing_version` (this changes `effective.pricing_version` in every golden under `data/contract/` and `EvalEndpointTests.cs`, so run `just golden` and fix tests that pin the string `[VERIFIED: grep for "anthropic-2026-10-04"]`). Haiku 5.5 bills a **second rate card above 100,000 prompt tokens** ($0.50/$2.50) `[CITED: same page]`; DANFE prompts are far below it (the dev run averaged about 17 K input+cache tokens per case), so a single rate card is acceptable, but state the limit in the pricing note or add a guard test. Haiku 5.5's newer tokenizer counts about 30% more tokens for the same text `[CITED: bundled claude-api skill, model-migration "Migrating to Claude Haiku 5.5"]`, so do not reuse Haiku 4.5 token counts for estimates.
**Do not change the extractor/agent default model** (`ExtractionSettings.Model = "claude-haiku-4-5"` `[VERIFIED: InvoiceExtractor.cs:63]`). Recommend: keep defaults untouched in Phase 6 and let every published recipe and the gate baseline pass `--model claude-haiku-5-5 --effort <x>` explicitly, so an Api default change cannot silently invalidate fixtures. Haiku 5.5 has no date-suffixed id and no alias, so `model_returned` equals `model_requested` there `[CITED: bundled skill "fixed ID with no date suffix and no separate alias"]`; D-21 pinning is "as tight as the model allows" and the published table should say so.

### Pitfall 3: The budget is tight and thinking is on by default for both models
**What goes wrong:** At the Haiku 4.5 dev run's token counts (431,589 input, 277,962 output, 350,548 cache-write-5m, 474,108 cache-read for 51 cases, US$2.307 `[VERIFIED: summary.json totals]`) the same tokens cost US$0.231 on Haiku 5.5 and US$4.57 on Sonnet 5.5 (computed with $2/$10/$2.50 and $0.10 cache read). Per row (dev, Haiku 4.5): text US$0.0511, image US$0.0369 per case `[VERIFIED: computed from summary.cases cost_usd]`. For the 100 `test` cases (60 text, 40 image): Sonnet ≈ US$9.08, Haiku 5.5 ≈ US$0.45. Plan total at constant tokens ≈ 9.08 + 0.45 + 0.24 (Haiku dev, 54 cases) + 0.9 (Sonnet 10-case check) + probe ≈ US$10.7, leaving about US$1.3 (11%) of margin. Both models run adaptive thinking when `thinking` is unset, and thinking tokens bill as output `[CITED: bundled skill: Haiku 5.5 "Runs adaptive (on by default)", default effort medium; Sonnet 5.5 "Runs adaptive", default effort high]`. Output was already 60% of the dev cost. A Sonnet at its default `high` effort can plausibly exceed the margin on its own.
**How to avoid:** Treat the 10-case Sonnet check (D-06 step 3) as the effort decision point: run it at the intended published effort, compute per-case cost by row, extrapolate to 60 text + 40 image, and add a margin for the Haiku test run and a possible one re-record. Present the numbers at a checkpoint before any `test` run (D-06 step 4 already requires "stop and ask"). Recommend the planner to propose **the same explicit effort for both models** so the comparison isolates the model (`medium` is Haiku 5.5's documented default and a step below Sonnet's `high`); record this as an open question for the user since it changes what the table claims. `[ASSUMED]` that a matched effort is the right comparison.
Set per-run `--max-cost-usd` and `--reserve-usd` from the measured per-case cost (Pitfall 4).
**Warning signs:** `incomplete_detail.stopped_reason: cost_cap` in a `test` summary: that run is incomplete and cannot be published as a headline.

### Pitfall 4: The runner's reserve stops a small-cap run after about one case
**What goes wrong:** The dispatch rule is `spent + assumed + max(reserve_usd, largest cost seen) > max_cost_usd → stop` and `DEFAULT_RESERVE_USD = 0.25` `[VERIFIED: runner.py:39, 675-676]`. With the live tier's US$0.25 cap and the default reserve, the second case is refused (`0.005 + 0.25 > 0.25`). A Haiku 5.5 case costs about US$0.005 (est.), so the live tier would report 1 of 20 cases and `stopped_reason: cost_cap`.
**How to avoid:** every recipe that passes a small cap must also pass `--reserve-usd` sized to one case of the model in use (for example `0.02` for Haiku 5.5; for Sonnet `test` runs size it from the measured maximum per-case cost, about 3x the mean is safe, because with concurrency 2 two cases can be in flight and overshoot is bounded by the in-flight pair). Add a recipe-level test that the live recipe passes `--reserve-usd`.

### Pitfall 5: Refused and truncated answers are never cached today
**What goes wrong:** `CachingLlmGateway.TryStore` stores only `EndTurn` or `ToolUse` `[VERIFIED: CachingLlmGateway.cs:50-55]`, so a refused/truncated case replays as `cache_miss` and leaves the denominator (D-46). Success criterion 3 needs exact replay. Also requirement LLM-05 literally says "truncated or refused responses are never cached" `[VERIFIED: REQUIREMENTS.md LLM-05]`; D-13 supersedes it, so add a note to REQUIREMENTS/DECISIONS.
**How to avoid (D-13, discretion):** bump `LlmCacheStore.EntryVersion` from `llm-cache-entry-2` to `-3` `[VERIFIED: LlmCacheStore.cs:49]` (keep reading 1 and 2). `TryStore` also stores `Refusal` and `MaxTokens` (the entry serializer already writes any stop reason and `stop_detail`, and `StopReasonFromWire` reads them back `[VERIFIED: LlmCacheStore.cs:175-176, 404-418]`). Serving rule: in `ReadOnly` serve any entry; in `ReadWrite` treat an entry whose stop reason is not `EndTurn`/`ToolUse` as a miss (the new live answer overwrites it); in `Refresh` never write an ineligible answer over an eligible entry (keeps today's "a refresh that is not end_turn keeps the previous entry", D-27). `StopSequence`/`Other` stay unstored. The recording runs (Haiku 5.5 dev, both `test` runs) must happen **after** this change ships, otherwise their refused/truncated attempts are unrecoverable.
**Tests to update:** `CachingGatewayTests.cs` and `AnthropicGatewayTests.cs` mention the old rule `[VERIFIED: grep results]`.

### Pitfall 6: Any content change in a request is a cache miss for forks (D-09)
**What goes wrong:** The key hashes model, max_tokens, `cache_document`, prompt/repair prompt versions, prompt text, schema, PDF bytes, follow-up turns (so the validator's repair feedback text) and replicate salt `[VERIFIED: LlmCacheKey.cs:80-105]`. Changing validators' messages, the repair prompt, `ExtractionSettings.MaxTokens` (16000) or `CacheDocument` (true only when `max_repairs > 0`) changes repair keys. Replay must therefore use `max_repairs = 2` exactly as recorded (a run with 0 has different initial keys, D-27).
**How to avoid:** the baseline stores the effective config and the replay command rebuilds the overrides from it; the failure message must name `max_tokens`, prompt version, schema hash and validator feedback text as the usual causes and give the re-record recipe. Document the consequence in README/AGENTS (fork PRs that change request content need a maintainer re-record).

### Pitfall 7: Layout test scans the justfile text for the test-split flag
**What goes wrong:** `_test_split_leaks(justfile)` fails on any `--allow-test-split` and any `--split` value other than `dev`, in comments too `[VERIFIED: test_repo_layout.py:28-42, 311]`.
**How to avoid:** replay selects cases from the published run's case list. The paid `test` run recipe (if the planner wants one) should accept pass-through typed arguments (for example a variadic `*flags` interpolated as `{{ flags }}`), so the literal flag exists only on the command line the user types, preserving D-49's "typed on purpose". Keep prose that names the flag out of the justfile. Add a layout assertion that the replay recipes never reference `_with-provider-key` and always unset the key variables, and update `test_dev_split_recipe_is_capped_to_the_dev_cases`-style tests to cover the new recipes.

### Pitfall 8: `ci.yml` constraints
**What goes wrong:** `ci.yml` may not contain `secrets.`, `paths:`, `pull_request_target`, or any `run:` that is not a bare `just <recipe>`; the job names `dotnet`, `python`, `contract` are required checks `[VERIFIED: test_repo_layout.py:157-177; ruleset]`.
**How to avoid:** add `- run: just replay-gate` (and `fixtures-check`/`replay-all` if wanted) to the `contract` job; put the live tier in its own file. Add a test for the live workflow (dispatch only, environment present, no `pull_request`, secrets referenced only under that environment job).

### Pitfall 9: Thinking, `max_tokens` and truncation on Haiku 5.5
**What goes wrong:** thinking counts toward `max_tokens` (16000 per attempt here) and a response can start with `thinking` blocks `[CITED: bundled skill, Haiku 5.5 section]`. The gateway maps blocks by kind and keeps `Text` from text blocks `[VERIFIED: AnthropicLlmGateway.cs:438-444 handles Thinking/RedactedThinking]`, so parsing is safe, but a long many-item invoice plus thinking could truncate, and `truncated` counts as not correct.
**How to avoid:** the probe must run at least one many-item case (the `length=many_items` slice) at the chosen effort and report output tokens and stop reason; if truncation appears, that is a finding for the effort choice, not a reason to change `MaxTokens` (key change, would also invalidate the planned fixtures' provenance relative to D-07 "dev baseline's configuration").

### Pitfall 10: Strict contract and summary tests reject additive fields
`contract.py` forbids unknown members and `test_summary_v4.py` / `test_compare.py` pin summary shapes `[VERIFIED: contract.py:4, 33; files exist]`. The D-01 additive row must be added without changing existing keys or `SUMMARY_VERSION` (D-49 precedent: additive keys, version unchanged), and `compare` must keep ignoring unknown keys (it validates specific fields; confirm with its negative tests).

### Pitfall 11: The D-01 row is one-way and must exist before any `test` result
Compute it from `summary.cases[].wrong[].path` (`recipient.name` is a path value `[VERIFIED: wrong_on_success has key "recipient.name"; compare._wrong_by_path uses entry["path"]]`): an image-row case counts as correct when `status == "success"` and every wrong path is `recipient.name`. Declare it (definition, code, tests) in a DECISIONS entry committed before the first `test` run; add the row beside, never replacing, `headline.<scope>.image`. This also needs wording care: it is a supplementary row, not a new primary metric.

### Pitfall 12: D-03 and the DECISIONS range
D-03 requires the Phase 7 holdout look to be recorded "with the Phase 6 results", before the first look at `test`. Write that DECISIONS entry in the same early plan as the image-row declaration and the US$12 cap (D-05), then extend the `docs-check` range (`D-18 ... D-49` → newest) and the three places `test_readme_drift.docs_range_drift` checks (justfile, README `just docs-check` row, AGENTS.md) `[VERIFIED: justfile docs-check, test_readme_drift.py:313-371]`.

### Pitfall 13: Live tier practicalities
Cache must be `off` for the live tier (otherwise it replays instead of measuring); the Api must not use the fixtures directory; `compare` against the Haiku 5.5 dev summary is only valid for the same manifest hash and grader version; a dispatch from a non-default ref still needs the workflow on `main` first `[CITED]`; concurrency 2 and the 300 s default timeout apply (dev run p95 latency was 125 s, max 250 s on Haiku 4.5 `[VERIFIED: summary.json latency_ms]`).

## Code Examples

### Effort on the request (shape; confirm member names at compile time)
```csharp
// Source: Anthropic .NET SDK 12.53.0 XML docs list OutputConfig.Effort and type Effort (not enumerated here)
var outputConfig = request.Effort is { } effort
    ? new OutputConfig { Format = new JsonOutputFormat { Schema = schema }, Effort = MapEffort(effort) }
    : new OutputConfig { Format = new JsonOutputFormat { Schema = schema } };
// Leave the property unset (not null) when no effort is requested, like System/Tools/CacheControl in this file.
```

### Cache key: add effort without moving old keys
```csharp
// Source: pattern from LlmCacheKey.WriteLegacy / WriteToolConversation (D-37 precedent)
// effort == null  -> legacy / tool-conversation recipe byte-for-byte (all recorded keys still match)
// effort != null  -> same members plus "effort": "<value>" and key_version "llm-cache-key-3"
```

### Gate check core (integers only)
```python
# Source: design; field names verified against summary.json of evals/results/dev-split-20261106T001800Z
def project(summary: dict) -> dict:
    return {
        "counts": summary["counts"],
        "headline": {row: {"cases": r["cases"], "correct": r["correct"]}
                     for row, r in summary["headline"]["dev"].items()},
        "fields": {f: [v["correct"], v["n"]] for f, v in summary["field_accuracy"].items()},
        "items": {k: summary["items"]["overall"][k] for k in ("matched", "predicted_rows", "true_rows")},
        "silent": {k: summary["silent_errors"]["overall"][k] for k in ("silent", "payment", "other")},
        "tags": summary["failure_tags"]["counts"],
        "cases": {c["case_id"]: c["correct"] for c in summary["cases"]},
    }
```

### Live workflow skeleton (inputs via env, secret scoped to one step)
```yaml
# Source: GitHub Actions security hardening pattern; names are the planner's
on:
  workflow_dispatch:
    inputs:
      model: { description: "Model id", default: "claude-haiku-5-5", required: true }
      max_cost_usd: { description: "Cap in USD (at most 0.25)", default: "0.25", required: true }
permissions:
  contents: read
jobs:
  live:
    runs-on: ubuntu-latest
    environment: live-eval
    steps:
      - uses: actions/checkout@v7
        with: { persist-credentials: false }
      # setup-dotnet, setup-uv, setup-just as in ci.yml
      - name: Run the live tier
        env:
          CARIMBO_ANTHROPIC_API_KEY: ${{ secrets.CARIMBO_ANTHROPIC_API_KEY }}
          LIVE_MODEL: ${{ inputs.model }}
          LIVE_MAX_COST_USD: ${{ inputs.max_cost_usd }}
        run: just live-ci
      - uses: actions/upload-artifact@v7
        if: always()
        with: { name: live-run, path: evals/runs/live-*, retention-days: 14 }
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Haiku 4.5 manual `budget_tokens` | Haiku 5.5: adaptive thinking on by default, `output_config.effort` (default `medium`), non-default sampling → 400, no prefill | Haiku 5.5 release (listed in bundled reference cached 2026-10-06) | Effort is the cost lever; the gateway already omits sampling and prefill. |
| Sonnet 5.5 cache read | $0.10/MTok (0.05x) per live pricing page | on the page fetched 2026-11-12 | `pricing.json` value `0.20` is stale. |
| Haiku flat price | Haiku 5.5 two rate cards split at 100,000 prompt tokens | Haiku 5.5 | Irrelevant at DANFE sizes; note the limit. |
| Cache stores only complete answers (D-27, D-46) | Also stores refused/truncated for replay only (D-13) | this phase | Replay reproduces the live rate exactly. |

**Deprecated/outdated:** `docs/DECISIONS.md` D-46's "limit of the free replay" paragraph (superseded by D-13); LLM-05's "never cached" wording.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | A matched explicit effort for both models (suggest `medium`) is the right comparison and fits the cap | Pitfall 3 | If the user wants each model at its vendor default (Haiku `medium`, Sonnet `high`), Sonnet's `test` run may exceed the US$12 cap; the Sonnet check will show it. |
| A2 | The prose-number anchor mechanism (`<!--fig:...-->` plus lint) is acceptable to the user for D-22 | Pattern 7 | Another marking scheme would change the drift test and the way RESULTS.md is authored. |
| A3 | `Effort` type member names / implicit conversions in SDK 12.53.0 allow a simple mapping from a string | Code Examples | Only the compile step; a small mapping switch is the fallback. |
| A4 | Putting the replay gate as a step in the `contract` job is preferable to a new job | Alternatives | A separate job would give a parallel check but needs a ruleset change. |
| A5 | A replay of all published runs (`replay-all`) in CI is affordable in time and desirable | Pattern 3 | If slow, restrict CI to the 20-case subset and run `replay-all` only on `main` or locally. |
| A6 | Thinking tokens at medium effort add less than the roughly 11% margin on the test runs | Pitfall 3 | The plan stops at the D-06 step 4 checkpoint; no money is spent past it. |
| A7 | DANFE prompts stay below 100,000 tokens so Haiku 5.5's single rate card is accurate | Pitfall 2 | Cost under-reported for a very long invoice; the dev run averaged about 17 K input-class tokens per case. |

## Open Questions

1. **Which effort for each model in the published pair?**
   - What we know: Haiku 5.5 default `medium`, Sonnet 5.5 default `high`; D-07 only says explicit, recorded, keyed. Cost is output-token dominated.
   - What's unclear: whether the table should compare vendor defaults or matched effort; the Sonnet 10-case check gives the cost evidence.
   - Recommendation: propose matched `medium`; decide at the D-06 checkpoint with measured numbers; the table states it either way.
2. **Does Haiku 5.5 pass the probe (PDF + `output_config.format` + schema within 24/16 limits, thinking behavior, truncation on many-item cases)?** Unknown until the paid probe. If it fails, D-04 says stop and ask.
3. **Which 10 dev cases for the Sonnet check?** Suggest a stratified pick of the CI subset (for example 6 text, 4 image, including one many-item and one multi-page case) so measured per-row cost is representative.
4. **Does `compare` treat unknown extra summary keys as acceptable?** Believed yes (it validates named fields); confirm with a test when adding the D-01 row.
5. **Where does the D-01 row live?** Suggest `headline.<scope>.image_excl_recipient_name` or a `supplementary` block; either is additive. Needs a name before the first `test` run.
6. **Dispatching the live tier before merge** is impossible (workflow must be on the default branch): accept post-merge UAT, or ship the workflow in an earlier small PR.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| dotnet SDK | Api build, tests | ✓ (devenv) | 10.0.400 | none needed |
| uv / Python | harness, tests | ✓ | uv 0.12.11, Python 3.12.14 | none |
| just | recipes | ✓ | 1.58.0 | none |
| gh CLI | ruleset/workflow checks | ✓ (`/run/current-system/sw/bin/gh`) | present | none |
| jq | not needed (use python) | ✗ on bare PATH | - | use Python one-liners |
| Provider key | paid steps only | ✗ not in this session's environment (presence check: 0 matching variables) | - | paid steps wait for the user (`secretspec run -- ...`) |
| Docker | Jaeger only | ✓ | present | not needed for this phase |
| GitHub environment `live-eval`, workspace key, Console spend limit | live tier | ✗ (human-created) | - | live tier cannot be dispatched until created |

**Missing dependencies with no fallback:** the provider key and the GitHub environment for the paid and live steps (human checkpoints).
**Missing with fallback:** `jq` (use Python).

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | xUnit v3 on Microsoft.Testing.Platform (.NET) ; pytest 9.1.1 (Python) |
| Config file | `global.json` (MTP runner), `python/pyproject.toml` |
| Quick run command | `devenv shell -- just py-check` ; `devenv shell -- bash -c 'cd dotnet && dotnet test --project tests/Carimbo.Llm.Tests'` |
| Full suite command | `devenv shell -- just check` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| CI-02 | replay-only Api never builds `AnthropicLlmGateway`, even with a key configured; miss → `cache_miss`; non-`read_only` override → 400 | .NET integration (WebApplicationFactory) | `cd dotnet && dotnet test --project tests/Carimbo.Api.Tests` | ❌ Wave 0 (new tests) |
| CI-02 | gate passes on matching summary; fails on cache miss, metric diff, flipped case flag, incomplete run, identity mismatch; shows exclusions | pytest unit (pure functions) | `uv run --project python pytest python/tests/test_gate.py -q` | ❌ Wave 0 |
| CI-02 | `replay-gate` recipe end to end against committed fixtures with key variables unset | recipe / e2e | `just replay-gate` | ❌ (needs Haiku 5.5 fixtures; before then a scripted-host test) |
| CI-04 | fixtures manifest hashes verify; publish refuses to overwrite; replay of a published run reproduces the score projection | pytest | `pytest python/tests/test_publish.py -q` ; `just replay <run>` | ❌ Wave 0 |
| D-13 | refused/truncated stored (entry v3); served in read_only; not served in read_write; refresh keeps eligible entry | xUnit | `dotnet test --project tests/Carimbo.Llm.Tests` (update `CachingGatewayTests`) | ✅ exists, needs updates |
| D-07 | effort in request, key (legacy keys unchanged when null), entry key_fields, eval override/echo, golden | xUnit + pytest contract | `CacheKeyTests`, `AnthropicGatewayTests`, `EvalEndpointTests`, `python/tests/test_contract_golden.py` | ✅ exist, need updates |
| EVAL-09 | `evals/reports/<run>` has exactly summary.json, summary.md, run.json, scores.csv; no `cases.jsonl` anywhere under reports | pytest layout | `pytest python/tests/test_repo_layout.py -q` | ✅ extend |
| CI-03 | live workflow: dispatch only, environment, `contents: read`, inputs via env, no split input, secrets only in that job; recipe passes `--reserve-usd` and cap ≤ 0.25 | pytest layout | `pytest python/tests/test_repo_layout.py -q` | ✅ extend |
| RES-01/02, D-22 | tables equal re-render from committed summaries; every anchored figure matches; unanchored `%`/`US$` figures fail; negative tests with drifted copies | pytest | `pytest python/tests/test_results_drift.py -q` | ❌ Wave 0 |
| D-01 | additive image row computed from `wrong[].path`, existing rows byte-identical | pytest | `pytest python/tests/test_summary_v4.py -q` (+ new cases) | ✅ extend |
| pricing | haiku-5-5 priced; sonnet cache_read 0.10; pricing version bump consistent | xUnit | `dotnet test --project tests/Carimbo.Llm.Tests` | ✅ extend |

### Sampling Rate
- **Per task commit:** the touched stack's test project (`dotnet test --project …`) or `pytest python/tests/<file> -q`.
- **Per wave merge:** `devenv shell -- just check`.
- **Phase gate:** `just check` green, `just replay-gate` green on a clean checkout with the key variables unset, then `/gsd-verify-work`.

### Wave 0 Gaps
- [ ] `dotnet/tests/Carimbo.Api.Tests/` replay-mode tests (key present, no Anthropic gateway; handler records zero requests)
- [ ] `python/tests/test_gate.py`, `test_publish.py`, `test_replay.py`, `test_results_drift.py`
- [ ] scripted-host variant so `replay-gate` logic is exercised in `just e2e` before real fixtures exist
- [ ] No new framework install needed.

## Security Domain

`security_enforcement` is enabled (absent/true), ASVS level 1, block on high.

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | yes (eval endpoint static key, GitHub environment gate) | ephemeral `CARIMBO_EVAL_API_KEY` per run (existing); required reviewer on `live-eval` |
| V3 Session Management | no | stateless |
| V4 Access Control | yes | no workflow input reaches the `test` split; replay mode rejects any non-`read_only` override; `workflow_dispatch` only |
| V5 Input Validation | yes | dispatch inputs validated in the recipe (model allow-list/regex, numeric cap clamp), overrides validated in `EvalEndpoint`, `effort` allow-list, `load_summary` size/shape checks (existing) |
| V6 Cryptography | no | SHA-256 fixture manifest only; no custom crypto |
| V7/V8 Secrets & data | yes | key only in the `live-eval` environment, scoped to one step; never printed; `secrets-check` stays in `just check`; fixtures contain only synthetic data, `msg_` provider ids and opaque thinking signatures (no key-shaped strings) |

### Known Threat Patterns

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Fork PR exfiltrates the key | Information disclosure | `pull_request` only (no `pull_request_target`), no secrets in `ci.yml` (test-enforced), key only in an environment-gated manual workflow |
| Script injection via dispatch inputs | Tampering | pass inputs through `env:`, validate in the recipe, never interpolate into `run:` |
| Workflow edited on a branch to print the secret, then dispatched | Information disclosure | required reviewer plus environment branch restriction to `main`; dedicated workspace key with Console spend limit (D-17) |
| Runaway live spend | Denial of wallet | runner cost cap with explicit reserve, Console spend limit, small default cap |
| Accidental `test`-split exposure | Tampering (holdout) | flag typed on the command line only, replay command bound to proven replay mode, layout test on the justfile |
| Crafted summary/fixture file DoS or traceback | Tampering | existing size/shape validation in `load_summary` (`MAX_SUMMARY_BYTES`); fixture reader treats malformed entries as misses `[VERIFIED: LlmCacheStore.TryRead catch list]` |
| Fixture tampering to fake a score | Tampering | per-file SHA-256 manifest checked in CI; entries keyed by request hash and re-validated by the real pipeline |

## Sources

### Primary (HIGH confidence — read or executed this session)
- Repo files: `justfile`, `.github/workflows/ci.yml`, `dotnet/src/Carimbo.Api/Program.cs`, `dotnet/src/Carimbo.Llm/{AnthropicLlmGateway.cs, LlmContracts.cs, pricing.json, Cache/*.cs}`, `dotnet/src/Carimbo.Extraction/InvoiceExtractor.cs`, `python/src/carimbo_evals/{cli.py, compare.py, summary.py, stats.py, runner.py (excerpts), contract.py (head)}`, `python/tests/{test_repo_layout.py, test_readme_drift.py (structure)}`, `docs/DECISIONS.md` D-15, D-20, D-27, D-46 to D-49, `.planning/{REQUIREMENTS.md, STATE.md, ROADMAP.md (Phase 6/7)}`, `evals/results/dev-split-20261106T001800Z/{summary.json, run.json, cases.jsonl}`, `data/dataset/manifest.json`.
- `~/.nuget/packages/anthropic/12.53.0/lib/net9.0/Anthropic.xml` (`OutputConfig.Effort`, `Effort`).
- `gh api` for `actions/upload-artifact` latest release and ruleset 26113239 rule types.
- devenv probe for tool versions.

### Secondary (MEDIUM confidence — official docs, not exercised here)
- https://platform.claude.com/docs/en/about-claude/pricing (fetched 2026-11-12): Haiku 5.5 and Sonnet 5.5 rows, long-prompt rate card, cache-hit multipliers.
- Bundled `claude-api` skill reference (cached 2026-10-06): Haiku 5.5 / Sonnet 5.5 thinking, effort defaults, tokenizer note, model ids.

### Tertiary (LOW confidence)
- Web search on `workflow_dispatch` default-branch requirement (third-party summaries of GitHub docs): treat as `[CITED]` but verify at the first post-merge dispatch.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — no new dependencies; all versions read from the repo.
- Architecture: HIGH for gate/publish/replay (built on read code); MEDIUM for Haiku 5.5 behavior under structured output and thinking until the probe runs.
- Pitfalls: HIGH for code-level ones (each tied to a read line); MEDIUM for the cost projection (assumes constant tokens).

**Research date:** 2026-11-12
**Valid until:** 2026-11-26 (model pricing and effort defaults move fast; recheck the pricing page and the Haiku 5.5 migration notes before recording `pricing_version`)
