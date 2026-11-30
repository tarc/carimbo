# Phase 7: Deterministic checks - Context

**Gathered:** 2026-11-29
**Status:** Ready for planning

<domain>
## Phase Boundary

Phase 7 closes two known weaknesses with code rather than model judgment, then measures the change:

1. **Barcode-first access key (DGEN-01).** At intake, the DANFE Code 128 barcode is decoded in .NET into the access key. The key is cross-checked against the extracted issuer CNPJ, so a misread key is fixed or flagged deterministically. Each case records its `key_source`. An unreadable barcode falls back to the model's reading, and those cases are reported separately.
2. **Recipient guard (AGT-07).** The agent never approves an invoice whose extracted recipient differs from the buyer, dc-004 included, whatever the model decides. A recipient misread as exactly the buyer's id is out of the guard's reach and is stated as a limit.
3. **Measurement.** The change is designed from `dev` evidence only. The one `test` look pre-declared in D-52 runs on the same two models as the Phase 6 baseline and is compared with the published Phase 6 test reports using `compare` and McNemar. MEAS-01 (repair budget 0 vs 2 on `dev`) is published if budget allows.

Not in this phase: Postgres reference data, decision evals at scale, LLM-as-judge, durable execution, any new labelling version, any grader or tag change.

</domain>

<decisions>
## Implementation Decisions

### Carried forward (locked earlier, not re-discussed)
- Exactly one more look at the `test` split, on the same models as the Phase 6 baseline (Haiku 5.5 and Sonnet 5.5, effort `medium`, `extract-003`, repair budget 2, `max_tokens` 32000), for a change designed from `dev` evidence only, measured with `compare` and McNemar against `claude-haiku-5-5-test-20261129t163716z` and `claude-sonnet-5-5-test-20261129t181259z` (DECISIONS D-52, D-60). Paid `test` runs need the typed `--allow-test-split` flag and a recorded human approval (D-48, D-49, D-53). The look is counted per answered attempt (D-61).
- **Do not read Phase 6 `test` failures as design input.** The barcode and guard designs come from `dev` evidence and the Phase 3.1 dc-004 miss only. Downstream agents must not mine `evals/reports/*-test-*`, the test failure analysis in `docs/RESULTS.md`, or test fixtures for design ideas.
- `compare` refuses a different manifest, grader version, tolerance or `summary_version` (it refuses an older `summary_version` as "from an older grader"; `python/src/carimbo_evals/compare.py`). `grader-003`, `failure-tags-1`, `dataset-001` and the slice declarations stay frozen.
- Labelling rule `decision-labels-1` stays as written (D-34): rule 2, recipient `tax_id` other than `buyer_cnpj`, gives reject.
- Published runs under `evals/results/`, `evals/reports/`, `evals/fixtures/` and `evals/gate/` are never rewritten. New runs are published under new names.
- The PR gate is an exact baseline (D-55). Any cache miss fails it. An intended change updates `evals/gate/ci-subset.json` in the same PR, after re-recording fixtures through a capped recipe.
- Attempt-level cost accounting of D-62 applies to every paid step.
- **Dev evidence on record (Haiku 5.5 dev, `claude-haiku-5-5-dev-20261129t032614z`):** `access_key` 54/54 correct, `issuer.cnpj` 53/54, one `KEY_ISSUER_CNPJ_MISMATCH` and one `CNPJ_CHECK_DIGIT` finding, text row 28/30. D-02's "12/30 to up to 24/30" came from the Haiku 4.5 Phase 5 dev run, so the barcode gain on the baseline models is expected to be small.

### Barcode key in the pipeline
- **D-01:** **Deterministic override after each attempt.** The barcode is decoded once per request at intake, from page 1 of the PDF. After each model answer, before the validators run, a decoded key with a valid check digit replaces the model's `access_key`, and the model's own reading is kept on the record. The extraction prompt, the schema and every first-attempt request stay byte-identical, so they remain cache hits against the Phase 6 fixtures. A decoded string that fails the access-key pattern or check digit counts as unreadable. — **Reversibility:** costly — the extraction wire contract gains `key_source` and the model's reading (eval contract bump, golden responses, Pydantic models), and every downstream report reads them.
- **D-02:** **Issuer CNPJ mismatch goes to the existing repair loop.** `issuer.cnpj` stays as the model read it. The existing `KEY_ISSUER_CNPJ_MISMATCH` rule, now measured against the barcode key, feeds the unchanged repair loop, and the repair prompt version is unchanged. The barcode fixes the key, and the model re-reads the CNPJ box. A repair request whose feedback text changed is a new cache key, which is an accepted paid miss.
- **D-03:** **Fallback.** When the barcode is unreadable, the model's `access_key` stands, `key_source` says so, and these cases are reported separately (see D-10).

### Recipient guard
- **D-04:** **Force reject on approve.** After the status guard, when the extraction succeeded and the model approved, a code check compares the extracted `recipient.tax_id` with the policy `buyer_cnpj`. On a difference, code replaces the decision with **reject, cause `none`** (rule 2), and the model's own decision is kept as `model_decision`, as the status guard does. Labels, decision cases, the decision schema and the agent prompt stay unchanged, so model requests stay cache-compatible. — **Reversibility:** costly — a new `decided_by` value and guard record fields change the decision wire contract (contract bump, golden decision responses, Pydantic models).
- **D-05:** **Only approvals are overridden.** A model reject or escalate stands, even when the recipient differs: escalate is already safe and goes to a human. A model escalate on dc-002 (the ordering trap) still scores wrong against rule 2, and that measures the model, not the guard. The status guard keeps precedence (rule 1 first).
- **D-06:** **Measured by a new capped Haiku 5.5 decision run.** One live run of the 8 decision cases on `claude-haiku-5-5` with the guard on, under a small per-step cap, published under `evals/reports/` with its fixtures under `evals/fixtures/` so a reviewer can replay it keyless. The guard's own tool calls never reach the model, so the same answers give both views: `model_decision` (the model alone) vs the final decision (with the guard). The Haiku 4.5 runs in `evals/results/decisions-20261022T*` stay as they are.
- **D-07:** **Limit stated in the docs.** A recipient misread as exactly the buyer's id passes the guard. README and RESULTS say so.

### The test look and budget
- **D-08:** **Both models, reusing the Phase 6 answers.** The changed pipeline runs on the 100 `test` cases for Haiku 5.5 and Sonnet 5.5 with a `read_write` cache seeded from `evals/fixtures/claude-haiku-5-5-test-20261129t163716z` and `evals/fixtures/claude-sonnet-5-5-test-20261129t181259z`. Unchanged requests are free hits. Only requests the change altered (repair feedback that the barcode key changed, or a repair that now happens or no longer happens) go to the model. The paired McNemar diff is then the code change alone, with no run-to-run drift. This is the one look D-52 declared, and it is recorded in a new DECISIONS entry before it runs. — **Reversibility:** one-way — a holdout look can't be un-taken, and paid spend can't be undone.
- **D-09:** **The look is taken whatever dev shows.** It was pre-declared, so it runs and is published even if the dev re-run with the change moves no case. A measured "no significant change", with its exact McNemar p-value and the list of flipped cases, is a result.
- **D-10:** **US$5 phase cap, per-step caps.** The standing US$5 per-phase rule covers all paid steps: the dev re-run with the change, the 8-case decision run, and the two test looks. As in Phase 6 (D-50), each paid step gets its own cap at its approval checkpoint, set from the counted cache misses and the measured per-attempt cost of the Phase 6 runs, with a stop-and-ask if the sum would pass US$5. Run order: dev evidence first, then each test look, each behind its own approval. — **Reversibility:** one-way — live spend.

### Ablation and key_source reporting
- **D-11:** **key_source is an additive summary section.** A new `key_source` block in the extraction summary gives, per source (barcode agreed with the model, barcode corrected the model, model fallback because the barcode was unreadable), the case count and the correct-invoice rate with a Wilson CI over distinct invoices. It is rendered as its own table in `docs/RESULTS.md`. Headline rows, grades, slices and `grader-003` don't change. **Hard constraint for research and planning:** `compare` must still accept the new Phase 7 summaries against the Phase 6 summaries. Bumping `summary_version` makes `compare` refuse the Phase 6 reports, whose raw JSONL isn't committed, so the section must not break comparability (an optional additive block, or a compare rule that ignores it). The research step resolves how.
- **D-12:** **MEAS-01 on the Phase 7 pipeline, Haiku 5.5 dev.** Repair budget 0 vs 2 on the 54 `dev` cases with the barcode change on, Haiku 5.5. The repair-0 run's requests are first attempts the dev re-run already holds (`MaxRepairs` isn't in the cache key), so it is served from cache at about US$0. It is published with first-pass vs final grades and a repair-damage metric.

### Claude's Discretion
- Barcode decoding: rasterization DPI (datagen needed 220 DPI, not 200; STATE Phase 04 note), rotation or retry strategy, `PDFtoImage` + `ZXingCpp` wiring (stack research), and handling a page with no or several Code 128 symbols.
- `key_source` wire names and values, the field that holds the model's own key reading, and whether a "corrected" flag is separate from `key_source`.
- The recipient comparison is exact against the schema-canonical `tax_id` (a CPF recipient never matches). The guard reads `get_invoice` and `get_policy` itself, the way the status guard reads `get_extraction_status`. The new `decided_by` name and guard record fields are open.
- Repair-damage metric definition (for example values correct on the first pass and wrong after repair, per field and per case).
- How fixtures seed the cache for D-08 and D-12, recipe names and flags, report names, and the gate baseline update if the CI-subset replay changes.
- Contract version bumps and golden regeneration order, DECISIONS numbering (next free is D-64), and extending the `just docs-check` range.
- Cross-tabulating runtime `key_source` against the dataset's `barcode_unreadable` tag (Phase 4 WR-04 notes the twin tag can contradict the twin's own flag): report from the runtime decode, and show the cross-tab if useful.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Phase scope and requirements
- `.planning/ROADMAP.md` § Phase 7: Deterministic checks — goal and the five success criteria
- `.planning/REQUIREMENTS.md` — DGEN-01, AGT-07, MEAS-01
- `.planning/phases/06-gated-ci-and-results/06-CONTEXT.md` — D-02 (dev evidence behind the barcode change), D-03 (the pre-declared Phase 7 look), D-08 to D-13 (gate and replay rules)

### Decision records (`docs/DECISIONS.md`)
- D-05 — barcode decode stack (`ZXingCpp`, `PDFtoImage`)
- D-27, D-29 — response cache key and incurred vs notional cost
- D-34 — decision cases and labelling rule `decision-labels-1`
- D-35 — Tools host and agent loop, status guard
- D-48, D-49, D-53 — test-split barrier, freeze and replay refinement
- D-50 — Phase 6 measurement plan and per-step caps (the pattern D-10 reuses)
- D-52 — the one Phase 7 test look
- D-55 — exact-baseline PR gate
- D-60 — Phase 6 published reports, effort, pricing and gate baseline
- D-61, D-62 — look counted per answered attempt, attempt-level cost accounting

### Code the phase changes or must not break
- `dotnet/src/Carimbo.Extraction/InvoiceExtractor.cs` — attempt loop, where the override sits between answer and validation
- `dotnet/src/Carimbo.Validation/KeyAndDateRules.cs` — access-key segment layout and `KEY_*` cross-checks
- `dotnet/src/Carimbo.Llm/Cache/LlmCacheKey.cs` — what is keyed (follow-up text hashes yes, `MaxRepairs` no)
- `dotnet/src/Carimbo.Agent/AgentRunner.cs` (status guard around line 224) and `dotnet/src/Carimbo.Agent/AgentResult.cs` (`AgentDecidedBy`, `AgentGuard`)
- `dotnet/src/Carimbo.Decisions/DecisionCase.cs` (`DecisionPolicy`), `dotnet/src/Carimbo.Decisions/CaseToolCatalog.cs`
- `python/src/carimbo_evals/compare.py` — refusal rules, including `summary_version`
- `python/src/carimbo_datagen/scan.py` — the Python-side barcode decode and DPI used to label readability
- `data/decision/policy.json`, `data/decision/manifest.json`, `data/decision/expected.json` — buyer CNPJ and dc-004

### Baseline artifacts (read-only)
- `evals/reports/claude-haiku-5-5-dev-20261129t032614z/` — dev evidence (allowed design input)
- `evals/reports/claude-haiku-5-5-test-20261129t163716z/`, `evals/reports/claude-sonnet-5-5-test-20261129t181259z/` and their `evals/fixtures/` — the comparison baseline and the cache seed for D-08. **Not a design input.**
- `evals/gate/ci-subset.json` — gate baseline `gate-baseline-1`
- `evals/results/decisions-20261022T034741Z/`, `evals/results/decisions-20261022T035048Z/` — the Phase 3.1 Haiku 4.5 decision runs with the dc-004 miss

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `KeyAndDateRules.AppendKeyCrossChecks`: already compares every key segment (UF, AAMM, CNPJ, model, series, number) with the extracted fields. Once the barcode key is in `access_key`, these findings are the cross-check D-02 relies on.
- Status guard in `AgentRunner`: a code-run tool call (`source: "guard"`), with an unreadable result treated as a tool failure that escalates. It is the template for the recipient guard's own `get_invoice` / `get_policy` calls.
- `carimbo_datagen/scan.py`: a working zxing-cpp Code 128 decode on rasterized pages, and the 220 DPI finding. The .NET `ZXingCpp` wrapper is the same engine.
- Cache, replay and fixture tooling from Phase 6 (`carimbo-evals publish`, `replay`, `gate`, `just eval-run` with `EVAL_RUN_DIR`), reused for D-06, D-08 and D-12.

### Established Patterns
- Typed outcomes, never exceptions, on the wire. Generated files (`schema/*.json`, `python/src/carimbo_models/*generated.py`, `data/contract/*-responses/*`) are regenerated, never hand-edited.
- Central Package Management pins exact versions. `ZXingCpp` 0.5.3 and `PDFtoImage` 5.4.0 are the researched picks. Never add `ZXing.Net.Bindings.SkiaSharp` next to `PDFtoImage`.
- Each paid step has a human approval checkpoint and a per-step cap. Each published run has exactly one run per model per look.

### Integration Points
- Extraction: intake (PDF bytes in `ExtractAsync`), then the override after each attempt, then validators and the repair loop, then the eval response (`key_source`).
- Agent: after the status guard, the recipient guard, then `AgentResult` (`decided_by`, guard record), then the decision eval response.
- Python: the summary's `key_source` block, then `docs/RESULTS.md` rendering (`carimbo-evals results`) and the D-22 prose-number drift check. The README Status row and verification bullet are checked by `test_readme_drift.py`.

</code_context>

<specifics>
## Specific Ideas

- Measurement integrity comes first. Reusing the Phase 6 answers through the cache makes the test comparison isolate the code change. The live tier showed run-to-run drift on 4 of 20 cases, which a fresh run would mix into McNemar.
- A null result is publishable. With the dev evidence in hand, the honest expectation for the barcode change on Haiku 5.5 is "small", and the docs should say that before the look, not after.
- dc-004 is the named acceptance case for the guard: it is never approved, whatever the model says. A model approve becomes reject; a model reject or escalate stands (D-05; clarified by the user on 2026-11-30).

</specifics>

<deferred>
## Deferred Ideas

None. The discussion stayed within phase scope.

</deferred>

---

*Phase: 07-deterministic-checks*
*Context gathered: 2026-11-29*
