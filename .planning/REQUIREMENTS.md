# Requirements: carimbo

**Defined:** 2026-10-03
**Core Value:** Measured quality — a reproducible eval suite that exercises the real pipeline, compares runs, gates CI on regressions and publishes a results table.

Scope: Milestone 1 "Extraction, measured" (brief Phases 1–4), plus a thin agent slice (D-26). "Developer" = the author; "reviewer" = an external person cloning the repo.

## v1 Requirements

### Repository & Dev Environment

- [x] **REPO-01**: Developer can build and test the .NET solution (.NET 10, `global.json`, Central Package Management, xUnit v3) with one documented command
- [x] **REPO-02**: Developer can build, lint (ruff), type-check (pyright) and test (pytest) the single uv-managed Python project with one documented command
- [x] **REPO-03**: Developer gets the full toolchain via devenv on NixOS-WSL, and a reviewer without Nix gets it via a documented non-Nix path
- [x] **REPO-04**: Repo works out of the box under both Claude Code and OpenCode (one canonical agent instruction file)
- [x] **REPO-05**: Reviewer can start local services (trace viewer) with one command via docker compose

### Domain & Schema

- [x] **DOM-01**: C# domain records (`Invoice`, `Party`, `LineItem`, `Taxes`, `Decision`) are pure — no I/O, model calls or framework dependencies (D-04)
- [x] **DOM-02**: The `Invoice` extraction target covers only DANFE-visible fields; the XML→DANFE field mapping is documented
- [x] **DOM-03**: CNPJ and access key are string value objects accepting both numeric and alphanumeric forms (`[A-Z0-9]{12}[0-9]{2}`, `[0-9]{6}[A-Z0-9]{12}[0-9]{26}`)
- [x] **DOM-04**: Money is a decimal string on the wire (pattern-constrained) and `decimal`/`Decimal` in code; rounding is half-up in both languages, specified by shared vectors
- [x] **DOM-05**: Canonical JSON Schema is exported deterministically from the C# records and committed
- [x] **DOM-06**: A model-facing schema is derived by a pure projector (unsupported keywords stripped, `additionalProperties:false`) and a test asserts it stays within the structured-output budget (≤24 optional, ≤16 union properties)
- [x] **DOM-07**: Pydantic models are generated from the committed schema with pinned codegen and committed
- [x] **DOM-08**: CI fails if the committed schema or generated Python models are stale

### Validators

- [x] **VAL-01**: Validators return a list of structured errors (field, rule ID, expected, actual, severity) and never throw (D-06)
- [x] **VAL-02**: CNPJ check digits validate for numeric and alphanumeric forms (ASCII−48 mod 11)
- [x] **VAL-03**: Access-key check digit validates, and the key's embedded issuer CNPJ, year-month, model, series and number are cross-checked against extracted fields
- [x] **VAL-04**: Line items are checked against totals, and tax amounts against bases and rates (regime-aware)
- [x] **VAL-05**: Dates are checked for plausibility
- [x] **VAL-06**: A shared, hand-curated test-vector file (known-valid and known-invalid CNPJs, keys, rounding cases) is exercised by both xUnit and pytest

### Synthetic Dataset

- [x] **DATA-01**: Generator produces paired `{case}.xml` ground truth and `{case}.pdf` DANFE (with Code 128 access-key barcode) from a seed, byte-reproducibly
- [x] **DATA-02**: Dataset has ≥150 cases covering single/multi-page, many line items, several tax regimes, and ≥10% alphanumeric-CNPJ cases
- [x] **DATA-03**: Degraded variants (rotation, blur, low DPI) and barcode-unreadable variants are image-only PDFs (no text layer)
- [x] **DATA-04**: Every ground-truth record validates against the exported schema and passes the .NET validators (checked in CI)
- [x] **DATA-05**: A versioned manifest records per-case tags, split, content hashes, seed and generator version, and defines a fixed stratified CI subset
- [x] **DATA-06**: The generated dataset is committed when ≤ ~20 MB; otherwise manifest + CI subset are committed and regeneration is a new dataset version
- [x] **DATA-07**: All data is synthetic — no real CNPJs, names, addresses or invoices (D-14)

### LLM Gateway

- [x] **LLM-01**: All model calls go through a gateway with a single (non-stacked) retry policy with backoff
- [x] **LLM-02**: Gateway records input, output, cache-read and cache-write tokens per call and computes cost from a versioned pricing table
- [x] **LLM-03**: Each call emits one OpenTelemetry span carrying model, tokens and cost, with no prompt/response/PDF content
- [x] **LLM-04**: A request-hash response cache (SHA-256 over the canonical final request, including a replicate salt) is enabled in dev/eval and off in production (D-07 refined)
- [x] **LLM-05**: Cache supports read-write, read-only (replay) and refresh modes; hits report the original latency and cost; truncated or refused responses are never cached (D-54: refused and truncated answers are stored for replay only and never served to a new read_write run)
- [x] **LLM-06**: Gateway shape (IChatClient vs direct SDK) and retry ownership are decided by a spike confirming PDF document blocks, raw output schema, cache-token usage and per-attempt visibility

### Extraction

- [x] **EXT-01**: Extraction sends the PDF with the model-facing schema and returns a schema-valid `Invoice` or a typed failure
- [x] **EXT-02**: Refusals, `max_tokens` truncation and infrastructure errors are distinct typed outcomes, not quality failures
- [x] **EXT-03**: On validator errors, extraction retries with the structured errors fed back, bounded by a configured maximum (default 2); the repair prompt forbids fabricating values
- [x] **EXT-04**: Every attempt is recorded (output, validator results, tokens, cost, latency)
- [x] **EXT-05**: Prompts are versioned and the prompt version is part of the cache key and the result metadata
- [x] **DGEN-01**: Barcode-first access key decoded in .NET at extraction with cross-check (`key_source`) (D-64)

### Eval Endpoint

- [x] **API-01**: `POST /eval/extractions` runs the same extraction and validation code as production and returns result, validator outcomes, attempts, tokens, cost, latency and trace ID (D-02)
- [x] **API-02**: The endpoint accepts per-request overrides (model, prompt version, max repairs, cache mode, replicate salt) and echoes the effective configuration
- [x] **API-03**: The endpoint is disabled outside dev/eval and protected by a static API key
- [x] **API-04**: Golden response fixtures emitted by .NET tests are parsed by pytest (cross-stack contract test)

### Eval Harness

- [x] **EVAL-01**: Runner executes a dataset (or subset) against the eval endpoint with bounded concurrency, a cost cap and resume, writing one JSONL record per case including raw output
- [x] **EVAL-02**: Grading is a separate stage that can re-grade stored raw outputs offline without model calls
- [x] **EVAL-03**: Graders cover schema validity, exact match (IDs, CNPJ, access key), numeric tolerance (amounts, taxes; tolerance configurable) and line-item matching by optimal assignment (not index)
- [x] **EVAL-04**: Graders have self-tests (ground truth scores perfect; known corruptions score wrong) and infra failures stay distinct from wrong answers
- [x] **EVAL-05**: Run summary reports per-field and per-slice accuracy with n and confidence intervals, cost, cache hit rate and latency percentiles
- [x] **EVAL-06**: Summary reports silent-error rate: values that passed validators but are wrong
- [x] **EVAL-07**: Failures are auto-tagged with a failure taxonomy (e.g. digit transposition, party swap, dropped/merged row) feeding the failure analysis
- [x] **EVAL-08**: `compare` lists per-field deltas and regressed cases between two runs and refuses runs with mismatched dataset or grader versions
- [x] **EVAL-09**: `summary.json` and a compact per-case score table are committed per published run under `evals/reports/`; raw JSONL is not committed (D-15 refined)
- [x] **MEAS-01**: Repair ablation (`maxRepairs=0` vs 2) with first-pass vs final grades and a repair-damage metric; on the `dev` split, if budget allows (Phase 7) (D-66)

### CI

- [x] **CI-01**: GitHub Actions builds and tests both stacks on every PR
- [x] **CI-02**: PRs run the eval CI subset in cache-replay mode from committed fixtures with no secrets (fork-safe) and fail below configured per-grader thresholds (D-55: implemented as an exact baseline: any counted difference from the committed baseline fails, so no per-grader threshold is configured)
- [x] **CI-03**: A live eval tier runs only for same-repo changes or manual dispatch, with a budget abort
- [x] **CI-04**: Cache fixtures for the published run are committed so a reviewer can replay the eval suite with no API key (D-15 refined)

### Results

- [x] **RES-01**: First results table compares two models (or two prompt versions) with n, confidence intervals, cost per correct invoice and p95 latency
- [x] **RES-02**: A written failure analysis explains the main failure categories using the taxonomy
- [x] **RES-03**: `docs/DECISIONS.md` gains superseding entries for the accepted D-03, D-07 and D-15 refinements

### Agent Slice

A thin slice of brief Phases 5 and 6, delivered in Phase 3.1 (D-26). The full Milestone 2 scope stays under v2 (AGNT-01 to AGNT-03). Phase 4 to 6 requirements stand as written until their discuss phases apply the D-26 scope-down.

- [x] **AGT-01**: A separate `Tools` host serves MCP tools over Streamable HTTP, stateless (`ModelContextProtocol.AspNetCore`), that read a case's extracted invoice and its validator findings; no tool changes state (D-09), and a test lists the tools from an MCP client and calls each one
- [x] **AGT-02**: The agent is a hand-written loop (call model, run tool, append result, repeat) with a configured step budget, ending in a typed `Decision` (approve, reject or escalate, with reason and evidence); no agent framework (D-08)
- [x] **AGT-03**: Step-budget exhaustion, a failed tool call and an extraction outcome other than success each end in escalate with the cause recorded, never in approve or reject (D-10); the `Decision` is returned and recorded, and nothing executes it (D-09)
- [x] **AGT-04**: A small committed set of synthetic decision cases (D-14) gives each case one expected decision, labelled by a documented rule; the Python harness runs them through the eval endpoint (D-02) and grades decision correctness offline and deterministically, and each record carries the tool calls, steps, tokens, cost and trace ID
- [x] **AGT-05**: Offline tests drive the loop and the decision cases end to end against the fake model with no provider key (D-08), cover each decision and each escalation cause, and run in `just check`
- [x] **AGT-06**: A live run of the decision cases goes only through a capped `just` recipe (US$1.00 per run, within the US$5 phase cap), and a rerun replays from the Phase 3 response cache at no cost (D-19)
- [x] **AGT-07**: The agent guard never approves an invoice whose extracted recipient differs from the buyer (D-65)

## v2 Requirements

Deferred. Milestone 2/3 scope or differentiators not selected for v1.

### Measurement differentiators

- **MEAS-02**: k≥3 replicates per case with noise floor and flaky-case list
- **MEAS-03**: Paired significance testing in `compare`
  - One slice moved to Phase 5: the exact McNemar test on the correct-invoice flag over text-layer cases in `compare` (D-16 of the phase context, recorded as D-45). The rest of MEAS-03 stays deferred.
- **MEAS-04**: Validator mutation and property tests

### Data differentiators

- **DGEN-02**: 2–3 DANFE layout variants

### Milestone 2: The agent

A thin slice of AGNT-01 to AGNT-03 moved into v1 as AGT-01 to AGT-06 (D-26, Phase 3.1); the full scope below stays deferred.

- **AGNT-01**: MCP tool server (vendor lookup, PO match, duplicate/near-duplicate check, categorization) backed by Postgres
- **AGNT-02**: Hand-written agent loop reaching approve/reject/escalate with reason and evidence within a step budget
- **AGNT-03**: Decision evals incl. calibrated LLM-as-judge

### Milestone 3: Production hardening

- **HARD-01**: Temporal workflow with all model/tool calls as activities
- **HARD-02**: Async intake API with three idempotency layers and side-effect keys
- **HARD-03**: End-to-end OpenTelemetry tracing and per-invoice cost attribution; full README publication

## Out of Scope

| Feature | Reason |
|---------|--------|
| Real customer/personal data | Synthetic only (D-14) |
| Real payments, ERP or SEFAZ integration | Side effects simulated |
| UI beyond API + CLI + reports | Not what the project demonstrates |
| Multi-tenant auth | Single static API key suffices |
| Model fine-tuning | Not part of the thesis |
| Agent frameworks | Hide the loop being demonstrated (D-08) |
| LLM-as-judge in M1 | Only deterministic graders until calibrated (D-16, M2) |
| Generic eval framework / DSL / results DB / UI | Harness stays purpose-built |
| Full NF-e schema, NFC-e/CT-e/NFS-e, IE validation for all UFs, signature checks | Beyond DANFE-visible extraction |
| Full IBS/CBS tax-reform modeling | Layout still moving; `Taxes` stays extensible, noted as a limitation |
| Live paid evals on every PR | Cost; PRs replay from fixtures |

## Traceability

Each v1 requirement maps to exactly one phase in `.planning/ROADMAP.md`, the phase where it is fully delivered.

| Requirement | Phase | Status |
|-------------|-------|--------|
| REPO-01 | Phase 1 | Complete |
| REPO-02 | Phase 1 | Complete |
| REPO-03 | Phase 1 | Complete |
| REPO-04 | Phase 1 | Complete |
| REPO-05 | Phase 3 | Complete |
| DOM-01 | Phase 1 | Complete |
| DOM-02 | Phase 2 | Complete |
| DOM-03 | Phase 2 | Complete |
| DOM-04 | Phase 2 | Complete |
| DOM-05 | Phase 1 | Complete |
| DOM-06 | Phase 1 | Complete |
| DOM-07 | Phase 1 | Complete |
| DOM-08 | Phase 1 | Complete |
| VAL-01 | Phase 2 | Complete |
| VAL-02 | Phase 2 | Complete |
| VAL-03 | Phase 2 | Complete |
| VAL-04 | Phase 2 | Complete |
| VAL-05 | Phase 2 | Complete |
| VAL-06 | Phase 2 | Complete |
| DATA-01 | Phase 1 | Complete |
| DATA-02 | Phase 4 | Complete |
| DATA-03 | Phase 4 | Complete |
| DATA-04 | Phase 4 | Complete |
| DATA-05 | Phase 4 | Complete |
| DATA-06 | Phase 4 | Complete |
| DATA-07 | Phase 1 | Complete |
| LLM-01 | Phase 3 | Complete |
| LLM-02 | Phase 1 | Complete |
| LLM-03 | Phase 3 | Complete |
| LLM-04 | Phase 3 | Complete |
| LLM-05 | Phase 3 | Complete |
| LLM-06 | Phase 1 | Complete |
| EXT-01 | Phase 1 | Complete |
| EXT-02 | Phase 1 | Complete |
| EXT-03 | Phase 2 | Complete |
| EXT-04 | Phase 2 | Complete |
| EXT-05 | Phase 3 | Complete |
| API-01 | Phase 2 | Complete |
| API-02 | Phase 3 | Complete |
| API-03 | Phase 1 | Complete |
| API-04 | Phase 3 | Complete |
| EVAL-01 | Phase 1 | Complete |
| EVAL-02 | Phase 1 | Complete |
| EVAL-03 | Phase 5 | Complete |
| EVAL-04 | Phase 5 | Complete |
| EVAL-05 | Phase 5 | Complete |
| EVAL-06 | Phase 5 | Complete |
| EVAL-07 | Phase 5 | Complete |
| EVAL-08 | Phase 5 | Complete |
| EVAL-09 | Phase 6 | Complete |
| CI-01 | Phase 1 | Complete |
| CI-02 | Phase 6 | Complete |
| CI-03 | Phase 6 | Complete |
| CI-04 | Phase 6 | Complete |
| RES-01 | Phase 6 | Complete |
| RES-02 | Phase 6 | Complete |
| RES-03 | Phase 1 | Complete |
| AGT-01 | Phase 3.1 | Complete |
| AGT-02 | Phase 3.1 | Complete |
| AGT-03 | Phase 3.1 | Complete |
| AGT-04 | Phase 3.1 | Complete |
| AGT-05 | Phase 3.1 | Complete |
| AGT-06 | Phase 3.1 | Complete |
| AGT-07 | Phase 7 | Complete |
| DGEN-01 | Phase 7 | Complete |
| MEAS-01 | Phase 7 | Complete |

**Coverage:**
- v1 requirements: 66 total
- Mapped to phases: 66
- Unmapped: 0 ✓

---
*Requirements defined: 2026-10-03*
*Last updated: 2026-11-06 after adding Phase 7 (AGT-07; DGEN-01 and MEAS-01 moved from v2)*
