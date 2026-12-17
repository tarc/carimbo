# carimbo

*invoice-agent: LLM-powered processing of Brazilian NF-e invoices, built with production discipline*

## What This Is

carimbo turns Brazilian electronic invoices (NF-e), received as DANFE PDFs, into strictly typed invoice records, and later into typed approve / reject / escalate decisions. It is a portfolio project. It shows a payments engineer applying production rigor to LLM agents in a regulated fintech setting, and backs that with evidence: structured outputs, deterministic validators, a reproducible eval suite, durable execution, idempotency, tracing and cost attribution.

The audience is reviewers hiring for senior AI platform roles (e.g. an "Operational AI / Agents Platform" team). They should be able to clone the repo, start local services with one command, process a sample invoice, run the eval suite and read measured results.

## Core Value

**Measured quality.** A reproducible eval suite that exercises the real pipeline, compares runs, gates CI on regressions and publishes a results table. The evidence is the product. When tradeoffs arise, choose whatever keeps quality measurable and reproducible.

## Current Milestone: v1.1 Review debt

**Goal:** Settle every open review finding carried over from v1.0 without moving any measured evidence.

**Target features:**
- The 11 carried-over review warnings: grader schema leniency (Phase 1 WR-06); totals-label assertions that cannot fail, the recipient-name rule on names with ` - `, cost-cap reserve on unanswered infrastructure failures, the undisposed inner gateway (Phase 2 WR-01, WR-02, WR-04, WR-05); the OTLP exporter switch, the compose loopback test, the replay pricing-version label (Phase 3 WR-02, WR-03, WR-04); the text-equals-XML proof, the `cli.py` lazy-import docstring, inherited twin `barcode_unreadable` tags (Phase 4 WR-02, WR-03, WR-04)
- The 46 carried-over info findings of Phases 1 to 4 and 3.1
- Every finding ends fixed, or closed as won't-fix with a written reason in its review ledger; all 16 todos completed, every ledger at `open: 0`

**Key context:** evidence frozen — dataset-001, prompt extract-003, the published runs and the gate baseline stay byte-identical, and no paid model calls; where a finding has several fix routes, take the one that keeps the evidence (Phase 2 WR-02 via a datagen name constraint and an assert, not a prompt rewording). Phase directories stay under `.planning/phases/`, where the review ledgers live; phases continue from 8.

## Requirements

### Validated

- ✓ .NET solution and Python project scaffolded in one repo; both build and test in GitHub Actions CI — v1.0, Phase 1 (UAT: PR #2 CI green; fresh clone `just check` exit 0 with devenv and without Nix)
- ✓ Repo works out of the box under both Claude Code and OpenCode — v1.0, Phase 1 (UAT: both answered `just check` from AGENTS.md)
- ✓ Deterministic validators (CNPJ check digits, access-key check digit, access key vs extracted fields, line items vs totals, tax consistency, date plausibility) return structured errors, with unit tests over known-valid and known-invalid inputs — v1.0, Phase 2 (shared cross-stack vector file; validators total, never throw, including on null list elements)
- ✓ Extraction returns a schema-valid `Invoice` or a typed failure, with a bounded validate-and-repair loop — v1.0, Phase 2 (MaxRepairs 0..5, default 2; nulls and non-exact enums are schema_invalid, D-25)
- ✓ Synchronous eval endpoint returns result, validator outcomes, attempts, tokens, cost, latency and trace ID — v1.0, Phase 2 (eval contract 2; typed failures are HTTP 200 with every paid attempt)
- ✓ LLM gateway with retries, token and cost accounting, an OpenTelemetry span per call, and a request-hash response cache (dev/eval only) — v1.0, Phase 3 (one retry owner, SDK MaxRetries 2; read_only replay makes zero model calls and reports original cost; costed `chat <model>` spans in local Jaeger, repair calls labelled; UAT: free replay traced in Jaeger)
- ✓ Thin agent slice: a read-only, stateless MCP `Tools` host over the decision cases, the hand-written loop ending in a typed `Decision`, escalation on tool failure, step-budget exhaustion and non-success extraction, eight synthetic decision cases graded offline, scripted e2e with no key, and a capped live run — v1.0, Phase 3.1 (live claude-haiku-4-5: 7/8 decisions, 4/4 causes, 8/8 citations, US$0.0621; read_only replay 16/16 cache hits at US$0)
- ✓ Seeded, reproducible synthetic dataset generator producing paired `{case}.xml` ground truth and `{case}.pdf` DANFE, with a Code 128 barcode of the access key — v1.0, Phases 1 and 4 (dataset-001 from seed 20261022; `just dataset-check` regenerates it byte for byte with or without `SOURCE_DATE_EPOCH`, D-41; UAT: CI run 40950655793 green on the GitHub runner, dataset-check 63 s)
- ✓ At least 150 cases: single and multi-page, many line items, several tax regimes, degraded scans (rotation, blur, low DPI), barcode-unreadable variants; ground truth validates against the exported schema — v1.0, Phase 4 (154 cases: 90 text-layer bases and 64 image-only twins, 44 barcode-unreadable, 20 two-page, 40 alphanumeric issuer CNPJs; .NET validator and JSON Schema gate over every case in CI; 19,562,414 bytes committed; UAT: blur severe at sigma 1.8 transcribed without a misread, D-41)
- ✓ Graders: schema validity, exact match (IDs, CNPJ, access key), numeric tolerance (amounts, taxes), line-item matching, with self-tests over all 154 cases — v1.0, Phase 5 (grader-003, tolerance 0.00 by default, optimal row matching, D-42)
- ✓ Run summary with per-field and per-slice accuracy, Wilson intervals on distinct invoices, silent-error rate and failure tags — v1.0, Phase 5 (failure-tags-1 frozen by D-48 before any `test` run; one capped live dev run, 51 of 54 cases, US$2.30699480)
- ✓ `compare` lists per-field deltas and regressed cases between two runs, with an exact McNemar verdict, and refuses runs that are not comparable — v1.0, Phase 5 (D-45)
- ✓ CI replays a small eval subset on every PR, fork PRs included, with no secrets, and fails on any regression — v1.0, Phase 6 (an exact baseline over 20 dev cases from committed fixtures, D-55, in place of per-grader thresholds; UAT: PR #12 CI run 46319733360 `gate: OK: 20 cases equal gate-baseline-1`), plus a dispatch-only live tier capped at US$0.25 (D-57, D-63; UAT runs 46321129041 stopped at its US$0.01 cap with exit 3, 46321908752 completed 20 cases for US$0.10776439)
- ✓ First results table comparing two models — v1.0, Phase 6 (Haiku 5.5 and Sonnet 5.5 on the 100-case `test` split, with intervals, cost per correct invoice, p95 latency, an exact McNemar verdict and a failure analysis in docs/RESULTS.md; every published run replays keylessly, D-56, D-60)
- ✓ Barcode-first access key: the Code 128 barcode is decoded in .NET at intake (PDFtoImage and ZXingCpp, 220 then 300 DPI), replaces the model's key when it is a valid key, and every case records where its key came from (`key_source`: `barcode_agreed`, `barcode_corrected`, `model_fallback`) — v1.0, Phase 7, DGEN-01 (D-64; a null result on correct invoices: it corrected 2 Haiku 5.5 and 8 Sonnet 5.5 test keys, shows in attempts used and not in the grades, and replays on the PR gate)
- ✓ The agent guard never approves an invoice whose extracted recipient differs from the buyer — v1.0, Phase 7, AGT-07 (D-65; the override is shown by the scripted e2e and the golden response for dc-004, not by the live run, because the live model rejected dc-004 itself; a recipient misread as exactly the buyer's id passes, stated as a limit)
- ✓ Repair measured as first pass against final on the same answers, with a repair-damage count — v1.0, Phase 7, MEAS-01 (D-66; Haiku 5.5 dev: 30 of 54 correct at first pass, 32 of 54 at the end, 2 fixed and 1 damaged; the literal repair-0 run is an independent sample, compare inconclusive)
- ✓ The 11 carried-over review warnings (Phase 1 WR-06; Phase 2 WR-01, WR-02, WR-04, WR-05; Phase 3 WR-02, WR-03, WR-04; Phase 4 WR-02, WR-03, WR-04) each end fixed, or closed as won't-fix with a written reason in their review ledger — v1.1, Phases 8 to 11 (complete 2026-12-16; 57 carried findings: 56 fixed, 1 closed won't-fix, Phase 4 IN-04; D-69 to D-72)
- ✓ The 46 carried-over info findings (Phase 1 IN-01..09, Phase 2 IN-01..08, Phase 3 IN-01..03, Phase 3.1 IN-01..18, Phase 4 IN-01..08) each end fixed, or closed as won't-fix with a written reason — v1.1, Phases 8 to 11 (complete 2026-12-16; 57 carried findings: 56 fixed, 1 closed won't-fix, Phase 4 IN-04; D-69 to D-72)
- ✓ The frozen evidence stays byte-identical through every fix: dataset-001, prompt extract-003, every published run under `evals/` and the gate baseline; no paid model calls — v1.1, Phases 8 to 11 (complete 2026-12-16; 57 carried findings: 56 fixed, 1 closed won't-fix, Phase 4 IN-04; D-69 to D-72)
- ✓ All 16 todos move to `.planning/todos/completed/`, and every review ledger of Phases 1 to 4 and 3.1 reads `open: 0` — v1.1, Phases 8 to 11 (complete 2026-12-16; 57 carried findings: 56 fixed, 1 closed won't-fix, Phase 4 IN-04; D-69 to D-72)

### Active

Current milestone: **v1.1 Review debt** (see Current Milestone below). Requirements with REQ-IDs live in `.planning/REQUIREMENTS.md`. All four v1.1 requirements are validated (listed above); the milestone awaits shipping and `/gsd-complete-milestone`.

Progress after Phase 8 (complete 2026-12-11): 4 of the 11 warnings (Phase 1 WR-06, Phase 2 WR-01, Phase 3 WR-03, Phase 4 WR-02) and the 8 Phase 2 info findings are fixed; 5 of the 16 todos are completed; ledgers read open 9 / 3 / 5 / 10 for Phases 1 to 4; the frozen evidence is unchanged (`regrade: runs=14 cases=682 published_diff=3 old_diff=0`, the three pre-existing in the Phase 1 run `skeleton-20261008T001300Z`, D-69). Phase 8's own code review found 3 warnings and 8 info findings over three rounds, all 11 fixed (`08-REVIEW-DISPOSITION.md`, open 0). UAT found one gap, G-08-1 (the README Phase 8 opening named no difference from .NET), closed by plan 08-10 and passed on re-test.

Progress after Phase 9 (complete 2026-12-14): 7 of the 11 warnings are fixed (Phase 2 WR-02 and Phase 4 WR-03 and WR-04 added), and the 8 Phase 4 info findings are settled: IN-01, IN-02, IN-03, IN-05 and IN-08 fixed, IN-06 and IN-07 closed by notes in D-70, IN-04 closed won't-fix because capping the discount would change dataset-001; 9 of the 16 todos are completed (7 pending); ledgers read open 9 / 2 / 5 / 0 for Phases 1 to 4; `just datagen-check` and `just dataset-check` regenerate `data/skeleton` and `data/dataset` byte for byte and the frozen paths equal `v1.0`. Phase 9's own code review found 1 warning and 4 info findings over two rounds, all 5 fixed (`09-REVIEW-DISPOSITION.md`, open 0). UAT found one gap, G-09-1 (D-70 and the README counted 8 rendering and severity slices as "twin renderings", and the README Phase 4 bullet called IN-06 and IN-07 fixed), closed by plan 09-07 and passed on re-test.

Progress after Phase 10 (complete 2026-12-15): all 11 warnings are fixed (Phase 2 WR-04 and WR-05 and Phase 3 WR-02 and WR-04 added), and the Phase 1 IN-01 to IN-09 and Phase 3 IN-01 to IN-03 info findings are settled; 15 of the 16 todos are completed (1 pending, the Phase 3.1 info findings for Phase 11); ledgers read open 0 / 0 / 0 / 0 for Phases 1 to 4; `just replay-all` matches all 8 published runs, `just replay-gate` matches 20 of 20 cases and the frozen paths equal `v1.0`; no model was called (D-71). Phase 10's own code review found 2 warnings and 2 info findings, all open at completion (`10-REVIEW-DISPOSITION.md`): WR-01 (a run started without `--cases` records an absolute `cases_dir` in `run.json`), WR-02 (no `timeout-minutes` on the three `ci.yml` jobs), IN-01 and IN-02. No UAT has been run yet.

Progress after Phase 11 (complete 2026-12-16): the 18 Phase 3.1 info findings are settled (D-72), so all 11 warnings and all 46 info findings are settled: 56 of the 57 fixed and 1 closed won't-fix (Phase 4 IN-04); all 16 todos are completed; the ledgers read open 0 for Phases 1, 2, 3, 3.1 and 4; `just replay-all` matches all 8 published runs, `just replay-gate` matches 20 of 20 cases, the frozen paths and `docs/spikes` equal `v1.0`, and no `live-eval.yml` run was created after the `v1.0` tag; no model was called in Phases 8 to 11. Phase 11's own code review ran four rounds and found 0 critical issues, 5 warnings and 8 info findings, all 13 fixed (WR-01 to WR-05, IN-01 to IN-08; D-73 supersedes three D-72 sentences; round 4's IN-08 made the README Phase 11 bullet cite the report commit of every round), so `11-REVIEW-DISPOSITION.md` reads open 0 of 13. Re-verification after the IN-08 fix passed 4/4 on 2026-12-17 (`just check`, `just replay-all` and `just replay-gate` green; 27 threats closed, 0 open; 25 tasks with automated checks, 0 gaps). No UAT has been run yet.

### Out of Scope

- Real customer or personal data — all data is synthetic (D-14)
- Real payments, ERP or SEFAZ integration — side effects are simulated and recorded
- UI beyond a demo (API + CLI + reports) — not what the project demonstrates
- Multi-tenant auth — a single static API key is enough
- Model fine-tuning — not part of the thesis
- Agent frameworks (Microsoft Agent Framework, Semantic Kernel agents) — they hide the loop being demonstrated (D-08)
- Webhooks for intake — clients poll (D-13)
- The brief's Milestone 2 "The agent" (Postgres reference data and its tools: vendor lookup, PO match, duplicate and near-duplicate checks, categorization; decision evals at scale; calibrated LLM-as-judge) — deferred past v1.1, which settles review debt only
- Milestone 3 (Temporal, async intake, idempotency, full observability and publication) — a later milestone via `/gsd-new-milestone`
- In v1.1, any fix that would move frozen evidence (a new prompt or repair-prompt version, dataset bytes, published reports, the gate baseline) or need a paid model call — the finding is closed as won't-fix with that reason instead

## Context

- **Author background:** low-latency backend systems, payments (PIX) and market data. .NET is the strongest stack. The project should read as "a payments engineer applying production discipline to LLM agents".
- **Why NF-e:** the official XML gives free, exact ground truth for the DANFE PDF, and the 44-digit access key gives a natural business identifier for idempotency.
- **Language split:** .NET for the production pipeline (domain, validators, LLM gateway, extraction, later agent, MCP, Temporal, API); Python for datagen, evals and reports. Python never reimplements pipeline logic and calls the .NET service over HTTP.
- **Components as built in v1.0:** .NET `Domain`, `Decisions`, `Llm`, `Extraction`, `Validation`, `GroundTruth`, `Tools`, `Agent`, `Api`; Python `carimbo_datagen`, `carimbo_evals`, `carimbo_models` (generated). `Workflows` (Temporal) is Milestone 3.
- **Source documents:** `docs/PROJECT-BRIEF.md` (full brief, all three milestones) and `docs/DECISIONS.md` (D-01..D-69). Consult `DECISIONS.md` in every discuss phase.
- **Open questions settled in v1.0:** docker compose for local services with devenv for the toolchain (not Aspire); the direct Anthropic SDK behind `ILlmGateway` (D-21); BrazilFiscalReport for the DANFE and ZXingCpp for the barcode (D-64); Haiku 5.5 against Sonnet 5.5 as the first pair (D-50); a 20-case CI subset gated by an exact baseline, not thresholds (D-55).

## Current State

- **Shipped:** v1.0 "Extraction, measured" on 2026-12-03 — 8 phases (1, 2, 3, 3.1, 4, 5, 6, 7), 114 plans, 16 merged pull requests, 2026-10-03 to 2026-12-03.
- **Code:** about 31.7k lines of C# in 102 files and 35.8k lines of Python in 80 files (generated models excluded); 154 committed synthetic dataset cases and eight decision cases.
- **Evidence:** two-model results on the 100-case `test` split in `docs/RESULTS.md`; every published run replays keylessly (`just replay-all`); every PR replays the CI subset against `evals/gate/ci-subset.json`.
- **Known debt:** 16 todos capturing the still-open review findings of Phases 1 to 4 and 3.1 (warnings and cosmetic info), deferred at the v1.0 close. The close was an override close: no milestone audit was run, and the GSD tool reads every phase's verification as stale because later commits changed files it covered (each `*-VERIFICATION.md` says `passed`).

## Constraints

- **Tech stack:** .NET 10 (LTS), Python 3.12+, ASP.NET Core minimal APIs, PostgreSQL, OpenTelemetry with a local viewer (e.g. Jaeger), xUnit; Python uses uv, ruff, pyright or mypy, pytest, typer, pandas — decided in the brief
- **Model provider:** Anthropic models, comparing at least two — decided
- **Needs research before planning:** .NET model SDK, `ModelContextProtocol` C# SDK, JSON Schema to Pydantic codegen, DANFE rendering and barcode libraries — these ecosystems move fast; verify against current docs
- **Dev environment:** NixOS-WSL with project-specific devenv; must also work for an external reviewer
- **Agent runtimes:** Claude Code and OpenCode, both supported
- **Budget:** modest API spend — response cache mandatory for dev and eval reruns; CI uses a small dataset subset
- **Language:** English for code, docs and commit messages
- **Timeline:** no hard deadline; size phases for quality

## Key Decisions

Locked decisions from `docs/DECISIONS.md`. A planner must not reverse one without raising it explicitly; record changes as new superseding entries there.

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| D-01 .NET pipeline, Python evals and data | Author's strongest stack for production; Python's data tooling for analysis | ✓ Good — v1.0 (pipeline in .NET, datagen and evals in Python) |
| D-02 Evals call the real pipeline over HTTP (sync eval endpoint) | Eval results must describe production code | ✓ Good — v1.0 (eval contracts 1 to 4, decision-1 and decision-2) |
| D-03 C# records are the schema source of truth; JSON Schema exported, Python generated, CI checks staleness | One schema for model contract, validation and ground truth | ✓ Good — v1.0 (refined by D-18; schema-check gate in CI) |
| D-04 Domain layer is pure | No I/O, model calls or framework deps in `Domain` | ✓ Good — v1.0 (Carimbo.Domain has no package dependencies) |
| D-05 Deterministic before probabilistic | Hard guarantees for regulated finance; free graders | ✓ Good — v1.0 (validators in Phase 2, barcode-first key in Phase 7, D-64) |
| D-06 Structured validator errors; bounded repair loop (default 2) | Good repair prompts and eval data; bounded cost | ✓ Good — v1.0 (D-23; repair measured in Phase 7, D-66) |
| D-07 LLM gateway with request-hash cache (dev/eval only) | Near-free eval reruns; central cost accounting | ✓ Good — v1.0 (refined by D-19, D-27, D-37) |
| D-08 Hand-written agent loop (Phase 3.1 slice per D-26; full in M2) | Small, testable, explainable | ✓ Implemented in Phase 3.1 (AgentRunner; full loop in M2) |
| D-09 The agent decides, the workflow acts; MCP tools read-only (Phase 3.1 slice per D-26; acting on decisions in M3) | Side effects outside the non-deterministic component | ✓ Implemented in Phase 3.1 (read-only tools; non-read-only servers refused; acting on decisions in M3) |
| D-10 Uncertainty escalates (Phase 3.1 slice per D-26; near-duplicates in M2) | False approvals and rejections cost more than review | ✓ Implemented in Phase 3.1 (tool failure, step budget and status guard escalate; near-duplicates in M2) |
| D-11 Temporal: deterministic workflows, everything else an activity (M3) | Replay requires determinism | — Pending |
| D-12 Idempotency in three layers plus side-effect keys (M3) | Each layer catches a different duplicate | — Pending |
| D-13 Async intake, 202 + polling (M3) | Simple, standard | — Pending |
| D-14 Synthetic data only, seeded and versioned | No real data, reproducible | ✓ Implemented in Phase 4 (dataset-001, D-40 and D-41) |
| D-15 JSONL per case + committed summaries; CI subset gating | Visible quality history in git | ✓ Good — v1.0 (refined by D-20 and D-55) |
| D-16 LLM-as-judge calibrated against human labels (M2) | Unvalidated judge is an unmeasured metric | — Pending |
| D-17 OpenTelemetry end to end; spans carry tokens and cost | Per-invoice traceability and cost | ✓ Partial — v1.0 (model-call spans in Phase 3, D-31; end to end is Milestone 3) |
| v1 roadmap covers Milestone 1 only | Keep the first milestone focused on measured extraction | ✓ Good — v1.0 shipped with Milestone 1 plus the D-26 agent slice and Phase 7 |
| D-18 Canonical schema, model-facing projection and generated models (refines D-03) | Model-facing schema must fit structured-output limits; Python models are generated, never hand-written | ✓ Implemented in Phase 1 (schema-check gate) |
| D-19 Request-hash cache keys, modes and reporting (refines D-07) | The cache is the reproducibility mechanism, since current models take no temperature | ✓ Implemented in Phase 3 (superseded in detail by D-27) |
| D-20 Committed per-case scores and replay fixtures (refines D-15) | Quality history visible in git and replayable offline | ✓ Implemented in Phase 6 (published reports and fixtures, D-53, D-56) |
| D-21 Direct Anthropic SDK behind ILlmGateway; MaxRetries 0 in Phase 1, Phase 3 owns the single retry policy | Live spike: the IChatClient path lost usage and stop details | ✓ Implemented in Phase 1 (spike spend US$0.26 of US$5) |
| D-22 Invoice v2: the full DANFE-visible invoice is the extraction target | Measure extraction of everything a reviewer sees, not a subset | ✓ Implemented in Phase 2 |
| D-23 Validation findings and bounded repair; feedback discloses expected values only for arithmetic and date rules | Repair must not invite fabrication of identifiers | ✓ Implemented in Phase 2 (live Haiku 4.5 skeleton runs repaired 0 cases) |
| D-24 Eval contract 2 | validation_failed candidates are graded; caught failures counted apart from success | ✓ Implemented in Phase 2 |
| D-25 NULL_VALUE, null-element rejection and exact-name enums (refines D-23) | "Success means schema-valid" must hold for nulls and enums too | ✓ Implemented in Phase 2 (gap closure 02-11, 02-12) |
| D-26 Thin agent slice in Milestone 1 as Phase 3.1, after Phase 3; Phases 4–6 scoped down when each is discussed | Agents-platform reviewers need to see an agent act with tools; a thin measured slice shows more than scale-up | ✓ Implemented in Phase 3.1 |
| D-27 Response cache key, entry format and modes, on by default in Development and Eval (refines D-19) | Replay is the reproducibility mechanism; the key must cover everything that changes the answer | ✓ Implemented in Phase 3 |
| D-28 One retry owner: the SDK, MaxRetries 2 (refines D-21) | Stacked retries multiply paid attempts | ✓ Implemented in Phase 3 |
| D-29 Eval contract 3: per-request overrides, cache block, incurred cost (refines D-24) | Experiments without redeploys; replay never mistaken for spend | ✓ Implemented in Phase 3 |
| D-30 Prompt catalog (EXT-05) | Prompt version in the cache key and result metadata | ✓ Implemented in Phase 3 |
| D-31 Model-call spans and the local trace viewer (refines D-17) | Trace any case to its costed model calls, with no content on spans | ✓ Implemented in Phase 3 |
| D-32 Golden eval-response fixtures (API-04) | Cross-stack contract test from .NET-emitted responses | ✓ Implemented in Phase 3 |
| D-33 Repair prompt version on model-call spans (refines D-31) | Tell a repair call from the first call in the trace viewer | ✓ Implemented in Phase 3 |
| D-34 Decision cases and labelling rule `decision-labels-1` | Labels come from a deterministic rule, never shown to the agent | ✓ Implemented in Phase 3.1 (eight cases dc-001..dc-008) |
| D-35 Tools host and agent loop: tool failure and step-budget exhaustion are code decisions; model failures are typed failures | The code, not the model, owns escalation on infrastructure trouble | ✓ Implemented in Phase 3.1 |
| D-36 Eval contract `decision-1` and decision grading | Decisions graded like extraction, offline and deterministically | ✓ Implemented in Phase 3.1 (citations check provenance, not values) |
| D-37 Response cache v2 for tool conversations (`llm-cache-key-2`; v1 key unchanged) | A whole agent run replays from the cache | ✓ Implemented in Phase 3.1 (replay 16/16 hits at US$0) |
| D-38 Live agent probe: structured output plus tools works on the chosen model | Gate the loop design on one cheap live probe | ✓ Recorded in Phase 3.1 (US$0.0287; thinking-block echo unverified live) |
| D-39 Review-fix policies: only end_turn is an answer, Agent:Model must be priced, tool calls bound to the run's case, decision-grader-002 | Close the code-review warnings without moving cache keys | ✓ Implemented in Phase 3.1 (published runs are grader-001 output, identical under grader-002) |
| D-40 Synthetic dataset dataset-001 (refines D-14, discharges D-26 for Phase 4) | A quota-driven, seeded dataset with image-only twins on eight curve bases, fixed splits and a dev-only CI subset, gated by the .NET validators | ✓ Implemented in Phase 4 (154 cases; scan DPI 220 so every base's barcode decodes) |
| D-41 Blur severe re-tuned and twin bytes independent of SOURCE_DATE_EPOCH (refines D-40) | Severe must mean hard reading, not misreads; dataset bytes cannot depend on an exported variable | ✓ Implemented in Phase 4 (sigma 1.8; PDF_EPOCH pin; UAT re-tests passed, CI run 40950655793) |
| D-42 Whole-invoice grading with optimal row matching and exact numbers (primary metric on distinct invoices) | The primary metric is fixed before any grader code and before any live number | ✓ Implemented in Phase 5 |
| D-43 Failure tag list and rule order | Count what a model gets wrong with ordered, first-match rules | ✓ Implemented in Phase 5, refined by D-48 |
| D-44 Headline rows, Wilson intervals on distinct invoices, seeded bootstrap over invoices | Image twins of one invoice are not independent evidence | ✓ Implemented in Phase 5 |
| D-45 `compare` from summaries only, one exact McNemar test, refusals with no override | A comparison of mismatched runs must not read as a result | ✓ Implemented in Phase 5 |
| D-46 D-26 review for Phase 5 and the live dev run | Cut what Phase 5 did not need, and bound the one paid run at US$2.50 | ✓ Run once in Phase 5: the cap stopped it at 51 of 54 dev cases |
| D-47 DANFE wrap hazards stay visible and unforgiven | A confound is reported, not hidden and not forgiven | ✓ Implemented in Phase 5: the hazards do not dominate the dev failures |
| D-48 Failure tag list frozen for the test split | The rules cannot be re-fitted once the holdout is seen | ✓ Recorded in Phase 5: failure-tags-1 with grader-003, human reply `freeze-as-is` |
| D-49 Review follow-ups of Phase 5: run state, the test-split barrier, primary-metric pointers | A killed or narrowed run must not grade as complete; the holdout opens only on purpose | ✓ Implemented in Phase 5, passed deliberately in Phase 6 |
| D-50 Phase 6 measurement plan, model pair and the one-time US$12 cap | Bound all Phase 6 spend before any paid step | ✓ Phase 6 billed US$8.21336399 including the UAT live run |
| D-51 Supplementary image row without recipient.name | Declared before the first test run so it cannot be fitted to the result | ✓ Reported in Phase 6, not a primary metric |
| D-52 One more test-split run pre-declared for Phase 7 | Exactly one further holdout look, for a change designed from dev evidence only, measured against the Phase 6 baseline | ✓ Taken in Phase 7 per model, both null results (D-67, D-68) |
| D-53 Keyless replay mode | A reviewer reproduces every published run with no provider key | ✓ Implemented in Phase 6 (`just replay-all`: 3 runs matched) |
| D-54 Refused and truncated answers are stored for replay | A replay must reproduce failures too, never serve them to a new run | ✓ Implemented in Phase 6 |
| D-55 The PR gate: an exact baseline over the CI subset | Replayed answers are deterministic, so any counted difference is a code change | ✓ Implemented in Phase 6, green on PR #12 |
| D-56 Published artifacts and the results document | Every published figure is anchored to a committed summary | ✓ Implemented in Phase 6 (`results --check`) |
| D-57 Live eval tier in one GitHub environment | Live scores need a key; confine it to a reviewed, main-only, capped dispatch | ✓ Implemented in Phase 6; UAT dispatched it twice |
| D-58 Effort in the request and the cache key; Haiku 5.5 pricing | Effort changes the answer, so it must be keyed and recorded | ✓ Implemented in Phase 6 |
| D-59 Extraction max_tokens 32000 for the Phase 6 runs | The Haiku 5.5 probe hit max_tokens 16000 on the 80-item case at every effort | ✓ Implemented in Phase 6 |
| D-60 Phase 6 published results and the gate baseline | Fix which runs are published and which one the gate replays | ✓ Recorded in Phase 6 |
| D-61 Sonnet test run re-run after an infrastructure stop | The first run stopped on `cost_cap` for a reason that was not spend | ✓ Recorded in Phase 6 |
| D-62 Attempt-level cost accounting | Billed attempts count as spend; provably rejected requests are free | ✓ Implemented in Phase 6 (review fixes WR-01, WR-02, WR-06) |
| D-63 The live tier offers Haiku 5.5 only | Keep the live tier within its US$0.25 cap and comparable to the published dev run | ✓ Implemented in Phase 6 |
| D-64 Barcode-first access key at intake (refines D-05) | The DANFE carries the key as a Code 128 barcode that code reads without a model; every case records its key source | ✓ Implemented in Phase 7 (dev re-run moved no case; barcode corrected 2 Haiku and 8 Sonnet test keys with the same final grades) |
| D-65 Recipient guard on the agent (refines D-35) | A mis-read recipient must not turn into an approval; the code compares, not the model | ✓ Implemented in Phase 7 (override shown by the scripted e2e and golden only; the live model rejected dc-004 itself, 8 of 8 on both views) |
| D-66 MEAS-01 as first pass against final (corrects Phase 7 context D-12) | Repair effect read from the same answers; a literal repair-0 run is an independent sample | ✓ Measured in Phase 7 (first pass 30 of 54, final 32 of 54; repair-0 run inconclusive, p 1) |
| D-67 The Phase 7 test look (executes D-52; refines D-50 and D-61) | One more holdout look per model, with a freeze check and a keyless miss count | ✓ Taken once per model in Phase 7: Haiku text 57 of 60 against 56 of 60 (inconclusive, p 1), Sonnet 60 of 60 in both runs (no change) |
| D-68 Phase 7 published results and the gate baseline (refines D-60 and D-64) | Write what was run, what it cost and what it showed in one place, null results stated as null | ✓ Recorded in Phase 7: five published runs, spend US$0.69386321 of the US$5 cap, gate baseline rebuilt on the barcode path with metrics unchanged |
| D-69 Grader strictness and the parse boundary (refines D-42 and D-25) | The offline grader's schema verdict and the `Wire.Options` parse boundary reject trailing newlines, impossible dates, repeated keys and unsupported enum shapes; the label stays `grader-003` | ✓ Implemented in Phase 8; no published score moved; the three pre-existing differences of `skeleton-20261008T001300Z` accepted by the human (D-03); integer-field gaps (`1.0`, values beyond int32) found by the Phase 8 review and fixed; one difference remains and is stated: an amount beyond the .NET `decimal` range |
| D-70 Generator findings (refines D-40 and D-41) | The generator refuses a recipient name the receipt-stub rule would cut short, derives each twin's `barcode_unreadable` tag from its own flag, keeps the skeleton commands from loading pypdfium2, zxing-cpp and reportlab, and settles the Phase 4 info findings by fix, note or won't-fix | ✓ Implemented in Phase 9; dataset-001 regenerated byte for byte; `barcode_readable` constant in 7 of the 8 rendering and severity slices of the twins (IN-06) and the blur mild/severe contrast stated against the published `test` slices at n = 5 (IN-07); the review's trailing ` -` gap (WR-01) closed by widening the guard |
| D-71 Pipeline findings (refines D-29, D-31 and D-62) | A failure costs US$0 only on per-attempt evidence that nothing was billed (never sent, or a 4xx other than 408 and 499); a may-be-billed failure is charged `max(reserve_usd, largest)`, reported from a close-time tally; replays name the pricing tables that priced them; the trace endpoint follows the traces variable first; recipe arguments are pattern-checked data | ✓ Implemented in Phase 10; Anthropic's documentation is silent on billing a 529 or 5xx, so those stay unknown and still stop a run on the cap; no published run, fixture or gate value moved; Phase 1 and Phase 3 ledgers at open 0 |
| D-72 Agent findings (refines D-35 and D-36) | The agent refuses a Tools host whose tool list is not exactly the catalog before any model call; the decision client waits 9000 s, the host's step ceiling at the default retries and timeout; decision summaries count labelled cases with no record; an interrupted or crashed live probe keeps its spend in a git-ignored sidecar; the case generator deletes only what it generates; one enum spelling (`Wire.EnumName`) | ✓ Implemented in Phase 11; the 9000 s ceiling holds only at the default retries and timeout; no published run, fixture or gate value moved; Phase 3.1 ledger at open 0, so every carried-over ledger reads open 0 |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd-transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd-complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-12-17 after the Phase 11 re-verification*
