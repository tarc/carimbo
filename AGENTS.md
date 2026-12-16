# carimbo agent instructions

This file is the single source of instructions for Claude Code and OpenCode. The root `CLAUDE.md` only imports it. Planning artifacts live under `.planning/`; `.claude/CLAUDE.md` is generated project context and is not duplicated here.

## Project

carimbo turns Brazilian electronic invoices (NF-e), received as DANFE PDFs, into strictly typed invoice records, and later into typed approve / reject / escalate decisions. It is a portfolio project that shows production rigor applied to LLM agents in a regulated fintech setting.

Core value: measured quality. A reproducible eval suite that exercises the real pipeline is the product. When a tradeoff arises, choose whatever keeps quality measurable and reproducible.

## Layout

```
dotnet/               .NET 10 solution (Carimbo.slnx)
  src/Carimbo.Domain      pure invoice records and the wire options (no dependencies)
  src/Carimbo.Decisions   decision cases, buyer policy, the labelling rule and what each tool returns
  src/Carimbo.Llm         ILlmGateway, the Anthropic adapter, pricing and cost accounting
  src/Carimbo.Extraction  extraction contract, schema projection, the repair loop
  src/Carimbo.Tools       the stateless MCP host serving the decision cases read-only
  src/Carimbo.Agent       the hand-written decision loop and its MCP client
  src/Carimbo.Api         ASP.NET Core minimal API composition root and the eval endpoint
  tests/                  xUnit v3 projects; Carimbo.ScriptedHost is the scripted-model host for e2e
  tests/Shared            test-support files linked into several test projects (not a project): Repo.cs, Leaks.cs, Scripts.cs, InProcessToolsHost.cs
  tools/SchemaExport      writes (or with --check verifies) schema/*.json
  tools/DecisionCases     writes (or with --check verifies) data/decision
  tools/LlmSpike          live gateway spike, never part of dotnet test
python/               one uv project
  src/carimbo_datagen     seeded synthetic NF-e XML + DANFE PDF generator, and image-only scan twins
  src/carimbo_evals       runner, grader, summary, tags, matching, statistics and compare for the eval endpoint
  src/carimbo_models      Pydantic models generated from the schema (never hand-edited)
  tests/                  pytest; markers e2e and live
schema/               canonical and model-facing JSON Schema exported from the Domain
data/skeleton/        committed synthetic cases (XML ground truth, PDF) and manifest.json
data/dataset/         generated Phase 4 dataset: 154 synthetic cases, XML ground truth, text-layer and image-only PDFs, manifest.json
data/decision/        generated decision cases, policy, manifest and expected labels
data/contract/        golden extraction and decision responses (generated) and the two hand-written request examples
evals/runs/           run output, git-ignored
evals/results/        committed copies of the live runs the README cites (verbatim)
evals/reports/        the published extraction and decision runs of Phases 6 and 7: summary.json, summary.md, run.json and scores.csv (no raw JSONL)
evals/fixtures/       each published run's cache entries, verbatim, and MANIFEST.json, for keyless replay
evals/gate/           ci-subset.json, the exact baseline of the PR gate
docs/                 DECISIONS.md (decision records), RESULTS.md (the results tables and failure analysis, rendered by carimbo-evals results) and docs/spikes/
.github/workflows/    ci.yml, which calls the same just recipes
.planning/            GSD planning artifacts
```

## Commands

Run from the repo root. `just check` is the one command that checks everything offline. Recipe arguments are checked by pattern before a recipe runs (`just` refuses a malformed one with exit 1 and starts nothing) and reach its shell only as quoted positional parameters, never as pasted text (D-71); `python/tests/test_justfile_args.py` guards the rule in `just py-check`.

| Recipe | Purpose |
|--------|---------|
| `just dotnet-check` | build with warnings as errors, verify formatting, run the .NET tests |
| `just py-check` | sync from the lock, ruff check and format check, pyright, pytest |
| `just schema` | export `schema/*.json` from the Domain, then regenerate the Pydantic models |
| `just schema-check` | regenerate, then fail if the committed artifacts differ (DOM-08) |
| `just datagen` | regenerate `data/skeleton` from the seed |
| `just datagen-check` | fail unless a regeneration is byte-identical to `data/skeleton` |
| `just dataset` | regenerate `data/dataset` from the quota table and the seed |
| `just dataset-check` | fail unless a regeneration is byte-identical to `data/dataset` |
| `just decision-cases` | regenerate `data/decision` from the skeleton cases and the specs in `dotnet/tools/DecisionCases` |
| `just decision-cases-check` | fail unless a regeneration is byte-identical to `data/decision` |
| `just golden` | regenerate the golden extraction and decision responses from the .NET tests; the compare-mode tests fail `just dotnet-check` when they are stale |
| `just e2e` | committed extraction cases (all 154 dataset cases on the extraction side) and decision cases over HTTP (the decision e2e starts the Tools host and the scripted Api as two processes) to a graded summary, against a scripted model |
| `just docs-check` | decision records D-18 to D-72, the spike recommendation and the schema-probe and agent-probe Result sections exist |
| `just secrets-check` | no key-shaped string in a tracked file |
| `just check` | every offline gate above |
| `just skeleton` | live paid run of the three skeleton cases, then grade (cap US$1.00 per run) |
| `just skeleton 1.00 0` | the same with repair disabled (second argument is `Extraction:MaxRepairs`, default 2) |
| `just skeleton 1.00 2 read_only` | replay the last recorded skeleton answers from `.cache/llm`: zero model calls, US$0 incurred, and no provider key needed (the Api runs in replay-only mode with both key variables unset; `CARIMBO_REPLAY_CACHE_DIR` names another directory to replay, for read_only only). The third argument is the cache mode: `read_write` default, `read_only`, `refresh`, `off`; every mode but `read_only` needs the key |
| `just spike-live` | live paid gateway spike (cap US$1.00); rewrites `docs/spikes/01-llm-gateway.md` |
| `just schema-probe` | live paid schema probe (cap US$0.25); rewrites `docs/spikes/02-schema-probe.md` |
| `just agent-probe` | live paid probe of tools plus structured output on the agent conversation (cap US$0.10); rewrites `docs/spikes/03-agent-probe.md` |
| `just decisions` | live paid run of the eight decision cases: starts the Tools host and the Api, runs `carimbo-evals decisions`, then grades (cap US$1.00 per run; second argument is the cache mode, the optional third the model id sent with every request, the optional fourth the reserve in US$, default 0.25, always passed to the runner as `--reserve-usd`) |
| `just decisions 0.20 read_write claude-haiku-5-5 0.03` | a live paid run with a small cap: the runner dispatches a case only while spent + assumed + reserve is within the cap, so a cap below the default 0.25 reserve needs a smaller reserve typed here; the recipe refuses a reserve above the cap before starting anything |
| `just decisions 1.00 read_only` | replay the last recorded decision answers from `.cache/llm`: zero model calls, US$0 incurred, and no provider key needed (replay-only Api with both key variables unset; the Tools host still runs) |
| `CARIMBO_REPLAY_CACHE_DIR=evals/fixtures/NAME just decisions 1.00 read_only MODEL` | replay a published decision run's fixtures through the recipe, keyless, with the model it was recorded with |
| `just dev-split` | live paid run of the 54 `dev` cases of `data/dataset`, then grade (cap US$2.50 per run; second argument is the cache mode) |
| `just dev-split 2.50 read_only` | replay the last recorded dev-split answers from `.cache/llm`: zero model calls, US$0 incurred, and no provider key needed (replay-only Api with both key variables unset) |
| `just model-probe` | live paid probe of `claude-haiku-5-5` on PDF plus structured output at several efforts (cap US$0.25); rewrites `docs/spikes/04-haiku-55-probe.md` |
| `just eval-run MODEL EFFORT MAX_COST RESERVE [flags]` | live paid run of `data/dataset` with the typed model, effort, cost cap and reserve (prompt `extract-003`, repair budget 2, `read_write` cache), then grade; the Phase 6 runs; trailing flags select cases and are passed as typed; `EVAL_RUN_DIR` reuses a run directory for a resume |
| `just live-ci` | the manually dispatched live tier (D-57): live paid run of the 20 CI-subset `dev` cases with the cache off, at most US$0.25 per run (`LIVE_MODEL` `claude-haiku-5-5` only, D-63; `LIVE_MAX_COST_USD` up to 0.25, both validated before the key is read), then grade and compare with the published Haiku 5.5 dev run; report only, fails on a cost-cap stop, harness errors, infrastructure failures, a grading failure or a missing summary, never on scores; GitHub dispatches it as the `Live eval` workflow |
| `just replay REPORT` | keyless replay of the published run `evals/reports/REPORT` from `evals/fixtures/REPORT` on the Api in replay mode, then the score check against the published summary; no provider key is needed or read. A decision report (summary version `decision-summary-1`) is replayed over `data/decision` and also starts the Tools host on 127.0.0.1:5090 behind the Api |
| `just count-misses REPORT` | keyless: re-send the graded cases of `evals/reports/REPORT` with the access-key barcode on and `read_only` to the replay-mode Api and print one line of counts (cases, cases with a cache miss, first-miss attempt counts, new attempts at most); no grade, no case id, nothing written under `evals/` (D-67) |
| `just replay-all` | keyless replay of every published run under `evals/reports`: one result line per run, a final count, non-zero if any did not match (not a CI step, D-55) |
| `just replay-gate` | the CI gate, keyless: replay the CI subset from the fixtures named by `evals/gate/ci-subset.json` and fail unless every counted score equals that baseline; a cache miss, an incomplete replay or an improvement fails too, and there is no waiver |
| `just replay-gate update` | rewrite the baseline's metrics from that replay after an intended change; the file is committed in the same PR |

`docker compose up -d` starts the local trace viewer (Jaeger, UI http://localhost:16686, loopback only).

Raw commands behind the two per-stack recipes:

- .NET: `dotnet build dotnet/Carimbo.slnx -warnaserror`, `dotnet format dotnet/Carimbo.slnx --verify-no-changes`, `cd dotnet && dotnet test`
- Python: `uv sync --project python --locked`, then `uv run --project python ruff check python`, `ruff format --check python`, `pyright -p python` and `pytest python/tests -q`

`carimbo-evals compare --first A --second B` reads two summary.json files and prints which cases regressed, worsened, improved or changed status; it exits 0 when it ran and 2 on a refusal (different dataset manifest, grader version or tolerance, a decision or old summary, a malformed file), with no override. `carimbo-evals grade --run RUN --cases CASES --out DIR` regrades a stored run into a new directory; a directory under `evals/results` that holds a summary.json is never rewritten.

`carimbo-evals publish --run RUN --name NAME` copies a graded run into `evals/reports/NAME` and its cache entries into `evals/fixtures/NAME` and refuses an existing name. `carimbo-evals replay --report evals/reports/NAME` re-sends the published cases to a host that answers `replay` on `GET /eval/mode` and compares the integer score projection (exit 0 match, 1 differences, 2 refusal, 4 harness errors); `replay --baseline evals/gate/ci-subset.json` replays the baseline's cases instead. A report graded before Phase 7 has no `access_key_barcodes` entry in its summary config, so it replays with `overrides.access_key_barcode` false (D-64); `carimbo-evals count-misses --report evals/reports/NAME` sends the same cases with the barcode on to the same kind of host and prints only counts, how many cases the new pipeline would re-ask and at which attempt (exit 0 counted, 2 refusal, 4 harness errors), and keeps no record (D-67). `carimbo-evals gate init|check|update` writes, checks and updates `evals/gate/ci-subset.json` (`gate-baseline-1`): `init` takes a published report and its fixtures and leaves the metrics null, `update` fills them from a complete replay summary, and `check` exits 0 only when the replay equals the baseline in identity, case set and every integer metric, 1 on any difference (printed with the baseline and actual values) and 2 on a missing, foreign or metric-less baseline; each prints `gate: declared exclusions: N` first and none has an option that waives, skips or loosens a check. `carimbo-evals results --write|--check` renders and verifies the marked tables of the results documents.

`carimbo-evals run` refuses (exit 2) any selection that holds a `test`-split case unless `--allow-test-split` is passed; running the test split is a human decision (D-48, D-49), no justfile recipe passes the flag, and `python/tests/test_e2e_full_dataset.py` does only because its scripted model produces no model output. Every command that takes `--base-url` (`run`, `replay`, `count-misses`, `decisions`) refuses (exit 2) plain http to any host other than 127.0.0.1, ::1 or localhost, before the eval key is read and without printing the value, with no override (D-71).

The root `global.json` pins the SDK and opts into Microsoft.Testing.Platform. The e2e and live pytest markers are deselected by default; `-m e2e` selects the former.

## Conventions

- English for code, docs and commit messages. Pin exact versions; no floating ranges.
- Wire format: snake_case names, string enums, and money as strings matching `^-?[0-9]+\.[0-9]{2}$`.
- The Domain stays pure (no package dependencies). One `Wire.Options` drives both schema export and parsing of model output.
- Generated files are never hand-edited: `schema/*.json`, `python/src/carimbo_models/generated.py`, `python/src/carimbo_models/decision_generated.py`, `data/skeleton/*`, `data/dataset/*`, `data/decision/*`, `data/contract/eval-responses/*` and `data/contract/decision-responses/*`. Regenerate with `just schema` (both model files), `just datagen`, `just dataset`, `just decision-cases` and `just golden` (both response sets). `data/contract/eval-request.json` and `data/contract/decision-request.json` are the hand-written files there.
- xUnit v3 on Microsoft.Testing.Platform. pytest markers `e2e` and `live`. LF line endings, per `.editorconfig`.
- All data is synthetic (DECISIONS D-14). Never add real taxpayer data.
- Model output is not reproducible run to run (no temperature control on the current models); the response cache and replay fixtures are the reproducibility mechanism.

## Secrets and live calls

- The provider key is read from `CARIMBO_ANTHROPIC_API_KEY`, then `ANTHROPIC_API_KEY` (D-10). It is optional: without it, everything except the live recipes runs against the fake model client.
- Dev procedure with secretspec (optional; exporting the variable works too): run `secretspec config global init` once per machine, then `secretspec set CARIMBO_ANTHROPIC_API_KEY` at the prompt (never with the value as an argument), then `secretspec run -- claude --continue` (or `secretspec run -- opencode`), because an agent session sees only the variables present at launch.
- An agent that invokes secretspec itself must pass `--reason` or set `SECRETSPEC_REASON`; the live recipes already do.
- Never print, log, echo or commit a key. Agents check presence only, never the value.
- The replay recipes (`just replay`, `just replay-all`, `just replay-gate`) and the `read_only` modes of `just skeleton`, `just dev-split` and `just decisions` never need or read a provider key (D-12): they start the Api in replay mode over committed fixtures with both key variables unset, refuse unless it logs `model gateway: replay-only`, and never go through secretspec (D-53).
- An interrupted (Ctrl-C, exit 130) or crashed (exit 70) live probe prints its spend, writes what it had to `evals/runs/probes/<probe>-<utc>.md` (git-ignored) and exits non-zero; it never rewrites its spike doc (D-72).
- Live paid steps run only through `just spike-live`, `just schema-probe`, `just agent-probe`, `just model-probe`, `just skeleton`, `just decisions`, `just dev-split`, `just eval-run` and `just live-ci`, with caps of US$1.00 per run (US$0.25 for the schema probe and the model probe, US$0.10 for the agent probe, US$2.50 for the dev split, and for `just eval-run` the cap and reserve typed on the command line) and US$5 per phase. Phase 6 instead has a one-time US$12 cap across all its paid steps, and each Phase 6 paid step takes a per-step cap decided at its approval checkpoint within that total, in place of the US$1.00 per-run default; the run order and the per-step check are in D-50. Phase 7 paid steps (the dev re-run, the decision run, the two test looks and the optional repair-0 run, D-67) each take a per-step cap decided at their approval checkpoint within the US$5 phase cap, with a stop-and-ask if the sum would pass it (CONTEXT D-10). PR CI uses no provider key. The manually dispatched live tier (`just live-ci`, at most US$0.25 per run, workflow `.github/workflows/live-eval.yml`) reads a dedicated workspace key from the GitHub environment `live-eval` only (D-57): the environment has a required reviewer and deployment branches limited to `main`, and the dispatch inputs reach the recipe through `env`, never a `run:` line.

## What not to use

- `JsonSerializerDefaults.Web` for schema export: it turns every number into a string-or-number union. Use explicit options.
- Forced `tool_choice`, assistant prefill, `Temperature`/`TopP`: 400 on the current models. Use structured outputs; omit sampling options.
- Polly or `Http.Resilience` on top of the SDK retries: double retries. One retry owner (D-21).
- `UseDistributedCache` as the response cache: the key must be ours (D-19).
- `ZXing.Net.Bindings.SkiaSharp` next to `PDFtoImage`: SkiaSharp native version clash. Use `ZXingCpp`.
- Alpine-based .NET images: the PDFium and Skia natives are glibc builds.
- `FluentAssertions` 8.x (commercial license): use xUnit `Assert`.
- Pillow `save(format="PDF")` for datasets (not reproducible), text-layer PDFs for degraded scans, `httpx` 0.28.1 (use `httpx2`), Swashbuckle, .NET Aspire as orchestrator, `pyzbar`.

## Branching and pull requests

- `main` changes only through pull requests. Nothing is pushed to `main` directly.
- Every phase runs on its own branch, `gsd/phase-{phase}-{slug}` (for example `gsd/phase-04-synthetic-dataset`), from `git.phase_branch_template` in `.planning/config.json`, where `git.branching_strategy` is `phase`. Create it from `origin/main` before the phase's first commit, the discuss-phase context commit: `git fetch origin main`, then `git switch --no-track -c gsd/phase-04-synthetic-dataset origin/main`. GSD creates the branch itself only when execute-phase starts, also from `origin/main`, so context, research and plan commits made on `main` before then would be stranded there. execute-phase reuses an existing local branch of that name.
- Quick tasks run on `gsd/quick-{num}-{slug}` (`git.quick_branch_template`), which the quick workflow forks from `origin/main`. A standalone docs change may use `docs/<slug>`.
- A phase ships with `/gsd-ship` as a pull request into `main`, merged with a merge commit once CI is green. No squash merge and no rebase merge.
- After a merge, rebase every branch still in flight onto `origin/main`.
- Before `/gsd-ship`, README.md reflects the completed phase: its Status row reads `Complete (YYYY-MM-DD)` with the completion date from the ROADMAP progress table, its Verification and UAT section has a `- Phase N:` bullet that links the phase's `*-VERIFICATION.md`, results and spend cite only committed, measured files (run directories under `evals/results/` or `evals/reports/`), and decision-record ranges reach the newest D-id.
- `python/tests/test_readme_drift.py` runs in `just py-check`, so `just check` and CI fail until the mechanical parts hold: the Status rows against the ROADMAP, the verification links, the `just docs-check` range in README.md, this file and the justfile, and the links to `evals/results/` and `evals/reports/` (every committed run directory under either must be linked from README.md, and every such link must exist). The ROADMAP marks a phase Complete only after its verification, so the Status row and the verification bullet are written then, on the phase branch, before `/gsd-ship`.
- The last plan of every phase carries the README task for the narrative parts (what works today, results, spend, what is not measured yet). Plan checkers flag a phase plan set whose last plan lacks it.

## Planning

GSD artifacts live under `.planning/`. Decisions are recorded in `docs/DECISIONS.md`, as superseding entries rather than rewrites.
