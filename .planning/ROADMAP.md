# Roadmap: carimbo

## Overview

Milestone 1, "Extraction, measured", gets to measured extraction with vertical slices. Phase 1 is a walking skeleton. It scaffolds both stacks and the C# → JSON Schema → Pydantic contract chain, generates a few seeded synthetic DANFEs, extracts them live through the .NET eval endpoint, and grades the stored results offline from Python. The whole measurement loop runs on real code before any breadth is added. Each later phase widens one part of that loop. Phase 2 adds the full DANFE-visible target, deterministic validators and bounded repair. Phase 3 makes reruns replayable and traceable. Phase 3.1, inserted by D-26, adds a thin agent slice: read-only MCP tools, a hand-written agent loop and a typed approve / reject / escalate decision, graded like extraction. Phase 4 grows the dataset to 150+ hard cases with validated ground truth. Phase 5 adds the full grader set, statistics and run comparison. Phase 6 closes the milestone with a fork-safe PR gate and a published two-model results table that a reviewer can reproduce without an API key. Phase 7 then adds the deterministic checks, measured with the one `test` run pre-declared in Phase 6 D-03. The rest of Milestone 2 (Postgres reference data and its tools, decision evals at scale, LLM-as-judge) and Milestone 3 (durable execution) are not part of this roadmap. Phases 4 to 6 will be scoped down to make room for Phase 3.1; the cuts are decided in their discuss phases (D-26).

## Phases

**Phase Numbering:**
- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [x] **Phase 1: Walking Skeleton** - A few synthetic DANFEs extracted live through the eval endpoint, graded offline from Python, summarized (completed 2026-10-08)
- [x] **Phase 2: Validated Extraction** - Full DANFE-visible target, deterministic validators, bounded repair loop with every attempt recorded (completed 2026-10-08)
- [x] **Phase 3: Replayable Runs** - Request-hash cache with replay modes, single retry policy, costed spans in a local trace viewer, per-request overrides (completed 2026-10-15)
- [x] **Phase 3.1: Thin Agent Slice** (INSERTED) - Read-only MCP tools, hand-written agent loop with a step budget, typed approve/reject/escalate decision, graded decision cases (completed 2026-10-22)
- [x] **Phase 4: Synthetic Dataset** - 150+ seeded, varied and degraded cases with validated ground truth, manifest and fixed CI subset (completed 2026-10-29)
- [x] **Phase 5: Comparable Measurement** - Full graders, confidence intervals, silent-error rate, failure taxonomy and run comparison (completed 2026-11-06)
- [x] **Phase 6: Gated CI and Results** - Fork-safe PR gate from committed fixtures, budgeted live tier, published two-model results and failure analysis (completed 2026-11-29)
- [x] **Phase 7: Deterministic checks** - Barcode access key at intake, recipient guard on the agent, measured against the Phase 6 baseline (completed 2026-12-03)

## Phase Details

### Phase 1: Walking Skeleton

**Goal:** As a developer, I want to generate a few synthetic DANFEs, extract them live through the .NET eval endpoint and grade the stored results from Python, so that the whole measurement loop runs end to end on real code before any breadth is added.
**Mode:** mvp
**Depends on**: Nothing (first phase)
**Requirements**: REPO-01, REPO-02, REPO-03, REPO-04, CI-01, DOM-01, DOM-05, DOM-06, DOM-07, DOM-08, LLM-02, LLM-06, EXT-01, EXT-02, API-03, DATA-01, DATA-07, EVAL-01, EVAL-02, RES-03
**Success Criteria** (what must be TRUE):
  1. On a fresh clone, the developer (devenv on NixOS-WSL) and a reviewer (documented non-Nix path) can each build, lint, type-check and test the .NET solution and the Python project with one documented command per stack. The repo works under both Claude Code and OpenCode from one canonical agent instruction file, and GitHub Actions builds and tests both stacks on every PR.
  2. The pure C# domain records export a committed canonical JSON Schema, a model-facing schema and generated Pydantic models. A test keeps the model-facing schema within ≤24 optional and ≤16 union properties, and CI fails when any of the three is stale. `docs/DECISIONS.md` records the accepted D-03, D-07 and D-15 refinements as superseding entries.
  3. Running the generator twice with the same seed produces byte-identical pairs of `{case}.xml` ground truth and `{case}.pdf` DANFE (with a Code 128 access-key barcode) for a few cases. The cases use only synthetic parties, CNPJs and addresses.
  4. With the static API key, `POST /eval/extractions` sends a generated PDF through the gateway and returns either a schema-valid `Invoice` or a typed refusal, truncation or infrastructure failure. The response includes tokens, cost from a versioned pricing table, latency and trace ID. A recorded live spike settles the gateway shape and retry ownership, confirming PDF document blocks, raw output schema and cache-token usage. Without the key, or outside dev/eval, the endpoint is unavailable.
  5. One documented command runs the Python runner over those cases (bounded concurrency, cost cap, resumable) and writes one JSONL record per case, including raw model output. It then grades the stored run offline, with no model calls, and writes a run summary with at least one field-level grade per case plus tokens, cost and latency.

**Plans:** 16/16 plans complete (14-16 are gap closure from VERIFICATION)

Plans:
**Wave 1**
- [x] 01-01-PLAN.md — Pinned Python toolchain behind a blocking supply-chain review (wave 1)
- [x] 01-02-PLAN.md — .NET solution (root global.json, CPM) and pure Domain records with Wire.Options (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 01-03-PLAN.md — Tracer: one PDF over HTTP → typed Invoice → JSONL → graded summary, scripted model (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 01-04-PLAN.md — Domain tests, canonical JSON Schema export with snapshot gate, DECISIONS D-18..D-20 (wave 3)
- [x] 01-06-PLAN.md — Seeded synthetic CNPJ/access-key math, NF-e XML and DANFE with Code 128 (wave 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 01-05-PLAN.md — Model-facing schema projector and ≤24/≤16 budget test; extractor sends the committed schema (wave 4)
- [x] 01-07-PLAN.md — carimbo-datagen build/check and the three committed skeleton cases (wave 4)

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 01-08-PLAN.md — Typed outcome tests and a locked-down eval endpoint (404/401/400/413, trace id, concurrency) (wave 5)
- [x] 01-09-PLAN.md — Generated Pydantic models, budgeted resumable runner, offline grader and summary CLIs (wave 5)
- [x] 01-10-PLAN.md — LLM-06 spike: offline self-test, live evidence within US$1, gateway-shape decision checkpoint (wave 5)

**Wave 6** *(blocked on Wave 5 completion)*
- [x] 01-11-PLAN.md — Versioned pricing table and cost on every eval response (wave 6)

**Wave 7** *(blocked on Wave 6 completion)*
- [x] 01-12-PLAN.md — Chosen Anthropic adapter, D-21, D-10 key resolution and a live smoke extraction (wave 7)

**Wave 8** *(blocked on Wave 7 completion)*
- [x] 01-13-PLAN.md — just recipes, reviewer and devenv paths, AGENTS.md, PR CI, and the live `just skeleton` phase gate (wave 8)

**Wave 9** *(gap closure, blocked on Wave 8 completion)*
- [x] 01-14-PLAN.md — Oversized amounts and pattern-violating fields become typed schema_invalid outcomes, never HTTP 500 or success (CR-01, WR-03) (wave 9)
- [x] 01-15-PLAN.md — Cost cap charges possibly-paid harness errors, grader splits JSONL on newline only, corrupt resume exits 2 (WR-02, WR-01, WR-05) (wave 9)

**Wave 10** *(blocked on Wave 9 completion)*
- [x] 01-16-PLAN.md — Cross-stack e2e proof of both gap truths, full `just check`, review ledger and validation map closed out (wave 10)

### Phase 2: Validated Extraction

**Goal:** As a developer, I want to have every extraction target the full DANFE-visible invoice, pass deterministic validators and be repaired within a bounded budget, so that extracted invoices carry hard guarantees before anything is measured at scale.
**Mode:** mvp
**Depends on**: Phase 1
**Requirements**: DOM-02, DOM-03, DOM-04, VAL-01, VAL-02, VAL-03, VAL-04, VAL-05, VAL-06, API-01, EXT-03, EXT-04
**Success Criteria** (what must be TRUE):
  1. The `Invoice` target holds exactly the DANFE-visible fields, and the XML→DANFE mapping is documented. CNPJ and access key accept both numeric and alphanumeric forms. Money crosses the wire as pattern-constrained decimal strings and rounds half-up the same way in C# and Python.
  2. One hand-curated vector file passes under both xUnit and pytest. It holds known-valid and known-invalid CNPJs (numeric and alphanumeric), access keys and rounding cases.
  3. For known-bad invoices, validators never throw. They return structured errors (field, rule ID, expected, actual, severity) for wrong CNPJ check digits, a wrong access-key check digit, key-vs-field mismatches (issuer CNPJ, year-month, model, series, number), line items that disagree with totals, tax amounts inconsistent with bases and rates for the regime, and implausible dates.
  4. When an attempt fails validation, extraction retries with the structured errors fed back, under a prompt that forbids fabricating values. It stops at the configured maximum (default 2) and then returns a typed failure. Scripted-model tests cover first-try success, successful repair and budget exhaustion.
  5. `POST /eval/extractions` returns validator outcomes and every attempt with its output, validator results, tokens, cost and latency, alongside the result and trace ID.

**Plans:** 13/13 plans complete (11-12 are gap closure from VERIFICATION, 13 from UAT)

Plans:
**Wave 1**
- [x] 02-01-PLAN.md — Tracer: the full DANFE-visible Invoice (v2) crosses C# → schema → Pydantic → HTTP → grader; shared fixture; prompt extract-002 (wave 1)
- [x] 02-02-PLAN.md — Shared validator-vectors.json under pytest (CNPJ, CPF, key, half-up); D-22..D-24; docs/DANFE-MAPPING.md (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 02-03-PLAN.md — Multi-turn gateway with a PDF cache breakpoint; live schema probe within US$0.25 (wave 2)
- [x] 02-04-PLAN.md — Carimbo.Validation: structured findings, D-23 rule catalogue, vectors under xUnit, never-throw loop (wave 2)
- [x] 02-05-PLAN.md — Skeleton cases reworked: CSOSN 101, Regime Normal with IPI and installments, multi-page alphanumeric-issuer CPF case; manifest as_of_date (wave 2)
- [x] 02-06-PLAN.md — Offline grader understands validation_failed, findings and attempts (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 02-07-PLAN.md — .NET XML→Invoice mapper and the ground-truth gate (zero validator errors), doc-drift test (wave 3)
- [x] 02-08-PLAN.md — Every extraction validated; eval contract 2 with findings, attempts and reference_date (wave 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 02-09-PLAN.md — Bounded repair loop (default 2) with redacted feedback and repair-001; scripted repair over HTTP (wave 4)

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 02-10-PLAN.md — Live `just skeleton` with max_repairs 2 and 0 on claude-haiku-4-5 (US$1.00 per run) (wave 5)

**Wave 6** *(gap closure, blocked on Wave 5 completion)*
- [x] 02-11-PLAN.md — A null items or installments element is a typed schema_invalid, never a validator crash or HTTP 500; NULL_VALUE keeps the validator total (CR-01) (wave 6)

**Wave 7** *(blocked on Wave 6 completion)*
- [x] 02-12-PLAN.md — Wire.Options reads enums by exact wire name with the committed schema unchanged; D-25; full `just check` (WR-01) (wave 7)

**Wave 8** *(gap closure from UAT, blocked on Wave 7 completion)*
- [x] 02-13-PLAN.md — Prompt extract-003, schema descriptions and DANFE-MAPPING.md quote the labels the DANFE prints; recipient name from the receipt stub; label test against the committed PDFs (G-02-1, G-02-2) (wave 8)

### Phase 3: Replayable Runs

**Goal:** As a developer, I want to replay eval reruns from a request-hash cache and see every model call as a costed span in a local trace viewer, so that I can iterate on prompts and graders without paying twice and can trace any case back to its model calls.
**Mode:** mvp
**Depends on**: Phase 2
**Requirements**: LLM-01, LLM-03, LLM-04, LLM-05, EXT-05, REPO-05, API-02, API-04
**Success Criteria** (what must be TRUE):
  1. Rerunning the Phase 1 cases in read-only (replay) mode makes zero provider calls and reports the original latency and cost. Refresh mode calls the model again. A different model, prompt version or replicate salt misses the cache. Truncated or refused responses are never cached, and the production configuration runs with the cache off.
  2. One `docker compose` command starts a local trace viewer. Looking up the trace ID from any eval response shows one span per model call, carrying model, tokens and cost but no prompt, response or PDF content.
  3. Transient provider errors are retried with backoff by exactly one retry policy, never SDK retries stacked on custom ones. Tests with a failing fake transport show this.
  4. Per-request overrides (model, prompt version, max repairs, cache mode, replicate salt) take effect, and the response echoes the effective configuration. The prompt version appears in both the cache key and the result metadata.
  5. pytest parses golden eval-response fixtures emitted by the .NET tests, so a breaking change to the response contract fails CI.

**Plans:** 11/11 plans complete (11 is gap closure from UAT)

Plans:
**Wave 1**
- [x] 03-01-PLAN.md — Tracer: request-hash cache key, atomic file store and mode matrix (read_write, read_only, refresh, off) as a gateway decorator; a fresh read_only gateway replays with zero model calls; key pinned (wave 1)
- [x] 03-02-PLAN.md — `docker compose up -d` starts a pinned loopback Jaeger v2; decision records D-27 to D-32 (D-27: cache on by default in Development/Eval) and docs-check (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 03-03-PLAN.md — Tracer: cache on by default in Development/Eval at .cache/llm, refused elsewhere, hermetic tests turn it off; read_only replay over HTTP with zero model calls; extractor stamps prompt version, cache mode and salt (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 03-04-PLAN.md — Eval contract 3 with cache_mode and replicate_salt overrides; `carimbo-evals run --cache-mode read_only` replays through the documented commands (wave 3)
- [x] 03-05-PLAN.md — One retry owner: SDK MaxRetries 2 with backoff, failing-transport and composed-chain tests, static single-owner guard (wave 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 03-06-PLAN.md — incurred_cost_usd on the wire, runner caps incurred spend, summaries show incurred vs notional cost and the hit rate (wave 4)
- [x] 03-07-PLAN.md — One content-free `chat <model>` span per model call on the eval trace; OTLP export only when configured (wave 4)

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 03-08-PLAN.md — Prompt catalog (extract-003 default, extract-002 restored) and the model, prompt_version and max_repairs overrides through the CLI (wave 5)

**Wave 6** *(blocked on Wave 5 completion)*
- [x] 03-09-PLAN.md — Golden eval-response fixtures emitted by xUnit, parsed by strict Pydantic; request fixture round trip; `just golden` (wave 6)

**Wave 7** *(blocked on Wave 6 completion)*
- [x] 03-10-PLAN.md — Live proof after a spend approval: capped seeding run, free read_only replay, Jaeger trace lookup, published evidence (wave 7)

**Wave 8** *(gap closure from UAT, blocked on Wave 7 completion)*
- [x] 03-11-PLAN.md — Repair-call spans carry `carimbo.llm.repair_prompt_version` beside the extraction prompt version (D-33 refines D-31), and the README lists the real cache-key inputs; offline only (G-03-1, G-03-2) (wave 8)

### Phase 03.1: Thin Agent Slice (INSERTED)

**Goal:** As a developer, I want an agent that reads a case's extracted invoice and validator findings through read-only MCP tools and returns a typed approve, reject or escalate decision, graded like extraction, so that the project shows an agent taking action with tools under the same measured discipline (D-26).
**Mode:** mvp
**Requirements**: AGT-01, AGT-02, AGT-03, AGT-04, AGT-05, AGT-06
**Depends on:** Phase 3
**Success Criteria** (what must be TRUE):
  1. A separate `Tools` host serves stateless MCP tools over Streamable HTTP that read a case's extracted invoice and its validator findings. No tool changes state, and a test lists the tools from an MCP client and calls each one.
  2. The agent is a hand-written loop with a configured step budget (no agent framework) that ends in a typed `Decision`: approve, reject or escalate, with reason and evidence. The decision is returned and recorded, and nothing executes it.
  3. Step-budget exhaustion, a failed tool call and an extraction outcome other than success each end in escalate with the cause recorded, never in approve or reject.
  4. A small committed set of synthetic decision cases, each with one expected decision labelled by a documented rule, runs through the eval endpoint and is graded offline and deterministically. Each record carries the tool calls, steps, tokens, cost and trace ID.
  5. `just check` drives the loop and the decision cases end to end against the fake model with no provider key, covering each decision and each escalation cause. A live run goes only through a capped `just` recipe (US$1.00 per run), and a rerun replays from the Phase 3 response cache at no cost.

**Plans:** 13/13 plans complete

Plans:
**Wave 1**
- [x] 03.1-01-PLAN.md — Decision contract: Domain record, decision schemas, generated Pydantic model (wave 1)
- [x] 03.1-02-PLAN.md — Tracer: tool turns cross the gateway seam; cache key v2 and stored tool_use answers replay a tool conversation with zero model calls (wave 1)
- [x] 03.1-12-PLAN.md — Decision records D-34 to D-37: labelling rule, loop terminal states and outcome-cause rule, decision-1 contract, cache v2 (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 03.1-03-PLAN.md — Generated decision cases dc-001..dc-008 and labelling rule decision-labels-1; decision-cases-check in `just check` and CI (wave 2)
- [x] 03.1-04-PLAN.md — Anthropic adapter maps tools, structured output, tool turns and echoed thinking blocks (wave 2)
- [x] 03.1-05-PLAN.md — `carimbo-evals decisions` on the generalised runner and the offline decision grader and summary (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 03.1-13-PLAN.md — What each tool returns for a case (no label in reach) and the pinned agent-001 prompt (wave 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 03.1-06-PLAN.md — Stateless MCP Tools host serving four read-only case tools, listed and called from an MCP client (wave 4)
- [x] 03.1-07-PLAN.md — Spike first: `just agent-probe` (US$0.10) live probe of tools plus the Decision schema on Haiku 4.5 and a thinking-echo check, human-run; D-38. A submit_decision_fallback or inconclusive result is a re-planning gate for 03.1-08 to 03.1-10 (wave 4)

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 03.1-08-PLAN.md — Hand-written agent loop over MCP: step budget, tool-failure escalation, status guard, typed model failures, outcome-cause rule, cached replay (wave 5)

**Wave 6** *(blocked on Wave 5 completion)*
- [x] 03.1-09-PLAN.md — POST /eval/decisions (contract decision-1), bounded Agent configuration, agent and tool spans (wave 6)

**Wave 7** *(blocked on Wave 6 completion)*
- [x] 03.1-10-PLAN.md — Two-process e2e of every decision and escalation cause plus a free replay in `just check`; decision golden fixtures (wave 7)

**Wave 8** *(blocked on Wave 7 completion)*
- [x] 03.1-11-PLAN.md — `just decisions` capped live run (US$1.00), human-run, free read_only replay, published results (wave 8)

### Phase 4: Synthetic Dataset

**Goal:** As a developer, I want to evaluate against a seeded dataset of at least 150 varied and deliberately hard invoices whose ground truth is proven valid, so that measured accuracy reflects realistic difficulty instead of a few clean cases.
**Mode:** mvp
**Depends on**: Phase 2
**Requirements**: DATA-02, DATA-03, DATA-04, DATA-05, DATA-06
**Success Criteria** (what must be TRUE):
  1. The manifest lists at least 150 cases. They cover short invoices and invoices spanning several pages, many line items and several tax regimes, and at least 10% of cases use alphanumeric CNPJs.
  2. Rotated, blurred and low-DPI variants, and barcode-unreadable variants, are image-only PDFs with no text layer.
  3. CI fails if any ground-truth record fails the exported JSON Schema or the .NET validators.
  4. The versioned manifest records per-case tags, split, content hashes, seed and generator version, and defines a fixed stratified CI subset. If the dataset is at most ~20 MB it is committed. Otherwise only the manifest and CI subset are committed, and regenerating the data counts as a new dataset version.

**Plans:** 12/12 plans complete (10-12 are gap closure from UAT)

Plans:
**Wave 1**
- [x] 04-02-PLAN.md — Scan stack pinned (numpy, reportlab, runtime Pillow, pypdfium2, zxing-cpp) behind a blocking supply-chain review (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 04-01-PLAN.md — Every validator-known CST and CSOSN, ST and deferral written, XSD-checked, printed and mapped; skeleton bytes unchanged (wave 2)
- [x] 04-03-PLAN.md — Image-only twins: rotation, blur, low DPI at two severities, image_clean, barcode_damaged; barcode flag from the final bytes; parameters frozen after preview (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 04-04-PLAN.md — Tracer: one ST invoice and its rotated twin through the quota plan, extended manifest and a tested byte-identical `just dataset-check` in `just check` and CI (wave 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 04-09-PLAN.md — DATA-04 gates over every manifest case: .NET validators with zero errors and the Python JSON Schema plus strict model, expected blocks recomputed from the quota plan (wave 4)

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 04-05-PLAN.md — 90 bases across eight regime x length strata with declared item bands, page bands, fixed trait slots (ST and mixed codes, alphanumeric CNPJ, CPF, MEI) and the stratified split (wave 5)

**Wave 6** *(blocked on Wave 5 completion)*
- [x] 04-06-PLAN.md — Long text that wraps but never truncates (D-05 printed-equals-XML test, 26-30 item long-text band in the multi strata) and confusable values under exact-format caps (wave 6)

**Wave 7** *(blocked on Wave 6 completion)*
- [x] 04-07-PLAN.md — 64 image-only twins on eight curve bases (154 cases, size-gated), the 20-case dev-only CI subset and the manifest invariants (wave 7)

**Wave 8** *(blocked on Wave 7 completion)*
- [x] 04-08-PLAN.md — DECISIONS D-40, AGENTS.md and README dataset docs, full `just check`; CI byte identity and visual severity as end-of-phase checks (wave 8)

**Wave 9** *(gap closure from UAT, blocked on Wave 8 completion)*
- [x] 04-10-PLAN.md — Twin PDF date pinned in code (epoch 315532800), so twins regenerate byte-identically with SOURCE_DATE_EPOCH unset (as on CI) or set to another value; tested in `just py-check`, no dataset byte changes (G-04-2) (wave 9)

**Wave 10** *(gap closure from UAT, blocked on Wave 9 completion)*
- [x] 04-11-PLAN.md — Blur severe re-tuned after a blocking human pick on native 220 DPI previews of nfe-0095; only the eight blur-severe twins and the manifest regenerate, DEGRADATION pinned in a test (G-04-1) (wave 10)

**Wave 11** *(gap closure from UAT, blocked on Wave 10 completion)*
- [x] 04-12-PLAN.md — D-41 (refines D-40), docs-check D-18 to D-41, README dataset figures, `just check` with SOURCE_DATE_EPOCH unset; CI re-proof after an approved push is UAT re-test 3 (G-04-1, G-04-2) (wave 11)

### Phase 5: Comparable Measurement

**Goal:** As a developer, I want to grade full-dataset runs field by field with confidence intervals, a silent-error rate and tagged failures, and compare any two runs case by case, so that I can tell real quality changes from noise.
**Mode:** mvp
**Depends on**: Phase 3, Phase 4
**Requirements**: EVAL-03, EVAL-04, EVAL-05, EVAL-06, EVAL-07, EVAL-08
**Success Criteria** (what must be TRUE):
  1. Graders score schema validity, exact match (IDs, CNPJ, access key) and numeric tolerance (amounts and taxes, configurable tolerance). Line items are matched by optimal assignment, not by position. Self-tests show ground truth scoring perfect and known corruptions scoring wrong.
  2. A full-dataset run summary reports per-field and per-slice accuracy with n and confidence intervals, plus cost, cache hit rate and latency percentiles. Infrastructure failures are counted separately from wrong answers.
  3. The summary reports the silent-error rate (values that passed validators but are wrong). Failures are auto-tagged by taxonomy (e.g. digit transposition, party swap, dropped or merged row) and counted.
  4. `compare` lists per-field deltas and regressed cases between two runs, and refuses runs whose dataset or grader versions differ.

**Plans:** 13/13 plans complete

Plans:
**Wave 1**
- [x] 05-01-PLAN.md — scipy pinned exactly behind a blocking supply-chain review (D-08) (wave 1)
- [x] 05-02-PLAN.md — Decision records D-42 to D-47: the primary metric declared before any number, grader-003, tags, reporting, compare, the D-26 discharge and the wrap hazards; docs-check range; MEAS-03 note (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 05-03-PLAN.md — Tracer: a stored run graded on the whole invoice, rows matched by optimal assignment, exact numbers by default, `correct` and `wrong` per case; grader-003, summary version 4 (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 05-04-PLAN.md — failure-tags-1 as an ordered first-match list, the shared corruption catalogue, EVAL-04 self-tests over all 154 cases (wave 3)
- [x] 05-05-PLAN.md — Correct-invoice rate on headline rows with Wilson intervals on distinct invoices, the declared slices, field stats, pinned statistics (wave 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 05-06-PLAN.md — Silent-error rate with the payment split, per-field wrong counts, tag counts, the incomplete flag, derived wrap hazards (wave 4)

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 05-07-PLAN.md — Item and installment metrics with a seeded bootstrap over invoices, per scope and per slice, nearest-rank latency, byte-stable regrades (wave 5)
- [x] 05-08-PLAN.md — `carimbo-evals compare`: refusals with no override, exact McNemar on text-layer cases, case lists, per-field deltas (wave 5)

**Wave 6** *(blocked on Wave 5 completion)*
- [x] 05-09-PLAN.md — `run --split`, `grade --out` and `--resamples`, the published-run guard, the capped `just dev-split` recipe (wave 6)

**Wave 7** *(blocked on Wave 6 completion)*
- [x] 05-10-PLAN.md — Offline full-dataset proof: 154 cases over HTTP with ground-truth and seeded answers, through the validators, the summary and `compare` (D-20), then every offline gate green on a recorded commit (wave 7)

**Wave 8** *(blocked on Wave 7 completion)*
- [x] 05-11-PLAN.md — A recorded spend approval, then one human-run live run of the 54 dev cases (cap US$2.50), a free replay, both published verbatim (wave 8)

**Wave 9** *(blocked on Wave 8 completion)*
- [x] 05-12-PLAN.md — Failure report from the dev run and a blocking human decision on the final tag list, then applied (D-12) (wave 9)

**Wave 10** *(blocked on Wave 9 completion)*
- [x] 05-13-PLAN.md — D-48 freezes the tag list before any test run; README narrative for the phase; final `just check` (wave 10)

### Phase 6: Gated CI and Results

**Goal:** As a reviewer, I want to see every PR gated on eval quality at no cost and reproduce the published two-model results table without an API key, so that the project's quality claims rest on evidence I can check myself.
**Mode:** mvp
**Depends on**: Phase 5
**Requirements**: EVAL-09, CI-02, CI-03, CI-04, RES-01, RES-02
**Success Criteria** (what must be TRUE):
  1. Every PR, fork PRs included, replays the eval CI subset from committed cache fixtures with no secrets, and fails when any grader falls below its configured threshold.
  2. A live eval tier runs only for same-repo changes or manual dispatch, and aborts when it exceeds its budget.
  3. Each published run commits `summary.json` and a compact per-case score table under `evals/reports/`; raw JSONL stays out of git. A reviewer without an API key can replay the published run from committed fixtures and get the same scores.
  4. A results table compares two models (or two prompt versions) with n, confidence intervals, cost per correct invoice and p95 latency. A written failure analysis explains the main failure categories using the taxonomy.

**Plans:** 21/21 plans complete
**Wave 1**
- [x] 06-01-PLAN.md — Tracer: effort in the model request, sent as output_config.effort, keyed (llm-cache-key-3/-4) and recorded in entry v3, every old key unchanged (wave 1)
- [x] 06-03-PLAN.md — D-50 to D-58 recorded before any spend or holdout look (cap, pair, supplementary row, Phase 7 look, replay, cache, gate, artifacts, live tier, effort); range to D-58 (wave 1)
- [x] 06-04-PLAN.md — `carimbo-evals results`: tables from committed summaries, cost per correct and p95, and the D-22 every-number check (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 06-02-PLAN.md — Effort on the eval endpoint (override and echo), Haiku 5.5 pricing, regenerated goldens and strict contract (wave 2)
- [x] 06-05-PLAN.md — `run --effort` recorded to config.efforts, the D-51 supplementary image row, `run --ci-subset` (wave 2)
- [x] 06-06-PLAN.md — D-13: refused and truncated answers stored and replayed in read_only, never served to a new run (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 06-07-PLAN.md — Replay-only Api mode (no key read, read_only locked, /eval/mode) and the D-12 proofs (wave 3)
- [x] 06-10-PLAN.md — Haiku 5.5 model probe (`just model-probe`, dry run offline) and the capped `just eval-run` recipe (wave 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 06-08-PLAN.md — `carimbo-evals publish` (reports, scores.csv, fixtures, MANIFEST) and keyless `replay` with the D-11 test-split exemption tested, proven over real HTTP (wave 4)
- [x] 06-12-PLAN.md — Paid probe after a recorded approval, then the human's effort decision (wave 4)

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 06-09-PLAN.md — Exact-baseline gate (init, check, update) and the keyless recipes `replay`, `replay-all`, `replay-gate` (wave 5)

**Wave 6** *(blocked on Wave 5 completion)*
- [x] 06-21-PLAN.md — Extraction max_tokens override (`overrides.max_tokens`, echoed and recorded per case and in config.max_tokens), `just eval-run` pins 32000, D-59 (gap from the 06-12 probe: nfe-0038 truncated at 16000) (wave 6)

**Wave 7** *(blocked on Wave 6 completion)*
- [x] 06-13-PLAN.md — Paid Haiku 5.5 dev run (54 cases, cap US$1.00), published with its fixtures (wave 7)

**Wave 8** *(blocked on Wave 7 completion)*
- [x] 06-14-PLAN.md — Keyless replay of the dev report, the gate baseline, and `just replay-gate` in the contract job (wave 8)
- [x] 06-15-PLAN.md — Paid 10-case Sonnet 5.5 dev check and the cost projection for both test runs (wave 8)

**Wave 9** *(blocked on Wave 8 completion)*
- [x] 06-16-PLAN.md — Cost checkpoint, unseen-holdout check, and the approved Haiku 5.5 test run (one look; a recorded resume completes it) (wave 9)
- [x] 06-19-PLAN.md — Keyless read_only for `just skeleton`, `just dev-split` and `just decisions` (replay-only Api, key variables unset), proven with a key present (wave 9)

**Wave 10** *(blocked on Wave 9 completion)*
- [x] 06-11-PLAN.md — Live tier: dispatch-only workflow, `just live-ci`, budget abort proof, the maintainer's environment and key (wave 10)
- [x] 06-17-PLAN.md — Haiku resume decision on its own record, then the separately approved Sonnet 5.5 test run (wave 10)

**Wave 11** *(blocked on Wave 10 completion)*
- [x] 06-20-PLAN.md — Both test runs published and replayed keyless; paired verdict and final spend (wave 11)

**Wave 12** *(blocked on Wave 11 completion)*
- [x] 06-18-PLAN.md — docs/RESULTS.md, failure analysis, README for the phase, D-60, final `just check` and `just replay-all` (wave 12)

### Phase 7: Deterministic checks

**Goal:** As a reviewer, I want a misread access key fixed or flagged by a deterministic barcode check and an invoice addressed to another company never approved, so that both known weaknesses are closed by code rather than model judgment, and the gain is measured against the published baseline.
**Mode:** mvp
**Depends on**: Phase 6
**Requirements**: DGEN-01, AGT-07, MEAS-01 (if budget allows)
**Success Criteria** (what must be TRUE):
  1. At intake, the DANFE barcode is decoded into the access key, and the issuer CNPJ is cross-checked against it, so a misread key is fixed or flagged deterministically, and each case records its key source.
  2. An unreadable barcode falls back to the model's reading, and those cases are reported separately.
  3. The agent guard compares the extracted recipient with the buyer, so an invoice whose extracted recipient differs from the buyer is never approved, dc-004 included, whatever the model decides; a recipient misread as exactly the buyer's id is out of the guard's reach and is stated as a limit.
  4. The change is designed from dev evidence only. The one test run pre-declared in Phase 6 D-03, on the same model(s) as the baseline, is compared with the Phase 6 baseline using `compare` and McNemar, and the result is published.
  5. If budget allows, a repair budget 0 vs 2 ablation on the dev split is published.

**Plans:** 15/15 plans complete

Plans:
**Wave 1**
- [x] 07-01-PLAN.md — D-64 to D-67 recorded before any paid step or test contact (barcode design, guard, MEAS-01 correction, test-look procedure); docs range to D-67 (wave 1)
- [x] 07-02-PLAN.md — Tracer: PDFtoImage + ZXingCpp reader (ladder 220, 300) and the per-attempt key substitution in InvoiceExtractor (wave 1)
- [x] 07-06-PLAN.md — Tracer: recipient guard in AgentRunner, dc-004 approve becomes reject (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 07-03-PLAN.md — Eval contract 4: outcome.key, effective and override access_key_barcode, golden barcode_corrected, Python models and runner (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 07-04-PLAN.md — key_source grading, additive summary block, compare config key, results kind, full-dataset e2e (wave 3)
- [x] 07-07-PLAN.md — Decision contract decision-2 with recipient_guard, decision grader and summary, dc-004 e2e (wave 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 07-05-PLAN.md — Replay off-switch for Phase 6 reports and keyless counts-only `just count-misses` (wave 4)
- [x] 07-09-PLAN.md — MEAS-01: first_pass per case and the repair_effect block and table; repair-0 flag precedence (wave 4)

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 07-08-PLAN.md — Decision reports: publish, keyless replay, `just decisions` model argument, replay-all coverage (wave 5)

**Wave 6** *(blocked on Wave 5 completion)*
- [x] 07-10-PLAN.md — Paid dev re-run with the barcode on after approval, published; dev evidence; gate rebuilt from it (wave 6)

**Wave 7** *(blocked on Wave 6 completion)*
- [x] 07-11-PLAN.md — Paid Haiku 5.5 decision run with the guard after approval, published and replayed keyless (wave 7)

**Wave 8** *(blocked on Wave 7 completion)*
- [x] 07-12-PLAN.md — The pre-declared test look on Haiku 5.5: freeze, counted misses, approval, human run, compare and McNemar (wave 8)

**Wave 9** *(blocked on Wave 8 completion)*
- [x] 07-13-PLAN.md — The pre-declared test look on Sonnet 5.5, same procedure (wave 9)

**Wave 10** *(blocked on Wave 9 completion)*
- [x] 07-14-PLAN.md — Optional literal repair-0 dev run behind its own approval, or a recorded skip (wave 10)

**Wave 11** *(blocked on Wave 10 completion)*
- [x] 07-15-PLAN.md — D-68, RESULTS Phase 7 section and the README narrative (Status row and verification bullet after verification) (wave 11)

## Planning Notes

Inputs for discuss and plan phases. They are not extra scope.

- **Phase 1:** The planner treats this phase as the walking skeleton. Run the spikes first:
  - the live SDK contract (LLM-06)
  - JSON Schema exporter `$defs` hoisting (fallback: NJsonSchema)
  - datamodel-codegen determinism
  - xUnit v3 runner opt-in
  - DANFE rendering and hybrid Code 128 for a few cases
  - confirming which package `httpx2` is

  The first `Invoice` may be a subset that Phase 2 completes. Fix the wire conventions here (snake_case, string enums, money as decimal strings) so that later phases only add fields.
- **Phase 2:** Before fixing the target, check the DANFE printed fields, the `vNF` formula and tolerances against the current MOC, and the alphanumeric CNPJ rules against NT 2025.001.
- **Phase 3:** Pin the OpenTelemetry GenAI semconv version, and check the per-model prompt-cache thresholds.
- **Phase 4:** This phase depends only on Phase 2, so it can run alongside Phase 3. Check renderer fidelity against reference samples. Whether the dataset bytes reproduce on NixOS-WSL, in CI and on a reviewer machine decides DATA-06 (commit or regenerate).
- **Phase 5:** Grader code can start early, because it needs only the generated models. The line-item assignment algorithm and the taxonomy rules still need design.
- **Phase 6:** The model pair is decided: Haiku 5.5 vs Sonnet 5.5 (06-CONTEXT D-04), with a capability check before any `test` run. Calibrate the CI subset size and thresholds from the first baseline before turning the gate on.

## Progress

**Execution Order:**
Phases execute in numeric order: 1 → 2 → 3 → 3.1 → 4 → 5 → 6 → 7

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Walking Skeleton | 16/16 | Complete    | 2026-10-08 |
| 2. Validated Extraction | 13/13 | Complete    | 2026-10-08 |
| 3. Replayable Runs | 11/11 | Complete    | 2026-10-15 |
| 3.1. Thin Agent Slice | 13/13 | Complete    | 2026-10-22 |
| 4. Synthetic Dataset | 12/12 | Complete    | 2026-10-29 |
| 5. Comparable Measurement | 13/13 | Complete    | 2026-11-06 |
| 6. Gated CI and Results | 21/21 | Complete    | 2026-11-29 |
| 7. Deterministic checks | 15/15 | Complete    | 2026-12-03 |
