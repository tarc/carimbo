# Requirements: carimbo

**Defined:** 2026-12-04
**Core Value:** Measured quality: a reproducible eval suite that exercises the real pipeline, compares runs, gates CI on regressions and publishes a results table.

## v1.1 Requirements

Milestone v1.1 "Review debt": settle the review findings carried over from v1.0 (the 16 todos in `.planning/todos/pending/`, deferred at the v1.0 close) without moving any measured evidence.

**Done rule:** a requirement tied to a review finding is satisfied when the finding is fixed, or closed as won't-fix with a written reason in its review ledger (`.planning/phases/<phase>/<phase>-REVIEW-DISPOSITION.md`). A fix that would move frozen evidence (DEBT-17) or need a paid model call is not allowed; such a finding is closed with that reason instead.

### Grader and tests

- [x] **DEBT-01**: The offline grader's schema-validity verdict rejects what the .NET extractor rejects: trailing newlines in pattern-checked fields and impossible calendar dates, with a test for each (Phase 1 WR-06)
- [x] **DEBT-02**: The DANFE totals-label test fails when VALOR DO ICMS, BASE DE CÁLCULO DO ICMS or DESCONTO is missing from its printed position (Phase 2 WR-01)
- [x] **DEBT-03**: The text-equals-XML test proves every graded string is printed as the DANFE prints it, or its claim is narrowed to the strings it lists, recorded as a superseding note rather than a rewrite of D-40 (Phase 4 WR-02)
- [x] **DEBT-04**: The compose loopback test checks every published port in short and long syntax, quoted or not, and forbids `network_mode: host` (Phase 3 WR-03)

### Synthetic data

- [x] **DEBT-05**: Synthetic recipient names never contain ` - `, asserted by a test, with the limit recorded in `docs/DANFE-MAPPING.md` (Phase 2 WR-02)
- [x] **DEBT-06**: A twin's `barcode_unreadable` tag follows its own `barcode_readable` flag and never inherits the base's (Phase 4 WR-04)
- [x] **DEBT-07**: The skeleton `carimbo-datagen` commands do not load the scan stack, or the `cli.py` docstring stops claiming they do not (Phase 4 WR-03)

### Pipeline

- [x] **DEBT-08**: An infrastructure failure whose attempts provably got no billable provider response is charged US$0 instead of the reserve, so an outage surfaces as failures rather than a cost-cap stop; failures that may have been billed keep the reserve (D-62) (Phase 2 WR-04)
- [x] **DEBT-09**: Host shutdown disposes the Anthropic gateway that the cost-accounting decorator created, never an instance a test supplied (Phase 2 WR-05)
- [x] **DEBT-10**: The trace-exporter switch and its startup line follow the endpoint the OTLP exporter actually uses, including the precedence of `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT`, and log only scheme, host and port (Phase 3 WR-02)
- [x] **DEBT-11**: A replayed response reports the pricing version that priced its attempts, with a marker when they differ, not the host's current version (Phase 3 WR-04)

### Info findings

- [x] **DEBT-12**: Phase 1 info findings IN-01 to IN-09 each end fixed or closed with a reason
- [x] **DEBT-13**: Phase 2 info findings IN-01 to IN-08 each end fixed or closed with a reason
- [x] **DEBT-14**: Phase 3 info findings IN-01 to IN-03 each end fixed or closed with a reason
- [x] **DEBT-15**: Phase 3.1 info findings IN-01 to IN-18 each end fixed or closed with a reason
- [x] **DEBT-16**: Phase 4 info findings IN-01 to IN-08 each end fixed or closed with a reason

### Frozen evidence and closeout

- [x] **DEBT-17**: At the end of the milestone, `data/dataset`, prompt extract-003, `evals/reports`, `evals/results`, `evals/fixtures` and `evals/gate/ci-subset.json` are byte-identical to the `v1.0` tag, `just dataset-check`, `just replay-all` and `just replay-gate` pass, and no live recipe was run
- [x] **DEBT-18**: Every review ledger of Phases 1 to 4 and 3.1 reads `open: 0`, each closed finding carries its commit or its won't-fix reason, and all 16 carried-over todos are in `.planning/todos/completed/`

## Future Requirements

Deferred past v1.1. Tracked, not in the current roadmap. IDs as in `milestones/v1.0-REQUIREMENTS.md`.

### Measurement differentiators

- **MEAS-02**: k≥3 replicates per case with noise floor and flaky-case list
- **MEAS-03**: Paired significance testing in `compare` beyond the exact McNemar test on text-layer cases (D-45)
- **MEAS-04**: Validator mutation and property tests

### Data differentiators

- **DGEN-02**: 2–3 DANFE layout variants

### Milestone 2 of the brief: The agent

- **AGNT-01**: MCP tool server (vendor lookup, PO match, duplicate/near-duplicate check, categorization) backed by Postgres
- **AGNT-02**: Agent loop reaching approve/reject/escalate with reason and evidence within a step budget, over those tools
- **AGNT-03**: Decision evals at scale, including a calibrated LLM-as-judge

### Milestone 3 of the brief: Production hardening

- **HARD-01**: Temporal workflow with all model/tool calls as activities
- **HARD-02**: Async intake API with three idempotency layers and side-effect keys
- **HARD-03**: End-to-end OpenTelemetry tracing and per-invoice cost attribution; full README publication

## Out of Scope

| Feature | Reason |
|---------|--------|
| Any fix that moves frozen evidence (new prompt or repair-prompt version, dataset bytes, published runs, gate baseline) | v1.1 keeps the v1.0 evidence byte-identical; the finding is closed with that reason |
| Paid model calls | v1.1 needs none; every check runs offline or from replay fixtures |
| New review findings beyond the 16 carried-over todos | v1.1 covers the carried-over items only; new ones go to a later milestone |
| Real customer/personal data | Synthetic only (D-14) |
| Real payments, ERP or SEFAZ integration | Side effects simulated |
| UI beyond API + CLI + reports | Not what the project demonstrates |
| Multi-tenant auth | Single static API key suffices |
| Model fine-tuning | Not part of the thesis |
| Agent frameworks | Hide the loop being demonstrated (D-08) |
| Generic eval framework / DSL / results DB / UI | Harness stays purpose-built |
| Live paid evals on every PR | Cost; PRs replay from fixtures |

## Traceability

Which phases cover which requirements. Filled during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| DEBT-01 | Phase 8 | Complete |
| DEBT-02 | Phase 8 | Complete |
| DEBT-03 | Phase 8 | Complete |
| DEBT-04 | Phase 8 | Complete |
| DEBT-05 | Phase 9 | Complete |
| DEBT-06 | Phase 9 | Complete |
| DEBT-07 | Phase 9 | Complete |
| DEBT-08 | Phase 10 | Complete |
| DEBT-09 | Phase 10 | Complete |
| DEBT-10 | Phase 10 | Complete |
| DEBT-11 | Phase 10 | Complete |
| DEBT-12 | Phase 10 | Complete |
| DEBT-13 | Phase 8 | Complete |
| DEBT-14 | Phase 10 | Complete |
| DEBT-15 | Phase 11 | Complete |
| DEBT-16 | Phase 9 | Complete |
| DEBT-17 | Phase 11 | Complete |
| DEBT-18 | Phase 11 | Complete |

**Coverage:**
- v1.1 requirements: 18 total
- Mapped to phases: 18
- Unmapped: 0 ✓

---
*Requirements defined: 2026-12-04*
*Last updated: 2026-12-04 after the v1.1 roadmap (Phases 8-11) was created*
