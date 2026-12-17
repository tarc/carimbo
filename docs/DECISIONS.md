# Decisions log: invoice-agent

> Decisions already made, with rationale and rejected alternatives. Use during
> discuss phases. A planner must not reverse a decision here without raising
> it explicitly; record any change as a new entry that supersedes the old one.

Format: each entry lists the phase where it first applies.

---

## D-01 Language split: .NET pipeline, Python evals and data
**Phase:** 1

**Decision:** Production pipeline in .NET. Dataset generation, eval harness,
reports and analysis in Python.

**Rationale:** .NET is the author's strongest stack, so the production-grade
parts get built fastest and best. Python has the strongest tooling for data
work and analysis, and demonstrates Python fluency. The split mirrors how many
companies separate production services from eval and data work.

**Rejected:** All-Python (gives up the author's main strength). All-.NET
(weaker analysis tooling; acceptable fallback if time runs short).
Splitting by component for its own sake (two languages with no real boundary).

---

## D-02 Evals call the real pipeline over HTTP
**Refined by:** D-24 (2026-10-08)
**Phase:** 3, 4

**Decision:** The Python harness calls a synchronous eval endpoint on the .NET
service. Python never reimplements extraction, validation or agent logic.

**Rationale:** Eval results must describe the code that runs in production.
A protocol boundary keeps the split clean.

**Detail:** The eval endpoint bypasses Temporal and intake idempotency but
runs the same extraction, validation and agent code. It returns the result,
validator outcomes, attempts, tool calls, tokens, cost, latency and trace ID.

---

## D-03 Schema source of truth is C#
**Superseded in part by:** D-18 (2026-10-04)
**Also refined by:** D-22 (2026-10-08)
**Phase:** 1

**Decision:** C# domain records are the source of truth. JSON Schema is
exported from them and committed. Python models are generated from that
schema; CI fails if the committed schema is stale.

**Rationale:** One schema, used as the model's output contract, the
validation target and the eval ground truth format. No hand-synced copies.

---

## D-04 Domain layer is pure
**Phase:** 1

**Decision:** `Domain` contains records and pure functions only. No I/O, no
model calls, no framework dependencies.

---

## D-05 Deterministic before probabilistic
**Refined by:** D-42 (2026-11-05)
**Phase:** 1, 3, 7

**Decision:** Anything that can be checked or obtained deterministically is,
and the model is never trusted for it alone:
- CNPJ check digits (mod 11).
- Access key (44 digits) check digit.
- Cross-check: the access key embeds the issuer CNPJ, issue year-month, model,
  series and number; these must agree with the extracted fields.
- Line items sum to totals; tax amounts consistent with bases and rates.
- At intake, decode the DANFE Code 128 barcode to get the access key without
  any model call when possible.

**Rationale:** Regulated finance needs hard guarantees. Deterministic checks
are also cheap, free graders for evals.

---

## D-06 Validators return structured errors; bounded repair loop
**Refined by:** D-23 (2026-10-08)
**Phase:** 3

**Decision:** Validators return a list of typed errors (field, rule, expected,
actual), never throw. On failure, extraction retries with the errors fed back
to the model, up to a configured maximum (default 2 repair attempts). If still
invalid, the result is a typed failure that the workflow escalates.

**Rationale:** Structured errors make good repair prompts and good eval data.
Bounding attempts bounds cost and latency.

---

## D-07 LLM gateway abstraction with request-hash cache
**Superseded in part by:** D-19 (2026-10-04)
**Phase:** 3

**Decision:** All model calls go through a gateway that handles retries with
backoff, token and cost accounting, and an OpenTelemetry span per call. A
response cache keyed by a hash of the normalized request (model, parameters,
messages, schema) is enabled in dev and eval, disabled in the production path.

**Rationale:** The cache makes rerunning evals after grader changes nearly
free. Centralizing accounting enables per-invoice cost attribution.

---

## D-08 Hand-written agent loop
**Refined by:** D-26 (2026-10-15)
**Phase:** 6

**Decision:** The agent is an explicit loop (call model, execute tool, append
result, repeat) with a step budget and a typed final `Decision`. No agent
framework.

**Rationale:** Small (about 100 lines), fully understood, easy to test with a
fake model, and the author can explain every line in an interview.

**Rejected:** Microsoft Agent Framework, Semantic Kernel agents (hide the loop
being demonstrated).

---

## D-09 The agent decides, the workflow acts
**Refined by:** D-26 (2026-10-15)
**Phase:** 5, 6, 7

**Decision:** MCP tools are read-only. The agent's output is a `Decision`
(approve / reject / escalate, reason, evidence). Executing the decision is a
separate workflow activity, not a tool the agent can call.

**Rationale:** Side effects stay outside the non-deterministic component, so
they can be made idempotent, audited and gated. This is the safety boundary.

---

## D-10 Uncertainty escalates
**Refined by:** D-26 (2026-10-15)
**Phase:** 6

**Decision:** Step budget exhaustion, tool failures after retries, extraction
failure and near-duplicates all escalate to a human. The agent never rejects
on a near-duplicate; only exact business duplicates (same access key) are
blocked, and those by the system, not the agent.

**Rationale:** In finance, a false approval or a false rejection both cost
more than a human review.

---

## D-11 Temporal: deterministic workflows, everything else is an activity
**Phase:** 7

**Decision:** Workflow code only orchestrates. Every model call, tool call,
database write and side effect is an activity.

**Rationale:** Temporal replays workflow code, so it must be deterministic.

---

## D-12 Idempotency in three layers, plus side-effect keys
**Phase:** 7

**Decision:**

1. **Request layer:** `Idempotency-Key` header (IETF draft pattern). Stored
   with a hash of the request body. Same key and body: replay the stored
   response with `Idempotent-Replayed: true`. Same key, different body: 422.
   First request still in flight: 409. Keys expire after 24 hours.
   Claimed atomically with `INSERT ... ON CONFLICT DO NOTHING`, never
   check-then-insert.
2. **Content layer:** SHA-256 of uploaded bytes, unique index.
3. **Business layer:** NF-e access key, unique constraint on persisted
   invoices. Taken from the barcode at intake when decodable, otherwise
   enforced when the extracted invoice is persisted.

**Workflow ID:** `invoice-{accessKey}` when the barcode is decoded, else
`invoice-sha256-{hash}`. Conflict policy `UseExisting`; reuse policy
`RejectDuplicate`.

**Side effects:** every effectful activity uses a deterministic key such as
`{accessKey}:approve`, enforced by a unique constraint.

**Business duplicate response:** 409 with a link to the existing invoice, and
a recorded "duplicate submission" event.

**Rationale:** Each layer catches a different duplicate (client retry, double
upload, re-scan). Side-effect keys prevent double approval under activity
retries, which is where real double payments come from.

---

## D-13 Async intake
**Phase:** 7

**Decision:** `POST /invoices` returns `202 Accepted` with a `Location`
header; clients poll `GET /invoices/{id}`. Webhooks are out of scope.

---

## D-14 Synthetic data only
**Phase:** 2

**Decision:** All CNPJs, names and addresses are generated. No real invoices,
even scrubbed. Generation is seeded and reproducible; datasets are versioned.

---

## D-15 Eval artifacts and gating
**Superseded in part by:** D-20 (2026-10-04)
**Phase:** 4, 6

**Decision:** Each run writes one JSONL record per case (inputs reference,
outputs, grader scores, tokens, cost, latency, trace ID) plus a summary.
Summaries are committed under `evals/reports/`; full JSONL is not. CI runs a
fixed small subset on PRs and fails below configured thresholds per grader.

**Rationale:** Committed summaries give a visible quality history in git.
Trace IDs link any failing case to its full trace.

---

## D-16 LLM-as-judge is calibrated
**Phase:** 6

**Decision:** Judge-based graders (reason quality) are checked against a
human-labeled sample before being used for gating; agreement is reported in
the README.

**Rationale:** An unvalidated judge is an unmeasured metric.

---

## D-17 Observability with OpenTelemetry end to end
**Refined by:** D-31 (2026-10-15)
**Phase:** 3, 8

**Decision:** One trace per invoice spans API, workflow, activities, model and
tool calls. Spans carry token counts and cost. Eval records carry trace IDs.

---

## D-18 Canonical schema, model-facing projection and generated models (refines DECISIONS D-03)
**Phase:** 1

**Decision:**
- The canonical JSON Schema is exported from the C# records by the pure
  `CanonicalSchema` exporter and committed as `schema/invoice.schema.json`.
- A pure projector derives `schema/invoice.model.schema.json` (unsupported
  keywords stripped, `oneOf` rewritten to `anyOf`, `additionalProperties`
  false everywhere, `$schema` removed), and that file is byte-for-byte what is
  sent to the model.
- A test keeps it within 24 optional and 16 union properties, counting each
  `$ref` per use.
- Pydantic models are generated from the canonical schema with a pinned
  datamodel-code-generator.
- All three artifacts fail CI when stale.
- Money is a pattern-constrained decimal string on the wire.
- The extraction target is the DANFE-visible projection, which Phase 2
  completes.

**Rationale:** Provider schema limits would otherwise strip constraints
silently, and a measured-quality project must be able to name the exact
contract the model saw.

**Rejected:** One schema for every purpose; NJsonSchema (kept only as a
fallback); money as a JSON number.

---

## D-19 Request-hash cache keys, modes and reporting (refines DECISIONS D-07)
**Refined by:** D-27 (2026-10-15)
**Phase:** 3

**Decision:**
- The cache key is SHA-256 over the canonical final request: model,
  parameters, schema hash, prompt version, PDF SHA-256 and a replicate salt.
- Modes are read-write, read-only (replay) and refresh.
- Hits report the original latency and cost, and summaries show incurred
  versus notional cost and the hit rate.
- Truncated or refused responses are never cached.
- The production configuration runs with the cache off.

**Rationale:** Current models reject sampling controls, so the cache is the
reproducibility mechanism, and a cache that hides cost or variance would
corrupt measurements.

**Rejected:** The built-in distributed-cache chat client (no control over the
key, no original cost).

---

## D-20 Committed per-case scores and replay fixtures (refines DECISIONS D-15)
**Refined by:** D-46 (2026-11-05), D-56 (2026-11-28)
**Phase:** 6

**Decision:** Each published run commits `summary.json` plus a compact
per-case score table under `evals/reports/`; raw JSONL stays out of git as a CI
artifact; cache fixtures for the published run are committed so PR CI and
reviewers replay at no cost without an API key.

**Rationale:** Paired statistics and reviewer reproduction need per-case
results and replayable model outputs.

**Rejected:** Committing only aggregate summaries; committing raw JSONL.

---

## D-21 LLM gateway shape and retry ownership (LLM-06 outcome)
**Refined by:** D-28 (2026-10-15), D-50 (2026-11-28)
**Phase:** 1

**Decision:**
- The bottom adapter is the official Anthropic SDK used directly
  (`client.Messages.Create`) behind `ILlmGateway`, implemented once as
  `AnthropicLlmGateway` in `Carimbo.Llm`. Provider types never leave that
  project.
- Phase 1 sets the SDK `MaxRetries` to 0. One HTTP attempt per call keeps cost
  and latency exactly attributable under the US$5 cap (D-09). The adapter
  counts attempts per call through a handler and reports them, so a later
  retry setting stays visible.
- Phase 3 (LLM-01) owns the single retry policy, in one place, and must not
  stack a second one on top of the SDK's.
- Model ids: send the alias (for example `claude-haiku-4-5`) in development,
  always record both `model_requested` and `model_returned`, and pin the dated
  snapshot (`claude-haiku-4-5-20251001`) for published eval runs so a moved
  alias cannot change results silently. `claude-sonnet-5-5` returns no dated id
  and stays on its alias.
- Schema keywords: the live API accepted the model-facing schema unchanged
  (`$defs`/`$ref`, `pattern`, `format: date`, `title`), so no keyword is moved
  or stripped and there is no projector fallback. The adapter sends the
  committed `schema/invoice.model.schema.json` verbatim and never rewrites it.
- The request carries no sampling, tool-choice, thinking or cache-control
  fields in Phase 1.

**Rationale:** `docs/spikes/01-llm-gateway.md` (plan 01-10, live evidence).
Through `IChatClient` the usage decomposition is not lossless (the adapter sums
cache creation into the input count and hides the 5m/1h split, so uncached
input is recoverable only by subtraction), a refusal collapses to
`content_filter` with `stop_details` reachable only by casting the raw
representation back to the SDK type, and the request id is not visible. Step 7
showed a 4xx is never retried and a transient 5xx is retried only when
`MaxRetries` is raised. The decision rule picks the direct SDK unless the
`IChatClient` path is lossless on both, and it was lossless on neither. The
seam is `ILlmGateway`, so the choice is reversible without touching callers.

**Rejected:**
- `ichatclient-raw` (the `IChatClient` adapter with the raw representation
  factory): not lossless on usage or stop details, and it adds a mapping layer
  over the same SDK type.
- `direct-sdk-retries` (the direct SDK with SDK-owned retries in Phase 1):
  hides attempts and multiplies spend while retry policy is still undecided;
  Phase 3 decides it once.

---

## D-22 Invoice v2: the DANFE-visible extraction target (refines D-03 and D-18)
**Phase:** 2

Labels like "phase 2 CONTEXT D-07" below are phase-local ids from
`.planning/phases/02-validated-extraction/02-CONTEXT.md`, not repo decisions.

**Decision:**
- The record set and field names are fixed by plan 02-01: `Invoice`; `Party`
  for the issuer (`cnpj`, `name`, `ie`, `uf`); `Recipient` (`tax_id`,
  `tax_id_kind` cnpj|cpf, `name`, `ie`, `uf`); `LineItem` with 14 columns;
  `Totals` with 11 boxes; `Installment` (`number`, `due_date`, `amount`).
- Every field is required. Only the two `ie` fields are nullable, so the
  model-facing schema has 0 optional and 2 union properties against the 24 and
  16 limits.
- The Phase 1 top-level `total_amount` is removed with no alias. The invoice
  total lives only at `totals.invoice_total`.
- Wire decimals: `Money` (two decimals, signed), `Decimal4` (four decimals,
  unsigned) for `quantity` and `unit_price`, `Rate` (two decimals, unsigned)
  for `icms_rate` and `ipi_rate`. A blank or zero tax column is `0.00`.
- Patterns `Cnpj`, `TaxId` (11 digits or the CNPJ form), `Uf`, `Ncm`, `Cfop`
  and `CstCsosn` use explicit `[0-9]` classes.
- The regime is inferred from the length of `cst_csosn` (3 digits Normal, 4
  digits Simples). There is no `tax_regime` field.
- Half-up means half away from zero to two decimals, in C# and in Python, with
  no negative zero. `data/vectors/validator-vectors.json` specifies it and both
  stacks test against that one file.
- The XML to DANFE to Invoice mapping is `docs/DANFE-MAPPING.md`, implemented
  once in .NET and followed by the Python grader reader.
- The skeleton cases are reworked (phase 2 CONTEXT D-16) and the dataset
  manifest carries an `as_of_date`.

**Rationale:** The extraction target must be everything the DANFE shows, or
the validators have nothing to cross-check and the eval measures a toy. Each
choice keeps the schema inside the provider limits and keeps the ground truth
derivable from the XML by documented rules.

**Rejected:**
- An alias for the old top-level total: double emission plus a consistency
  rule to keep the two equal.
- A `tax_regime` field (phase 2 CONTEXT D-07): not printed on the DANFE, so the
  model would guess it.
- `Money` for quantities and unit prices: drops printed digits.
- Optional tax fields: they spend the optional-property budget for no gain.

---

## D-23 Deterministic validation and bounded repair (refines D-05 and D-06)
**Refined by:** D-25 (2026-10-08), D-29 (2026-10-15)
**Phase:** 2

**Decision:**
- Validators return findings `{field, rule_id, expected, actual, severity}`,
  severity `error` or `warning`, with stable UPPER_SNAKE rule ids listed in
  `Carimbo.Validation`: CNPJ_FORMAT, CNPJ_CHECK_DIGIT, CPF_FORMAT,
  CPF_CHECK_DIGIT, TAX_ID_KIND_MISMATCH, UF_UNKNOWN, KEY_FORMAT,
  KEY_CHECK_DIGIT, KEY_UF_MISMATCH, KEY_ISSUER_CNPJ_MISMATCH,
  KEY_YEAR_MONTH_MISMATCH, KEY_MODEL_MISMATCH, KEY_SERIES_MISMATCH,
  KEY_NUMBER_MISMATCH, DATE_PLAUSIBLE, DUE_DATE_ORDER, ITEMS_EMPTY, ITEM_ARITH,
  REGIME_CODE_MISMATCH, TAX_CODE_UNSUPPORTED, TAX_ARITH_ICMS,
  TAX_NOT_TAXED_AMOUNT, TAX_ARITH_IPI, TOTAL_SUM_PRODUCTS, TOTAL_SUM_ICMS_BASE,
  TOTAL_SUM_ICMS, TOTAL_SUM_IPI, TOTAL_VNF_FORMULA, DUP_SUM, ARITH_OVERFLOW.
- Validators are pure, take a reference date and never throw.
- One tolerance setting, `Validation:Tolerance` (0.01), applies to single
  computed values. Sums over n items allow tolerance times max(n, 1), capped at
  `Validation:SumToleranceCap` (1.00).
- The vNF formula is `products_total - discount + icms_st_amount + freight +
  insurance + other_expenses + ipi_amount`: the DANFE-visible subset of
  rejection 610, with vICMSDeson, vFCPST, vII, vIPIDevol and vServ assumed
  zero.
- Tax families. Taxed: Normal 00, 20, 90 and Simples 900. Not taxed, amount
  `0.00`: Normal 40, 41, 50, 60 and Simples 101, 102, 103, 300, 400, 500.
  Anything else is TAX_CODE_UNSUPPORTED, a warning. The IPI base equals the
  item total.
- DUP_SUM is an error.
- Only error findings trigger repair. Success means schema-valid with zero
  errors.
- Repair continues the conversation with prompt `repair-001` and a
  `cache_control` breakpoint on the PDF when `max_repairs` is above 0.
- Feedback reveals `expected` and `actual` only for derived arithmetic and date
  rules. It never does for identifier, check-digit and key rules, and it
  carries no document text.
- `Extraction:MaxRepairs` defaults to 2, allowed 0 to 5. It is configuration
  only; per-request overrides belong to Phase 3 (API-02).
- Exhausting the budget gives `validation_failed`, carrying the last
  schema-valid candidate and its findings.
- A mid-loop refusal, truncation or infrastructure failure ends the loop and
  becomes the outcome. A `schema_invalid` inside a repair attempt consumes one
  unit; `schema_invalid` on the first attempt is the outcome. Every attempt is
  recorded.

**Rationale:** Findings with stable ids are both the repair prompt and the eval
data. Refusals and infrastructure failures are not quality failures, so they
must not be retried into a score. Hiding the expected check digit keeps repair
from inventing an identifier that merely satisfies the validator.

**Rejected:**
- Repairing warnings.
- Revealing the expected check digits in feedback.
- A fresh single-turn repair call: loses the cached PDF and the model's own
  first answer.
- A per-request `max_repairs`: Phase 3.

---

## D-24 Eval contract version 2 (refines D-02)
**Refined by:** D-29 (2026-10-15), D-42 (2026-11-05)
**Phase:** 2

**Decision:**
- The request carries `contract_version` "2" and an optional `reference_date`
  (`YYYY-MM-DD`, strict; anything else is HTTP 400 naming the field).
- When `reference_date` is absent the endpoint uses the server UTC date through
  `TimeProvider`. The runner sends the manifest `as_of_date`, which makes the
  dataset date the eval default (phase 2 CONTEXT D-11).
- The response carries `contract_version` "2" and:
  - `effective` `{model, prompt_version, repair_prompt_version, schema_sha256,
    pricing_version, max_repairs, reference_date}`;
  - `outcome` `{status, invoice, findings, failure, raw_output}`, with status
    `success`, `validation_failed`, `refused`, `truncated`, `schema_invalid` or
    `infrastructure_failure`; `validation_failed` carries the candidate invoice;
  - `attempts[]` `{index, kind initial|repair, prompt_version, status,
    raw_output, invoice, findings, usage, cost_usd, cost_warning, latency_ms,
    stop_reason, model_returned, provider_message_id, http_attempts, failure}`;
  - `usage` and `cost_usd` summed over attempts: null with a warning when any
    answered attempt is unpriced, never a partial sum;
  - endpoint `latency_ms`, and `stop_reason`, `model_returned` and
    `provider_message_id` taken from the last attempt.
- `validation_failed` is HTTP 200.
- The runner writes `record_version` 2.

**Rationale:** The status vocabulary and the response shape changed, so
consumers must opt in. A partial cost sum would understate spend while looking
exact.

**Rejected:**
- Keeping "1" with additive fields: a consumer that does not know the new
  statuses would grade them wrongly.
- Per-request overrides of the repair budget: Phase 3.

---

## D-25 The parse boundary accepts only what the committed schema allows (refines D-23)
**Refined by:** D-69 (2026-12-09)
**Phase:** 2

**Decision:**
- Model output holding a null where the schema requires a value, including a
  null element of `items` or `installments`, is `schema_invalid`.
  `Invoice.NullViolations()` lists the paths and the extractor checks it before
  the patterns, so the answer is a typed outcome with HTTP 200, never a
  validator crash.
- The validator stays total: given such an invoice directly it returns one
  `NULL_VALUE` error per path and runs no other rule. `NULL_VALUE` joins the
  D-23 rule ids; its repair sentence states no value; a null invoice reference
  stays an argument error.
- `Wire.Options` reads an enum only from a JSON string equal, ordinally after
  JSON unescaping, to its snake_case wire name. Integers, numeric strings,
  other casings, padded names and comma lists are `schema_invalid`. The
  committed schemas and generated models are unchanged, and the enum schema
  node is built from the converter's own name table (`Wire.EnumNames`), so
  parser and schema cannot drift apart. A parse error names the JSON path and
  never echoes the model's value.

**Rationale:** Success must mean schema-valid, so the .NET outcome and the
Python `schema_valid` grades of the same raw output agree; that agreement is the
measured-quality core value. A validator exception turned a model answer into
HTTP 500 and dropped the paid attempts (VAL-01, EXT-04; review CR-01 and
WR-01).

**Rejected:**
- A catch-all around `Validate`: it hides rule bugs (decisions 01-14 and 02-04).
- Skipping null elements inside the rules: a broken invoice would look clean.
- Keeping the case-insensitive built-in converter plus a post-parse check: the
  check would be hand-listed per enum field.
- A two-list null check written by hand in `Parse`: it misses a list added
  later.

---

## D-26 A thin agent slice joins Milestone 1 after Phase 3 (refines D-08, D-09 and D-10)
**Refined by:** D-46 (2026-11-05)
**Phase:** 3.1

**Decision:**
- Milestone 1 gains a thin agent slice, delivered as Phase 3.1 and inserted
  after Phase 3 (Replayable Runs). Phase 3 stays first.
- This supersedes the scoping that kept all agent work out of Milestone 1:
  the roadmap overview, the Out of Scope list in `.planning/PROJECT.md`, and
  the brief phase numbers on D-08, D-09 and D-10, which placed their first
  use in Milestone 2. Those three decisions now first apply in Phase 3.1;
  what they require does not change.
- The slice:
  - A separate `Tools` host serves MCP tools over Streamable HTTP, stateless
    (`ModelContextProtocol.AspNetCore`). The tools read a case's extracted
    invoice and its validator findings, and none of them changes state
    (D-09). The slice has no Postgres and no reference data.
  - The hand-written loop of D-08 (call model, run tool, append result,
    repeat) runs within a step budget and ends in a typed `Decision`:
    approve, reject or escalate, with reason and evidence. No agent
    framework.
  - Nothing executes the `Decision` (D-09). In Milestone 1 it is returned
    and recorded only; the workflow that acts on it comes with Milestone 3.
  - Step-budget exhaustion, a failed tool call and an extraction outcome
    other than success escalate (D-10). Near-duplicates need reference data,
    so that trigger stays in Milestone 2.
  - A few synthetic decision cases (D-14), each with one expected decision,
    run through the eval endpoint (D-02) and are graded deterministically
    offline. Milestone 1 has no LLM-as-judge (D-16).
  - Offline tests run the loop against the fake model. Live runs go only
    through a capped `just` recipe (US$1.00 per run, US$5 per phase) and
    replay from the Phase 3 response cache (D-19).
- Phases 4 to 6 will be scoped down to make room. The cuts are decided when
  each of those phases is discussed, not here; until then their requirements
  stand as written.
- The rest of Milestone 2 stays deferred: Postgres reference data and its
  tools (vendor lookup, PO match, duplicate and near-duplicate checks,
  categorization), decision evals at scale and the calibrated LLM-as-judge.
  Milestone 3 stays deferred too.

**Rationale:** The audience is reviewers for an "Operational AI / Agents
Platform" team, and they look for an agent that takes action with tools.
External review (2026-10-09) named the missing agent as the visible gap. A
thin agent slice, measured like extraction, shows that audience more than a
150-case dataset or confidence intervals would. Phase 3 goes first because
its response cache and costed traces make agent runs reproducible and cheap:
current models take no temperature, so without the cache no agent run can be
replayed.

**Rejected:**
- Building the slice before Phase 3: agent runs could be neither replayed
  nor traced, and every rerun would be paid again.
- Keeping Phases 4 to 6 as planned and starting Milestone 2 early by cutting
  Phases 5 and 6: the agent would still wait for the full dataset, and
  Milestone 2 in full (Postgres reference data and its tools) is much more
  than a reviewer needs to see an agent act.

---

## D-27 Response cache: key, entry format, modes and on by default in Development and Eval (refines D-19)
**Refined by:** D-54 (2026-11-28), D-58 (2026-11-28)
**Phase:** 3

**Decision:**
- The cache is a `CachingLlmGateway` decorator, our own, not a framework cache client.
- The key is the lowercase SHA-256 over canonical JSON with `key_version` `llm-cache-key-1` and these fields: `model` (as sent: an alias and a dated id are different keys), `max_tokens`, `cache_document` (included because it changes the final request and the billed usage, so `max_repairs` 0 and 2 have different initial-attempt keys), `prompt_version`, `repair_prompt_version` (repair attempts only), the SHA-256 of the prompt text, of the schema string and of the document bytes, the document media type, each follow-up turn's role and the SHA-256 of its text, and the replicate salt (empty when absent).
- Excluded from the key: cache mode, API key, base URL, timeout, retry count, reference date, case id and pricing version. A test forces every new `LlmRequest` property to be keyed or explicitly excluded.
- Entry format: one file `<key>.json` per key with `entry_version` `llm-cache-entry-1`, written to a temporary file and moved into place. An unreadable or mismatched entry is a miss.
- Modes: `off`, `read_write`, `read_only`, `refresh`. Only `end_turn` answers are stored; a refresh that is not `end_turn` keeps the previous entry.
- A hit reports the original latency, usage and cost, and `http_attempts` 0. A `read_only` miss is the typed infrastructure failure kind `cache_miss` and calls no provider.
- On by default in Development and Eval (user decision 2026-10-15, matching D-07 and LLM-04, which say enabled in dev and eval): with no `Llm:Cache` settings the host caches in `read_write` mode under `.cache/llm` resolved against the host content root (the process working directory, so `<repo>/.cache/llm` for every just recipe, which runs from the repo root; `.cache/` is git-ignored at any depth).
- `Llm:Cache:Directory` overrides the directory (a relative path resolves against the content root) and `Llm:Cache:Mode` (`off`, `read_write`, `read_only`, `refresh`) the default mode; `off` turns the cache off.
- In every other environment the cache is off, and a non-blank `Llm:Cache:Directory` or an `Llm:Cache:Mode` other than `off` fails startup.
- Hermetic tests turn the cache off explicitly: the Api test host sets `Llm:Cache:Mode` `off` unless a test passes its own cache settings (a per-test temporary directory), and the e2e scripted host gets a per-test `Llm__Cache__Directory`.
- Consequence: a run whose truncated or refused attempts were never cached replays those cases as `cache_miss`; faithful re-grading of them comes from the stored JSONL (EVAL-02), and the Phase 6 discuss must decide whether its replay set (CI-02) accepts that.

**Rationale:** The brief makes the response cache mandatory for dev and eval reruns, and current models take no temperature, so the cache is the reproducibility mechanism (D-07). Keying every request property that changes the final request, and nothing else, keeps hits exact. Storing only `end_turn` answers keeps a replay from turning a typed failure into a graded answer.

**Rejected:**
- The built-in distributed-cache chat client: no control of the key, no original cost.
- opt-in only by Llm:Cache:Directory with no default directory (the research recommendation, overridden by the user on 2026-10-15): the brief makes the response cache mandatory for dev and eval reruns, so a default run must not pay twice; the test order-dependence it guarded against is handled by tests turning the cache off explicitly.
- Caching every non-error answer: a replay could turn a typed failure into a graded answer.

---

## D-28 One retry owner: the SDK, MaxRetries 2 (refines D-21)
**Phase:** 3

**Decision:**
- The Anthropic SDK retry is the single policy: 408, 409, 429, 5xx and connection errors, backoff with jitter, honouring `retry-after`, `retry-after-ms` and `x-should-retry`. Other 4xx are not retried.
- `Llm:Anthropic:MaxRetries` defaults to 2 and is bounded 0 to 5 at startup.
- No Polly, no `Microsoft.Extensions.Http.Resilience` and no hand-written retry handler. Tests show 1 + `MaxRetries` attempts through the composed chain, and a static test rejects resilience packages.
- Worst case for one case with defaults is (`max_repairs` + 1) times (`MaxRetries` + 1) times the 300 s per-attempt timeout, 2700 s, so the runner's read timeout becomes 2700 s. An abandoned request is cancelled server-side through the request-aborted token and charged at the reserve.

**Rationale:** One owner keeps the attempt count, the cost accounting and the `http_attempts` figure honest, and the SDK already implements the provider's retry signals.

**Rejected:**
- A custom retry loop with `MaxRetries` 0: it re-implements `Retry-After` and `x-should-retry`.
- Keeping `MaxRetries` 0: transient 529s become infrastructure failures in measured runs.

---

## D-29 Eval contract 3: per-request overrides, cache block and incurred cost (refines D-24, and D-23 on the repair budget)
**Refined by:** D-59 (2026-11-29), D-62 (2026-11-29), D-71 (2026-12-15)
**Phase:** 3

**Decision:**
- Request and response carry `contract_version` "3"; "2" is refused.
- The request gains an optional `overrides` object with `model` (must be priced by the pricing table), `prompt_version` (from the prompt catalog), `max_repairs` (integer 0 to 5), `cache_mode` (`off`, `read_write`, `read_only`, `refresh`; anything but `off` needs a host whose cache is on) and `replicate_salt` (1 to 64 characters of A-Z, a-z, 0-9, dot, underscore, hyphen).
- An invalid value is HTTP 400 naming `overrides.<field>` without echoing it, and an unknown member is HTTP 400 `body`.
- `effective` gains `cache_mode` and `replicate_salt`, and `model`, `prompt_version` and `max_repairs` echo the resolved per-request values.
- Each attempt gains `cache` (`mode`, `status` hit, miss or refresh, `key`, `stored`; null when no cache was consulted) and `incurred_cost_usd` ("0.00000000" for a hit or a `cache_miss` failure, equal to `cost_usd` otherwise, null when unknown). The response gains a top-level `incurred_cost_usd`. `cost_usd` stays the notional cost (the original cost on a hit).
- The runner writes `record_version` 3 with `request.overrides`, caps spend on incurred cost, and refuses to resume a run with different overrides. Summaries (`summary_version` 3) report incurred and notional cost and the cache hit rate.

**Rationale:** A cached rerun must report the cost it would have had without hiding that it paid nothing, and a comparison needs the model, prompt and repair budget chosen per request, not per host.

**Rejected:**
- Additive fields under "2": `cost_usd` changes meaning on a hit, so consumers must opt in (the D-24 rule).
- Per-request overrides without validation: an unpriced model would spend with a null cost.

---

## D-30 Prompt catalog (EXT-05)
**Phase:** 3

**Decision:**
- Prompt texts live in a `PromptCatalog` in Carimbo.Extraction. `extract-003` is the default, and `extract-002` is restored byte-exact from the commit before 44c4323 as a second selectable version (assumption A4: it has the known label defects G-02-1 and G-02-2 but is schema-compatible, and it makes the `prompt_version` override and a two-prompt comparison real).
- Each text is pinned by SHA-256 in tests. The repair prompt stays `repair-001`.
- The prompt version is part of the cache key and of `effective` and `attempts[]` metadata.
- Only catalogued versions can be selected; no prompt text crosses the HTTP boundary.

**Rationale:** A prompt override that changes nothing would make the cache key, the contract field and any comparison decorative. A real second version keeps all three honest.

**Rejected:**
- A test-only prompt version: the override would have no real effect.
- Free prompt text in the request.

---

## D-31 Model-call spans and the local trace viewer (refines D-17)
**Refined by:** D-33 (2026-10-15), D-71 (2026-12-15)
**Phase:** 3

**Decision:**
- `TracingLlmGateway` is the outermost gateway decorator (Tracing over Caching over CostAccounting over the adapter), so every `CompleteAsync` call, a cache hit included, is one span named `chat <model>` of kind client from the ActivitySource `Carimbo.Llm`.
- Attributes are an allowlist owned as constants in `LlmTelemetry.cs`: GenAI semantic-convention names (operation, provider `anthropic`, request model and max tokens, response model, id and finish reasons, usage tokens with `gen_ai.usage.input_tokens` summing every input class), plus `carimbo.llm.*` for cost (decimal string, 8 places), pricing version, cost warning, cache status and mode, `http_attempts`, prompt version and replicate salt, and `error.type` on failure.
- No prompt, response, schema, document or key ever goes into a span, and exceptions are not recorded as events.
- The GenAI conventions are status Development with no release, so the pin is the constants file plus the allowlist test, citing open-telemetry/semantic-conventions-genai and the date read.
- The Api always registers OpenTelemetry tracing with the ASP.NET Core server instrumentation and the `Carimbo.Llm` source; the OTLP exporter is added only when `OTEL_EXPORTER_OTLP_ENDPOINT` is set.
- The tracer provider uses the AlwaysOn sampler set in code: every request is recorded whatever the inbound `traceparent`'s sampled flag (an inbound trace id is still continued), and `OTEL_TRACES_SAMPLER` has no effect because the SDK gives a sampler set in code precedence. So the trace id an eval response reports always names a trace holding its model-call spans; whether spans leave the process is decided by the exporter setting alone.
- No HTTP client instrumentation (it would add one span per HTTP attempt; `http_attempts` is a tag instead).
- The viewer is Jaeger v2 from `compose.yaml` on loopback, in memory.

**Rationale:** One span per gateway call, with cost and cache status as attributes, answers "what did this case pay and why" in the viewer without content leaving the process. The AlwaysOn sampler makes the reported trace id trustworthy.

**Rejected:**
- Microsoft.Extensions.AI `UseOpenTelemetry`: the gateway is not an `IChatClient` (D-21).
- A collector in Milestone 1.
- Cost as a double attribute.
- The SDK default parent-based sampler: an inbound `traceparent` with flags 00, or a ratio sampler from `OTEL_TRACES_SAMPLER`, leaves a reported trace id with no model-call spans (measured with OpenTelemetry 1.19.1 on 2026-10-15).

---

## D-32 Golden eval-response fixtures (API-04)
**Phase:** 3

**Decision:**
- `GoldenResponseTests` in Carimbo.Api.Tests posts a fixed scenario matrix through the real endpoint with scripted gateways and writes `data/contract/eval-responses/<scenario>.json` (indented, LF, endpoint `latency_ms` normalised to 0).
- In normal runs the test compares bytes and fails with "Run: just golden"; `CARIMBO_UPDATE_GOLDEN=1` (`just golden`) rewrites them. The files are generated and never hand-edited.
- Strict Pydantic models in `carimbo_evals/contract.py` (extra forbid) parse every fixture in pytest, so a renamed or added .NET field fails CI.
- `data/contract/eval-request.json` is a hand-written contract 3 request that the .NET test posts and the runner's payload builder must reproduce.

**Rationale:** The wire contract between the .NET endpoint and the Python runner is the seam where silent drift is most likely, and a committed response per scenario makes any change visible in review and in CI.

**Rejected:**
- Generating Pydantic response models from a response JSON Schema: no exporter exists, and strict hand models plus fixtures cover the contract with far less machinery.
- A separate golden-check recipe: the compare-mode test already fails `just dotnet-check`.

---

## D-33 Repair prompt version on model-call spans (refines D-31)
**Phase:** 3

**Decision:**
- A model-call span carries its `LlmRequest`'s prompt labels one to one. `carimbo.llm.prompt_version` stays the extraction prompt version on every call, and the new allowlisted `carimbo.llm.repair_prompt_version` is set only when the request has a repair prompt version (every repair call, `repair-001` today), error spans included.
- The prompt a call used, as `attempts[].prompt_version` reports it, is `carimbo.llm.repair_prompt_version` when present and `carimbo.llm.prompt_version` otherwise: the same rule the extractor applies to the record.
- The two names match the cache-key fields `prompt_version` and `repair_prompt_version` (D-27) and `effective.prompt_version` and `effective.repair_prompt_version` (D-29), so one vocabulary covers key, record and trace.
- The value is a catalogued version label, never prompt text. The allowlist grows by exactly this name, and the rest of D-31 stands.

**Rationale:** UAT gap G-03-1 found every repair span labelled with the extraction version, so the viewer told a repair call from the first call only by order. A repair call sends both prompts (the first user turn holds the extraction prompt, the follow-ups the repair feedback), so both labels belong on it, and mirroring the request keeps the tracing decorator observe-only with no extraction rule in Carimbo.Llm.

**Rejected:**
- Making `carimbo.llm.prompt_version` the per-call version: it changes the meaning of an attribute the 03-10 traces already exported, diverges from the cache-key and `effective` names, moves the extractor's labelling rule into the gateway, and drops the extraction version from repair spans.
- An attempt index or kind attribute: the gateway does not know attempts, and span start order already matches `attempts[]` order (D-31).

---

## D-34 Decision cases and the labelling rule (refines D-14 and D-26)
**Phase:** 3.1

**Decision:**
- A decision case starts from a committed extraction outcome (status, invoice when present, validator findings), never from a PDF, so only the agent is measured.
- Cases are generated by `dotnet/tools/DecisionCases` from specs kept in code: a skeleton base case mapped by `NfeXmlMapper`, a mutation, and a forced status for typed failures. The real `InvoiceValidator` validates them at the skeleton `as_of_date`.
- Output goes to `data/decision/` (`cases/<case_id>.json`, `policy.json`, `manifest.json`, `expected.json`), and `just decision-cases-check` fails on any byte difference.
- Case ids are neutral (`dc-001` to `dc-008`), so the id the model sees never names its label.
- The buyer policy is one generated `policy.json` with `buyer_cnpj` (a synthetic alphanumeric CNPJ with valid check digits) and `approval_limit` (money string `"200000.00"`).
- Labelling rule `decision-labels-1` is ordered and the first match wins:
  1. extraction status other than `success` gives escalate, cause `extraction_not_success`;
  2. recipient `tax_id` other than `buyer_cnpj` gives reject;
  3. any warning finding gives escalate, cause `policy_warning`;
  4. `totals.invoice_total` strictly greater than `approval_limit` gives escalate, cause `over_limit` (a total equal to the limit is not over it);
  5. otherwise approve.
  Approve and reject carry cause `none`.
- `DecisionRules.Label` in Carimbo.Decisions is the single implementation. The generator labels every case with it and the agent prompt states the same list in prose.
- Labels live only in `expected.json` and case intents only in `manifest.json`; the Tools host reads neither.
- The eight cases are one per rule path: approve on a Simples invoice, approve on a Regime Normal invoice, reject (recipient not the buyer), escalate on a `TAX_CODE_UNSUPPORTED` warning, escalate over the limit, escalate on `validation_failed`, escalate on a typed extraction failure (refused), and the ordering trap (recipient not the buyer and over the limit gives reject).
- Step-budget exhaustion and tool failure are runtime faults injected by offline tests, not dataset cases.
- Reversibility: case bytes feed tool results and so every agent cache key, and the rule order fixes every label, so a change is a new labelling version, never an edit of `decision-labels-1`.

**Rationale:** AGT-04 asks for cases labelled by a documented rule, so the rule is written here before any case exists (phase decision D-09). Starting from committed outcomes keeps extraction misreads out of decision accuracy and keeps a live decision run from paying for extraction (D-26). One implementation of the rule, used by the generator and stated in the prompt, keeps labels, cases and prompt from drifting apart.

**Rejected:**
- Hand-written case files: findings could disagree with the validators.
- Descriptive case ids: the id would leak the label.
- Labels inside served case files: they would be one tool call away.
- Starting from PDFs: extraction misreads would blur decision accuracy and every live run would pay for extraction.

---

## D-35 Tools host and agent loop (refines D-08, D-09 and D-10)
**Refined by:** D-72 (2026-12-16)
**Phase:** 3.1

**Decision:**
- Tools host: a separate Carimbo.Tools process (`ModelContextProtocol.AspNetCore` 2.2.0) serves four read-only MCP tools over Streamable HTTP at `/mcp`, `HttpServerSessionMode.Stateless`, default URL `http://127.0.0.1:5090`, `AllowedHosts` restricted to loopback names. It reads `Tools:CasesDirectory` (default `data/decision`) and never writes.
- The tools are `get_extraction_status(case_id)`, `get_invoice(case_id)`, `get_validator_findings(case_id)` and `get_policy()`. An unknown or malformed case id is a tool error; a case without an invoice answers normally with invoice null.
- The host has no compose service and is started as a process by the recipes and tests, like the Api.
- Agent: Carimbo.Agent, a hand-written loop inside the Api. It opens an MCP client per run (`Agent:ToolsUrl`, default `http://127.0.0.1:5090/mcp`, loopback only) and refuses a listed tool whose `ReadOnlyHint` is not true.
- One step is one model call. `Agent:MaxSteps` is configuration only, 1 to 10, default 6, echoed as `effective.max_steps`.
- Every request carries the pinned system prompt `agent-001` (the D-34 policy in prose), a first user turn of exactly `case_id: <case_id>` then a newline and the task sentence, the four tools, and the Decision model-facing schema as `output_config.format`, with no `tool_choice` and no sampling parameters.
- An answer without tool calls is the final answer. It is parsed strictly with `Wire.Options` plus `Decision.NullViolations` plus the outcome-cause rule: approve and reject carry cause `none`; escalate carries `extraction_not_success`, `policy_warning` or `over_limit`; every other pair is `schema_invalid`.
- Structured-output path: D-38 records whether the live probe confirmed tools combined with `output_config.format`. A probe that rejects the combination makes phase decision D-13's strict local `submit_decision` tool (input schema the Decision, `tool_choice` auto) the final-answer path. That switch is an explicit re-planning gate: the agent loop, endpoint and e2e plans are re-planned for it before they run.
- The tool calls of one answer run in block order and their results return in one user message.
- Terminal states made by code:
  - a tool failure (MCP error result, unknown tool, transport failure or timeout, while listing, during the loop or in the guard) ends the run at once with the code decision escalate / `tool_failed`, no retry, the tool name and error kind recorded;
  - a `tool_use` answer on step `MaxSteps` ends with escalate / `step_budget_exhausted` and its tools are not run.
- Typed failures with no decision, never escalate causes: a model refusal, `max_tokens`, an unparseable or schema-violating Decision, an outcome-cause pair outside the rule, a `tool_use` answer with no tool call, and any gateway failure including `cache_miss`. They surface as status `refused`, `truncated`, `schema_invalid` or `infrastructure_failure` (user decision 1).
- Guard (source `guard`, user decision 2): after a parsed model decision the guard calls `get_extraction_status` itself. This is not a model step and not citable. When the status is not `success` the final decision is the guard's escalate / `extraction_not_success`, with `guard.overridden` true when the model said approve or reject and the model's own decision kept as `model_decision`.
- Code-made decisions carry a fixed reason and no evidence.
- One Decision type `{evidence, reason, outcome, cause}`. The cause enum includes the code-only values; the prompt allows the model `none`, `extraction_not_success`, `policy_warning` and `over_limit`, and the parse boundary enforces the pairs.
- Default model `claude-haiku-4-5`. Any priced model may be chosen by override because assistant turns echo thinking blocks (D-37); D-38 records whether the echo was verified live.
- Nothing executes a Decision: it is returned and recorded only.

**Rationale:** The terminal-state table keeps decision accuracy about the agent: model reliability problems stay typed failures (EXT-02, EVAL-04), while faults of the environment (a tool that fails, a loop that runs out of steps) are escalations the system itself makes. The guard's own recorded call removes trust in the model having fetched the status, which it may skip by answering on its first turn. One Decision type with a pair rule at the parse boundary avoids two schemas for one prompt.

**Rejected:**
- An agent framework or the `IChatClient` tool loop: against D-08 and D-21.
- Passing tool errors back to the model: deferred by the phase discussion.
- Escalating on model failures: it would mix model reliability into decision accuracy, against EXT-02 and EVAL-04.
- Trusting the model to have fetched the status: it may answer on its first turn.
- A separate model-facing draft type: two schemas and two generated models for one prompt rule.
- A per-request `max_steps`: deferred.

---

## D-36 Eval contract decision-1 and decision grading (refines D-02 and D-29)
**Refined by:** D-72 (2026-12-16)
**Phase:** 3.1

**Decision:**
- Route `POST /eval/decisions` with the gating, static key, auth-before-binding and per-field 400s of `/eval/extractions`. Typed failures are HTTP 200.
- Request: `contract_version` `"decision-1"`, `case_id` matching `^[a-z0-9][a-z0-9-]{0,63}$`, and optional `overrides` `{model (priced by the table), cache_mode, replicate_salt}`. There is no `prompt_version` override: one pinned prompt, `agent-001`.
- Response members:
  - `contract_version`, `case_id`, `trace_id`;
  - `effective` `{model, prompt_version, max_steps, schema_sha256, tools_sha256, pricing_version, cache_mode, replicate_salt}`;
  - `outcome` `{status (decided, refused, truncated, schema_invalid, infrastructure_failure), decision, model_decision, decided_by (model, guard, tool_failure, step_budget), guard {extraction_status, overridden, tool_call}, tool_failure {tool, source, error_kind, error_message}, failure {kind, http_status, request_id, message}, raw_output}`;
  - `steps[]` `{index, usage, cost_usd, cost_warning, incurred_cost_usd, latency_ms, stop_reason, model_returned, provider_message_id, http_attempts, cache, failure, tool_calls[]}`, where each tool call is `{id, name, arguments, source (model or guard), outcome (ok, error or skipped), error_kind, error_message, latency_ms}`;
  - `usage`, `cost_usd`, `cost_warning`, `incurred_cost_usd`, `latency_ms` for the whole run.
- Incurred versus notional cost follows D-29 per step. Extraction contract 3 and its goldens are untouched.
- The offline grader (`carimbo-evals grade-decisions`) scores `decision_correct` (final outcome equals the expected label) as primary, `cause_correct` when the expected decision is escalate, and `citations_valid` (every `model_decision` evidence source is a tool the model itself called in that run; guard calls never count). It reports `model_decision_correct`, guard overrides, steps, tool calls, tokens, incurred and notional cost, cache hit rate and latency.
- Typed failures and harness errors are counted apart and never as wrong decisions. There is no LLM judge (D-16).
- The runner is the generalised `run_cases` (`carimbo-evals decisions`, decision `record_version` 1 with `record_kind` `"decision"`).
- `just decisions [max_cost] [cache_mode]` is the only live path (US$1.00 default cap; `read_only` replays free and needs the Tools host running).
- Golden decision-1 responses live in `data/contract/decision-responses` (`just golden`) and are parsed by strict Pydantic models. `data/contract/decision-request.json` is hand-written like `eval-request.json` and documented as such in AGENTS.md.

**Rationale:** The decision endpoint is a second contract beside extraction, and the same seam-drift argument as D-32 applies: a committed response per scenario makes any change visible. Scoring the final outcome as primary measures the system, while `model_decision_correct` and the override count measure how often the model alone would have broken policy.

**Rejected:**
- Extending contract 3: it would churn the extraction goldens and records.
- Grading the guard's final cause only: `model_decision` measures how often the model alone would have broken policy.

---

## D-37 Response cache v2 for tool-use conversations (refines D-27)
**Refined by:** D-58 (2026-11-28)
**Phase:** 3.1

**Decision:**
- A request with no system prompt, no tool definitions, a document and plain-text follow-ups keeps the exact `llm-cache-key-1` canonical JSON, so Phase 3 entries keep replaying.
- Any other request is keyed by `llm-cache-key-2`, which adds `system_sha256`, the tool definitions (name, description SHA-256, input schema SHA-256, in order), null document members when there is no document, and per follow-up turn its content blocks (kind, SHA-256 of text, signature and data, tool-use id, name and input SHA-256) and tool results (`tool_use_id`, content SHA-256, `is_error`).
- `end_turn` and `tool_use` answers are stored. This supersedes D-27's "only `end_turn` answers are stored". Refusal, `max_tokens`, `stop_sequence` and other answers never are.
- Entries are written as `llm-cache-entry-2` with the response's ordered content blocks (text, thinking with its signature, `redacted_thinking` data, `tool_use` id, name and input). `llm-cache-entry-1` entries are still read.
- An assistant turn echoes the model's content blocks unchanged and in order, thinking signatures included, so a thinking model can continue a tool conversation.
- Provider tool-use ids stay in the key, so refreshing an early step makes later steps miss instead of replaying under a different history.
- A replay needs the Tools host running, because tool definitions and results are inputs of every key.

**Rationale:** Tool conversations carry inputs that key 1 cannot express (system prompt, tools, tool results), so they need their own key, while leaving key 1 byte-identical for extraction keeps the committed Phase 3 replays valid. A `tool_use` answer is a valid, replayable step, unlike a refusal or truncation, which would turn a typed failure into a graded answer.

**Rejected:**
- Changing the v1 shape: it breaks Phase 3 replays and the pinned key.
- A second cache for agent calls: D-19 keeps a single cache.
- Dropping thinking blocks: the next request would be rejected or degraded on thinking models.

---

## D-38 Agent final-answer path (live probe outcome, refines D-35)
**Phase:** 3.1

**Decision:**
- Path: `structured_output`. Tools are available on every step and the Decision model-facing schema is `output_config.format`; an answer without tool calls is the final answer. The strict local `submit_decision` fallback of phase decision D-13 is not needed, so there is no re-planning gate: plans 03.1-08 to 03.1-10 proceed as written.
- Evidence (`docs/spikes/03-agent-probe.md`, live run 2026-10-22, pricing table `anthropic-2026-10-04`, MaxRetries 0, no cache):
  - Every request carried the pinned `agent-001` system prompt, the four tools and `output_config.format` with no `tool_choice` and no sampling field. All six calls returned HTTP 200.
  - `claude-haiku-4-5` on `dc-001`: step 1 `tool_use` (four tool calls), step 2 `end_turn`; final answer parsed, Approve / None, 6 citations.
  - `claude-haiku-4-5` on `dc-003`: step 1 `tool_use` (four tool calls), step 2 `end_turn`; final answer parsed, Escalate / PolicyWarning, 4 citations.
- Tool use first (RESEARCH A2): confirmed. With `agent-001`, Haiku 4.5 called all four tools on its first turn in both runs, and every evidence source in its final answer was a tool it had called. The loop adds nothing for this: the grader's citation check and the guard measure it.
- Thinking-block echo: unverified (`no_thinking_block`). The `claude-sonnet-5-5` run (probe-only MaxTokens 2048, two steps) answered `tool_use` on step 1 with no thinking block, so the step-2 request had nothing to echo; it returned HTTP 200 and a parsed Approve / None, and its step-2 answer did carry a thinking block, which is not the echo path. The unchanged-signature echo of assistant turns is therefore pinned only by the offline tests (plans 03.1-04 and 03.1-13) and by the D-37 cache entries; live confirmation is open. A thinking model chosen through `overrides.model` is unproven live for tool conversations. The default `claude-haiku-4-5` does not think and is unaffected. A later live run (for example `just decisions` on a thinking model) can close this if a step-1 answer carries a thinking block.
- Spend and cost (RESEARCH A3): US$0.0287 of the US$0.10 probe budget, counted toward the US$5.00 Phase 3.1 cap. Measured cost per Haiku run: US$0.0065 on `dc-001` (US$0.0027 + US$0.0038) and US$0.0065 on `dc-003`. Sonnet 5.5 on `dc-001`: US$0.0159 for two steps. Pre-flight estimates ran 2.5 to 16 times the measured cost per call (US$0.0424 against US$0.0027 for the Haiku first call), so they are a safe ceiling, not a forecast.

**Rationale:** The probe was the cheapest way to learn whether the final-answer path holds before building the loop on it. It does on the default model, with tool use before the answer. The echo question stays open and is recorded as such rather than assumed.

**Rejected:**
- The `submit_decision` fallback: not needed, since the live API accepted tools together with `output_config.format`.
- Raising the probe budget to force a thinking block: the US$0.10 cap was deliberate and the echo is covered offline.

---

## D-39 Review refinements of the decision agent and its grading (refines D-35 and D-36)
**Phase:** 3.1

**Decision:**
- Stop reasons: only `end_turn` ends the loop with an answer to parse. `tool_use` continues the loop, `refusal` is `refused`, `max_tokens` is `truncated`, and every other stop reason (`stop_sequence`, `pause_turn`, a context-window stop, anything the gateway maps to `Other`) is status `truncated` with failure kind `unexpected_stop`. The partial text is kept as `raw_output` and never parsed, so a half-written answer is not counted as `schema_invalid` and a complete-looking answer from a paused turn is not accepted. No new status is added.
- Default model: `Agent:Model` is checked against the pricing table at startup, like `overrides.model` per request. An empty or unpriced model id fails startup naming the setting, so a typo or a newly released id cannot produce runs with a null cost that slip past the cost cap.
- Case binding: the Tools host serves every case by id, so a model-initiated call to `get_extraction_status`, `get_invoice` or `get_validator_findings` must carry a `case_id` argument equal to the run's case. Any other call (a different case, a missing or non-string id, arguments that are not a JSON object) is a tool failure of kind `invalid_arguments` with the fixed message "The case_id argument is not the case under review.", ends the run as escalate / `tool_failed` (D-35), and is never sent to the host. The guard's own call is built from the run's case id and is not checked. Tool definitions and schemas are unchanged, so no cache key moves.
- Grader `decision-grader-002` (the published live runs were graded by `decision-grader-001`, whose committed summaries stay verbatim): a case with status `decided` but no usable `decision` object is graded `decision_correct` false and `decision_schema_valid` false, so it stays in the accuracy, escalation and schema denominators instead of silently leaving them. No committed run contains such a case.
- Citations, same grader: an approve or reject `model_decision` with an empty `evidence` list is `citations_valid` false (a decision that cites nothing is unsupported); an escalate with no evidence is not judged invalid. The summary's `citations` block gains `uncited` (graded cases whose `evidence_count` is 0) and `summary.md` prints `citations valid: N/M (K uncited)`, so the headline can tell checked citations from none. The check is still provenance of the `source` only (D-36).
- Published numbers: the two committed live runs in `evals/results/decisions-20261022T034741Z` and `decisions-20261022T035048Z` were graded by `decision-grader-001` and stay verbatim. Regrading copies of both with `decision-grader-002` gives the same counts, accuracy, cause accuracy, model accuracy, citations 8/8, guard, escalation, tool calls, tokens, cost, cache and latency; the only difference is the added `citations.uncited` (0).

**Rationale:** The runner treated those stop reasons as ordinary answers, which mixed failure classes the eval counts apart (EXT-02, EVAL-04).

---

## D-40 Synthetic dataset dataset-001 (refines D-14, discharges D-26 for Phase 4)
**Refined by:** D-46 (2026-11-05), D-70 (2026-12-14)
**Superseded in part by:** D-41 (2026-10-29)
**Phase:** 4

**Decision:**
- Location and identity ("CONTEXT D-nn" below is decision nn of `.planning/phases/04-synthetic-dataset/04-CONTEXT.md`; "D-nn" alone is this file): `data/dataset`, dataset `dataset`, version `dataset-001`, master seed 20261022, `as_of_date` 2026-10-01, case ids `nfe-0001` to `nfe-0154` (the 90 text-layer bases in quota order, then the 64 twins), regenerated by `just dataset` and checked by `just dataset-check`. `data/skeleton` is unchanged, because the published runs and `data/decision` are keyed to its bytes.
- D-26 for Phase 4 (CONTEXT D-02): the review cut nothing. Generation is offline and free, so the live budget for full-dataset runs is a Phase 5 or 6 question, where the D-26 cuts land.
- Quota table (CONTEXT D-03 and D-04, committed in `carimbo_datagen/quota.py` and hashed into `quota_sha256`): eight strata of regime (normal, simples) by length. Short holds 14 bases per regime at 1 to 8 items, medium 14 at 9 to 25, many_items 7 at 26 to 40, and multi_page 10 at two pages. Each multi_page stratum holds 4 bases in the 50 to 80 item band and 6 long-text bases in the 26 to 30 band, chosen so that every base's item-count length tag matches its stratum (short, medium, many_items, and many_items with multi_page). Trait counts over the 90 bases, measured from the manifest tags and asserted literally by `test_dataset_spec.py` at fixed slot indices: alphanumeric issuer CNPJ 24, alphanumeric recipient 4, CPF recipient 18, MEI 4, ST or deferral 14, mixed tax codes 40 (the requirement is at least 30; a mixed_tax_codes slot declares a band whose low end is at least 2, so each has at least 2 items and 2 distinct codes), long text 18, confusable 18. Edge item counts are pinned (1, 9, 25, 26, 40, 50 and 80), and the page count of every case is asserted against its stratum: 134 of the 154 cases are one page and the 20 multi_page bases are two.
- Renderings (CONTEXT D-07 to D-09): the frozen scan parameters are the manifest's `generator.scan` object (CONTEXT D-08 records them in the generator block): scan and barcode-decode DPI 220, JPEG quality 50, rotation 1 and 3.5 degrees, blur sigma 1.2 and 2.4 pixels at the scan DPI, low_dpi 110 and 72, and barcode damage as 3 pale bands of 8 percent of the box width at gray 215 to 245. The DPI is 220, not the 200 first frozen in plan 04-03: the DANFE Code 128 is about 0.29 mm per module, 2.3 pixels at 200 DPI, and eight text bases (nfe-0011, 0015, 0030, 0046, 0049, 0058, 0060 and 0066) did not decode there; a sweep of 17 DPIs decoded all 90 text bases at 204, 216, 220, 224, 232, 290 and 300, and 220 is the centre of the 216 to 224 band, the one where all eight image_clean twins also decode at the scan DPI (plan 04-07). `barcode_readable` is true when zxing-cpp finds a Code 128 equal to the access key on page 1 of the final PDF bytes at 220 DPI. `barcode_damaged` is the targeted rendering (8 cases, none readable); `barcode_unreadable` is the measured tag of every case whose flag is false (44 of 154, among them the rotation severe, blur and low_dpi twins that happen to lose the barcode).
- Per-item discount and freight (CONTEXT D-04): per-item discount and freight sum exactly to the header `vDesc` and `vFrete` (SEFAZ rejections 535 and 537 require the ICMSTot values to equal the item sums). Per-item values are XML-only and ungraded; the header totals are graded (user decision 2026-10-29, superseding the same-day omission). `vProd` stays gross, so the validators' item arithmetic (quantity times unit price equals the item total) and the DANFE item row agree. The DANFE has no per-item discount column (`docs/DANFE-MAPPING.md`) and the Invoice target has no per-item field, so what is graded is `totals.discount` (DESCONTO) and `totals.freight` (VALOR DO FRETE). `data/skeleton` is untouched.
- Twins (CONTEXT D-06 and D-10; RESEARCH open questions 1 and 2): 8 single-page curve bases, 3 dev and 5 test (nfe-0001, 0003, 0019, 0020, 0048, 0049, 0064 and 0065), each with all eight renderings in this order: image_clean, rotation mild and severe, blur mild and severe, low_dpi mild and severe, barcode_damaged. So n = 8 per rendering slice, and 64 of the 154 cases are image-only. Each twin's XML is a byte copy of its base's XML (equal `xml_sha256`). This is the user-approved amendment of CONTEXT D-06 and D-18 (2026-10-22, signed off during plan-phase): those decisions said that twins share the base's XML. The ground truth is the same document, but the runner pairs each PDF with a same-stem XML and the grader loads `{case_id}.xml`, so one file per case keeps both unchanged.
- Splits and CI subset (CONTEXT D-14 to D-16): per stratum `(n+1)//3` bases are dev, chosen by SHA-256 rank with the explicit curve splits first, which gives 30 of the 90 bases and, with the 24 twins of the three dev curve bases, 54 of the 154 cases as dev (100 test). Twins inherit the split of their base. The CI subset has 20 cells in a fixed order, each filled by the dev case with the smallest seeded SHA-256 rank among those matching its predicate, and never a test case; it is stored sorted in the manifest as `ci_subset`.
- DATA-04 gate (CONTEXT D-18): `NfeXmlMapper` plus the .NET validators give zero error findings at `as_of_date` (TAX_CODE_UNSUPPORTED warnings are allowed and expected on ST and deferral cases), and the mapped ground truth passes JSON Schema Draft 2020-12 and the strict model, over every manifest case in CI. The NF-e XSD is a unit test of the generator's writers only, not the dataset gate.
- DATA-06 (CONTEXT D-11 to D-13): the dataset is committed in full, 309 files and 19,368,019 bytes by `du -sb data/dataset` (cap 20,000,000, size-test warning at 18,000,000, so 631,981 bytes of headroom). Byte-identical regeneration is promised on Linux x64 only (CI and the author's WSL); other platforms use the committed files. `just dataset-check` runs in `just check` and in the CI python job. Measured locally through `devenv shell`: `just dataset-check` 49.5 s (50.9 s in plan 04-07) and `just dataset` 52.6 s (plan 04-07), well under the roughly 3 minutes of CONTEXT D-13; the first CI run is the end-of-phase check of that figure and of byte identity on the GitHub runner. Had the size exceeded 20,000,000 bytes, the fallback of CONTEXT D-12 would have committed the XML, the text-layer PDFs, the manifest and the CI-subset image PDFs, a set wider than the "manifest + CI subset" wording of ROADMAP Phase 4 criterion 4 and DATA-06; D-12 governs.
- Printed text and renderer fidelity (CONTEXT D-05; ROADMAP Phase 4 planning note): `test_dataset_text_equals_xml.py` proves that every graded string of each XML (names, natOp, item code, description, NCM, unit, quantities, prices, totals and the access key) appears in the text layer of its PDF, with all whitespace stripped. It does not judge layout. The one-time human comparison of a committed text DANFE with a reference DANFE layout (BrazilFiscalReport's own sample output, or an nfelib sample XML rendered by the same library into a scratch directory outside the repository, a structural reference never committed as data, D-14) adds the check of block placement, labels, item columns and barcode position. That comparison and the visual severity check of the twins are end-of-phase human checks.
- Versioning (the user-approved qualification of CONTEXT D-17, 2026-10-29): before dataset-001 first merges to main, regenerations on the phase branch keep the label dataset-001, and no eval run may be recorded against dataset-001 until plan 04-07 commits the final bytes (none was: no file under `evals/results` cites it). After that merge, any byte change to any file is a new `dataset_version`. Pre-publication churn: `data/dataset` was regenerated and committed in plans 04-04, 04-05, 04-06 and 04-07 while the quota grew (2, 91, 91 and 154 cases), all under the label dataset-001. Those intermediate commits are not dataset versions, and dataset-001 names the bytes of the final plan 04-07 commit. The image twins entered history once, in plan 04-07, apart from the single tracer twin. The change of the DPI from 200 to 220 happened inside that window and therefore did not create a version.

**Rationale:** Difficulty is measured with a known n per slice (n = 8 per rendering, a quota table that fixes every stratum and trait), paired twins separate the effect of degradation from the content of the invoice, and a dev-only CI subset keeps the test split a holdout for published numbers. Every figure above is read from the committed manifest, the committed files or a plan SUMMARY, never estimated.

**Rejected:**
- Header-only discount and freight without per-item values: SEFAZ rejections 535 and 537 would reject the XML (user decision 2026-10-29).
- One shared XML per twin plus a runner change: the runner pairs same-stem files and the grader loads `{case_id}.xml`.
- 150 DPI for image_clean: unreadable even on the text PDF, and below the 220 DPI at which the barcode decodes.
- Sixteen bases with four renderings each (RESEARCH open question 1): broader content but partial curves; eight bases with all eight renderings give complete degradation curves of the same invoices, which is what separates degradation from content, at n = 8 per rendering slice.
- A combined "realistic scan" degradation (rotation, blur and low DPI together): not chosen by the phase discussion, two levels of one single type only.
- Pillow's PDF writer: it embeds timestamps, so the PDFs would not be byte-reproducible.
- The NF-e XSD as the dataset gate: it validates the writers, not the mapped ground truth the grader reads.
- Trimming twins or raising the size cap: CONTEXT D-12 forbids both.

---

## D-41 Blur severe re-tuned and twin bytes independent of SOURCE_DATE_EPOCH (refines D-40)
**Refined by:** D-70 (2026-12-14)
**Phase:** 4

**Decision:**
- Blur severe (UAT gap G-04-1, CONTEXT D-08; plan 04-11): the Gaussian sigma of the severe blur is 1.8 pixels at the 220 DPI scan, replacing 2.4. At 2.4 a careful reader misread the item-table digits of nfe-0095 at native resolution (code D00137 read as D00132, NCM 39191010 as 39198890), so severe produced misreads, not hard reads. The 2.4 had been frozen from 200 DPI previews in plan 04-03 and kept in pixels when plan 04-07 raised the scan DPI to 220. The user chose 1.8 on native-resolution previews of nfe-0095 among five candidates (1.2, which is the mild level and the reference, 1.6, 1.8, 2.0 and the old 2.4), rendered by the same `render_twin` call the dataset uses (as a self-check, the renders at 2.4 reproduced the committed `pdf_sha256` of all eight twins, and the render of nfe-0095 at 1.2 the committed `pdf_sha256` of nfe-0094, its blur mild twin). The user transcribed the item table without the answer key: nothing readable at 2.4; at 2.0 item 1 came out as D00137 / 39191010 / 31.8096 (the printed quantity is 31,6096), one digit wrong, so 2.0 fails; all three items correct at 1.8 and at 1.6; all three correct at 1.2. At 1.6 to 2.0 the user read the printed decimal comma of items 1 and 2 as a period, and no digit was lost; a diagonal stroke printed on the page itself crosses the CFOP, UN and quantity area of row 3 in every band, including 1.2. 1.8 is 1.5 times the mild 1.2, about 0.21 mm at 220 DPI. The optional cross-check on nfe-0127 and on the access key of nfe-0095 was not performed, so the choice rests on the nfe-0095 item table alone, and UAT re-test 1 re-reads the committed nfe-0095 at the end of the phase. Blur mild 1.2, both rotations, both low_dpi severities, image_clean and barcode_damaged were judged fine in UAT and are unchanged. The whole `DEGRADATION` table is now pinned literally by `test_degradation_parameters_are_the_frozen_values`.
- What changed in the data (plan 04-11, commit e84a9a9): exactly the eight blur-severe twins (nfe-0095, 0103, 0111, 0119, 0127, 0135, 0143 and 0151) and, in `manifest.json`, `generator.scan.degradation.blur.severe` and the eight `pdf_sha256` values. Every other byte of `data/dataset` is unchanged (309 files, as before). The eight twins grew from 1,208,192 to 1,402,587 bytes, so `du -sb data/dataset` is now 19,562,414 bytes (was 19,368,019), 437,586 bytes below the cap of 20,000,000 (was 631,981); the size-test warning at 18,000,000 still fires, as it did. The `barcode_readable` flag of all eight blur-severe twins is false, and 44 of the 154 cases carry `barcode_unreadable` (unchanged). Scan DPI, JPEG quality, the twin count and the cap are unchanged (CONTEXT D-12).
- Twin PDF date (UAT gap G-04-2, CONTEXT D-13; plan 04-10): reportlab 5.0.1 takes the PDF date and the seed of the document /ID from `SOURCE_DATE_EPOCH` when it is set, and from 2000-01-01 otherwise in invariant mode. The devenv shell exports 315532800 and the GitHub runner sets nothing, so before plan 04-10 the 64 twins regenerated byte-identically only in shells exporting that value: CI run 40915848246 failed `just py-check`, and `env -u SOURCE_DATE_EPOCH` made `dataset-check` report exactly the 64 twin PDFs (nfe-0091 to nfe-0154) as different, with all 90 text PDFs and all XML matching. `scan.py` now sets the variable to `PDF_EPOCH` = 315532800 (1980-01-01T00:00:00Z, which the PDF writes as `D:19800101000000`) only while a twin is written, and restores the previous value or absence afterwards, also when writing raises. The pin reproduced every committed byte: plan 04-10 changed nothing under `data/`. `PDF_EPOCH` is a documented constant of `scan.py`, not a `scan_parameters()` entry, so the manifest is not affected by it.
- How environment independence is tested: `just py-check` runs separate Python processes with `SOURCE_DATE_EPOCH` removed and with it set to 1700000000, builds nfe-0001, nfe-0091 and nfe-0095, and compares them with the committed `pdf_sha256` values; two in-process tests prove that the twin bytes do not depend on the variable and that writing a PDF restores it. Plan 04-10 proved locally, in the devenv shell with the variable removed, `just dataset-check` (47 s), `just datagen-check` (2 s) and `just py-check` (52 s), and `dataset-check` also with 1700000000 (48 s); plan 04-11 repeated `dataset-check` with the variable removed after the blur change. The first CI run after these commits is the end-of-phase check of byte identity on the GitHub runner and of the `dataset-check` time (UAT re-test 3). Until it runs, the local runs are local evidence, not CI evidence.
- Versioning (the user-approved qualification of CONTEXT D-17): dataset-001 has not merged to main and no file under `evals/results` cites it (`git grep -l dataset-001 -- evals/results` is empty), so the label stays dataset-001. dataset-001 now names the bytes of the plan 04-11 data commit (e84a9a9), not of the final plan 04-07 commit. After the first merge to main, any byte change is a new `dataset_version`.
- Superseded in D-40: the blur severe sigma 2.4 in the Renderings bullet (the sigma is 1.8; mild stays 1.2), the size of 19,368,019 bytes and the headroom of 631,981 bytes in the DATA-06 bullet (they are 19,562,414 and 437,586), and "dataset-001 names the bytes of the final plan 04-07 commit" in the Versioning bullet. The rest of D-40 stands; its promise of byte-identical regeneration on Linux x64 only stands without any dependence on the caller's environment.

**Rationale:** CONTEXT D-08 asks for severe renderings that are hard but readable, so the severe point of the curve has to measure hard reading and not guesswork, and the user's own reading at native resolution is the instrument. The dataset is worth what `just dataset-check` proves: its bytes are what the generator writes wherever CI runs it, so they cannot depend on an exported variable. Every figure above is read from the committed manifest, `du -sb data/dataset`, the UAT file or the plan 04-10 and 04-11 SUMMARYs, never estimated.

**Rejected:**
- Lowering the scan DPI or the JPEG quality to make room or to ease reading, and trimming twins or raising the size cap: CONTEXT D-12 forbids both, and 437,586 bytes of headroom remain.
- Re-tuning the renderings the user judged fine (blur mild, rotations, low_dpi, image_clean, barcode_damaged): UAT found nothing to change there.
- Overwriting reportlab's private document timestamp and /ID signature: it copies a private recipe that a reportlab bump could change silently.
- Exporting `SOURCE_DATE_EPOCH` in the justfile, `ci.yml` or `devenv.nix`: pytest, direct CLI calls and a reviewer's own shell would stay environment-dependent.
- Recording `PDF_EPOCH` in the manifest's generator block: it would have changed manifest bytes in a fix whose proof is that no byte changed.
- A new `dataset_version`: the D-17 qualification applies before the first merge, and no published run cites dataset-001.

---

## D-42 Correct-invoice rate and the grader-003 rules (refines D-05 and D-24)
**Refined by:** D-49 (2026-11-06), D-69 (2026-12-09)
**Phase:** 5

**Decision:**
- Reading guide ("CONTEXT D-nn" below is decision nn of `.planning/phases/05-comparable-measurement/05-CONTEXT.md`; "D-nn" alone is this file). This record is written before any grader code of Phase 5 and before any number exists, so the primary metric predates every result (CONTEXT D-01).
- Primary metric `correct_invoice_rate` (CONTEXT D-01): an invoice is correct when its status is `success` and every graded value is right: the 27 header fields, the 14 item columns on every true row, and every installment's number, due date and amount, with no missing or extra row or installment. A `validation_failed` candidate with every value right stays caught, not correct (D-24).
- Denominator (CONTEXT D-02): every case except `infrastructure_failure` and `harness_error`. Refused, truncated and `schema_invalid` cases count as not correct, and refused and truncated are still not wrong answers. The two excluded statuses are reported apart and mark the run incomplete, so a model cannot improve its rate by truncating on an 80-item invoice.
- Numbers (CONTEXT D-03): `DEFAULT_TOLERANCE` is 0.00 for amounts, quantities and rates, still configurable with `--tolerance`, and independent of the validator tolerance of 0.01, which stays in `data/vectors/validator-vectors.json` for .NET and for the validators. The summary also counts values off by R$0.01 or less, so both views come from one grading.
- Text (CONTEXT D-04): `normalize_name` for names, descriptions, item codes and units; `normalize_id` for `ncm`, `cfop` and `cst_csosn`. This is research Assumption A4: the wire patterns `^[0-9]{8}$`, `^[0-9]{4}$` and `^[0-9]{3,4}$` mean a schema-valid answer carries digits only, so the choice changes no grade of a schema-valid answer. Nothing fuzzy ever counts as correct.
- Silent errors (CONTEXT D-05, D-06 and D-07): the headline is `success` cases with at least one wrong value divided by `success` cases, split into those touching a payment value and the rest. Payment values are `access_key`, `issuer.cnpj`, `recipient.tax_id`, `issue_date`, `totals.invoice_total`, any item `total`, and any installment `due_date` or `amount`. A missing or extra row counts as a wrong item total, and a missing or extra installment as a wrong installment amount. Per-field wrong counts on `success` cases show what the validators cannot see.
- Row matching (CONTEXT D-08 and D-09): `scipy.optimize.linear_sum_assignment` over an integer score of 7 identity columns: `code` 3, `description` 3, `ncm` 1, `unit` 1, `quantity` 2, `unit_price` 2, `total` 2, sum 14. A pair scoring below 6 earns nothing and stays unmatched. The cost is `(14 - credit) * 10**6 + abs(i - j)`, so ties resolve by index distance. Installments use `number` 2, `due_date` 2, `amount` 1, with a minimum of 2. Matching ignores `--tolerance`, so a regrade at another tolerance never changes a pair, and row order never affects a pass. The measurement behind the minimum, over the 154 cases of `dataset-001`: two other rows of one invoice score at most 5 (906 pairs reach 5), and the two partners of a confusable pair score exactly 7 in all 36 pairs, so a minimum of 6 sits between them.
- Versions: `grader-003` and summary version 4.

**Rationale:** The metric is declared before any number exists so that no later result can pick it (CONTEXT D-01), and Phase 6's results table and cost per correct invoice divide by it. The skeleton result suggests the rate may be low on Haiku, because the access key alone left 2 of 3 cases `validation_failed`; that is a finding, not a reason to loosen the metric. The tolerance is exact because the DANFE prints totals to the cent and quantities and unit prices to four decimals, so a tolerance would only forgive wrong digits. The row score carries weight on `code` and `description` because the partners of a confusable pair differ in code and total, and the minimum of 6 keeps unrelated rows apart without turning a model that copies the first partner into the second slot into a dropped plus an invented row.

**Rejected:**
- A payment-values pass rate as the primary metric: CONTEXT D-06's list makes it a free regrade if Phase 6 wants it.
- Tolerance 0.01 by default: it forgives a wrong cent that a payment system would not.
- Row matching over all 14 columns: unrelated rows reach a score of 0.714 against 0.5 for confusable partners, so the separation fails.
- Fuzzy text credit: nothing fuzzy ever counts as correct; a near miss is a `text_near_miss` tag (D-43), not a pass.

---

## D-43 Failure tags failure-tags-1 and when they freeze (refines D-42)
**Refined by:** D-48 (2026-11-06)
**Phase:** 5

**Decision:**
- Reading guide: "CONTEXT D-nn" is decision nn of `.planning/phases/05-comparable-measurement/05-CONTEXT.md`; "D-nn" alone is this file.
- Shape (CONTEXT D-10 and D-11): one tag per wrong value, from an ordered first-match rule list versioned as `failure-tags-1` with the grader, the same shape as the decision labelling rule of D-34. The rule number is recorded per value. Tag counts add up to the wrong-value total, an `untagged` bucket shows what the rules miss, and each case lists its tags. The rules are pure code over the graded diff and the row assignment; no model judges a failure.
- Order, first match wins: `schema_invalid` (rule 0), `party_swap`, `merged_rows`, `split_rows`, `trailing_rows_lost`, `dropped_row`, `invented_row`, `value_from_other_row`, `value_from_other_box`, `thousands_misparse`, `zero_for_blank`, `digit_transposition`, `digit_substitution`, `digit_count`, `text_near_miss`, `text_wrong`, `tax_code_wrong`, `date_wrong`, `untagged`.
- What changed from CONTEXT's draft, and why. `merged_rows` and `split_rows` come before the generic row tags: a merge leaves one truth row unmatched, which `dropped_row` would already tag, so in a first-match list the generic tags would make the two specific ones unreachable (research Pitfall 5). Rule 0 `schema_invalid` is new: that status is wrong on every field, so without it all 27 header fields and every row would land in `untagged` and swamp the bucket that exists to show the rule gaps (Pitfall 6). `zero_for_blank` means the predicted value is numerically zero where the expected one is not, because the DANFE prints `0,00` for an absent tax, so "blank" is never printed. `item_count` and `installment_count` are graded values too, and take the tag of the first row event in index order. Dates skip the digit rules and go straight to `date_wrong`.
- Freeze rule (CONTEXT D-12): the list may be extended from the live dev run's failures, then it is frozen with its grader version before the `test` split is ever run. Any later change is a grader version bump. Once `test` results are seen, the rules cannot be re-fitted without leaking the holdout, which makes the freeze one-way.
- What counts as running the test split: a `test`-split run is a live model run that includes a `test` case, so model answers for that case exist in a run directory or in `.cache/llm`. The seeded self-tests (EVAL-04 puts them on all 154 cases) and the scripted-model proof of CONTEXT D-20 grade `test` cases before the freeze, from ground truth and seeded corruptions, with no model output. They show no model result and do not count.

**Rationale:** Tags make failures countable without a judge (D-16), and a rule list fitted after seeing the holdout would report the holdout's failures as if they had been found independently. The freeze is therefore keyed to the first live run that contains a `test` case, not to the first time a `test` case is graded. Research proved the list on seeded corruptions: ground truth gives zero wrong values in 154 of 154 cases, and each of 18 corruption kinds produced a wrong-value set tagged by exactly its expected tag in every applicable case.

**Rejected:**
- The CONTEXT draft order, because it makes `merged_rows` and `split_rows` unreachable.
- Excluding `schema_invalid` values from the tag counts: it breaks the rule that tag counts add up to the wrong-value total.
- A model-judged taxonomy: D-16 keeps the judge out of this milestone.
- Freezing at the first grading of a `test` case: the seeded self-tests do that over all 154 cases before the dev run, which would forbid extending the list from the dev run's failures.

---

## D-44 Headline rows, intervals and slices (refines D-42)
**Refined by:** D-49 (2026-11-06)
**Phase:** 5

**Decision:**
- Reading guide: "CONTEXT D-nn" is decision nn of `.planning/phases/05-comparable-measurement/05-CONTEXT.md`; "D-nn" alone is this file.
- Headline rows (CONTEXT D-13): the primary row is the correct-invoice rate on the text-layer cases of `test` (60 cases, 60 independent invoices). The second row is the image-only cases of `test` (40 cases from 5 invoices), with the degradation curve under it. The same two rows are computed for `dev` and for `full`. A pooled row is available and is not the headline. Every dev figure is labelled dev.
- Intervals (CONTEXT D-14): every case-level rate carries a 95% Wilson interval with n set to the number of distinct `base_case` values in the row. Each row shows both counts, for example 40 cases, 5 invoices. With no twins in the row this is plain Wilson on the case count. It errs wide because it treats twins as fully correlated, and it needs no random seed. A seeded bootstrap over invoices is kept for pooled row-level metrics such as item column accuracy, because rows within an invoice are correlated: 10,000 resamples, resampling `base_case`, with `random.Random.random` as the stable stream, and the seed and resample count recorded in `stats.bootstrap`.
- Slices (CONTEXT D-15): a declared list `slices-1` of 11 dimensions fixed in code and versioned with the grader: regime, length band, multi-page, alphanumeric CNPJ, CPF recipient, ST/deferral, mixed tax codes, long text, confusable, rendering by severity, barcode readable. Each is computed for `test`, `dev` and `full`. Slices are descriptive; the only significance test is the one of D-45.
- The field-by-slice view `field_by_slice`: header fields carry the same Wilson interval as any case-level rate. Item and installment columns are pooled row counts, so each carries `invoices` and a seeded bootstrap interval over that slice's invoices, from one resample draw per slice, with the resample count in `stats.bootstrap`. Every entry of `field_by_slice` has an interval. That bootstrap runs narrow on few invoices (simulated coverage of a nominal 95 percent: 70 at 3 invoices, 78 at 5, 85 at 8), and the rendering slices hold 3, 5 or 8 invoices (dev, test, full), so `invoices` is read beside the interval.
- Cost of the statistics: a whole 154-case regrade at 10,000 resamples costs about 11 s, and `grade --resamples` lowers it.

**Rationale:** The test split holds 100 cases but 60 invoices, because the 40 image-only cases are twins of 5 invoices; counting them as 100 independent trials would overstate the precision. Putting text first keeps the primary row at 60 independent invoices, and the image-only row is reported next to it, not mixed into it. Rendering rows hold n of 3, 5 and 8 on dev, test and full, which is small, and the intervals say so.

**Rejected:**
- A pooled headline: it would blend 60 independent invoices with 5 invoices seen eight times.
- Wilson with n set to the case count on rows with twins: the intervals would be too narrow.
- A bootstrap for every case-level rate: Wilson needs no seed and errs on the side of width.
- Significance tests per slice: slices are descriptive, and 11 dimensions on small n would yield noise.

---

## D-45 Run comparison with compare (refines D-42 and D-44)
**Phase:** 5

**Decision:**
- Reading guide: "CONTEXT D-nn" is decision nn of `.planning/phases/05-comparable-measurement/05-CONTEXT.md`; "D-nn" alone is this file.
- Input and test (CONTEXT D-16): `compare` reads two `summary.json` files only, never raw JSONL, so it works on the artifacts Phase 6 commits. It runs one exact McNemar test on the correct-invoice flag over the text-layer `test` cases both runs share. When the runs share no `test` case it falls back to the shared text-layer cases, labelled with their split. Field deltas stay descriptive.
- Verdict: `significant` when p is below 0.05; `no change` when shared cases exist and there is no discordant pair; `inconclusive` otherwise, including when there is no shared text-layer case. The verdict states that it covers case sampling only, not run-to-run model variation.
- Case lists (CONTEXT D-17): regressed (correct in the first run, not in the second), worsened (not correct in both, more wrong values in the second), improved (the mirror of both) and not comparable (an infrastructure failure or harness error in either run, never listed as regressed). Each listed case names the values that flipped and their tags.
- Refusals (CONTEXT D-18): with no override, `compare` refuses a different dataset manifest hash, a different grader version, a different tolerance (compared as `Decimal`, so `0` and `0.00` are equal), a decision summary and a malformed file. The message names the fix: regrade both runs with the current grader. Model, prompt, repair budget and cache mode may differ and are printed as what changed. Different case sets compare on the intersection and print how many cases were excluded.
- Exit codes: 0 whenever the comparison ran, even with regressions; 2 on a refusal. The gate belongs to Phase 6.
- Scope: this moves one slice of MEAS-03 into Phase 5, the exact McNemar test on the correct-invoice flag over text-layer cases. `.planning/REQUIREMENTS.md` records that under MEAS-03; the rest of MEAS-03 stays deferred.

**Rationale:** An exact test on paired binary outcomes needs no model of the noise and no seed, and the discordant pairs are the cases the case lists name. Refusing mismatched runs without an override is what keeps a published delta meaningful: a different manifest, grader or tolerance changes what a number means (research Pitfall 14 of `.planning/research/PITFALLS.md`).

**Rejected:**
- An override flag for mismatched runs: Phase 6's gate builds on this contract.
- `compare` on raw JSONL: it would rebuild the grading inside `compare`.
- A gate exit code in this phase: thresholds and gating are Phase 6.
- Slice deltas in `compare`: Phase 6's results table reads slices from each run's summary.

---

## D-46 D-26 review for Phase 5 and the live dev run (discharges D-26 for Phase 5 and D-40's budget question)
**Refined by:** D-49 (2026-11-06), D-50 (2026-11-28), D-54 (2026-11-28)
**Phase:** 5

**Decision:**
- Reading guide: "CONTEXT D-nn" is decision nn of `.planning/phases/05-comparable-measurement/05-CONTEXT.md`; "D-nn" alone is this file. This record discharges D-26 for Phase 5 and answers the open budget question that D-40 left to Phase 5 or 6.
- Cuts (CONTEXT D-21): the paid full-dataset run, `compare` on decision runs (it refuses them with a clear message), slice deltas in `compare`, repair ablation metrics (MEAS-01), and replicates and a noise floor (MEAS-02). None of EVAL-03 to EVAL-08 is cut.
- The one live run (CONTEXT D-19): the 54 `dev` cases through a new capped recipe `just dev-split`, with a per-run cap of US$2.50 for that recipe only, and a free `read_only` replay afterwards. The estimate is US$1.2 to 2.2 on `claude-haiku-4-5`, scaled from the three published skeleton cases, and is marked rough. The `test` split is not run. The run happens after an explicit spend approval, like the earlier live proofs.
- Proof of criterion 2 (CONTEXT D-20): the full-dataset summary is proven offline, with the scripted model answering all 154 cases and seeded corruptions, graded to a full summary.
- Model (RESEARCH open question 2): the alias `claude-haiku-4-5`, with `model_returned` stored per case, because a dev figure is not a published number. D-21's dated snapshot applies to the published `test` run in Phase 6.
- Limit of the free replay: the response cache stores only `end_turn` answers. A `read_only` replay therefore reproduces every cached answer, while a refused or truncated case replays as `infrastructure_failure` with failure kind `cache_miss`. That case leaves the replay's denominator (CONTEXT D-02) and marks the replay incomplete, so the replay's rate can differ from the live run's. The live run stays the measure.
- Scope of D-20: `evals/results/` keeps verbatim copies of a published run, `cases.jsonl` included, by the existing convention of AGENTS.md and the earlier phases. D-20's rule that raw JSONL stays out of git governs `evals/reports/`, which starts in Phase 6.
- Dataset-scale live budget beyond the dev run stays a Phase 6 question (CONTEXT D-22). The phase cap of US$5 stands.

**Rationale:** The dev run is the one paid step because the tag list needs real failures before it freezes (D-43), and dev is the split built for iteration. Everything else the roadmap asks of Phase 5 is provable offline, free and byte-stable. The estimate rests on three published skeleton cases (about US$0.012 for a first attempt on a 3-item page, US$0.006 per repair, about 122 output tokens per item on the 50-item case) against 900 items on dev, so it is a range, not a promise; the US$2.50 cap stops the run early and leaves the summary `incomplete` if it is wrong.

**Rejected:**
- A paid full-dataset run in this phase: the test split must not be run before the tag list freezes.
- A dated snapshot for the dev run: a dev figure is not published, and `model_returned` already records the snapshot.
- Raising the per-run cap of the other recipes to US$2.50: the cap is for `just dev-split` only.
- Committing the dev run's raw JSONL under `evals/reports/`: that directory belongs to Phase 6.

---

## D-47 DANFE wrap hazards stay visible and unforgiven (refines D-40)
**Phase:** 5

**Decision:**
- Reading guide: "CONTEXT D-nn" is decision nn of `.planning/phases/05-comparable-measurement/05-CONTEXT.md`; "D-nn" alone is this file.
- Two wrap hazards exist in the text layer of `dataset-001`, measured over the 90 text-layer DANFEs with a whole-token check (research Pitfall 1). Descriptions, party names, `natOp` and item codes do not wrap mid-word in any case, including the 18 `long_text` cases, so collapsing whitespace is enough for them.
- Unit `PAR` wraps as `PA` over `R` in the narrow `UN.` column: 62 rows in 43 cases carry it, 35 of the 90 text-layer cases plus 8 image-only twins; 25 of the 60 text-layer `test` cases and 10 of the 30 text-layer `dev` cases.
- Large unit prices and item totals wrap mid-number: an item `unit_price` or `total` of at least 100000 occurs in exactly the 18 `confusable` cases, none of which has an image-only twin, and every other case stays at or below a unit price of 499.54 and a total of 29388.10.
- Combined effect on the headline row: 31 of the 60 text-layer `test` cases carry at least one hazard, and 12 of the 30 text-layer `dev` cases do.
- `dataset-001` is frozen (Phase 4 CONTEXT D-17), so the grader adapts to it. The grader never forgives a wrapped value: D-42 allows nothing fuzzy, and `PA` against `PAR` is a `text_wrong` (D-43).
- Each case record carries a derived `render_hazards` list computed from the ground truth, with no dataset change: `unit_wrap` when a row has unit `PAR`, `number_wrap` when an item `unit_price` or `total` is at least 100000. The summary counts the hazards per scope. This is not a slice and not a headline.
- The README names the confound, and does not describe the confusable slice as measuring row matching alone.
- Open assumption A1: whether a model reassembles the wrapped text depends on the view of the page it gets, and only the live dev run shows it. If dev failures concentrate on `PAR` rows and the confusable many-digit line, they are read as a rendering confound before they are read as model weakness.

**Rationale:** A correct answer stays correct only if the model reassembles the value, and an honest grader must not hide that either way. A per-case flag keeps the confound visible in `summary.json` at no cost to the frozen dataset.

**Rejected:**
- A new `dataset_version` that avoids the wraps: any byte change is a new version under Phase 4 CONTEXT D-17, and the wraps are part of what a real DANFE does.
- Grader forgiveness for `PA`/`R` or split numbers: it would break D-42.
- A headline slice for the hazards: 31 of 60 headline cases are affected, so a slice would split the primary row into noise.

---

## D-48 Failure tag list frozen for the test split (refines D-43)
**Refined by:** D-49 (2026-11-06)
**Phase:** 5

**Decision:**
- Reading guide: "CONTEXT D-nn" is decision nn of `.planning/phases/05-comparable-measurement/05-CONTEXT.md`; "D-nn" alone is this file. Recorded 2026-11-06.
- The frozen list: `TAGS_VERSION` is `failure-tags-1` and `GRADER_VERSION` is `grader-003`, both read from `python/src/carimbo_evals/tags.py` and `summary.py`. The ordered rules, first match wins, are: `schema_invalid`, `party_swap`, `merged_rows`, `split_rows`, `trailing_rows_lost`, `dropped_row`, `invented_row`, `value_from_other_row`, `value_from_other_box`, `thousands_misparse`, `zero_for_blank`, `digit_transposition`, `digit_substitution`, `digit_count`, `text_near_miss`, `text_wrong`, `tax_code_wrong`, `date_wrong`, `untagged`. The rule number of a tag is its index in that list.
- What the live dev run changed: nothing. The failures of the dev run were reviewed against the rules (plan 05-12), eight candidate rules were measured on them, and the human chose `freeze-as-is` on 2026-11-06. No tag was added, merged, split or reordered, no version moved, and no regraded run directory exists. The 265 wrong values that stay `untagged` (32.0% of 827) are header ids and amounts that field accuracy already reports per column, and 243 of them sit on image cases that are renderings of three invoices; Phase 6 reads that bucket again.
- The list freezes before the `test` split is ever run, in D-43's sense: no live model run of a `test` case exists. At the time of this record no run directory under `evals/results` or `evals/runs` and no entry of `.cache/llm` holds a model answer for a `test` case (checked by reading every `cases.jsonl` and every cache entry against the 100 `test` PDF hashes of the manifest). The seeded self-tests of plan 05-04 and the scripted proof of plan 05-10 graded `test` cases before this freeze with no model output, so they do not count.
- A later change to the tag list or its order is a grader version bump (`GRADER_VERSION` and `TAGS_VERSION` together), with regraded copies of any run it is compared against. `test_tag_order_is_pinned` and `test_tags_version_and_rule_list_size` in `python/tests/test_tags.py` enforce the order, the size and the version, so an accidental edit fails `just py-check`.
- Open limit: the rules rest on seeded corruptions and on the 51 of the 54 dev cases that ran (the cost cap stopped the live run, D-46), on one model (`claude-haiku-4-5`) and one run. Five tags (`schema_invalid`, `party_swap`, `merged_rows`, `split_rows`, `thousands_misparse`) were proven only on seeded corruptions, because the dev run produced none, and several others occur on image cases only. Whether the list fits the `test` split is not known until Phase 6.

**Rationale:** D-12 makes the freeze one-way: once a `test` result is seen, re-fitting the rules would report the holdout's failures as if they had been found independently. The recommended and chosen reading is that the list is good enough to count failures and that the untagged bucket is itself information, so the project keeps a smaller number honest rather than renaming the bucket with per-column catch-all tags.

**Rejected:**
- Re-fitting the rules after the `test` split: it leaks the holdout (D-12).
- Freezing without looking at real failures: the freeze would rest on seeded corruptions only, and D-43 extended the list from the dev run on purpose.
- Extending the list with catch-all tags such as `id_garbled` or `amount_garbled`: they would shrink `untagged` from 265 to about 148 by renaming it, and the image evidence is three invoices.

---

## D-49 Review follow-ups of Phase 5: run state, the test-split barrier and the primary-metric pointers (refines D-42, D-44, D-46 and D-48)
**Refined by:** D-53 (2026-11-28)
**Phase:** 5

**Decision:**
- Reading guide: "D-nn" is a record of this file. Recorded 2026-11-06 after the code review of Phase 5 (`05-REVIEW.md`) and its two fix rounds. Nothing here changes a grade, a tag, `GRADER_VERSION`, `TAGS_VERSION` or the summary version (4), and the published summaries stay valid input to `compare`.
- A run is incomplete without a usable `run.json` (refines D-42, whose denominator rule marks a run incomplete). `run.json` is the one witness that every selected case ran. The runner writes it before the first dispatch with `stopped_reason: "in_progress"` and replaces it only when the run ends normally, so a run that was killed or interrupted keeps the marker and grades as incomplete, with the selected cases that have no record counted in `cases_not_run`. On `--resume` the selection is the union of the earlier `run.json` and the current one, so resuming with `--case` after a cost-cap stop cannot make the other unrun cases disappear. The grader goes one step further: a run directory whose `run.json` is missing, unreadable, not an object or without a `case_ids` list grades without error and is flagged `incomplete: true`, with `incomplete_detail.run_state` set to `"missing"` or `"damaged"` and `run.json missing` or `run.json damaged` in the INCOMPLETE line of `summary.md`. The `run_state` key exists only when it fires, so a run with a good `run.json` keeps its exact summary. All nine run directories under `evals/results` have a `run.json`, and the decision grader does not read it, so no published run changes.
- Cache misses are named (refines D-46's limit of the free replay). `incomplete_detail.cache_miss` counts the infrastructure failures whose failure kind is `cache_miss`, only when above 0, and the INCOMPLETE line shows it next to the infrastructure count, so a replay that lacked an answer is told apart from a provider failure. The `unpriced` count in `summary.md` is labelled `unpriced (notional)`, because it counts cases without a notional price and says nothing about the incurred cost.
- The test split needs a flag (refines D-48). `carimbo-evals run` refuses with exit 2 when any selected case has manifest split `test`, whether it got there by `--split test`, by a run with no `--split` over a directory whose manifest has test cases (that selects all 154), or by `--case` naming a test case. The refusal comes before any request and before anything is written to `--out`, and its message says that a test-split run is a human decision (D-48). `--allow-test-split` lifts it. A cases directory whose manifest has no splits, such as `data/skeleton`, is unaffected. No recipe in the justfile passes the flag, and the layout test rejects `--allow-test-split` and any `--split` value other than `dev` anywhere in the justfile. `python/tests/test_e2e_full_dataset.py` passes it because its proof runs all 154 cases against the scripted model, which produces no model output (D-43). Running the test split stays a decision of the person at the keyboard: the flag is typed on purpose, not inherited from a recipe.
- The primary-metric pointers are optional (refines D-44). `primary_metric.headline_row` (`test.text`) and `second_row` (`test.image`) name rows of `headline`, so they are `null` when the summary has no `test` scope, as in the two published dev-split summaries; `test.text` and `test.image` stay when the scope exists. A consumer following a pointer no longer lands on a key that is not there.
- `compare` reports `incomplete` and `stopped_reason` of both runs in `compare.json` (`first` and `second`) and in `compare.md`, additively: `COMPARE_VERSION`, the verdict and every case classification are unchanged.

**Rationale:** The product is the measured number, so every way a partial run could publish as a finished one is closed at the source (the marker) and again at the reader (the grader), and the holdout needs more than the absence of a recipe: a flag that a script cannot supply by accident and that this file names. A null pointer says "there is no such row" where a constant said something false for every dev run.

**Rejected:**
- Trusting the absence of `run.json` as "nothing to report": it is exactly the state of a killed run.
- Treating a damaged `run.json` as an error in `grade`: grading must still succeed and show the cases it has, flagged.
- An environment variable instead of a flag for the test split: it can be inherited by a recipe or a shell without anyone typing it.
- Refusing in `grade`: grading is offline and spends nothing, and the e2e proof grades all 154 cases.

---

## D-50 Phase 6 measurement plan, model pair and the one-time US$12 cap (refines D-21 and D-46)
**Refined by:** D-59 (2026-11-29), D-60 (2026-11-29), D-61 (2026-11-29)
**Phase:** 6

**Decision:**
- Reading guide: "CONTEXT D-nn" is decision nn of `.planning/phases/06-gated-ci-and-results/06-CONTEXT.md`; "D-nn" alone is this file. Recorded 2026-11-28, before any paid step of Phase 6 and before any `test`-split run.
- Scope (CONTEXT D-02): Phase 6 measures the pipeline as it is. No barcode decode of the access key, no recipient check and no prompt change enter the published runs; those belong to Phase 7 (D-52).
- Model pair (CONTEXT D-04): `claude-haiku-5-5` against `claude-sonnet-5-5`. `just model-probe` (cap US$0.25) runs first. If Haiku 5.5 fails the probe the phase stops for a human decision, because the fallback pair (`claude-haiku-4-5` against `claude-sonnet-5-5`, about US$13.60 by list-price scaling) does not fit the cap below.
- The cap (CONTEXT D-05): a one-time cap of US$12 covers every paid step of Phase 6. The US$5 per-phase rule of D-09 and D-46 stays in force for every other phase.
- Per-step caps: each Phase 6 paid step takes a per-step cap, set at its approval checkpoint, in place of the US$1.00 per-run default. Before each paid step, the spend so far plus that step's cap must not exceed US$12; the approval checkpoint states both numbers and the spend is read from the committed or just-written summaries, not from memory.
- Run order (CONTEXT D-06), with no `test` run until the steps before it have passed:
  1. `just model-probe`: the capped Haiku 5.5 probe. It confirms a PDF plus structured output and checks the thinking and effort behaviour.
  2. The full 54-case Haiku 5.5 `dev` run (estimate about US$0.25). It measures cost per case, compares like for like with Haiku 4.5 and records the CI fixtures (D-55).
  3. A 10-case Sonnet 5.5 `dev` check (estimate about US$0.90), before its `test` run, so its per-case cost is measured.
  4. Each `test` cap is set from the measured costs. If the measured costs do not fit US$12, stop and ask before the `test` runs.
  5. The two `test` runs, each with its own explicit spend approval and the typed `--allow-test-split` flag (D-49).
- The estimates scale the dev run's US$0.051 per text case and US$0.037 per image case by list price on the same token counts, so they are rough, and the Haiku 4.5 dev run already overran its estimate (D-46).
- One look per model, and the resume rule. User decision, 2026-11-13: a resume of the same `test`-split run (the same run directory through `EVAL_RUN_DIR` and the runner's resume flag), under its own recorded human approval, completes the one look, because a resume calls the model only for the cases that have no answer yet. A second run of a model on the `test` split, whether in a new run directory or by re-asking answered cases, is forbidden in Phase 6.
- Test-run configuration (CONTEXT D-07): `extract-003`, repair budget 2, `max_tokens` 16000, and an explicit effort chosen at a human checkpoint after the probe, recorded and part of the cache key (D-58). Thinking is the model's adaptive default, because the gateway sends no thinking parameter. Neither model has a dated snapshot id, so the pin is the model id plus `model_returned` stored per case; this refines D-21's dated-snapshot rule, which assumed ids that carry a date.
- Paid runs go through `just eval-run` with the model, the effort, the cap and the reserve typed, plus any flag typed by the person running it. Claude never runs a paid recipe.

**Rationale:** The measured comparison table is the product, and a spend rule that every approval re-checks keeps the phase from drifting past what the user agreed to. The one-time cap exists because the two `test` runs on 100 cases of two models, with a probe and a Sonnet cost check beforehand, do not fit US$5. Stating the resume rule before the first `test` run means an interrupted run does not force a choice between an incomplete holdout number and a forbidden second look.

**Rejected:**
- Raising the US$5 rule for all later phases: the exception is for this phase's two-model holdout only.
- Keeping the US$1.00 per-run default for the Phase 6 steps: the Sonnet `test` run alone costs more than that.
- Running the fallback pair after a failed probe without asking: it does not fit the cap.
- Forbidding every resume of a `test` run: a resume reads the cache for answered cases and asks only the missing ones, so it completes the single look instead of taking a second one.
- Pinning a dated snapshot: neither model has one, so a pin that names one cannot be written.

---

## D-51 Supplementary image row without recipient.name, declared before the first test run
**Phase:** 6

**Decision:**
- Reading guide: "CONTEXT D-nn" is decision nn of `.planning/phases/06-gated-ci-and-results/06-CONTEXT.md`; "D-nn" alone is this file. Recorded 2026-11-28, before any `test`-split run.
- `dataset-001` stays frozen. The summary gains an additive key `supplementary_rows`: `{version: "supplementary-rows-1", definition, rows: {<scope>: {image_without_recipient_name: {cases, invoices, excluded, correct, rate, ci95}}}}`, with one entry for each headline scope. The key and row names were chosen under the D-01 discretion that CONTEXT grants.
- Definition: the image-only cases of the scope that have a verdict. A case counts as correct when its status is success and every wrong value has the path `recipient.name`; a fully correct case counts too.
- The row is supplementary and never a primary metric. The headline rows, the grades, `grader-003`, `failure-tags-1` and summary version 4 are unchanged, and the new key is additive in the way D-49 added fields.
- Implemented in plan 06-05, before any `test` run.

**Rationale:** CONTEXT D-01. Every dev image case that got an answer (21 of 21) is wrong on `recipient.name`, because the homologation notice of the rendering replaces the name. That does not explain the 0% dev image row, since each of those cases has at least 16 wrong values, but a stronger model could otherwise be scored 0% on the image row because of one field. A row declared after `test` results exist would be fitted to the holdout, so the row, its key and its definition are written down first.

**Rejected:**
- Replacing the image row: the primary rows stay comparable with the dev run and with D-44.
- Forgiving `recipient.name` in the grader: that is a grader change, which would move every grade (D-42 allows nothing fuzzy).
- A `dataset-002` without the homologation notice: the dataset is frozen and a new version would restart the dev evidence.

---

## D-52 One more test-split run pre-declared for Phase 7
**Phase:** 6

**Decision:**
- Reading guide: "CONTEXT D-nn" is decision nn of `.planning/phases/06-gated-ci-and-results/06-CONTEXT.md`; "D-nn" alone is this file. Recorded 2026-11-28, before the first `test` run (CONTEXT D-03).
- Exactly one further look at the holdout is allowed, in Phase 7 (Deterministic checks, the barcode-decoded access key and the dc-004 recipient check). It runs on the same model or models as the Phase 6 baseline, for a change designed from `dev` evidence only, and is measured against the published Phase 6 baseline with `compare` and McNemar's test on the paired cases.
- Its spend is outside the Phase 6 cap of D-50.

**Rationale:** A holdout look cannot be un-taken, and a change designed from `test` failures would leak the holdout. Declaring the second look before the first one makes the count of looks, and the rule that the change comes from `dev` evidence, part of the record the results are read against.

**Rejected:**
- Leaving the Phase 7 look undeclared until Phase 7: the first look would then have no stated count to be held to.
- Designing the Phase 7 change after reading the Phase 6 `test` failures: it leaks the holdout.
- Counting the Phase 7 spend against the Phase 6 cap: that phase has its own US$5 rule (D-50).

---

## D-53 Keyless replay mode and the replay refinement of the test-split barrier (refines D-49)
**Phase:** 6

**Decision:**
- Reading guide: "CONTEXT D-nn" is decision nn of `.planning/phases/06-gated-ci-and-results/06-CONTEXT.md`; "D-nn" alone is this file. Recorded 2026-11-28 (CONTEXT D-11 and D-12).
- Api setting `Llm:Replay`: the host registers a replay-only gateway that cannot call a provider and reads no provider key. `Llm:Cache:Directory` is required and must exist, the cache is forced to `read_only`, any other `overrides.cache_mode` is a 400, and a host-registered gateway together with replay is a startup failure. `GET /eval/mode` answers `{"mode":"replay"}`.
- `carimbo-evals replay` selects the cases that the published summary graded (`summary.cases`, because `run.json` also lists the cases a cost cap never reached, which have no answer to replay) or the cases of the gate baseline minus its declared exclusions (D-55). It never selects by `--split`. It refuses unless the host answers replay, it always sends `read_only`, and it may therefore include `test` cases without `--allow-test-split`. `carimbo-evals run` keeps D-49 unchanged: a paid `test` run still needs the typed flag.
- The replay recipes (`just replay <report>`, `just replay-all`, `just replay-gate`) never use `_with-provider-key` or secretspec, and they unset both key variables. The layout test enforces this: the update that CONTEXT D-11 asks for is the new replay-recipe assertions. `_test_split_leaks` and its test stay unchanged, because the justfile still never names the `test` split, so the existing scan needs no change.
- Keyless `read_only` of the existing recipes. User decision, 2026-11-13 (CONTEXT D-12 as written): in `read_only` mode, `just skeleton`, `just dev-split` and `just decisions` skip the provider-key check and `_with-provider-key`, and start the Api in replay-only mode over `.cache/llm` (or `CARIMBO_REPLAY_CACHE_DIR`, `read_only` only) with both key variables unset. They refuse unless the Api logs `model gateway: replay-only`. Their other cache modes keep the key check and their caps. A recipe-level test with a key present proves zero provider connections (plan 06-19).

**Rationale:** A reviewer with no API key must get the published scores (success criterion 3), and a key in the environment must never be able to turn a replay into a paid call. Putting the guarantee in the Api, in the recipe and in a test with a key present gives three independent barriers, while the CLI refusal keeps a paid `test` run a typed human decision.

**Rejected:**
- Letting `carimbo-evals run` accept `test` cases in `read_only` mode: the CLI cannot know that the host is unable to call the provider, so the barrier stays on the paid path.
- Selecting replay cases by `--split`: it would include cases with no stored answer and name the `test` split in the justfile.
- Keeping the key check in `read_only` for the existing recipes: it contradicts keyless reproduction, and the earlier key-gated wording is withdrawn.
- Selecting from `run.json`: it lists cases a cost cap never reached.

---

## D-54 Refused and truncated answers are stored for replay (supersedes the "Limit of the free replay" bullet of D-46; refines D-27 and LLM-05)
**Phase:** 6

**Decision:**
- Reading guide: "CONTEXT D-nn" is decision nn of `.planning/phases/06-gated-ci-and-results/06-CONTEXT.md`; "D-nn" alone is this file. Recorded 2026-11-28 (CONTEXT D-13).
- Cache entries are written as `llm-cache-entry-3`. Refusal and `max_tokens` answers are stored; `stop_sequence` and other stop reasons stay unstored.
- `read_only` serves any entry. `read_write` treats a stored refusal or truncation as a miss, calls the provider and overwrites it. `refresh` never overwrites an `end_turn` or `tool_use` entry with a refusal or a truncation.
- A replay therefore reproduces refused and truncated outcomes and the live rate exactly. Recording runs come after this ships.
- The "Limit of the free replay" bullet of D-46 no longer holds: a refused or truncated case no longer replays as `infrastructure_failure` with kind `cache_miss`.

**Rationale:** Success criterion 3 asks for the same scores from a replay as from the live run, and a refused or truncated case is part of the live rate. Serving a stored refusal only in `read_only` keeps a new `read_write` run asking the model, so the cache never freezes a bad answer into a future run.

**Rejected:**
- Storing refused and truncated answers and serving them to every mode: a new run would never ask the model again.
- Leaving them unstored: the replay's denominator would differ from the live run's, and the published rate could not be reproduced.
- A separate fixture format for those outcomes: one entry version with one write rule is simpler to verify.

---

## D-55 The PR gate: an exact baseline over the CI subset (CI-02, CI-03)
**Phase:** 6

**Decision:**
- Reading guide: "CONTEXT D-nn" is decision nn of `.planning/phases/06-gated-ci-and-results/06-CONTEXT.md`; "D-nn" alone is this file. Recorded 2026-11-28 (CONTEXT D-08 to D-10).
- The baseline is `evals/gate/ci-subset.json` (`gate-baseline-1`), written only by `carimbo-evals gate init` and `carimbo-evals gate update`. It holds the source report, the fixtures directory, an identity (manifest sha256, dataset version, grader version, tags version, tolerance, `config.models_requested`, `prompt_versions`, `max_repairs`, `efforts`, `schema_sha256s`, `replicate_salts`), the 20 CI-subset ids, declared exclusions with reasons, and integer metrics only: status counts; headline cases, invoices, excluded and correct; `field_accuracy` correct and n; items matched, predicted rows and true rows; silent errors (silent, payment, other); failure-tag counts; plus each case's status and correct flag. No float, rate, interval, cost or latency is gated.
- `just replay-gate` (with `check` and `update` modes, `carimbo-evals gate check` underneath) is one more step of the existing `contract` job, so the required checks are unchanged. Any cache miss, incomplete replay, identity mismatch, metric difference or flipped case fails it, an improvement too, until `just replay-gate update` is committed in the same PR. There is no waiver, label or skip, and the failure message names the re-record path.
- The fixtures come from the Haiku 5.5 `dev` run (D-50 step 2). A subset case with no cached answer is a declared exclusion in the baseline, never a manifest edit, and exclusions are counted and shown on every run.
- Published-run replays are not a PR gate, because a deliberate request change would force re-recording the `test` runs, which is a paid new holdout look.

**Rationale:** Replay is deterministic, so any difference from the committed baseline is a real code effect, and an exact baseline needs no per-grader threshold to tune or to argue over. Each case's correct flag keeps offsetting flips from hiding behind an equal total. A fork PR needs no secret, and the cost of a prompt or schema change is stated up front: a maintainer re-records the fixtures.

**Rejected:**
- Per-grader thresholds: the CI-02 wording "below configured per-grader thresholds" is met by an exact baseline, with no threshold configured.
- A waiver label or a skip for cache misses: either would let the gate pass without evidence.
- Gating the published `test` runs on every PR: a deliberate request change would force a new holdout look.
- Gating cost, latency or rates: they move without a code effect or are derived from the integer counts.

---

## D-56 Published artifacts and the results document (refines D-20)
**Phase:** 6

**Decision:**
- Reading guide: "CONTEXT D-nn" is decision nn of `.planning/phases/06-gated-ci-and-results/06-CONTEXT.md`; "D-nn" alone is this file. Recorded 2026-11-28 (CONTEXT D-18 to D-22).
- `evals/reports/<run>/` holds exactly `summary.json`, `summary.md`, `run.json` and `scores.csv`, never raw JSONL. `carimbo-evals publish` writes it and it is never rewritten (`grade --out` refuses it). `evals/fixtures/<run>/` holds the referenced cache entries verbatim plus `MANIFEST.json` (`fixtures-manifest-1`: key to sha256 and case ids, entry versions, cases without an answer, recording commit). Replay verifies the manifest first. `.cache/llm` stays git-ignored. Published with fixtures: both `test` runs and the Haiku 5.5 `dev` run. Run names are `<model>-<split>-<UTC stamp>`.
- `docs/RESULTS.md` tables come from `carimbo-evals results` between `<!--results:begin KIND key=value ...-->` and `<!--results:end-->` markers that name their source summaries. The README shows the headline block and links to RESULTS.md.
- Headline content (CONTEXT D-21): n as cases and invoices, the Wilson 95% interval, cost per correct invoice (the recorded notional cost of every case of the row divided by its correct count), nearest-rank p95 latency, silent errors split into payment and other, and each model's effort in the table (from `config.efforts`). Its thinking setting goes in a hand-written caption right after the table, sourced to D-50 (no thinking parameter is sent, so thinking is the model's adaptive default) and to the probe document, because no committed field records thinking. Notes name the image-row confound (D-51) and the wrap hazard (D-47).
- Prose figures (CONTEXT D-22): a figure is followed by `<!--fig SOURCE KEY FORMAT-->`, where SOURCE is a committed `summary.json` or `run.json`, KEY is a JSON pointer or a named derived metric, and FORMAT is a named formatter. A pytest check recomputes every anchor and re-renders every block.
- Every-number rule. User decision, 2026-11-13, with the anchor scheme confirmed: inside `docs/RESULTS.md` and the README region between `<!--figures:begin-->` and `<!--figures:end-->`, every run of digits must be the value just before a verified anchor, or carry the not-measured mark (`<!--unmeasured-->` right after the token, or a `<!--unmeasured:begin-->` ... `<!--unmeasured:end-->` span), or fall in one of the excluded classes named in `results.DIGIT_EXCLUSIONS`: generated results blocks, HTML comments, inline code, link targets, ISO dates and UTC stamps, decision, threat and requirement ids, plan numbers and Phase references, model display names (Haiku 5.5 and the like), percentile labels such as p95, lowercase hyphenated identifiers that carry a letter segment (model ids, prompt, grader, tag and dataset versions, case ids, key versions) and ordered-list markers. Any other digit fails `just check`, and each class is tested in both directions.
- Known limit, recorded as such: the older README results sections (Phases 1 to 5) are not linted for figures, because the user scoped the rule to `docs/RESULTS.md` and the Phase 6 region, and those sections predate the anchor scheme. Their links to `evals/results` stay covered by `results_drift` in `python/tests/test_readme_drift.py`, and every anchor anywhere in README.md is still verified.

**Rationale:** The results are the product, so every figure a reader sees must trace to a committed summary, and a drifting number must fail the check instead of a review. Keeping raw JSONL out of `evals/reports/` keeps the directory small and reviewable, while the fixtures carry what a replay needs.

**Rejected:**
- Committing raw JSONL under `evals/reports/`: it is large and the per-case score table carries what the statistics need.
- Hand-typed table numbers: they drift without anyone noticing.
- Linting only tables: the prose carries claims too (CONTEXT D-22).
- Linting the Phase 1 to 5 README sections: they predate the anchor scheme and the user scoped the rule out.

---

## D-57 Live eval tier (supersedes "CI uses no provider key" for one GitHub environment)
**Refined by:** D-63 (2026-11-29)
**Phase:** 6

**Decision:**
- Reading guide: "CONTEXT D-nn" is decision nn of `.planning/phases/06-gated-ci-and-results/06-CONTEXT.md`; "D-nn" alone is this file. Recorded 2026-11-28 (CONTEXT D-14 to D-17).
- `.github/workflows/live-eval.yml` runs on `workflow_dispatch` only. Its inputs are `model` (a choice of `claude-haiku-5-5` or `claude-sonnet-5-5`) and `max_cost_usd` (default 0.25, which may be lowered and never raised). There is no split input. The permissions are `contents: read`. The job runs in the GitHub environment `live-eval`, with the maintainer as required reviewer and deployment branches limited to `main`.
- The key is a dedicated carimbo-workspace key with a Console spend limit. It is exposed only to the step that runs `just live-ci`, and the inputs reach that step through `env`.
- `just live-ci` runs the 20 CI-subset `dev` cases with the cache off, a cap of at most US$0.25 with an explicit reserve, and the effort taken from the gate baseline. It is report only: the summary and a `compare` against the published Haiku 5.5 `dev` run go to the job summary and an artifact. It fails on a cost-cap stop, harness errors, infrastructure failures or a host that does not start, never on scores, and it is never a required check.
- The maintainer creates the key, the Console spend limit and the environment by hand, and the value is never printed or logged. PR jobs stay secret-free.

**Rationale:** A live tier shows that the pipeline still works against the real provider, which a replay cannot. A manual trigger, a required reviewer, a spend-limited dedicated key and a cap in the recipe keep the exposure to one reviewed environment, and a report-only job cannot block a merge on model noise (no noise floor exists yet, MEAS-02).

**Rejected:**
- Running the live tier on same-repo PRs or on a nightly schedule: a secret on PR paths and spend without a person present.
- A floor on live scores: it needs a noise floor, which is MEAS-02 in v2.
- A workflow input that reaches the `test` split: it would make a holdout look a dropdown choice.
- A repository-level secret: it would be visible to every workflow.

---

## D-58 Effort in the request and the cache key; Haiku 5.5 pricing (refines D-27, D-29 and D-37)
**Phase:** 6

**Decision:**
- Reading guide: "CONTEXT D-nn" is decision nn of `.planning/phases/06-gated-ci-and-results/06-CONTEXT.md`; "D-nn" alone is this file. Recorded 2026-11-28 (CONTEXT D-07).
- `LlmRequest.Effort` (`low`, `medium`, `high`, `xhigh`, `max`) is sent as `output_config.effort` only when set. Eval contract 3 gains `overrides.effort` and `effective.effort` additively, and `contract_version` stays "3". The effort is recorded per case and summarised as `config.efforts`.
- Cache key: a request with no effort keeps `llm-cache-key-1` and `llm-cache-key-2` byte for byte. A request with an effort gets `llm-cache-key-3` (the document-only shape) or `llm-cache-key-4` (the tool-conversation shape) with an effort member. Entries are `llm-cache-entry-3` and carry `key_fields.effort`; entries 1 and 2 still read, with the effort null.
- Pricing version `anthropic-2026-11-12`: `claude-haiku-5-5` input 0.10, cache write (5m) 0.125, cache write (1h) 0.20, cache read 0.01 and output 0.50 per MTok, for prompts up to 100,000 tokens (longer prompts bill at a rate card the table does not model; DANFE prompts are far below it). `claude-sonnet-5-5` cache read is 0.10 (it was 0.20).
- Extractor and agent defaults stay `claude-haiku-4-5`. Every Phase 6 recipe passes the model and the effort explicitly.

**Rationale:** The effort changes the model's output, so a cached answer for one effort must never be served for another, and the published table states each model's effort (D-56). Making the effort a version switch, as D-37 did for tool conversations, leaves every recorded key and entry valid. Moving the default model is a separate change from measuring the new one.

**Rejected:**
- An always-present effort member in the key: it would move every recorded key and strand the Phase 3 to 5 fixtures.
- Changing the default model together with the pricing table: the published pair is passed explicitly, so the defaults need not move.
- Bumping `contract_version`: the new members are additive and older clients keep working.

---

## D-59 Extraction max_tokens 32000 for the Phase 6 runs, set per request and recorded (refines D-29 and D-50)
**Phase:** 6

**Decision:**
- Reading guide: "CONTEXT D-nn" is decision nn of `.planning/phases/06-gated-ci-and-results/06-CONTEXT.md`; "D-nn" alone is this file. Recorded 2026-11-29 (CONTEXT D-07: the configuration of a published run is explicit and recorded).
- Evidence: the probe (`docs/spikes/04-haiku-55-probe.md`, plan 06-12) hit `max_tokens` 16000 on nfe-0038 (80 items, 2 pages) at low, medium and high, each response one thinking block and none schema-valid, and Haiku 5.5 thinks by default. The committed Haiku 4.5 dev run (`evals/results/dev-split-20261106T001800Z`, no thinking) answered nfe-0038 with 14119 output tokens, 34637 characters and 119 item rows for 80 items, which at Haiku 5.5's tokenizer (about 30% more tokens) is about 18400 tokens before any thinking. A correct 80-row answer is about 9600 Haiku 4.5 tokens (about 283 characters per row), about 12500 at the new tokenizer. Thinking at medium on the probe's small cases was roughly 800 (nfe-0002) and 2000 (nfe-0094) tokens, inferred as total output minus the answer because the probe does not split tokens per block. The manifest tags 34 cases many_items (10 dev, 24 test, all text-layer), the largest two with 80 items (nfe-0038 dev, nfe-0083 test).
- Mechanism: eval contract 3 gains `overrides.max_tokens` (a JSON integer from 1 to 128000, JSON null counts as absent, anything else is a 400 keyed `overrides.max_tokens` that does not echo the value) and an always-present `effective.max_tokens` (the override, else `Extraction:MaxTokens`), with `contract_version` staying "3" (additive, as D-58). The value is recorded in run.json `overrides`, per graded case as `max_tokens` and in summary.json `config.max_tokens`; `compare` lists it under what changed and the gate baseline identity (D-55) includes it. `max_tokens` has been in every cache key since `llm-cache-key-1` (D-27), so no key version changes, every recorded key stays valid, and a replay at another value misses instead of serving an answer recorded under another cap. `carimbo-evals replay` re-sends the recorded overrides, so a keyless replay uses the recorded value.
- Value: `just eval-run` pins `--max-tokens 32000` beside `extract-003` and repair budget 2, so the Haiku 5.5 dev run, the Sonnet 5.5 check and both test runs share it, and the live tier of plan 06-11 passes the same value. `Extraction:MaxTokens` stays 16000 for every other caller. The `max_tokens` 16000 of D-50's test-run configuration becomes 32000.
- Why 32000: the largest estimated answer (about 18400 tokens, if rows are over-generated as Haiku 4.5 did) plus a few thousand thinking tokens fits with room, and an answer that still reaches 32000 is more than 2.5 times a correct answer for the largest invoice, a model failure rather than the cap.
- Limits: Claude Haiku 5.5 and Claude Sonnet 5.5 accept up to 128K output tokens on the synchronous Messages API (models overview fetched 2026-11-29; the claude-api reference cached 2026-11-03 agrees), hence the override's upper bound 128000. The gateway sends non-streaming requests with an explicit per-attempt timeout (`Llm:Anthropic:TimeoutSeconds`, default 300 s), so the SDK derives no timeout from `max_tokens` and refuses nothing, and an adapter test proves a 32000 request is sent unchanged against the pinned SDK 12.53.0.
- Time: Haiku 5.5 wrote 16000 tokens in 45.6 to 47.2 s on nfe-0038, so a full 32000-token attempt takes about 95 s, inside 300 s. Sonnet 5.5's long-output speed is not measured in this project, and a full 32000-token attempt fits 300 s only above about 107 tokens per second, so plan 06-15 records the Sonnet check's largest output and latency per attempt and any timeout before the cost checkpoint (known risk).
- Cost (pricing `anthropic-2026-11-12`: Haiku 5.5 output 0.50 and input 0.10, Sonnet 5.5 output 10.00 and input 2.00 per MTok): the worst case is three full-cap attempts per case, the two repairs carrying the earlier answers as input, so the raise adds at most 48000 output and 48000 input tokens per case, US$0.0288 on Haiku (US$0.29 over the 10 dev many_items cases, US$0.69 over the 24 test ones) and US$0.576 on Sonnet (US$1.73 over the three many_items cases of the Sonnet check, US$13.82 over the 24 test ones). The per-case ceiling at 32000 is about US$0.06 on Haiku and US$1.20 on Sonnet (about US$0.03 and US$0.62 at 16000). Expected cost moves far less, because only answers longer than 16000 tokens change, on the Haiku 4.5 evidence the 80-item invoices.
- Caps (none is changed here): plan 06-13 (Haiku dev, US$1.00): the D-06 estimate of about US$0.25 plus the US$0.29 worst case stays under the cap. Plan 06-15 (Sonnet check, US$1.50): its three many_items cases (34, 38 and 50 items) have answers of about 5500 to 7900 tokens at the new tokenizer, so the old cap bound them only if Sonnet thought for more than about 8000 tokens; the estimate holds, the worst case exceeds the cap as the 16000 worst case already did, and a cap stop is kept, not rerun. Plans 06-16 and 06-17: the test caps are set from costs measured at 32000, and plan 06-15 records the per-case ceilings and the in-flight overshoot bound (two cases in flight) for the cost checkpoint. The US$12 Phase 6 cap and its per-step check (D-50) are unchanged.

**Rationale:** The human decided after plan 06-12 to raise the cap so the scores measure the model and not the output cap (06-12-SUMMARY.md, open issues). A request override echoed in `effective` is recorded per case and in every summary and replays from run.json without any host setting, which an Api setting cannot do.

**Rejected:**
- An `Extraction__MaxTokens` setting passed by `just eval-run`: it is host-level, never echoed or recorded per case, and a replay host started without it misses every entry with no recorded reason.
- A typed `max_tokens` positional on `just eval-run`: the published runs could differ.
- Raising the default `Extraction:MaxTokens`: every recorded key of Phases 3 to 5 and of the skeleton and dev-split recipes would move.
- 64000: the Haiku dev worst case would add US$0.86 against a US$1.00 cap, a full Haiku attempt takes about 185 s against the 300 s timeout, and the Sonnet per-case ceiling doubles.
- 128000: a full Haiku attempt passes the 300 s timeout.
- Keeping 16000: the over-generated answer alone exceeds it at Haiku 5.5's tokenizer, so the score would measure the cap.
- Disabling Haiku 5.5's thinking: accepted at medium, but it changes the configuration D-50 records, plan 06-12's effort decision was taken with thinking on, and Sonnet 5.5 rejects `disabled`.
- Streaming requests: a gateway change that 32000 does not need at Haiku's measured speed.

---

## D-60 Phase 6 published results and the gate baseline (refines D-50 and D-55)
**Refined by:** D-68 (2026-12-03)
**Phase:** 6

**Decision:**
- Reading guide: "CONTEXT D-nn" is decision nn of `.planning/phases/06-gated-ci-and-results/06-CONTEXT.md`; "D-nn" alone is this file. Recorded 2026-11-29, in plan 06-18, from the plan summaries 06-12 to 06-17 and 06-20 and the committed run files.
- Published reports (`evals/reports/<run>/`, with fixtures in `evals/fixtures/<run>/`; every run: dataset `dataset-001`, grader `grader-003`, prompt `extract-003`, repair budget 2, `max_tokens` 32000 per D-59, pricing `anthropic-2026-11-12`, effort `medium` for both models by the human's `matched-medium` choice in plan 06-12, thinking adaptive because the gateway sends no thinking parameter, D-50):

  | Report | Model | Split | Cases | `stopped_reason` | `spent_usd` |
  |---|---|---|---|---|---|
  | `claude-haiku-5-5-dev-20261129t032614z` | `claude-haiku-5-5` | dev | 54 | none (complete) | 0.29505769 of a US$1.00 cap |
  | `claude-haiku-5-5-test-20261129t163716z` | `claude-haiku-5-5` | test | 100 | none (complete) | 0.50004651 of a US$0.70 cap |
  | `claude-sonnet-5-5-test-20261129t181259z` | `claude-sonnet-5-5` | test | 100 | none (complete) | 5.12896090 of a US$6.53 cap, notional 6.63483650 (D-61) |

  The Haiku 5.5 test run and the Sonnet 5.5 test run are the one look each at the holdout that D-50 allows; neither was resumed or capped, and no run was chosen among several after its results were seen. The paired verdict on the test text row is inconclusive (exact McNemar, `compare` between the two test reports); the failure analysis in `docs/RESULTS.md` describes failures and proposes no pipeline change (D-52).
- Phase 6 spend: the billed total is US$8.10559960 of the one-time US$12 cap (D-50), US$3.89440040 under it, and it is the figure the project cites. It is the Haiku 5.5 probe 0.0378 (the probe line of `docs/spikes/04-haiku-55-probe.md`), the Haiku 5.5 dev run 0.29505769, the Sonnet 5.5 check 0.63785890, the Haiku 5.5 test run 0.50004651 and the Sonnet 5.5 test run 6.63483650 (the notional cost of the published report, equal to what both Sonnet attempts billed). D-61 states the recorded-convention total, US$7.96697310, and the 0.13862650 difference.
- The Sonnet 5.5 check (plan 06-15, ten dev cases, effort `medium`, cap US$1.50) is dev cost evidence only: it measured the per-case cost that set the test caps (Sonnet about 11.9 times Haiku 5.5 per case), its quality figures are not a result, and it is not published and has no fixtures.
- Gate baseline (D-55): `evals/gate/ci-subset.json`, `gate-baseline-1`, written by `carimbo-evals gate init` and `just replay-gate update` from the Haiku 5.5 dev report `claude-haiku-5-5-dev-20261129t032614z` and its fixtures, over the 20 CI-subset dev cases. Declared exclusions: none. A case without a recorded answer would be an exclusion with a reason, and the MANIFEST `cases_without_answer` of that run is empty, so every one of the 20 cases replays from a recorded answer; the count is printed on every gate run.
- D-58 reconciled with `dotnet/src/Carimbo.Llm/pricing.json` when this record was written: the pricing version `anthropic-2026-11-12`, the five Haiku 5.5 prices (input 0.10, cache write 5m 0.125, cache write 1h 0.20, cache read 0.01, output 0.50 per MTok) and the Sonnet 5.5 cache-read price 0.10 are the same in both, so D-58 carries no correction. The Haiku 5.5 rate card for prompts over 100,000 tokens is not in the table, as D-58 says.
- One more look at the holdout is pre-declared for Phase 7 and nothing else (D-52): it runs on the same two models, for a change designed from dev evidence only, against these two test reports, and its spend is outside the Phase 6 cap. Phase 6 results are not a tuning input.
- Deviations from the plan of record, each recorded where it was decided: `max_tokens` 32000 in place of 16000 (D-59); one Sonnet 5.5 test re-run in a new run directory after an infrastructure stop (D-61); no Haiku resume was needed, and no run was capped.

**Rationale:** The results are the product, so the records that qualify them (what was run, at what effort, what it cost, which baseline gates the PRs, what was not looked at) sit next to them and are written once, from files, after the last run. Citing the billed total and not the sum of the recorded `spent_usd` fields keeps the cap check honest: an understated spend is the failure the cap exists to prevent.

**Rejected:**
- Publishing only the better of two runs of a model, or any run chosen after its scores were seen: each model has exactly one published test run.
- Publishing the Sonnet check run: ten hand-picked dev cases are not a split result.
- Declaring exclusions in the gate baseline to make it pass: there is none to declare, and an exclusion without a reason makes the baseline malformed.
- Keeping the Sonnet 5.5 check out of the spend: it is real spend inside the cap.

---

## D-61 Sonnet test run re-run after an infrastructure stop, and attempt-cost accounting (refines D-50 and D-52)
**Refined by:** D-62 (2026-11-29)
**Phase:** 6

**Context:** D-50 forbids a second run of a model on the `test` split in Phase 6, and plan 06-17 told the person running the paid step that a capped run is not rerun. The first Sonnet 5.5 test run stopped with `cost_cap` for a reason that was not spend.

**Decision:**
- Reading guide: "CONTEXT D-nn" is decision nn of `.planning/phases/06-gated-ci-and-results/06-CONTEXT.md`; "D-nn" alone is this file. Recorded 2026-11-29, in plan 06-18, from `06-17-SUMMARY.md` and the files it names.
- What happened. The first attempt (`evals/runs/claude-sonnet-5-5-20261129T175727Z`, git-ignored, not published) stopped with `cost_cap` after 61 of the 100 selected cases: 24 `success` and 37 `infrastructure_failure`. The first failure was the repair attempt of nfe-0036, an HTTP 400; every later case failed at its first attempt within about 260 ms with HTTP 400 and zero tokens. The cause, confirmed in the Anthropic Console, was the monthly spend limit of the `carimbo` workspace, US$5, showing US$5.28 and 100% used, so the API refused every call. The runner booked each of the 37 unpriced failures at the reserve of US$0.18, 6.66 assumed spend in all, and that tripped the US$7.90 cap: the stop was a misbooked infrastructure failure, not real spend (recorded `spent_usd` 1.36724910).
- The re-run. The human approved `approve-rerun` (2026-11-29T18:09:58Z): a fresh run in a new directory, not a resume, at effort `medium`, with cap US$6.53 (US$7.90 less the US$1.37 of attempt 1) and reserve US$0.18, after raising the workspace limit. Its run is `evals/runs/claude-sonnet-5-5-20261129T181259Z`, complete and not capped: `spent_usd` 5.12896090, notional 6.63483650, published as `claude-sonnet-5-5-test-20261129t181259z`.
- Refined rule. D-50's "a second run of a model on the `test` split is forbidden" and the "a capped run is not rerun" rule apply to a stop caused by real spend, and to asking the model again about a case it has answered. A stop caused by infrastructure failures that never reached the model may be re-run in a new run directory, under a new recorded human approval, provided every attempt the model had already answered is served from the cache. The look at the holdout is counted per answered attempt, not per run directory, so D-52's count is unchanged.
- The no-second-look check. The 27 attempts the re-run served from the cache are exactly the 27 attempts the model had answered in attempt 1 (the attempts of its 24 `success` cases plus the first attempt of nfe-0036), verified by cache key: the two key sets are equal, and none of the 123 attempts that were cache misses has a key attempt 1 stored. Every other attempt was one the model had never answered, so no case the model had seen was seen again, and its repair request was the only request of nfe-0036 the model had not answered.
- `--resume` was rejected. The runner skips completed records, and an infrastructure failure counts as completed, so a resume would have kept the 37 failures and kept charging them their assumed US$6.66, and would have stopped again at once.
- The accounting gap, a known runner defect to be fixed in a later phase, not in this one: an attempt that reached the model and was billed, but whose case ends as `infrastructure_failure`, is not counted in `spent_usd`, because the case-level record carries no incurred cost. Attempt 1 is the instance: nfe-0036's first attempt cost US$0.13862650 and nothing recorded it, so its `spent_usd` 1.36724910 is below the sum of its attempts, its `notional_usd` 1.50587560, by exactly that amount. The re-run then served that attempt from the cache at no cost, and its `notional_usd` 6.63483650 equals attempt 1's notional plus its own spent (1.50587560 + 5.12896090), which is what the two attempts billed together. No runner code changed in Phase 6 for this.
- The Phase 6 spend the project cites is the billed total, US$8.10559960: the probe 0.0378 + the Haiku 5.5 dev run 0.29505769 + the Sonnet check 0.63785890 + the Haiku 5.5 test run 0.50004651 + the Sonnet 5.5 test run 6.63483650, where the last figure is the published report's notional cost (`run.json` `notional_usd`, `summary.json` `totals.cost_usd`), equal to the billed total across both attempts. By the recorded convention, summing each run's `spent_usd` including 1.36724910 for attempt 1, the total is US$7.96697310. It is US$0.13862650 lower, the gap above. Both are under US$12, so no cap decision depends on the choice. As a consistency check only: the Console showed US$5.28 for the workspace after attempt 1, and the billed total up to attempt 1 (0.0378 + 0.29505769 + 0.63785890 + 0.50004651 + 1.50587560 = 2.97663870) plus the Phase 5 dev run's 2.30699480, if it was billed to the same workspace in the same month, is 5.28363350, while the recorded convention would give about 5.15. The Console also holds any other spend of the month, so this is not a proof, and the Console was not read for the final total.
- Which figures a drift check can anchor: the Haiku 5.5 dev and test `spent_usd` and the Sonnet test `notional_usd` and `spent_usd` are in committed `run.json` files and are anchored in the README. The probe, the Sonnet check, the attempt-1 figures and both totals are in plan summaries and the probe document only, so the README carries them with the not-measured mark of D-56 and names their sources.

**Rationale:** The rule against a second look protects the holdout from being seen twice, and the cache keys show that nothing was. Refusing the re-run would have left the second model with no published holdout result because of a billing limit, which is not what the rule is for. Recording the departure, its cap derivation, its approval and the accounting gap keeps the Phase 6 spend and the one-look count checkable from files.

**Rejected:**
- `--resume` of attempt 1: see above.
- Publishing attempt 1 as the Sonnet result: it holds 61 of 100 cases, 37 of them infrastructure failures, and the re-run supersedes it; it stays unpublished and is listed in `06-20-SUMMARY.md` (T-06-41).
- Counting only the recorded `spent_usd` total as the Phase 6 spend: it understates the billed spend by US$0.13862650.
- Fixing the runner's accounting inside Phase 6: it would change the tool after the runs it measured were recorded; it is left as a known defect for a later phase.

---

## D-62 Attempt-level cost accounting: billed attempts count as spend, rejected requests are free (refines D-29 and D-61)
**Refined by:** D-71 (2026-12-15)
**Phase:** 6

**Context:** The Phase 6 code review (WR-01, WR-02) confirmed the two defects D-61 recorded as a known gap and as a misbooking: an attempt that reached the model and was billed was left out of `spent_usd` when its case ended as `infrastructure_failure`, and every failure without a response was booked at the reserve, which turned a provider refusing calls with HTTP 400 into a false `cost_cap` stop.

**Decision:**
- Reading guide: "D-nn" is this file. Recorded 2026-11-29 on the Phase 6 branch, after the code review and before the phase ships; no paid call was made for it.
- Rule for a call that produced no response (`IncurredCost.Of`, shared by extraction attempts and decision steps): incurred 0 for a cache miss (D-29) and for a failure with a known HTTP status from 400 to 499 other than 408 and 499; null (unknown, may have been billed) for 408 (request timeout), 499 (client closed request), 5xx, timeouts, connection errors and a failure with no status. 408 and 499 stay unknown because the provider may already have processed, and billed, the request (the human's decision on 2026-11-29). A 4xx answer is the provider rejecting the request (a bad request, authentication, a spend limit, rate limiting) before it generates anything, so it cannot have been billed. The wire contract is unchanged: only the value of `incurred_cost_usd` for such an attempt moves from null to `"0.00000000"`, so the golden responses did not change. The status is the last HTTP attempt's only, and the SDK retries inside one call, so a 4xx is free only when it ended a call of exactly one HTTP attempt (`LlmGatewayException.HttpAttempts`, which is not on the wire); a 4xx after a retry is unknown, because an earlier attempt may have been billed, and the reserve is charged (WR-06).
- Rule for a case whose case-level `incurred_cost_usd` is null (`account` in `runner.py`): the incurred cost of each call (`attempts`, or `steps` for a decision) that has one is recorded in `spent_usd`, and the reserve is charged for each call whose own cost is null, once at least per case. A record with no `incurred_cost_usd` key (contract 2) is still accounted on `cost_usd`, and a known case-level value is used as is.
- The model probe (`dotnet/tools/LlmSpike`, WR-05) follows the same rule. Its budget counts a reserve of US$0.03 for every call that may have been billed without a known cost, an answered call whose model is unpriced and a failure that is not a 4xx rejection, and the next call is sent only while spend plus assumed plus one reserve fit in the budget. The Spend section it writes names the assumed amount. The committed probe record (`docs/spikes/04-haiku-55-probe.md`) is not regenerated: all its eight calls were answered and priced, so the rule changes none of its figures.
- Scope. The fixes change how future runs compute `spent_usd` and `assumed_usd`, and nothing that is graded: score projections, the gate and the replays are unchanged. The published runs under `evals/reports`, `evals/fixtures`, `evals/gate` and `evals/results` are measured artifacts and are not recomputed, so the Sonnet 5.5 first attempt keeps its recorded `spent_usd` 1.36724910, and the figures D-61 and the README cite (US$8.10559960 billed, US$7.96697310 by the recorded convention) stand as measured, with the US$0.13862650 difference explained by the defect this record fixes.

**Rationale:** The cap bounds recorded plus assumed spend. Counting billed attempts as spend makes the reported total match the sum of what the provider billed, and charging the reserve per unknown call keeps the cap conservative where it is not known. Charging nothing for a request the provider provably rejected keeps a billing outage from ending as a cost-cap stop instead of a list of infrastructure failures, which matters most for the live tier, whose cap is US$0.25 (D-57).

**Rejected:**
- Treating every failure as free: a timeout or a 5xx after the provider began generating may be billed.
- Treating only HTTP 400 as free: 401, 403 and 429 are rejections of the same kind.
- Recomputing the published runs' `spent_usd`: they are committed measured artifacts, and the README figures anchor to them.

---

## D-63 The live tier offers Haiku 5.5 only (refines D-57)
**Phase:** 6

**Context:** D-57 gave the `model` input of the live workflow two choices, `claude-haiku-5-5` and `claude-sonnet-5-5`, under a per-dispatch ceiling of US$0.25. The Phase 6 code review (WR-03) found that the second choice cannot finish.

**Decision:**
- Reading guide: "D-nn" is this file. Recorded 2026-11-29 on the Phase 6 branch, after the code review; no paid call was made for it.
- The `model` input of `.github/workflows/live-eval.yml`, the `case` of `just live-ci` and the effort and reserve `case` of `_live-ci-run` accept `claude-haiku-5-5` only. Any other value is refused with exit 2 before the key lookup, as before.
- The ceiling stays at US$0.25 (D-57). It is not raised.
- Why Sonnet 5.5 cannot finish under it. The runner dispatches a case only while `spent + assumed + max(reserve, largest case cost) <= cap`. The Sonnet 5.5 reserve is US$0.18 (1.5 times the largest dev case, US$0.11517400), and the Sonnet 5.5 test run cost US$6.63483650 over 100 cases, about US$0.066 a case, so 20 cases cost about US$1.3. A dispatch would stop on `cost_cap` after a few cases and exit 3, which is a failed job with a partial summary, not the scores D-57 promises. Haiku 5.5 cost US$0.29505769 over the 54 dev cases, so the 20-case subset fits.
- Comparing Sonnet 5.5 is done by a person with `just eval-run`, which takes the cap and the reserve typed on the command line (D-50).

**Rationale:** An input that is structurally unable to complete is a trap, so it is not offered.

**Rejected:**
- Raising the live ceiling for Sonnet: it is a recorded decision (D-57) and a larger cap on an unattended tier is a different risk.
- Keeping the choice and documenting that it always stops at the cap.
- A smaller case selection for Sonnet: the tier's value is one fixed, comparable subset (D-57).

---

## D-64 Barcode-first access key at intake (refines D-05)
**Refined by:** D-68 (2026-12-03)
**Phase:** 7

**Context:** DGEN-01. The Phase 6 dev evidence shows the baseline models already read the access key well (Haiku 5.5 dev: `access_key` 54/54 correct, `issuer.cnpj` 53/54, one `KEY_ISSUER_CNPJ_MISMATCH` and one `CNPJ_CHECK_DIGIT` finding). The DANFE carries the same key as a Code 128 barcode, which code can read without a model. Phase 7 context decisions D-01, D-02, D-03 and D-11 ask for the key to be decoded at intake, to replace the model's reading when the decode is a valid key, and for every case to record where its key came from. This record freezes the design before any Phase 7 paid step and before any Phase 7 contact with test fixtures (D-08, D-10 of the Phase 7 context).

**Decision:**
- Reading guide: "D-nn" is this file. Recorded 2026-11-30 on the Phase 7 branch, before any Phase 7 paid step or test-fixture contact.
- Decode once per request, from page 1 only (page index 0), with PDFtoImage 5.4.0 and ZXingCpp 0.5.3 (D-05). The DPI ladder is 220 then 300, frozen here: the decode is tried at 220 DPI first and at 300 DPI only if 220 yields no valid key. Only Code 128 is read, with the library's default TryHarder, TryRotate and TryDownscale. A decoded string counts only if `Identifiers.IsValidAccessKey` accepts it (44 digits and the check digit).
- Outcome. At the first DPI that yields valid strings, exactly one distinct key is `decoded`; more than one distinct key is unreadable with reason `ambiguous`. Otherwise the barcode is unreadable. The five unreadable reasons are `no_symbol` (no Code 128 symbol was read), `invalid_key` (a Code 128 symbol was read but none is a valid key), `ambiguous`, `pdf_unreadable` (PDFtoImage raised a `PdfException`) and `page_too_large` (the page's pixel count at a ladder DPI exceeds the 25,000,000-pixel budget, checked before rendering).
- Substitution. After each answered attempt and before strict parsing, a decoded key replaces the answer's `access_key` in a JSON copy of the answer text. The attempt's `raw_output`, the follow-up assistant turn of a repair and every request byte stay as the model sent them, so every first attempt stays a cache hit against the Phase 6 fixtures and the repair requests are re-keyed only by feedback text that the new key changed.
- `key_source` is defined on the attempt whose outcome the result reports (the final candidate): `barcode_agreed` (decoded, and the model's `access_key` equal to it), `barcode_corrected` (decoded, and the model's key different, missing or not a string) and `model_fallback` (the barcode is unreadable and the model's key stands). It is null when that attempt's text is not a JSON object (refused, truncated, infrastructure failure, unparseable). The model's own reading is kept as `model_access_key`.
- The issuer CNPJ is not overwritten (Phase 7 context D-02). The existing `KEY_ISSUER_CNPJ_MISMATCH` rule, now measured against the barcode key, feeds the unchanged repair loop and repair prompt `repair-001`. A repair whose feedback text changed is a new cache key, an accepted paid miss.
- Switch (user decision of 2026-11-30). Host setting `Extraction:AccessKeyBarcode` (default true). Request override `overrides.access_key_barcode` (JSON true or false; null means absent), echoed as `effective.access_key_barcode`. `carimbo-evals replay` sends false for a published report whose summary config has no `access_key_barcodes` entry, so every Phase 6 report (dev and test) keeps replaying on the new code. The run option `--test-split-barcode-off` sends false with every selected test-split case and sends nothing with any other case (see the hygiene rule below).
- Eval contract 4. `effective.access_key_barcode` and `outcome.key` (null when the switch is off; otherwise `key_source`, `model_access_key` and `barcode` with `status`, `access_key`, `dpi` and `reason`). `schema/*.json`, `Invoice` and the model-facing schema are unchanged.
- Summary, additive only. Per case: `key_source`, `model_access_key_correct`, `access_key_barcode` and `barcode_status`. Config: the list `access_key_barcodes`. Per scope: a `key_source` block with a row per source (the correct-invoice rate with a Wilson interval over distinct invoices), an unassigned count and a cross-tab against the manifest `barcode_readable` flag. `summary_version` stays 4, and grades, headline rows, slices and `grader-003` do not change (D-51 precedent), so `compare` keeps accepting the Phase 6 summaries. `schema_valid_jsonschema` keeps grading the model's raw text.
- Gate. After the Phase 7 dev re-run is published, `evals/gate/ci-subset.json` is rebuilt from it (`carimbo-evals gate init`, then `just replay-gate update`) so the PR gate replays the barcode path. The gate identity keys stay as they are, because replay derives the switch from the source summary.
- Trust assumption. The barcode is trusted over the model's reading; the `KEY_*` cross-checks flag a document whose printed fields disagree with it.
- Test-split hygiene before the freeze, scoped to the Phase 7 .NET reader and the key substitution. No Phase 7 reader result for a test-split PDF is read before FREEZE_SHA (D-67) or can change this design. No gate run before FREEZE_SHA runs the Phase 7 .NET reader or the substitution on a test-split PDF, and no gate outcome before FREEZE_SHA depends on either. The scripted full-dataset e2e is the one test that sends test-split PDFs to the real pipeline: every run of it that selects test-split cases passes `--test-split-barcode-off`, so each such request carries `overrides.access_key_barcode` false, its decode never runs, and the response echoes `effective.access_key_barcode` false with `outcome.key` null. Dev and skeleton cases keep the barcode on, and barcode outcomes are asserted on them only.
- Two pre-existing Phase 4 label checks also decode test-split PDFs, and Phase 7 leaves both unchanged: `python/tests/test_dataset_scans.py::test_barcode_flag_equals_a_decode_of_the_committed_bytes`, which `just py-check` runs over all 154 manifest cases with the Python zxing-cpp at 220 DPI, and `just dataset-check`, whose regeneration decodes every PDF to set the manifest `barcode_readable` flag (`carimbo_datagen.dataset`). Each reduces a decode to one boolean per case (a Code 128 equal to the XML key, or not) and compares it with the committed manifest flag. Neither prints a decoded string or key, neither uses the Phase 7 reader, its ladder or the substitution, and neither result feeds the Phase 7 design.
- The replay of a Phase 6 test report sends false as well (the switch above), and `just count-misses` runs on a test report only after FREEZE_SHA. No test-split outcome may change the ladder, the reasons, the pixel budget or the substitution: a failure on a test case is recorded as a deviation, and the design stays as recorded here.
- Expectation stated before any look. On Haiku 5.5 dev the model already read `access_key` 54/54, so the expected correctness gain on the baseline models is small. The `key_source` table is the main deliverable: it says how often the barcode agreed, corrected or was unreadable.

**Rationale:** A key printed as a barcode is a deterministic second reading of the same document, and the 44-digit check digit makes a wrong decode detectable. Overriding after each answer and before strict parsing keeps the extraction prompt, schema and every first-attempt request byte-identical, so the Phase 6 fixtures stay valid and the paired comparison isolates the code change. The explicit switch lets the Phase 6 reports keep replaying and keeps the test-split PDFs out of the new reader until the design is frozen.

**Rejected:**
- An override after strict parsing: a wrong-length model key is a terminal `schema_invalid` before the override could run.
- Editing the raw text: it would re-key every repair request.
- A new member in `Invoice`: it would re-key every fixture and change the model-facing schema.
- A `summary_version` bump: `compare` would refuse the Phase 6 reports, whose raw JSONL is not committed.
- A 340 DPI third ladder step: it adds only two `barcode_damaged` renderings built to be unreadable.

---

## D-65 Recipient guard on the agent (refines D-35)
**Phase:** 7

**Context:** AGT-07. The Phase 3.1 Haiku 4.5 decision runs approved dc-004, an invoice whose recipient is not the buyer, against labelling rule 2 (D-34). D-35 already runs a status guard in code around the model; Phase 7 context D-04 to D-07 add a second guard of the same kind.

**Decision:**
- Reading guide: "D-nn" is this file. Recorded 2026-11-30 on the Phase 7 branch, before any Phase 7 paid step or test-fixture contact.
- Approve answers only, after the status guard. Only when the extraction status is success and the model approved, code reads `get_invoice` and `get_policy` itself (tool calls with source `guard` that never reach the model) and compares `invoice.recipient.tax_id` with `buyer_cnpj` using `string.Equals(..., StringComparison.Ordinal)`, the comparison `DecisionRules.Label` uses.
- On a difference the final decision becomes reject with cause none (rule 2), `decided_by` becomes `recipient_guard`, and the model's own decision is kept as `model_decision`. A model reject or escalate stands. The status guard keeps precedence.
- A failed call or an unreadable result escalates as `tool_failed` with `decided_by` `tool_failure`, never an approve.
- Acceptance case dc-004 (clarified by the user on 2026-11-30): it is never approved. A model approve becomes reject; a model reject or escalate stands (Phase 7 context D-05).
- Wire. The record `recipient_guard` (`recipient_tax_id`, `buyer_cnpj`, `matched`, `overridden`, `invoice_call`, `policy_call`) is on the wire in decision contract `decision-2`. Labels, decision cases, the decision schema and the agent prompt are unchanged, so every model request stays cache-identical.
- Measurement. One capped live run of the 8 cases on `claude-haiku-5-5` (Phase 7 context D-06), published under `evals/reports` with its fixtures. `publish` and keyless `replay` are extended to decision reports and `just decisions` takes a model argument. The same answers give both views: `model_decision` (the model alone) and the final decision (with the guard).
- Limit (Phase 7 context D-07). A recipient misread as exactly the buyer's id passes the guard. README and RESULTS state it.

**Rationale:** A fixed rule about who may receive an approved invoice is a check, not a judgment, so code enforces it. Overriding only approvals leaves escalate, which already sends the case to a human, alone, and keeps the guard's effect separable from the model's.

**Rejected:**
- Overriding every non-reject answer: it would turn a safe escalate into a reject and hide what the model did.
- Changing the agent prompt or the labels: it would re-key every decision request and move the measured baseline.
- Letting a failed guard call fall through to the model's decision: an unreadable recipient must never produce an approve.

---

## D-66 MEAS-01 on the Phase 7 pipeline: first pass against final (corrects Phase 7 context D-12)
**Phase:** 7

**Context:** MEAS-01 asks for the effect of the repair budget on the `dev` split. Phase 7 context D-12 assumed that a repair-0 run would be served from the cache of the repair-2 run at about US$0, because "`MaxRepairs` isn't in the cache key". That assumption is wrong, and this record corrects it before any run.

**Decision:**
- Reading guide: "D-nn" is this file. Recorded 2026-11-30 on the Phase 7 branch, before any Phase 7 paid step or test-fixture contact.
- Correction. `InvoiceExtractor` sets `CacheDocument = maxRepairs > 0`, and `cache_document` is a keyed property of `LlmCacheKey`. A request with repair budget 0 therefore never hits an entry written with budget 2. A literal repair-0 dev run costs about US$0.23 on Haiku 5.5 (the 54 initial entries of the Phase 6 dev fixtures) and is a fresh sample, not paired with the repair-2 run. The derivation of `CacheDocument` is not changed: doing so would re-key every repair-0 entry.
- The MEAS-01 deliverable is the first-pass view of the repair-2 Phase 7 dev re-run. Per case, `first_pass` grades `attempts[0]` exactly as the final candidate is graded (status, correct, wrong paths).
- Definitions. `first_pass` is the grade of the first attempt. `repair_fixed` is a case wrong at first pass and correct at the end. `repair_damaged` is a value correct at first pass and wrong at the end (counted per value, and as `repair_damaged_cases` per case).
- Summary block `repair_effect`. Per scope: the first-pass correct-invoice rate (what repair budget 0 yields on the same first answers) and the final rate, both with Wilson intervals; the repaired cases; `repair_fixed`; `repair_damaged_cases`; fixed and damaged value counts; and per field counts with item and installment indexes collapsed. It is additive, as the `key_source` block is (D-64).
- The literal `--max-repairs 0` dev run on Haiku 5.5 is optional, behind its own approval checkpoint, with a cap of about US$0.25 (user decision of 2026-11-30). If it is run, it is published, compared with `compare`, and stated as a fresh sample, not a paired one.

**Rationale:** The first-pass grade of a repair-2 run is a measurement of what budget 0 would have returned on those same first answers, at no extra spend, and it is paired by construction. A fresh repair-0 run adds model variance, which the live tier already showed (4 of 20 cases changed between runs), so it is offered as an extra, not as the method.

**Rejected:**
- Relying on the repair-2 cache for a repair-0 run: the keys differ, so the run would be a paid fresh sample presented as free.
- Dropping `cache_document` from the key or deriving it differently: it re-keys every existing repair-0 entry and every fixture.
- Making the repair-0 run mandatory: the first-pass view already answers MEAS-01 and the cap is tight.

---

## D-67 The Phase 7 test look (executes D-52; refines D-50 and D-61)
**Phase:** 7

**Context:** D-52 pre-declared exactly one more look at the `test` split, for a change designed from `dev` evidence only. Phase 7 context D-08, D-09 and D-10 settle its form and its cost rules. This record fixes the procedure before it runs, so nothing about the measurement can be fitted to its result.

**Decision:**
- Reading guide: "D-nn" is this file. Recorded 2026-11-30 on the Phase 7 branch, before any Phase 7 paid step or test-fixture contact.
- One look per model: `claude-haiku-5-5` and `claude-sonnet-5-5`, effort medium, prompt `extract-003`, repair budget 2, `max_tokens` 32000 (the Phase 6 configuration), through `just eval-run ... --split test` with the D-49 flag typed by the person running it, after a recorded human approval (D-48, D-49, D-53).
- Cache seed. Before each paid run `.cache/llm` is seeded with the 64-hex `*.json` entries (never MANIFEST.json) of `evals/fixtures/claude-haiku-5-5-test-20261129t163716z` and `evals/fixtures/claude-sonnet-5-5-test-20261129t181259z`, so unchanged requests are free hits and only requests the change altered reach the model.
- Freeze. The barcode design (D-64's ladder, reasons, pixel budget, substitution and key block) is frozen at a recorded commit, FREEZE_SHA, before any miss is counted.
- Miss count. `just count-misses REPORT` is keyless (a replay-mode Api with the barcode on) and prints counts only: cases, cases with a miss, first-miss attempt counts and new attempts at most. It never prints a grade or a per-case line.
- Cap rule (D-10). Per-step cap = new attempts at most, times 3, times that model's Phase 6 test mean notional cost per attempt (summary `totals` and `attempts` only: Haiku 5.5 about US$0.50 over 132 attempts, Sonnet 5.5 about US$6.63 over 150 attempts), plus the typed reserve. Stop and ask if Phase 7 spend so far plus the caps would pass US$5. The human sets each cap at its approval checkpoint.
- Comparison. `carimbo-evals compare` against the Phase 6 report of the same model, with the exact McNemar verdict on the test text row. For image rows, compare's descriptive improved, regressed and field-delta lists only: the image renderings are of five invoices and are not independent, so no new statistic is applied.
- The look is taken and published whatever the dev re-run shows (Phase 7 context D-09). A measured "no significant change", with its exact p and the flipped cases, is a result.
- Later changes. A change to the extraction pipeline that alters behaviour fails `just replay-all` on the Phase 7 test reports and needs a new decision.
- Spend is counted per answered attempt (D-61) and by the attempt-level rule of D-62.
- This record was written without opening any Phase 6 test case data.

**Rationale:** Reusing the Phase 6 answers through the cache makes the paired comparison isolate the code change from run-to-run drift. Recording the freeze, the cap derivation and the comparison before the first test-fixture contact is what makes the look a pre-declared one and not a fitted one.

**Rejected:**
- A fresh test run without the cache seed: the McNemar diff would mix model drift with the code change, at a cost of about US$7 for the two models.
- Choosing the cap after the miss counts are known: the multiplier is recorded here, and the human decides each cap at its checkpoint.
- A new statistic for the image rows: five invoices rendered many times are not independent samples.
- Skipping the look if dev moves nothing: it was pre-declared, and a null result is publishable.

---

## D-68 Phase 7 published results and the gate baseline (refines D-60 and D-64)
**Phase:** 7

**Context:** DGEN-01, AGT-07, MEAS-01. D-64 to D-67 fixed the barcode key, the recipient guard, the first-pass measurement and the test look before any Phase 7 paid step. This record states what was run and published, what each step cost, and what the comparisons showed, so the README and `docs/RESULTS.md` cite one place for the Phase 7 outcome.

**Decision:**
- Reading guide: "CONTEXT D-nn" is decision nn of `.planning/phases/07-deterministic-checks/07-CONTEXT.md`; "D-nn" alone is this file. Recorded 2026-12-03 on the Phase 7 branch after the last paid step (plan 07-14), in plan 07-15, from the plan summaries 07-10 to 07-14 and the committed run files.
- Published reports (`evals/reports/<run>/`, with fixtures in `evals/fixtures/<run>/`; every extraction run: dataset `dataset-001`, grader `grader-003`, prompt `extract-003`, effort `medium`, `max_tokens` 32000, pricing `anthropic-2026-11-12`, barcode on; the decision run: dataset `decision-001`, grader `decision-grader-002`, prompt `agent-001`):

  | Report | Model | Scope | Cases | Repair budget | Fixtures | `spent_usd` | Approved cap and reserve |
  |---|---|---|---|---|---|---|---|
  | `claude-haiku-5-5-dev-20261203t123038z` | `claude-haiku-5-5` | dev | 54 | 2 | 75 | 0.00000000, notional 0.29505769 (all 75 answered attempts from the Phase 6 cache) | US$0.10, US$0.03 |
  | `decisions-claude-haiku-5-5-20261203t144003z` | `claude-haiku-5-5` | 8 decision cases | 8 | not applicable | 16 | 0.00822860 | US$0.20, US$0.03 |
  | `claude-haiku-5-5-test-20261203t151033z` | `claude-haiku-5-5` | test | 100 | 2 | 130 | 0.01543561, notional 0.49751533 (128 of 130 answered attempts from the cache) | US$0.10, US$0.03 |
  | `claude-sonnet-5-5-test-20261203t153815z` | `claude-sonnet-5-5` | test | 100 | 2 | 141 | 0.45110010, notional 6.49530400 (133 of 141 answered attempts from the cache) | US$2.04, US$0.18 |
  | `claude-haiku-5-5-dev-repair0-20261203t174116z` | `claude-haiku-5-5` | dev | 54 | 0 | 54 | 0.21909890, notional 0.21909890 (no cache hit) | US$0.40, US$0.03 |

  All five are complete (`stopped_reason` none) and replay keyless (`just replay REPORT`, `just replay-all`).
- Phase 7 spend: US$0.69386321 of the US$5 phase cap (US$4.30613679 under it), the sum of the `spent_usd` column: US$0 for the dev re-run, US$0.00822860 for the decision run, US$0.01543561 for the Haiku 5.5 test look, US$0.45110010 for the Sonnet 5.5 test look and US$0.21909890 for the repair-0 run (attempt-level accounting of D-61 and D-62). The first attempt at the decision run spent US$0: it stopped at the cost cap before its first case because `just decisions` did not forward the approved reserve to the runner (`38dc9aa`, a human-decided fix recorded in 07-11); that run is not published. The provider workspace limit and month-to-date spend (D-61) were not stated at any Phase 7 approval, so no workspace figure is cited.
- Test verdicts, as `carimbo-evals compare` recorded them against the Phase 6 report of the same model (exact McNemar on the correct-invoice flag, row `test text`, 60 cases, alpha 0.05; the scope is case sampling only, not run-to-run model variation):
  - Haiku 5.5: b 0, c 1, n 1, exact p 1, verdict **inconclusive** ("p is not below alpha"). Text row 57 of 60 against 56 of 60. The one flipped case is nfe-0081, which became correct on a new third attempt in `items[5].unit_price`, a field the barcode does not touch, so the flip is not attributed to the barcode.
  - Sonnet 5.5: b 0, c 0, n 0, exact p 1, verdict **no change** ("no case is correct in one run only"). Text row 60 of 60 in both runs, no case changed correctness or status.
  - Image rows are reported by `compare`'s descriptive lists only (CONTEXT D-09, D-67), not by a test: on Haiku 5.5 the image row is 6 of 40 in both runs and the improved list holds no image case; on Sonnet 5.5 it is 23 of 40 in both runs and every list is empty. Both looks are null results, published as measured; neither shows a gain.
- Both looks were taken, so no deviation from CONTEXT D-09 or from ROADMAP Phase 7 success criterion 4 is recorded, the gate was rebuilt (below), and the decision run was taken, so no deviation from CONTEXT D-06 is recorded either.
- Dev `key_source` outcome (Haiku 5.5, 54 cases): 38 cases `barcode_agreed` (29 correct) and 16 `model_fallback` (3 correct, the barcode unreadable), and none `barcode_corrected`, because the model's own access key was already correct in 54 of 54 cases. The dev re-run moved no case against the Phase 6 dev report (compare: no field changed, none flipped, exact p 1, verdict no change). On the test split the barcode corrected the model's key in 2 cases on Haiku 5.5 and 8 on Sonnet 5.5, with the same final grades, so its effect shows in attempts used (130 against 132 on Haiku 5.5, 141 against 150 on Sonnet 5.5), not in correct invoices.
- MEAS-01 first-pass result (D-66, Haiku 5.5 dev, the same answers graded at attempt 0 and at the end): first pass 30 of 54 correct, final 32 of 54; 12 cases were repaired, 2 were fixed (wrong at first pass, correct at the end) and 1 was damaged (correct at first pass, wrong at the end). The literal repair-0 run is an independent sample (30 of 54 correct, compare against the repair-2 dev report b 2, c 1, p 1, inconclusive), so it is not paired with the repair-2 run and does not confirm the first-pass view case by case.
- Recipient guard on the live decision run (Haiku 5.5, 8 cases): final-decision accuracy 8 of 8 and model-alone accuracy 8 of 8; the guard checked the 2 model approvals (dc-001 and dc-007) and overrode none. The model itself rejected dc-004, so dc-004 took the D-65 branch "a model reject stands": the live run does not show the override of a model approve to reject, which only the scripted dc-004 e2e and the golden responses of 07-07 show. One run, no replicates. The limit (CONTEXT D-07): a recipient misread as exactly the buyer's id passes the guard.
- `schema_valid_jsonschema` and `schema_valid_pydantic` grade the model's raw text, which the barcode substitution never edits (D-64), so a case that ends `success` after its key was substituted can show schema_valid false.
- Gate baseline (D-55, D-64): `evals/gate/ci-subset.json` was rebuilt from the Phase 7 dev report `claude-haiku-5-5-dev-20261203t123038z` and its fixtures (`carimbo-evals gate init`, then `just replay-gate update`): 0 declared exclusions, 20 cases. Only `fixtures` and `source` changed; `identity` and `metrics` equal the Phase 6 baseline's, because no CI-subset case moved. The gate now replays the barcode path.
- The `test` split has been looked at twice per model in total, once in Phase 6 (D-50) and once in Phase 7 (D-67). No further look is declared, and no Phase 7 test result is a tuning input (D-52).

**Rationale:** The results are the product, so what was run, what it cost and what it showed are written once, from the plan summaries and the committed `run.json` files, after the last paid step. A null result is stated as a null result with its exact p and the flipped case, and the live decision run's dc-004 branch is stated as what it was, so neither the barcode nor the guard is credited with a gain the runs did not show.

**Rejected:**
- Citing the larger of two spend figures or the workspace console: the project cites the recorded `spent_usd` of each published run and the plan summaries, and the workspace figures were not stated.
- Reporting the image rows with a new statistic: five invoices rendered many times are not independent samples (D-67).
- Reading the repair-0 run as the paired repair effect: it is a fresh sample, and the paired view is the first-pass grade of the repair-2 run (D-66).

---

## D-69 Grader strictness and the parse boundary (refines D-42 and D-25)
**Phase:** 8

**Context:** DEBT-01, DEBT-13 and D-13 of `.planning/phases/08-grader-and-test-findings/08-CONTEXT.md`. Phase 7 left the offline grader's `jsonschema` verdict more lenient than the .NET parse boundary on three inputs (a trailing newline in a pattern-checked string, an impossible date, a repeated JSON key), so a green `just check` could say a raw answer was schema-valid that the extractor rejects. Phase 8 closed that gap in the grader and the parse boundary without moving frozen evidence, and regraded every published run to prove it. This record states what changed, what the regrade showed and what stays different.

**Decision:**
- Reading guide: "CONTEXT D-nn" is decision nn of `08-CONTEXT.md`; "D-nn" alone is this file. Recorded 2026-12-09 on the Phase 8 branch in plan 08-08, after the regrade of plan 08-07 and the human's D-03 reply.
- Grader, refining D-42 (CONTEXT D-01, D-13): the `jsonschema` verdict is a Draft 2020-12 validator whose `pattern` keyword full-matches (`re.fullmatch`) and which is built with a `FormatChecker`, so `format: date` is checked; a raw answer with a repeated JSON key grades both checks false (`json.loads` with an `object_pairs_hook` that rejects duplicates). What got stricter, each now schema-invalid under `jsonschema` as under pydantic and .NET: a trailing newline in a pattern-checked string (an access key or a CNPJ with a final `\n`), an impossible or non-ISO date in `issue_date` or an installment `due_date` (`2026-02-30`; a real leap day, `2028-02-29`, stays valid), and a repeated key (in either order). Plan 08-01 (`31c7549`, `2a686f1`) pins each with a test; the field grades of a parsed invoice are untouched.
- The label stays `grader-003` and `summary_version` is unchanged. The gate baseline's identity pins `grader_version: grader-003` (`gate.summary_identity`, `evals/gate/ci-subset.json`), and the baseline, the published runs and their fixtures are frozen for v1.1 (DEBT-17). A `grader-003` summary written before this record was therefore graded by the more lenient verdict; this record and the regrade below are what tell the two apart.
- Regrade evidence (CONTEXT D-02, D-03), copied from `08-07-SUMMARY.md`. The driver is `.planning/phases/08-grader-and-test-findings/regrade-schema-flags.py` (`01958fe`); the pre-phase commit is the merge-base of HEAD and `origin/main`, `a33fae2ea6369f892508ff4a4adba172713ee713`, and HEAD at the run was `01958fef42d8fcc90db82dcb5c194b1f759476e4`. It regraded all 14 published extraction runs (682 case rows) with the Phase 8 grader and the pre-phase grader. The final line:

  ```
  regrade: runs=14 cases=682 published_diff=3 old_diff=0
  ```

  The per-run lines that show a difference (13 of the 14 runs show `published_diff=0 old_diff=0`, 679 case rows):

  ```
  regrade: skeleton-20261008T001300Z: cases=3 published_diff=3 old_diff=0
      case-001 published=(True, True) new=(False, False) old=(False, False)
      case-002 published=(True, True) new=(False, False) old=(False, False)
      case-003 published=(True, True) new=(False, False) old=(False, False)
  ```

  `skeleton-20261008T001300Z` is a Phase 1 run (`summary_version` 1, `grader_version` grader-001, graded against the Phase 1 schema). Its published summary claims 3 of 3 schema-valid on both checks; no grader in this repository reproduces that, the pre-phase grader included, which also gives 0 of 3. The difference predates Phase 8: Phase 8 moved no published schema-valid flag.
- Replay gates after the regrade, at `01958fe`: `just replay-gate` printed `gate: declared exclusions: 0` and `gate: OK: 20 cases equal gate-baseline-1`; `just replay-all` printed `replay-all: 8 run(s), 0 did not match`. Nothing under `evals/`, `data/` or `evals/gate/` changed.
- D-03 outcome, verbatim: the pause predicate held (`published_diff=3`, `old_diff=0`), and the human replied `accept-preexisting` (2026-12-09T23:21:55Z). It is allowed only when `old_diff` is 0 for every differing case, and it is. The published file stays frozen; its unreproducibility is stated here and not fixed.
- Parse boundary, refining D-25 (CONTEXT D-10, IN-07 and IN-05; plan 08-05, `964e025` and `d25db6d`): `Wire.Options` sets `AllowDuplicateProperties = false`, so a repeated property is `schema_invalid`, D-25's "accepts only what the committed schema allows" now holds for repeated keys, and the grader matches it. `Wire.EnumNames` and the strict enum converter refuse a `[Flags]` enum or an enum with a shared value with `InvalidOperationException`, so a future enum cannot silently parse a spelling the schema does not list. The exported schemas did not change.
- The null asymmetry is intended (IN-06, refining D-25 with D-23's rule "A `schema_invalid` inside a repair attempt consumes one unit; `schema_invalid` on the first attempt is the outcome"): a null in the first answer is `schema_invalid` and is the outcome; the same null in a repair answer is `schema_invalid` inside the loop and consumes one unit of the repair budget. The `NULL_VALUE` repair sentence stays as validator defence in depth, is unreachable through the extractor and is pinned by a test (plan 08-06, `b24b9b3`), so the repair feedback and the repair cache keys are unchanged.
- A known remaining difference: an amount beyond the .NET `decimal` range is schema-valid to the grader (the money pattern has no length bound) and `schema_invalid` in .NET. Bounding the pattern would change the committed and model-facing schemas and so every recorded cache key, which v1.1 forbids. The e2e comment in `python/tests/test_e2e_fake.py` names it without a promise of a later fix.
- Amendment, 2026-12-10 (WR-01 of the Phase 8 code review; the text above is unchanged): the `jsonschema` verdict also refuses the two integer-field values that .NET refuses. The Draft 2020-12 `integer` type is redefined in the grader's validator to accept a JSON integer in the int32 range only, as `Invoice.Number` and `Invoice.Series` are C# `int`: an integral float (`1.0`, `1e0`) and an integer outside -2147483648 to 2147483647 (`99999999999`) are now schema-invalid under `jsonschema`, and `System.Text.Json` throws on each. Pydantic's strict check already refused the integral float, so both flags are False for it. Pydantic's `int` has no bound, so the grader applies the same int32 range to `number` and `series` (the schema's only two `integer` fields) after the strict parse in `_schema_grades` (IN-06 of the same review, closed in the same phase): for text such as `99999999999` both flags are now False, as .NET reports `schema_invalid`. The oversized amount in the item above is therefore the one known remaining difference. The committed schemas, every cache key and every published score are unchanged: after the change `just replay-gate` printed `gate: OK: 20 cases equal gate-baseline-1` and `just replay-all` printed `replay-all: 8 run(s), 0 did not match`. The tests are in `python/tests/test_grader.py`.
- D-40 keeps its claim, "Printed text and renderer fidelity", now proven field by field: plan 08-03 (`b97f820`, `3325b48`) found no committed DANFE departing from its XML on a graded field (90 of 90 text cases), so D-07 did not trigger and D-40 gets no superseding note.

**Rationale:** A green `just check` must mean the grader rejects what .NET rejects, without moving frozen evidence. The label is kept because relabelling would break the gate identity and force a republished baseline for no change in any published score. The regrade is the proof that nothing published moved: 679 of 682 case rows are identical under both graders, and the other 3 differ from their published summary exactly as the pre-phase grader already did.

**Rejected:**
- A `grader-004` bump: it breaks the frozen gate identity and needs a republished baseline (DEBT-17 forbids it for v1.1).
- Stating the gap instead of fixing it (CONTEXT D-01): the three differences were cheap to close and each now has a test.
- A cross-stack parity fixture (CONTEXT D-05): the oversized-amount difference is stated here, not hidden behind a fixture.
- Dropping the `NULL_VALUE` entry (CONTEXT D-10): it is cheap defence in depth and changing the repair text would change the repair cache keys.
- Softening D-25 to match what the .NET parser did (CONTEXT D-10, IN-07): the parse boundary was made to match D-25 instead.

---

## D-70 Generator findings (refines D-40 and D-41)
**Phase:** 9

**Context:** DEBT-05, DEBT-06, DEBT-07 and DEBT-16 of `.planning/phases/09-generator-findings/09-CONTEXT.md`. The data generator's names, tags and comments did not all say what the code does (Phase 2 WR-02, Phase 4 WR-03, WR-04 and IN-01 to IN-08), and the evidence they describe is frozen for v1.1 (DEBT-17). Phase 9 settled each finding in code, in a test or in this record, without moving a committed byte.

**Decision:**
- Reading guide: "CONTEXT D-nn" below is decision nn of `09-CONTEXT.md`; "D-nn" alone is this file. Recorded 2026-12-14 on the branch `gsd/phase-09-generator-findings` in plan 09-05, after plans 09-01 to 09-04. Before the phase merged, plan 09-07 (392bd76) corrected the IN-06 bullet below to count rendering and severity slices (09-REVIEW IN-01); no figure changed. Commits are cited as `plan 09-0N (sha)`.
- Byte identity (CONTEXT D-14): every change below keeps `data/skeleton` and `data/dataset` byte-identical to `v1.0`, and prompt `extract-003` unchanged. At `f686af5`, the HEAD before this record, `just datagen-check` printed `ok: data/skeleton matches a regeneration from seed 20261004`, `just dataset-check` printed `ok: data/dataset matches a regeneration from seed 20261022`, and `git diff --quiet v1.0 -- data` exited 0.
- Recipient-name guard, refining D-40 (CONTEXT D-04 to D-06, Phase 2 WR-02): the receipt-stub rule reads the recipient name up to the first ` - `, so a generated name containing it would be read short. `ensure_recipient_name` in `spec.py` refuses such a name, and any name the stub's first separator would cut short, including one that ends with ` -` or starts with `- `, with a `ValueError` that names the case; it never redraws and draws no random number, so no committed byte moves. Both builders call it after their last rewrite of the name (`build_case_spec` after its redraw loop, `build_dataset_spec` after the `long_text` block and before `_plain_cep`). `python/tests/test_recipient_name_guard.py` proves, by calling the guard itself, that none of the 3 skeleton and 154 dataset XML files holds such a name, and that each builder refuses a drawn name that does. The limit itself, as a production gap the synthetic data does not exercise, is a bullet in `docs/DANFE-MAPPING.md` under the receipt-stub assumption. Plan 09-02 (`9599e4b`, `b859ed9`, `353795c`, `0e3500e`).
- Twin tags, refining D-40 (CONTEXT D-07, Phase 4 WR-04): a case's `barcode_unreadable` tag is set or cleared from its own `barcode_readable` flag, never inherited. `_twin_tags` drops `text_layer` and `barcode_unreadable` from the base's tags and `_with_barcode_tag` applies the case's own flag to bases and twins alike. The manifest is unchanged, because every text base decodes (no base carried the tag) and `barcode_unreadable` already read as exactly the cases whose flag is false. Plan 09-03 (`518c488`, `d883519`).
- Scan-stack isolation (CONTEXT D-01 to D-03, Phase 4 WR-03): `DATASET_SEED` moved to the light `common.py`, and the dataset modules load only inside the dataset commands, so `carimbo-datagen build` and `check` load none of pypdfium2, zxing-cpp or reportlab. A fresh-interpreter test proves it, with a positive control that imports `carimbo_datagen.dataset` and sees all three. fpdf2 imports numpy and Pillow and python-barcode imports Pillow, so the skeleton commands can never avoid those two; for that reason ROADMAP criterion 3 was amended (CONTEXT D-02) and the `cli.py` docstring claims only what the test shows. Plan 09-01 (`e563509`, `99d5c24`).
- IN-01, IN-02, IN-03, IN-05 and IN-08, each with its commits. IN-01: `dataset-check` and `check` print `error: <message>` and exit 2 on a generation `ValueError`, as `dataset-build` already did (plan 09-01, `5a397c0`, `eb31911`). IN-02 and IN-03 (plan 09-04, `add396e`, `0872676`, `f720e8e`): the helpers and package lists that dataset.py took from the cli module live once in `common.py` under public names; `ST_CODES` in `dataset_spec.py` stays the ordered tuple, because `rng.sample` draws from it and an unordered set would change the draw stream; `_length_tag` and the six quota bands are both written from `SHORT_MAX_ITEMS` and `MEDIUM_MAX_ITEMS`; the comment above `QUOTA` is two comments. IN-05 and IN-08 (plan 09-03, `b63fca9`, `f93543f`): `_pinned_pdf_state` pins `SOURCE_DATE_EPOCH` and `rl_config.useA85` and restores both on every exit, with a tolerant pop; its docstring states that the generator runs in a single thread, that the pin is not thread-safe and that there is no lock (CONTEXT D-12).
- IN-04, refining D-40, closed won't-fix: item 12 of nfe-0087 (`vProd == vDesc == 6.16`) is fully discounted. `_shares` in `python/src/carimbo_datagen/dataset_spec.py` caps each slot at its cap, and `_with_freight_and_discount` passes each discount slot's gross total as that cap, so a discount spread can absorb a whole item. In `python/src/carimbo_datagen/spec.py`, `ItemSpec.total` is quantity times unit price, `ItemSpec.icms_base` returns that total (reduced by pRedBC for CST 20) and `ItemSpec.st_base` grows it by the MVA, so neither subtracts the item's `discount`; only `CaseSpec.invoice_total` (vNF) does. The data is internally consistent and graded as printed. Computing the ICMS and ST bases on the gross item total is this generator's synthetic convention, not how SEFAZ bases usually work. Capping the discount would change nfe-0087 and so dataset-001 bytes (DEBT-17); a later dataset version may cap it.
- IN-06, refining D-40: read from `data/dataset/manifest.json`, `barcode_readable` is constant in 7 of the 8 rendering and severity slices of the twins. Among the 64 twins, the manifest's `rendering` field takes 5 values (the 90 text bases carry `text`): rotation, blur and low_dpi each have a mild and a severe slice, and image_clean and barcode_damaged have no severity. It is true in all 8 twins of image_clean and of rotation mild, and false in all 8 twins of blur mild, blur severe, low_dpi mild, low_dpi severe and barcode_damaged. Only rotation severe varies: rotation severe 4 of 8 twins are readable. Within those seven slices the flag, and so the `barcode_unreadable` tag, is not an independent covariate and must not be used as one; the count in the title of the review finding is stale and this bullet replaces it.
- IN-07, refining D-41 (CONTEXT D-13): the risk the review raised, that blur mild and blur severe might be nearly indistinguishable in model accuracy, can now be checked against published runs, which grade the two as separate slices. The figures are read from `evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json` and `evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json`, at the JSON pointers `/slices/test/rendering=blur~1mild/correct`, `/slices/test/rendering=blur~1mild/cases`, `/slices/test/rendering=blur~1severe/correct` and `/slices/test/rendering=blur~1severe/cases`. Claude Haiku 5.5, test split: blur mild 1 of 5 and blur severe 0 of 5 correct invoices. Claude Sonnet 5.5, test split: blur mild 4 of 5 and blur severe 2 of 5. In both runs severe is the lower figure. With n = 5 per slice, the 95 percent intervals in the same files (Sonnet 0.3755 to 0.9638 for mild and 0.1176 to 0.7693 for severe) overlap, so the figures neither establish severe as hard but readable nor show mild and severe indistinguishable. No further transcription of nfe-0143 was made and no model was called. The `DEGRADATION` comment in `scan.py` points here and to D-41 (plan 09-03, `f93543f`).

**Rationale:** The generator's names, tags and comments now say what the code does, and what a fix would move (IN-04's cap) is recorded instead of done, because the evidence is frozen. Every figure above is read from the committed manifest, the committed summary files, `data/dataset/nfe-0087.xml` or a plan summary, never estimated.

**Rejected:**
- Redrawing a recipient name that holds ` - ` (CONTEXT D-04): it would hide the limit and draw random numbers.
- Rewording `extract-003` to anchor on the end of the address (CONTEXT D-05): a new prompt version, and the prompt is frozen for v1.1.
- A docstring-only fix of WR-03 (CONTEXT D-01): the import stayed, so the claim would have been false.
- Unifying the ST codes on an unordered set: it would change the `rng.sample` stream and so committed bytes.
- A lock around the twin PDF writer (CONTEXT D-12): the generator is single-threaded, and the assumption is stated instead.
- Capping the discount of nfe-0087 (IN-04): it changes dataset-001 bytes (DEBT-17).
- A second human transcription of a blur severe twin (CONTEXT D-13): the published slices answer the question that was raised, within their n.

---

## D-71 Pipeline findings (refines D-29, D-31 and D-62)
**Phase:** 10

**Context:** DEBT-08 to DEBT-12 and DEBT-14 of `.planning/phases/10-pipeline-findings/10-CONTEXT.md`. The spend and provenance a run reports were not all true: an outage with no provider contact was charged the reserve and could end a run on `cost_cap` (Phase 2 WR-04), the gateway the host created was never disposed (Phase 2 WR-05), the trace switch and the startup line read a different variable than the one the operator set (Phase 3 WR-02), a replay named the host's pricing table instead of the table that priced it (Phase 3 WR-04), and nine Phase 1 and three Phase 3 info findings were open (Phase 1 IN-01 to IN-09, Phase 3 IN-01 to IN-03). The evidence the runs produced is frozen for v1.1 (DEBT-17). Phase 10 settled each finding in code, in a test or in this record, with no paid call and no live recipe.

**Decision:**
- Reading guide: "CONTEXT D-nn" is decision nn of `10-CONTEXT.md`; "D-nn" alone is this file. Recorded 2026-12-15 on the branch `gsd/phase-10-pipeline-findings` in plan 10-09, after plans 10-01 to 10-08 and 10-11. Commits are cited as `plan 10-NN (sha)`; every figure below is read from a committed file or a plan summary.
- Byte identity (CONTEXT D-25, DEBT-17): the frozen paths are byte-identical to `v1.0`. At `5026d93`, the HEAD before this record, `git diff --quiet v1.0 -- data evals schema python/src/carimbo_models dotnet/src/Carimbo.Extraction/PromptCatalog.cs` exited 0. The published runs are not recomputed, as D-62 did not recompute them: every change below governs how future runs compute and label what they report, and no published `run.json`, summary, fixture, golden response or gate baseline moved.
- Per-attempt billing rule, refining D-62 (CONTEXT D-01, D-03; plan 10-01 `6b74210`, `e76923d`, `cb6ed2e`; plan 10-07 `21debf1`, `b042d4d`, `c670fd8`): the gateway records how every HTTP attempt of a call ended, retries included (`LlmHttpAttempt`: `Responded` with its status, `NotSent` or `MaybeSent`), and `LlmGatewayException.ProvablyUnbilled` is true only when every attempt was never sent or got a 4xx other than 408 and 499. An attempt is `NotSent` only when the `HttpRequestException` carries one of four `HttpRequestError` values, all produced while a connection is being established: `NameResolutionError`, `ConnectionError`, `SecureConnectionError` and `ProxyTunnelError`. Everything else that throws is `MaybeSent` (`ResponseEnded`, `Unknown`, `HttpProtocolError`, `InvalidResponse`, a timeout, a cancellation, an `IOException`), because the request may already have been in the provider's socket buffer; socket error codes are never inspected. An empty evidence list is never proof, and an exception built without evidence keeps the D-62 rule, a lone 4xx, through `ProvablyUnbilledByStatus`. `IncurredCost.Of` returns 0 for a cache miss or a provably unbilled failure and null for every other failure, at both endpoints from the one bool (`InfrastructureFailure.ProvablyUnbilled`, `AgentFailure.ProvablyUnbilled`, neither on the wire), so a lone 4xx stays free and a 4xx after a never-sent attempt is now free too, while a 4xx after a 429 or a 5xx stays unknown. The wire contract is unchanged: only the value of `incurred_cost_usd` moves, from null to `"0.00000000"`, and no golden response moved (no contract bump). Two limits, stated so nobody reads the rule wider: an answered call is still priced at its final response only, so an earlier maybe-billed attempt of an answered call is outside this rule (Research Pitfall 4); and the paid probes in `dotnet/tools/LlmSpike` still read `HttpStatus` and `HttpAttempts` and keep D-62's stricter single-attempt rule, which is more conservative than this one. The runner side is proven in both branches by pytest, and over HTTP by `python/tests/test_e2e_unbilled_outage.py` (plan 10-07 `21debf1`): an outage scripted as never sent runs all three skeleton cases to `infrastructure_failure` at `"0.00000000"` with spent 0, assumed 0 and no `cost_cap`, and one scripted as `not_sent` then `maybe_sent` still stops on `cost_cap` after two cases.
- The documentation check (CONTEXT D-02): a 529 or 5xx counts as unbilled only on a cited Anthropic statement, and there is none. On 2026-12-14 these nine pages were fetched and searched for billing language: `https://platform.claude.com/docs/en/api/errors`, `https://platform.claude.com/docs/en/api/handle-errors`, `https://platform.claude.com/docs/en/api/rate-limits`, `https://platform.claude.com/docs/en/api/service-tiers`, `https://platform.claude.com/docs/en/api/overview`, `https://platform.claude.com/docs/en/build-with-claude/streaming`, `https://platform.claude.com/docs/en/build-with-claude/prompt-caching`, `https://platform.claude.com/docs/en/build-with-claude/batch-processing` and `https://platform.claude.com/docs/en/about-claude/pricing`. They are silent on billing a 529 or a 5xx from the synchronous Messages API: the errors page gives the statuses ("529 - `overloaded_error`: The API is temporarily overloaded.", "500 - `api_error`: An unexpected error has occurred internal to Anthropic's systems.") and its only billing hit is the 402 `billing_error` for payment information. The two not-billed sentences that exist are scoped elsewhere, and are what the documentation does cover: for a request inside a Message Batch that errored, "Request encountered an error and a message was not created. Possible errors include invalid requests and internal server errors. You aren't billed for these requests." (batch-processing), and for one server tool, "A web search that fails with an error is not billed." (pricing). Neither speaks for `/v1/messages`, so 529 and 5xx stay unknown, with 408, 499, timeouts and failures with no status, and a billing outage still stops on `cost_cap` (D-62). The same pages say nothing about 4xx either: D-62's free-4xx rule is a reasoned decision of 2026-11-29, a 4xx being the provider rejecting a request before it generates anything, and not a documented one. It is kept as that, with the same human decision behind it.
- The D-04 bound, refining D-62 and the "charges the reserve" wording of ROADMAP Phase 10 criterion 1 (CONTEXT D-04, D-05; plan 10-04 `6871465`, `bc1c72d`, `bacd97b`): every call of unknown cost in a completed record and every possibly-paid harness-error record is charged `max(reserve_usd, largest)`, `largest` being the largest known case cost, with no per-case cap, because each was a separate request that may have been billed. The reserve is the floor of the bound, so the criterion is read through this record and the ROADMAP text stays as written. An unbilled outage (incurred `0.00000000`) is a known cost of zero and charges nothing. The reading the user settled on 2026-12-14: the reported `assumed_usd` (the `run.json` value, `RunReport` and the CLI run line, with the breakdown counts below) is computed at close by `tally_records`, an order-independent two-pass function that `--resume` also uses to seed itself (completed records first to find `largest`, then each possibly-paid harness error and each unknown call charged `max(reserve_usd, largest)`), while every dispatch decision, the cost-cap stop included, reads the running total, whose bound covers only the records seen so far because a live run cannot know a later completion's cost, which is the dispatch rule D-63 already uses. D-04's order independence is therefore a property of the reported total, which can exceed what dispatch counted when it decided, and a fresh run and a resume of the same `cases.jsonl` report the same amount (plan 10-04's tests). The breakdown is two keys, `assumed_harness_errors` and `assumed_unknown_calls`, in `RunReport`, in the `run.json` of new runs only, and on the run line of both `run` and `decisions` as `assumed=<usd> (assumed_harness_errors=<n> assumed_unknown_calls=<m>)`; every reader tolerates their absence in a published `run.json`. A run with nothing to charge keeps writing `"assumed_usd": "0"`. The `--resume` help of both commands says that `assumed_usd` is rebuilt from every earlier record in `cases.jsonl` and that a fresh run directory starts from zero.
- Pricing-version label, refining D-29 (CONTEXT D-07 to D-10; plan 10-03 `7a83d81`, `e9c960e`): `effective.pricing_version` is derived by one helper, `LlmPricingVersions.Label`, from the stored cost of the priced answered attempts (extraction) or steps (decision), cache hits included, so a replay names the table that priced it. One distinct version is reported as is; several are reported in the `mixed:` form, `mixed:` followed by the distinct versions sorted ordinally and joined by `,` with no spaces, for example `mixed:anthropic-2026-10-04,anthropic-2026-11-12`. CONTEXT D-08 stands as written, and the user kept it on 2026-12-14: only a priced answered attempt (a non-null cost amount) counts, and an unpriced answer carries no version for the label even though its stored cost names the table that tried to price it, so a response whose answers are all unpriced, or that has no answered attempt, reports the host's current table. Plan 10-03 pins that with an unpriced-only replay test on both endpoints. The value stays a string: no contract bump and no Python change. Replays are insensitive to it: 773 of 773 fixture entries carry anthropic-2026-11-12, which is the current table (`dotnet/src/Carimbo.Llm/pricing.json`), and after the change `just replay-gate` printed `gate: OK: 20 cases equal gate-baseline-1`. A version string containing a comma would make `mixed:` ambiguous to split; versions are `anthropic-YYYY-MM-DD` and no reader splits the value.
- `AMOUNT_NEGATIVE` (CONTEXT D-11, D-12; plan 10-05 `5a734c4`): a new validator rule at severity error flags a negative money amount on 16 field paths, 4 per item (`total`, `icms_base`, `icms_amount`, `ipi_amount`), 11 in the totals block and 1 per installment (`installments[j].amount`), and is appended after every existing finding in items, totals, installments order, so an invoice it does not flag keeps its findings and its repair turn byte for byte. `0.00` and `-0.00` raise nothing. The repair turn has its own fixed sentence, "This amount is negative, and no amount on this document is negative. Re-read it on the document.", with no value in it, and `repair-001`, `Patterns.Money`, the exported schemas, prompt `extract-003` and every cache key are unchanged: the pattern still accepts a leading minus, because the schema cannot change. It is the one change of the phase that could move a verdict, so the precondition was measured before it landed, at `cf65491`, on the unmodified tree: no recorded model answer carries a negative value in any attempt, repairs included. The scan found 773 cache entries in evals/fixtures, 405 raw outputs in evals/results and 29 raw outputs in data/contract, and the local `.cache/llm` held 663 answers (599 entries) per 10-05-SUMMARY.md, all with 0 negative values; the committed test counts tool-call inputs as answers too, which is why it prints 805 for `evals/fixtures` (the 773 entries and 32 tool-call blocks). The scan is kept as `python/tests/test_negative_amounts.py` (plan 10-05 `539f461`), with a negative control, and scans the local cache only when `CARIMBO_NEGSCAN_CACHE_DIR` names a directory. The grader's own `total_delta` negatives are grader output, not answers.
- The OTLP endpoint, refining D-31 (CONTEXT D-23, D-24; plan 10-02 `a4eeb82`): `AddOtlpExporter()` in OpenTelemetry 1.19.1 reads only `OTEL_EXPORTER_OTLP_ENDPOINT`: it builds its options with the `Default` configuration type, and only the `UseOtlpExporter()` path builds the `Traces` type that reads `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT`. The earlier statement, in the Phase 3 WR-02 todo and in `03-SECURITY.md` (T-03-18 residual 2 and AR-03-03), that the exporter already honoured the traces variable was therefore wrong, and the startup line could name a destination the spans did not reach. The host now makes it true: `ResolveTraceEndpoint` takes `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` first and `OTEL_EXPORTER_OTLP_ENDPOINT` second, from the same `IConfiguration` the exporter reads, the exporter is added when either is set, and the host assigns `o.Endpoint` only when the traces variable wins, leaving the generic variable to the library so that `/v1/traces` is appended for http/protobuf. Every set variable is validated, not only the winner: a value that is not an absolute http or https URI stops startup with a message that names the variable and never its value. The startup line reads `tracing: OTLP export to <scheme>://<host>:<port> (from <VARIABLE NAME>)` and shows no userinfo, path or query. Loopback receiver tests show spans reaching the receiver the line names, and a mutation of the endpoint assignment makes the both-variables test fail. `03-SECURITY.md` was corrected in the same commit.
- Gateway disposal (CONTEXT D-22, D-20; plan 10-02 `c991734`, `fe42287`): `DecorateGateway` re-registers the original gateway under the key `carimbo:inner-gateway` with the same implementation kind and lifetime, and the decorating factory resolves it from there, so the container disposes a gateway a factory or a type registration created, once, at host shutdown, and never disposes an instance a test supplied. The three wrappers stay plain classes. This closes Phase 2 WR-05 and Phase 1 IN-03 with the same commit.
- The `--base-url` refusal and the anchored defaults (CONTEXT D-13, D-14; plan 10-08 `42e0721`, `b59fb4c`, `7d99164`): `run`, `replay`, `count-misses` and `decisions` refuse with exit 2, before the eval key is read and without printing the value, any `--base-url` that is not `https` to a host or `http` to `127.0.0.1`, `::1` or `localhost`; an empty value, a value with no scheme and a non-http scheme are refused too, and there is no override. The schema default and the case directories (`data/skeleton`, `data/dataset`, `data/decision`) come from `carimbo_evals.paths` anchored to the repository root, so the CLI works from any working directory, and `grader.py` has one schema default. The `evals/...` defaults (the run directory, `evals/reports`, `evals/fixtures` and the gate baseline) stay relative to the working directory on purpose: they are output and committed-evidence roots, written where the user is, and the `paths.py` docstring says so. `python/tests/test_contract_golden.py` now ties `CONTRACT_VERSION` and `DECISION_CONTRACT_VERSION` to the committed request and response files.
- The recipe-argument rule (CONTEXT D-15; plan 10-06 `9d6aa85`, `7123253`, `f9765c7`): every recipe that takes arguments, public and private, carries `[positional-arguments]` and an `[arg('name', pattern='...')]` line per non-variadic parameter, and its body reads `$1`, `$2`, ... into named variables and never writes a parameter as `{{ param }}` in shell text; `eval-run`'s trailing flags travel as `"$@"`. The `[arg(pattern)]` attribute needs just 1.45.0, so CI is pinned to just 1.58.0, the devenv version (plan 10-11 `b17f997`). A value that does not match is refused by just itself with exit 1 and `does not match pattern`, before any recipe body runs and before the key is read; a well-formed reserve above the cap still exits 2 from the body, and the in-body checks stay as defence in depth for a direct call of a private recipe. `python/tests/test_justfile_args.py` runs in `just py-check` and fails on an interpolated parameter or an unpatterned one.
- The rest: HTTP 408 maps to `Timeout` and 409 to `ServerError`, and `LlmFailureKind.NotConfigured`, which nothing produced, is deleted; the kind is a label only, and the cost rule keys on the evidence alone, so 408 stays unknown (CONTEXT D-16; plan 10-01 `cb6ed2e`). The six `FormatException` messages of `Wire.cs` (two each for `Money`, `Decimal4` and `Rate`) and the `JsonException` read from the wire say what was expected and never repeat the text, so no model-controlled value reaches `failure.message` that way and the value stays in `raw_output` (CONTEXT D-18; plan 10-05 `7e3c536`, `539f461`). Every action in `ci.yml` (10) and `live-eval.yml` (5) is pinned to a 40-character commit with a `# vX.Y.Z` comment, the job names are unchanged, and `.gitignore` carries `!.env.example` after `.env.*` (CONTEXT D-17; plan 10-11 `b17f997`, `21f93b7`). Phase 1 IN-04 was fixed earlier by `d3262e2` (plan 02-08), which replaced the .NET literal with the `contractVersion` parameter, and plan 10-08 (`b59fb4c`) adds the test that ties the Python copy to the contract files (CONTEXT D-19). Phase 3 IN-01 is closed by removing both `Task.Delay` calls from `TracingGatewayTests.cs` and finding each span by tag (plan 10-01 `e76923d`), and Phase 3 IN-02 by the `**Refined by:**` stamp on D-31 that this record adds (CONTEXT D-21); D-29 and D-62 gain the same stamp.

**Rationale:** The cap and the labels are only worth what they say. Charging nothing for an attempt that provably never reached the provider keeps an outage from ending a run as a cost-cap stop, and charging the bound for what may have been billed keeps the cap conservative where nothing is known; the documentation was checked and is silent, so the line stays where D-62 drew it. A reported total that does not depend on record order is what lets a resume and a fresh run agree, and dispatch can only use what it has seen. A replay that names the table that priced it, and a trace line that names the endpoint spans reach, are provenance; neither can change a score, and every frozen byte stays as it was.

**Rejected:**
- A cross-signal OTLP helper, `UseOtlpExporter()`: it also turns on logging and metrics, so a host whose stated property is that no span leaves the process by default would export two more signals nobody reviewed.
- `SocketException` code tables to tell never sent from maybe sent: the same refused connection surfaces under several codes, and `HttpRequestError` already encodes "while connecting".
- An ownership flag on the three decorator wrappers: three classes would gain `Dispose`, and tests build them directly with fakes, so the default would have to stay off; the keyed re-registration needs none.
- A schema change for negative money: `Patterns.Money`, the exported schemas and every cache key are frozen, and a validator rule closes the finding without moving them.
- Treating 529 or 5xx as free without a documented statement: the user wanted evidence, not reasoning, and the documentation is silent.
- Counting an unpriced answer's table version in the label (Research open question 1, which recommended it): the user kept CONTEXT D-08 as written on 2026-12-14.
- An `--allow-insecure-remote` override for a remote plain-http Api: nothing in the repository needs it, so it is deferred until a real need appears.

---

## D-72 Agent findings (refines D-35 and D-36)
**Refined by:** D-73 (2026-12-17)
**Phase:** 11

**Context:** DEBT-15, DEBT-17 and DEBT-18 of `.planning/phases/11-agent-findings-and-closeout/11-CONTEXT.md`. The agent slice of Phase 3.1 left 18 info findings open (IN-01 to IN-18): the Tools host was never checked for the exact tool set before the first paid call, the decision client could give up before the host's own step ceiling, a summary was silent about labelled cases it never ran, a cancelled or crashed live probe lost the record of what it had spent, and the generator deleted files it had not made. The evidence the runs produced is frozen for v1.1 (DEBT-17). Phase 11 settled each finding in code, in a test or in this record, with no paid call and no live recipe.

**Decision:**
- Reading guide: "CONTEXT D-nn" is decision nn of `11-CONTEXT.md`; "D-nn" alone is this file. Recorded 2026-12-16 on the branch `gsd/phase-11-agent-findings-and-closeout` in plan 11-11, after plans 11-01 to 11-10 and before plan 11-12. Commits are cited as `plan 11-NN (sha)`; every figure below is read from a committed file or a plan summary.
- Byte identity (CONTEXT D-09, DEBT-17): the frozen paths are byte-identical to `v1.0`. At `7120fa8`, the HEAD before this record, `git diff --quiet v1.0 -- data/dataset evals/reports evals/results evals/fixtures evals/gate/ci-subset.json` and `git diff --quiet v1.0 -- data evals schema python/src/carimbo_models dotnet/src/Carimbo.Extraction/PromptCatalog.cs` both exited 0, so every published run, summary, fixture, golden response, decision case and the gate baseline is as it was, and prompt `extract-003` and its pin are unchanged. The agent prompt `agent-001` (`AgentPromptCatalog.cs`), `CaseToolCatalog.cs`, `dotnet/src/Carimbo.Tools` and `docs/spikes` are identical to `25e28ef`, the start of the phase, and `docs/spikes` is also identical to `v1.0`, so the agent prompt pin and the served tool-list pin are unchanged. The published runs are not recomputed: every change below governs how future runs and probes behave, and no published `run.json`, summary or replay moved.
- The exact tool-set gate (CONTEXT D-04; plan 11-02 `584bb99`): after the `not_read_only` loop, `McpAgentToolbox.ConnectAsync` requires the listed tool names to equal `CaseToolCatalog.Names` (ordinal, none missing, none extra). A mismatch throws `AgentToolException` with the code `protocol_error` and a message naming the missing and the unexpected tools, each name clipped to 64 characters and the whole message to 300, so the run ends as a `tools/list` tool failure before any model call (the test asserts `model.Calls == 0` through `AgentRunner`). A write tool still gives `not_read_only` first. The expected set is an optional last constructor parameter defaulting to `CaseToolCatalog.Names`; production passes nothing and only the fault-test servers, which serve their own tool names, pass theirs. Closes IN-06.
- The decision timeout ceiling (CONTEXT D-05; plan 11-06 `7520536`, `e294354`): `DECISION_SPEC.timeout_s` went from 5400 to 9000 seconds, which is `MaxStepsLimit` 10 x (`DefaultMaxRetries` 2 + 1) x `DefaultTimeoutSeconds` 300, and `test_decision_timeout_covers_the_host_step_ceiling_at_the_default_retries_and_timeout` pins it by parsing the three `const int` literals from `AgentSettings.cs` and `Carimbo.Api/Program.cs`. The limit is stated, here and in the runner comment: the ceiling covers every `Agent:MaxSteps` only at the default `Llm:Anthropic:MaxRetries` and `TimeoutSeconds`; raising `MaxRetries` (up to `MaxRetriesLimit` 5) or `TimeoutSeconds` (unbounded) still needs a larger `timeout_s`. The trade-off is accepted: a hung request now waits longer before it is recorded as a harness error. No request, record or summary format changed. Closes IN-16 for the step that sets the client timeout.
- `counts.labelled_not_run` (CONTEXT D-08; plan 11-07 `5bd0cc9`, `c52d24e`, `79e626e`, `67e4315`): the grader computes labels minus records and `build_summary` writes it into `counts` of new `summary.json` files only; `summary.md` shows `- labelled cases with no record: M` only when M is non-zero, and a status the summary does not know is listed in the `cases:` breakdown after the known ones, in ordinal order. Readers use `.get`, so a published summary without the key renders and replays as before; `SUMMARY_VERSION` stays `decision-summary-1` and `GRADER_VERSION` stays `decision-grader-002`. A run restricted with `--case` also shows a non-zero value: it counts what the run did not cover, and is not a failure. Replays are unmoved because `decision_projection` reads no counts: `just replay decisions-claude-haiku-5-5-20261203t144003z` still matches its 8 cases. Closes IN-18.
- The probe sidecars (CONTEXT D-07; plan 11-04 `cd57b52`, `e6cd8b2`, `5c0fcaf`): all four live probes (`agent`, `schema`, `model` and the gateway spike) run their paid section inside `ProbeInterruption.RunAsync`. A Ctrl-C ends the probe as `interrupted` (exit 130) and an unhandled exception as `crashed` (exit 70), and each writes its calls, parse outcomes and spend so far to `evals/runs/probes/<probe>-<utc>.md`, which is git-ignored. A sidecar records the exception type only, never a message, a prompt, a tool result or model text, is written through a temporary file and a non-overwriting move (`-2`, `-3` suffixes), and is refused if its path equals `--out`: an interrupted or crashed probe never rewrites its committed spike doc. Closes IN-03.
- The narrowed generator deletion (CONTEXT D-06; plan 11-10 `d69ca39`, `e73c183`, `55712a5`): the write mode of `tools/DecisionCases` deletes only a stale `cases/*.json` directly under `cases/` and the three known files `manifest.json`, `policy.json` and `expected.json`; every other file it did not produce, including a JSON file in a subfolder of `cases/`, stays and is logged as `kept (not generated): data/decision/<path>`. `--check` is unchanged and still reports every extra file as stale. `CaseStore.Exists`, which had no production caller, is removed with its test lines. `data/decision` is byte-identical and the generator was never run in write mode against the repository. Closes IN-05.
- The other findings (plan numbers per finding; the Phase 3.1 ledger has each row): `Wire.EnumName<T>` is the one enum wire-name function and eleven production sites use it (plan 11-03 `fbcd6ef`, `a85979a`, `091f110`); the two Llm-layer sites in `LlmCacheStore.cs` and `TracingLlmGateway.cs` stay, because `Carimbo.Llm` has no Domain reference and a stored cache-entry field must not move, and the test helpers that serialize through `Wire.Options` stay as the independent oracle (IN-04). The shared test folder `dotnet/tests/Shared`, linked and not a project (plan 11-01 `768841e`, `ddefc49`, `ca89692`; plan 11-09 `44e075b`, `29275eb`), holds one `Repo.cs`, one `Leaks` walk, the scripted fixtures and the in-process Tools host; the other inline repo-root finders (Domain, Extraction, Api, Llm and Validation tests, Api's `EvalEndpointTests.FindRepoRoot()`) and `ToolsTestHost.cs` stay in place (IN-09, IN-10). The tool-error clip no longer ends on a lone high surrogate (plan 11-02 `f248873`, IN-02). Manifest case ids must match the server's pattern and may not repeat, and the strict contract base is public `StrictModel` with the stale docstring fixed (plan 11-06 `e294354`, `1d5bb55`, IN-13 to IN-15). The four grading recipes keep the run status and print the summary line when grading fails (plan 11-08 `4ebf3cf`, `22e4721`, `f4f7207`, IN-17). The test hygiene items, a bound never-listening port, an explicit theory arm, an asserted server span, two renamed tests, two prompt rule phrases and the moved comment, are plan 11-05 (`2e110b8`, `6a20a38`, IN-01, IN-07, IN-08, IN-11, IN-12); for IN-11 the tracing test took the branch that keeps its claim and asserts the server span.

**Rationale:** An evaluation run is only worth what its guards and its records say. A Tools host that serves a different tool set than the one the prompt describes would make every paid answer meaningless, so it is refused before the first call. A client that gives up before the host does leaves the host spending on a request nobody reads, so the ceiling is the host's own, with its limit stated instead of implied. A summary that cannot say how many labelled cases were never run lets a partial run read as a full one. A probe that loses its record on Ctrl-C loses paid evidence, and a generator that deletes what it did not make loses a person's work. None of these changes can move a published score, and every frozen byte stays as it was.

**Rejected:**
- A hard-wired gate with no `expectedTools` parameter: the fault-test servers serve their own tool names and would be refused.
- A cross-stack fixture file for the timeout pin: the test parses the three C# literals, so the numbers have one home each and no copy to drift.
- Moving the two Llm-layer enum sites onto `Wire.EnumName`: it would need a Domain reference in `Carimbo.Llm`, and a stored cache-entry field must not change.
- A permanent `just frozen-check` recipe for the byte identity: deferred to the next milestone that freezes evidence; here the two `git diff` commands above are the check and their result is recorded.

---

## D-73 Agent findings, review amendments (refines D-72)
**Phase:** 11

**Context:** The code review of Phase 11 found, after D-72 was recorded, that fixes made to its own code left three sentences of D-72 untrue (WR-05; the review report that lists it is in commit `e7e3a1f`, because `11-REVIEW.md` holds only the latest round, and the fix report `11-REVIEW-FIX.md` and the ledger `11-REVIEW-DISPOSITION.md` of the phase keep it), and two info findings of the first round, IN-01 and IN-02 (report in commit `aac6950`), were still open; this entry also records their fixes. D-72 is not rewritten (the header of this file); this entry supersedes three sentences of D-72 and records the fixes that followed. No frozen path, published run, fixture, golden response or gate baseline moved, and nothing here was measured with a model call.

**Decision:**
- The tool-set gate also refuses a repeated name (supersedes "none missing, none extra" and the message wording of the tool-set bullet of D-72; WR-03, `f5051c1`; IN-04, `50bfc36`). `McpAgentToolbox.RequireExpectedToolSet` groups the listing by ordinal name, so a host that lists a catalog tool twice, with no name missing or unexpected, is refused with `protocol_error` where D-72 accepted it. The message reads `missing: ...; duplicated: ...; unexpected: ...`, each name clipped to 64 characters and the whole message to 300; the `duplicated` part appears only when a name is repeated, and sits before `unexpected` so the 300-character cut drops a long list of unexpected names and not the repetition. A write tool still gives `not_read_only` first, and that message now goes through the same 64-character name clip and the 300-character cut (WR-02, `5ce1c3f`).
- The clip never ends on a lone high surrogate for a tool name either (extends the surrogate sentence of D-72; WR-01, `1c71464`). One `McpAgentToolbox.ClipSafe` serves the name lists, the message cut and the runner's clip of a model-chosen name, and one constant, `McpAgentToolbox.MaxToolNameLength` (64), serves both classes (IN-05, `4e4a5ba`).
- `--check` of the generator no longer calls every extra file stale (supersedes "`--check` is unchanged and still reports every extra file as stale" in the generator bullet of D-72; WR-04, `d271c70`). It classifies each file with the rule write mode uses: `stale:` names what a rerun of the generator fixes (a missing or different output, or a file the generator owns and no longer produces), and `extra (not generated, remove by hand): data/decision/<path>` names a file write mode keeps and only a person can remove. It still exits 1 when either list is not empty, prints the `Run:` hint only when a `stale:` file exists, and prints `up to date` only when both lists are empty. `Write` and `Check` consume one `Leftovers` enumeration, so they cannot disagree again (IN-05). `data/decision` is unchanged.
- Only a Ctrl-C ends a probe as `interrupted` (supersedes "A Ctrl-C ends the probe as `interrupted` (exit 130)" in the probe bullet of D-72; IN-01, `bc0699b`). `ProbeInterruption.RunAsync` takes the token the Ctrl-C handler cancels and reports `interrupted` only when that token is cancelled; any other exception, an `HttpClient` timeout (a `TaskCanceledException`) included, is `crashed (TaskCanceledException)` with exit 70, so the sidecar no longer calls a timeout an interruption. The console line of an abort goes to a `TextWriter` the caller can pass (default `Console.Out`), which lets the test read it without swapping the process-wide console (IN-02, `e0603cc`).

**Rationale:** A decision record that the code contradicts is worse than none, because the record is the cited source of truth and `just docs-check` checks only that its heading exists. Superseding the three sentences in a new entry keeps the history of what D-72 said, and keeps the claim a reader can test: each bullet above names the behaviour and the commits whose tests pin it.

**Rejected:**
- Editing the three sentences of D-72 in place: the header of this file asks for a superseding entry.
- A `just docs-check` assertion that the README and D-72 agree with the code: a text check cannot read behaviour, and the tests of the commits named above already pin each behaviour.

---

## Open questions (resolve in discuss phases)

- **Local services:** devenv services, docker-compose, or .NET Aspire.
  Constraint: must work on NixOS-WSL and for an external reviewer.
- **.NET model SDK:** Anthropic C# SDK directly, `Microsoft.Extensions.AI`
  as the abstraction, or both. Verify current maturity first.
- **DANFE rendering and barcode decoding libraries** (Python for rendering,
  .NET for decoding).
- **Which two models** to compare in the first results table.
- **Exact CI eval subset size** and threshold values.
