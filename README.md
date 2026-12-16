# carimbo

carimbo turns Brazilian electronic invoices (NF-e), received as DANFE PDFs, into strictly typed invoice records, and later into typed approve / reject / escalate decisions. It is a portfolio project: a payments engineer applying production rigor to LLM agents in a regulated fintech setting, backed by evidence (structured outputs, deterministic validators, a reproducible eval suite, durable execution, idempotency, tracing and cost attribution). The core value is measured quality: an eval suite that exercises the real pipeline and publishes results anyone can reproduce.

Milestone 1, "Extraction, measured", has eight phases, including Phase 3.1 (Thin Agent Slice), inserted after Phase 3 by D-26. Phases 1 and 2 are complete (2026-10-08), Phase 3 is complete (2026-10-15), Phase 3.1 is complete (2026-10-22), Phase 4 is complete (2026-10-29) and Phase 5 is complete (2026-11-06). Phase 5, Comparable measurement, built the grader, confidence intervals, silent-error rate, failure tags and run comparison, proved them offline over all 154 dataset cases, and froze the failure tag list (D-48) before the `test` split was run. Phase 6, Gated CI and results, is complete (2026-11-29). It put every pull request behind an exact replay gate that needs no provider key, made every published run replay without one, and published the first two-model results on the held-out `test` split, with a failure analysis ([`docs/RESULTS.md`](docs/RESULTS.md)). Those are the first published results: one run each of Haiku 5.5 and Sonnet 5.5 on the 100 `test` cases of the 154-case dataset. Phase 7, Deterministic checks, is complete (2026-12-03). It added a barcode-first access key at intake (each case records whether its key came from the barcode or from the model) and a recipient guard on the agent that never approves an invoice addressed to another company, and it measured both against the Phase 6 baseline. The measured result is null: on the held-out `test` split the exact paired test is inconclusive for Haiku 5.5 and shows no change for Sonnet 5.5, and the one live decision run did not need the guard to override anything (see Phase 7 published results below). The older evidence is small: three synthetic extraction cases (one model, one run per configuration), eight synthetic decision cases (one model, one live run), and one incomplete live run of Haiku 4.5 on 51 of the 54 dev cases, a dev result and not a published one. The sections below separate what is measured from what is not.

Milestone v1.1, Review debt, settles the review findings carried over from v1.0 without moving any measured evidence. Phase 8, Grader and test findings, is complete (2026-12-11). Phase 9, Generator findings, is complete (2026-12-14). Phase 10, Pipeline findings, is complete (2026-12-15). Phase 11, Agent findings and closeout, is complete (2026-12-16), and with it milestone v1.1.

## Status

| Phase | What it delivers | State |
|-------|------------------|-------|
| 1. Walking Skeleton | A few synthetic DANFEs extracted live through the eval endpoint, graded offline from Python, summarized | Complete (2026-10-08) |
| 2. Validated Extraction | Full DANFE-visible target, deterministic validators, bounded repair loop with every attempt recorded | Complete (2026-10-08) |
| 3. Replayable Runs | Request-hash cache with replay modes, single retry policy, costed spans in a local trace viewer, per-request overrides | Complete (2026-10-15) |
| 3.1. Thin Agent Slice (inserted) | Read-only MCP tools, hand-written agent loop with a step budget, typed approve/reject/escalate decision, graded decision cases | Complete (2026-10-22) |
| 4. Synthetic Dataset | 150+ seeded, varied and degraded cases with validated ground truth, manifest and fixed CI subset | Complete (2026-10-29) |
| 5. Comparable Measurement | Full graders, confidence intervals, silent-error rate, failure taxonomy and run comparison | Complete (2026-11-06) |
| 6. Gated CI and Results | Fork-safe PR gate from committed fixtures, budgeted live tier, published two-model results and failure analysis | Complete (2026-11-29) |
| 7. Deterministic checks | Barcode access key at intake, recipient guard on the agent, and a measured comparison against the Phase 6 baseline | Complete (2026-12-03) |
| 8. Grader and test findings | Grader schema verdict matches the .NET extractor; label, printed-text and compose guard tests that can fail; Phase 2 info findings settled | Complete (2026-12-11) |
| 9. Generator findings | Recipient names without ` - `, twin tags from their own flag, an honest import claim and the Phase 4 info findings, dataset-001 unchanged | Complete (2026-12-14) |
| 10. Pipeline findings | Unbilled outages cost US$0, gateway disposal, true trace endpoint and replay pricing version; Phase 1 and Phase 3 info findings settled | Complete (2026-12-15) |
| 11. Agent findings and closeout | Phase 3.1 info findings settled, frozen evidence checked against v1.0, every carried-over ledger at open 0 | Complete (2026-12-16) |

The plan is in [`.planning/ROADMAP.md`](.planning/ROADMAP.md). A thin agent slice moved into Milestone 1 as Phase 3.1 (D-26 in [`docs/DECISIONS.md`](docs/DECISIONS.md)); the full agent scope (Milestone 2) and durable execution (Milestone 3) stay outside this roadmap.

Each phase is built on its own branch and reaches `main` as a pull request merged with a merge commit; the branching, merge and README upkeep rules are in [`AGENTS.md`](AGENTS.md#branching-and-pull-requests).

## What works today

Decisions D-22 to D-33 are recorded in [`docs/DECISIONS.md`](docs/DECISIONS.md).

- **Invoice v2 (D-22).** Issuer, recipient (CNPJ or CPF), 14-column line items, 11 totals boxes and installments. Every field is required and only the two IE fields are nullable, so the model-facing schema uses 0 optional and 2 union properties against the provider limits of 24 and 16. CNPJ and access key accept numeric and alphanumeric forms. Money crosses the wire as pattern-constrained decimal strings and rounds half away from zero identically in C# and Python. [`docs/DANFE-MAPPING.md`](docs/DANFE-MAPPING.md) maps every field to its DANFE label and NF-e XML source, and a test keeps its rows equal to the 42 schema leaf paths.
- **Validators (D-23).** `Carimbo.Validation` is pure, takes a reference date, never throws, and returns findings `{field, rule_id, expected, actual, severity}` for CNPJ and CPF check digits, the access-key check digit, key-versus-field mismatches, item and tax arithmetic, totals, installments and date plausibility.
- **Shared oracle.** `data/vectors/validator-vectors.json` holds hand-curated valid and invalid CNPJs, CPFs, access keys and rounding cases, and runs under both xUnit and pytest.
- **Bounded repair (D-23).** Only error findings trigger repair. The conversation continues under prompt `repair-001` with the PDF cached, and `Extraction:MaxRepairs` defaults to 2 (allowed 0 to 5). Feedback reveals expected and actual values only for arithmetic and date rules, never for identifiers, check digits or keys, so repair cannot invent an identifier that merely satisfies a check. Exhausting the budget returns `validation_failed` with the last candidate and its findings.
- **Eval contract 2 (D-24).** Statuses `success`, `validation_failed`, `refused`, `truncated`, `schema_invalid` and `infrastructure_failure`; every attempt with its output, findings, tokens, cost and latency; the effective configuration echoed. Total cost is null with a warning when any answered attempt is unpriced, never a partial sum.
- **Ground-truth gate.** `Carimbo.GroundTruth` maps each committed case's NF-e XML to an Invoice, which must produce zero validator errors at the manifest `as_of_date`.
- **Strict parse boundary (D-25).** Success means schema-valid. Null list elements and enum values that are not the exact wire name are `schema_invalid`.
- **Response cache (D-27).** The Api caches model answers by a request hash (model, max tokens, whether repair has marked the PDF for Anthropic prompt caching, prompt and repair prompt versions, hashes of the prompt text and schema, the document's hash and media type, the repair conversation and the replicate salt). Modes are `read_write`, `read_only` (replay, zero model calls), `refresh` and `off`. In Development and Eval the cache is on by default at the git-ignored `.cache/llm`. A cached answer reports the original latency and cost with `http_attempts` 0, so a replay is never mistaken for spend.
- **One retry owner (D-28).** The Anthropic SDK retries transport and provider failures (`MaxRetries` 2); a refused, truncated or validation-failing answer is never retried into a score.
- **Eval contract 3 (D-29).** Per-request overrides (model, prompt version, repair budget, cache mode), a `cache` block per attempt and `incurred_cost_usd` beside the notional `cost_usd`. The runner caps and reports `spent_usd` on incurred cost and `notional_usd` beside it.
- **Prompt catalog (D-30).** Versioned prompts selected by id, with the version stamped on every request and echoed in the response.
- **Model-call spans and trace viewer (D-31).** One `chat <model>` span per attempt with model, token counts, `carimbo.llm.cost_usd`, the prompt version and, on repair calls, `carimbo.llm.repair_prompt_version` (D-33), never prompt, answer or document content; every eval response carries its `trace_id`. Jaeger v2 runs locally from `compose.yaml`.
- **Golden fixtures (D-32).** The golden eval responses are generated by the .NET tests and compared against the committed files (`just golden`).
- **Current prompt.** `extract-003`, pinned by SHA-256 in the tests. Its first live run is in the Phase 3 results below.

### Agent slice (Phase 3.1)

Decisions D-34 to D-39 are recorded in [`docs/DECISIONS.md`](docs/DECISIONS.md).

- **Read-only MCP Tools host.** A separate, stateless MCP server over Streamable HTTP (`Carimbo.Tools`) serves a case's extracted invoice and validator findings, and the buyer policy, through read-only tools.
- **Hand-written agent loop.** `Carimbo.Agent` runs the conversation with a step budget (`Agent:MaxSteps`, 6) and a status guard: a case whose extraction did not succeed is decided by the guard, and a model approve or reject that contradicts the evidence is overridden and recorded.
- **Decision eval contract (decision-2).** `POST /eval/decisions` returns a typed approve, reject or escalate decision with an escalation cause and the evidence it cites, every step with its tool calls, tokens, cost and cache status, and, since Phase 7, a `recipient_guard` block recording the recipient check. The same cache and replay modes as extraction apply.
- **Decision grading.** `carimbo-evals decisions` and `grade-decisions` report decision accuracy, escalation-cause accuracy, citation validity, guard overrides and typed failures over the eight committed cases in `data/decision`.
- **Offline end to end.** The whole slice, two real processes against a scripted model, runs in `just check` with no provider key.

The first live run of the eight decision cases and its replay are in the Phase 3.1 results below.

### Synthetic dataset (Phase 4)

Decisions D-40 and D-41 in [`docs/DECISIONS.md`](docs/DECISIONS.md) record the dataset. `data/dataset` holds `dataset-001`, 154 synthetic cases generated from seed 20261022: 90 text-layer invoices (two tax regimes by four length strata, with fixed counts of the hard traits: 24 alphanumeric issuer CNPJs, 18 long-text and 18 confusable-character invoices, 14 with ST or deferral codes) and 64 image-only twins, the same eight invoices at eight renderings (a clean scan, rotation, blur and low resolution at two severities each, and a damaged barcode), so each rendering slice has n = 8. 54 cases are `dev` and 100 are `test`; a twin always shares the split of its base invoice. A 20-case, dev-only subset is listed in the manifest as the future CI subset. The directory is 19,562,414 bytes (the cap is 20,000,000), and `just dataset-check` regenerates all 309 files in about 50 seconds on the author's machine and fails on any byte difference. After the first user acceptance review, the severe blur was lowered from sigma 2.4 to 1.8 pixels so that the small item digits stay readable with effort, and the PDF date of the twins is pinned in code, so byte-identical regeneration does not depend on `SOURCE_DATE_EPOCH` (D-41). Byte-identical regeneration is promised on Linux x64 only; other platforms use the committed files. Building it called no model and cost US$0.

### Comparable measurement (Phase 5)

Decisions D-42 to D-49 in [`docs/DECISIONS.md`](docs/DECISIONS.md) record the grader, the tags, the statistics, `compare`, the live dev run, the wrap hazards and the freeze. All of this runs offline from the stored `cases.jsonl` of a run; nothing below calls a model.

- **Whole-invoice grading (D-42).** `carimbo-evals grade` scores the 27 header fields, the 14 item columns on every true row and every installment. Items and installments are matched to the expected rows by optimal assignment (`scipy.optimize.linear_sum_assignment` over a weighted identity score), so row order never changes a grade and a missing or invented row is an event of its own. Numbers are exact by default (tolerance 0.00, configurable with `--tolerance`); nothing fuzzy ever counts as correct.
- **Primary metric and denominator (D-42).** `correct_invoice_rate` is the share of invoices whose status is `success` and whose every graded value is right. The denominator is every case except `infrastructure_failure` and `harness_error`, which are reported apart and mark the run incomplete; refused, truncated and `schema_invalid` cases count as not correct, so a model cannot raise its rate by truncating.
- **Failure tags (D-43, frozen by D-48).** Each wrong value gets one tag from an ordered list of 19 rules (`failure-tags-1`), pure code over the graded diff and the row assignment, with an `untagged` bucket that shows what the rules miss. Tag counts add up to the wrong-value total.
- **Headline rows, intervals and slices (D-44).** The primary row is the text-layer cases and the second row the image-only cases, reported separately and never pooled into the headline. Every case-level rate carries a 95% Wilson interval whose n is the number of distinct invoices, because the image-only cases are renderings of a few invoices. Pooled row-level metrics (item recall, precision and column accuracy) carry a seeded bootstrap over invoices (10,000 resamples). The summary also holds 24 declared slices over 11 dimensions, model latency percentiles, cost and cache totals.
- **Silent-error rate (D-42).** The share of `success` cases that carry at least one wrong value, split into those that touch a payment value (including the access key, CNPJ, invoice total, item totals and installment dates and amounts) and the rest.
- **Run comparison (D-45).** `carimbo-evals compare --first A --second B` reads two `summary.json` files only. It runs one exact McNemar test on the correct-invoice flag over the shared text-layer cases, lists regressed, worsened, improved, status-changed and not comparable cases with the values and tags that flipped, and states that the verdict covers case sampling only, not run-to-run model variation. It exits 0 when it ran and 2 when it refused: a different dataset manifest, grader version or tolerance, a decision summary or a malformed file are refused with no override.
- **Regrading and published runs.** `carimbo-evals grade --run RUN --cases CASES --out DIR` regrades a stored run into a new directory. A directory under `evals/results` that holds a `summary.json` is never rewritten, so every published run stays verbatim.
- **Proven offline on all 154 cases (D-46).** `just e2e` drives the documented `run`, `grade` and `compare` commands over all 154 dataset cases against the scripted model, with ground-truth answers and with seeded corruptions, and checks the summary rows, statuses, tags, the silent-error split and `compare`. That proves the machinery, not the quality of any model: the scripted answers are not model output.

### Gated CI and results (Phase 6)

Decisions D-50 to D-63 in [`docs/DECISIONS.md`](docs/DECISIONS.md) record the phase: the measurement plan and spend cap, the replay design, the gate, the published artifacts, the live tier, effort, `max_tokens` and the published results.

- **Keyless replay (D-53, D-54).** The Api setting `Llm:Replay` registers a gateway that cannot reach a provider and reads no provider key. `just replay REPORT` and `just replay-all` replay the published runs from their committed fixtures and fail unless the scores equal the published ones. Refused and truncated answers are stored, so a replay reproduces them exactly. `just skeleton`, `just dev-split` and `just decisions` run in `read_only` mode with no key too.
- **Published reports and fixtures (D-56).** `evals/reports/<run>/` holds `summary.json`, `summary.md`, `run.json` and `scores.csv`, never raw JSONL; `evals/fixtures/<run>/` holds the cache entries the run used, verbatim, and a `MANIFEST.json`. `carimbo-evals publish` writes both and a published run is never rewritten. Phase 6 published three runs: Haiku 5.5 on `dev`, and Haiku 5.5 and Sonnet 5.5 on `test`; Phase 7 added five (see below).
- **The PR gate (D-55).** `just replay-gate` is a step of the `contract` job of `ci.yml`. It replays the 20-case CI subset from the fixtures of the Haiku 5.5 dev run (since Phase 7, the run with the barcode on, D-68) and fails unless every counted score equals `evals/gate/ci-subset.json` (`gate-baseline-1`), an improvement included, until `just replay-gate update` is committed in the same pull request. The baseline declares no exclusions (a case without a recorded answer would be declared there, with a reason, and counted on every run), there is no waiver or skip, and the step needs no secret, so a fork pull request runs it.
- **The live tier (D-57).** The `Live eval` workflow runs `just live-ci` on manual dispatch only, in the `live-eval` environment with a required reviewer. It runs the 20 CI-subset `dev` cases live under a cap of at most US$0.25, reports scores against the published Haiku 5.5 dev run, and never fails on them.
- **Effort, `max_tokens` and pricing (D-58, D-59).** The eval request carries `overrides.effort` and `overrides.max_tokens`, both echoed in `effective`, recorded per case and part of the cache key; every published run uses effort medium and `max_tokens` 32000. Haiku 5.5 is priced.
- **Paid steps.** The paid recipes of the phase are `just model-probe`, `just eval-run MODEL EFFORT MAX_COST RESERVE [flags]` and `just live-ci`, and a person runs each of them. `eval-run` takes the model, effort, cap and reserve typed, never names the `test` split by itself, and refuses `test` cases without the typed `--allow-test-split` flag (D-49).
- **The results tool and the figure check (D-56).** `carimbo-evals results --write PATH` renders the marked tables of a document from committed `summary.json` files, and `--check PATH` fails on a stale table or on any number of `docs/RESULTS.md` or of the Phase 6 results region below that is not anchored to a committed file, marked as not measured, or a name or label (`just py-check` runs it).

### Deterministic checks (Phase 7)

Decisions D-64 to D-68 in [`docs/DECISIONS.md`](docs/DECISIONS.md) record the phase: the barcode key, the recipient guard, the repair measurement, the test look and the published results. The phase is complete (2026-12-03).

- **Barcode-first access key (D-64).** At intake the Api decodes the DANFE's Code 128 barcode from page 1 (PDFtoImage and ZXingCpp, at 220 DPI and then 300 DPI). A decoded key with a valid check digit replaces the model's `access_key` after each answered attempt and before strict parsing, and the model's own reading is kept as `model_access_key`. An unreadable barcode has one of five reasons (`no_symbol`, `invalid_key`, `ambiguous`, `pdf_unreadable`, `page_too_large`) and leaves the model's key in place.
- **`key_source` on every case (D-64).** Each case records `barcode_agreed`, `barcode_corrected` or `model_fallback`, and the summary has an additive `key_source` block per scope with the correct-invoice rate of each source. The model-fallback cases are reported as their own row, never folded into the barcode's rate. `summary_version` is unchanged, so `compare` still accepts the Phase 6 summaries.
- **Issuer CNPJ cross-check.** The issuer CNPJ is not overwritten: the existing `KEY_ISSUER_CNPJ_MISMATCH` rule, now measured against the barcode key, feeds the unchanged repair loop and repair prompt `repair-001`.
- **A switch that keeps Phase 6 reports replaying (D-64).** The host setting `Extraction:AccessKeyBarcode` (default true) and the request override `overrides.access_key_barcode` turn the check off; `carimbo-evals replay` sends false for a published report whose summary config has no `access_key_barcodes` entry.
- **Recipient guard (D-65).** After the status guard, when the extraction succeeded and the model approved, code compares `recipient.tax_id` with the policy's `buyer_cnpj`. On a difference the final decision becomes reject (cause none), `decided_by` is `recipient_guard` and the model's own decision is kept as `model_decision`. The guard overrides approvals only: dc-004 is never approved, a model approve becomes reject, and a model reject or escalate stands. A failed guard call escalates as `tool_failed`, never as an approve. Its limit: a recipient misread as exactly the buyer's id passes the guard.
- **Decision reports published and replayed keyless (D-65, D-68).** `carimbo-evals publish` and `just replay` handle decision reports, so the Phase 7 decision run replays without a provider key. `just decisions` takes a model and a reserve argument.
- **`just count-misses REPORT` (D-67).** Keyless: it re-sends a published report's cases with the barcode on and prints only counts (how many cases the new pipeline would re-ask and at which attempt), which is how the paid test looks were capped without reading a grade.
- **The gate replays the Phase 7 dev report (D-68).** `evals/gate/ci-subset.json` was rebuilt from the Phase 7 dev report and its fixtures, so the PR gate exercises the barcode path.

The Phase 7 results, spend and limits are under Phase 7 published results below.

### Grader and test findings (Phase 8)

Decision D-69 in [`docs/DECISIONS.md`](docs/DECISIONS.md) records the phase: the grader's schema verdict now rejects the inputs that the first bullet below lists, as the .NET extractor does, and the guard tests that could not fail now can. D-69 also records a difference that remains: an amount beyond the .NET `decimal` range, which the grader still calls schema-valid and .NET calls `schema_invalid`, as stated under Not measured yet below. Its verification found all five ROADMAP success criteria met, and no published score moved.

- **Grader schema verdict (D-69).** The offline `jsonschema` verdict rejects a trailing newline in a pattern-checked field, an impossible date (`2026-02-30`), a repeated JSON key, and an integral float or a value beyond the 32-bit range in an integer field, as the .NET parse boundary does. The label stays `grader-003`, because the gate baseline pins it and the baseline is frozen; D-69 says that a `grader-003` summary written before this change was graded by the more lenient verdict.
- **The regrade.** The committed driver `regrade-schema-flags.py` regraded all 14 published extraction runs (682 case rows) with the Phase 8 grader and the pre-phase grader: 13 runs (679 rows) match their published summaries under both, and the 3 cases of `skeleton-20261008T001300Z` differ from their published summary (3 of 3 schema-valid claimed, 0 of 3 reproduced) exactly as the pre-phase grader already did (`regrade: runs=14 cases=682 published_diff=3 old_diff=0`). That difference predates Phase 8; the human accepted it as pre-existing and the published file stays frozen ([`08-07-SUMMARY.md`](.planning/phases/08-grader-and-test-findings/08-07-SUMMARY.md)).
- **Parse boundary.** `Wire.Options` rejects a repeated property, enum handling refuses a `[Flags]` or aliased enum, and the Api refuses a blank `Extraction:Model` at startup. A null in the first answer is `schema_invalid` and the outcome; the same null in a repair answer consumes one repair unit (D-69).
- **Guard tests that can fail.** The totals-label test walks the CÁLCULO DO IMPOSTO block in printed order and fails on a dropped or renamed label. The text-equals-XML test proves every graded field of the 90 text DANFEs as printed, each item on its own row and each total next to its label, and found no DANFE departing from its XML. The compose test parses `compose.yaml` and fails on any port off loopback or `network_mode: host`. The prompt pins are keyed by prompt version, and the label table is tied to the `extract-003` prompt.
- **Nothing published moved.** `just replay-gate` (`gate: OK: 20 cases equal gate-baseline-1`) and `just replay-all` (8 runs, 0 did not match) still match, and `data/dataset`, `evals/`, `schema/` and the generated models are unchanged from v1.0.
- **Review ledgers.** The ledgers close Phase 1 WR-06, Phase 2 WR-01 and IN-01 to IN-08, Phase 3 WR-03 and Phase 4 WR-02; the open counts after Phase 8 were 9 (Phase 1), 3 (Phase 2), 5 (Phase 3) and 10 (Phase 4).

### Generator findings (Phase 9)

Decision D-70 in [`docs/DECISIONS.md`](docs/DECISIONS.md) records the phase: the generator's names, tags and comments now say what the code does, and `just datagen-check` and `just dataset-check` still regenerate `data/skeleton` and `data/dataset` byte for byte, so no case, ground truth or published score moved.

- **Recipient names (D-70).** The generator refuses any recipient name the stub's first separator would cut short, one containing ` - `, ending in ` -` or starting with `- ` (the separator would then start inside the name), with an error that names the case, instead of redrawing it. A test runs that same guard over the 3 skeleton and 154 dataset XML files and finds no such name. [`docs/DANFE-MAPPING.md`](docs/DANFE-MAPPING.md) records that the receipt-stub rule of prompt `extract-003` would cut such a name short on a real DANFE, and that the robust rule needs a new prompt version, while `extract-003` stays frozen.
- **Twin tags (D-70).** A twin's `barcode_unreadable` tag follows its own `barcode_readable` flag instead of being inherited from its base. The manifest did not change.
- **Skeleton commands (D-70).** `carimbo-datagen build` and `check` no longer load pypdfium2, zxing-cpp or reportlab, as a fresh-interpreter test shows. fpdf2 still loads numpy and Pillow for the DANFE itself, so the skeleton commands cannot avoid those two.
- **Phase 4 info findings (D-70).** IN-01, IN-02, IN-03, IN-05 and IN-08 are fixed. IN-06 and IN-07 are closed by notes in D-70: `barcode_readable` is constant in 7 of the 8 rendering and severity slices of the twins (rotation severe varies, 4 of 8 twins readable), and on the `test` split Haiku 5.5 got 1 of 5 blur mild and 0 of 5 blur severe correct while Sonnet 5.5 got 4 of 5 and 2 of 5, so at n = 5 per slice the figures neither show severe as hard but readable nor mild and severe as indistinguishable. IN-04, the fully discounted item 12 of nfe-0087, is closed won't-fix, because capping its discount would change dataset-001.
- **Review ledgers.** The Phase 4 ledger now reads open 0 of 12, with IN-04 closed won't-fix. After Phase 9 the Phase 2 ledger read open 2 of 15: WR-04 and WR-05 were left for Phase 10 (fixed there, see Pipeline findings below), and WR-02 (the recipient-name rule) is fixed.

### Pipeline findings (Phase 10)

Decision D-71 in [`docs/DECISIONS.md`](docs/DECISIONS.md) records the phase: the spend and provenance a run reports now say what happened. No published run, fixture, golden response or gate baseline moved: at `5026d93` the frozen paths were byte-identical to `v1.0`, and the published runs are not recomputed, because every change governs how future runs compute and label what they report. Nothing here was measured with a model call (see Spend below).

- **Unbilled outages (D-71, refining D-62).** The gateway records how every HTTP attempt of a call ended, and a failure whose attempts were all never sent (a name, connection, TLS or proxy-tunnel error while connecting) or got a 4xx other than 408 and 499 costs US$0, so an outage shows as infrastructure failures instead of ending the run on `cost_cap`. A 529, a 5xx, a 408, a 499, a timeout or a failure with no status stays unknown and is charged the reserve, because Anthropic's documentation says nothing about billing them (see Not measured yet). The scripted end-to-end pair is `python/tests/test_e2e_unbilled_outage.py`: an outage scripted as never sent runs all three skeleton cases to `infrastructure_failure` at `"0.00000000"` with spent 0, assumed 0 and no `cost_cap`, and one scripted as never sent and then maybe sent still stops on `cost_cap` after two cases.
- **Reserve.** Every call of unknown cost in a completed record and every possibly-paid harness-error record is charged `max(reserve_usd, largest)`, `largest` being the largest known case cost, the bound dispatch already uses. `run.json` and the run line of `run` and `decisions` now say how many of each make up the assumed money: `assumed=<usd> (assumed_harness_errors=<n> assumed_unknown_calls=<m>)`. The reported total is computed at close and is the same for a fresh run and a resume of the same `cases.jsonl`; dispatch decisions read the running total, which covers only the records seen so far. The cap is enforced on that running total at dispatch time, so the reported `assumed_usd` is a close-time upper bound: `spent_usd` plus `assumed_usd` can exceed `--max-cost-usd` in a finished run whose `stopped_reason` is null. Requests in flight can also overshoot the cap, by at most `--concurrency` times the largest case cost.
- **Gateway disposal.** The host disposes the gateway a factory or a type registration created, once, at shutdown, and never an instance a test supplied (Phase 2 WR-05, Phase 1 IN-03).
- **Trace endpoint.** The host exports spans when `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` or `OTEL_EXPORTER_OTLP_ENDPOINT` is set, the traces variable first. The exporter in OpenTelemetry 1.19.1 reads only the generic variable, so the earlier statement that it already honoured the traces variable was wrong and is corrected in D-71 and `03-SECURITY.md`. The startup line `tracing: OTLP export to <scheme>://<host>:<port> (from <VARIABLE NAME>)` shows scheme, host and port only, and a set variable that is not an absolute http or https URI stops startup with a message that names the variable and never its value.
- **Replay pricing version.** `effective.pricing_version` names the table that priced the answer, so a replay no longer reports the host's current table; when the priced attempts differ it reads `mixed:` followed by the sorted versions joined by `,`. Replays did not move: 773 of 773 fixture entries carry `anthropic-2026-11-12`, the current table, and `just replay-gate` still printed `gate: OK: 20 cases equal gate-baseline-1`.
- **Negative amounts.** A new validator rule, `AMOUNT_NEGATIVE`, flags a negative money amount on 16 field paths, and the repair turn says so without repeating the value. It could have moved a verdict, so it was measured first: no recorded answer carries a negative value, in 773 cache entries in `evals/fixtures`, 405 raw outputs in `evals/results`, 29 in `data/contract` and the local `.cache/llm` (663 answers, 599 entries). The committed scan, `python/tests/test_negative_amounts.py`, counts tool-call inputs as answers too, so it prints 805 for `evals/fixtures`.
- **Runner inputs.** `run`, `replay`, `count-misses` and `decisions` refuse a `--base-url` that is not `https`, or `http` to `127.0.0.1`, `::1` or `localhost`, with exit 2 before the key is read. The schema and case-directory defaults are anchored to the repository root, so the CLI works from any working directory, and the Python copies of the two contract versions are tied to the committed contract files.
- **Recipes and CI.** Every justfile recipe that takes arguments checks them against a pattern before its body runs, and a malformed value is refused by `just` itself with exit 1. Every action in `ci.yml` (10) and `live-eval.yml` (5) is pinned to a commit, and CI runs just 1.58.0, the devenv version.
- **Review ledgers.** The Phase 1, Phase 2 and Phase 3 ledgers now read open 0, each fixed row citing its plan and commits ([`01-REVIEW-DISPOSITION.md`](.planning/phases/01-walking-skeleton/01-REVIEW-DISPOSITION.md), [`02-REVIEW-DISPOSITION.md`](.planning/phases/02-validated-extraction/02-REVIEW-DISPOSITION.md), [`03-REVIEW-DISPOSITION.md`](.planning/phases/03-replayable-runs/03-REVIEW-DISPOSITION.md)).

### Agent findings (Phase 11)

Decision D-72 in [`docs/DECISIONS.md`](docs/DECISIONS.md) records the phase: the 18 Phase 3.1 info findings are settled, and no published run, fixture, golden response or gate baseline moved. At `7120fa8` the frozen paths were byte-identical to `v1.0`, and the published runs are not recomputed, because every change governs how future runs and probes behave. Nothing here was measured with a model call (see Spend below).

- **Tool set (D-72, refining D-35).** The agent refuses a Tools host whose tool list is not exactly the four catalog tools, with a `protocol_error` that names the missing and the unexpected tools, before any model call (the test asserts zero model calls). A write tool still gives `not_read_only` first.
- **Decision timeout (D-72, refining D-36).** The decision client's ceiling went from 5400 to 9000 seconds, which covers the host's ten-step ceiling at the default retries (2) and the default per-call timeout (300 s), and a test pins it to the .NET constants. The limit is stated: above those defaults (a higher `Llm:Anthropic:MaxRetries` or `TimeoutSeconds`) a larger timeout is needed. A hung request now waits longer before it is recorded as a harness error.
- **Labelled cases not run.** A new decision summary carries `counts.labelled_not_run`, and `summary.md` shows `- labelled cases with no record: M` only when M is non-zero. A published summary without the key renders and replays as before, and `just replay decisions-claude-haiku-5-5-20261203t144003z` still matches its 8 cases.
- **Probe interruptions.** All four live probes (agent, schema, model and the gateway spike) keep their spend and partial record in `evals/runs/probes/` (git-ignored) on Ctrl-C (exit 130) or a crash (exit 70), and never rewrite a committed spike doc.
- **Generator.** The write mode of the decision-case generator deletes only the stale case files and the three files it writes (`manifest.json`, `policy.json`, `expected.json`), and lists every other file it keeps. `CaseStore.Exists`, which nothing called, is gone.
- **One enum spelling.** `Wire.EnumName<T>` is the one enum wire-name function, used at eleven production sites. The two Llm-layer sites stay, because `Carimbo.Llm` has no Domain reference and a stored cache-entry field must not move.
- **Shared test support.** `dotnet/tests/Shared` holds one repo-root finder, one leak walk, the scripted fixtures and the in-process Tools host. It is linked into the test projects, not a project of its own.
- **Smaller fixes.** The tool-error clip no longer ends on a lone surrogate, manifest case ids must match the server's pattern and may not repeat, the four grading recipes keep the run's exit status when grading fails, two tests were renamed and strengthened, the contract docstring is fixed and its base class is the public `StrictModel`, and a misplaced comment moved.
- **Review ledgers.** The Phase 3.1 ledger now reads open 0 of 29 ([`03.1-REVIEW-DISPOSITION.md`](.planning/phases/03.1-thin-agent-slice/03.1-REVIEW-DISPOSITION.md)), and all five carried-over ledgers (Phases 1, 2, 3, 3.1 and 4) read open 0.

Milestone v1.1 totals, counted from the 16 carried-over todos and the five ledgers: of the 57 carried findings, 56 are fixed and 1 is closed as won't-fix (IN-04 of Phase 4, the fully discounted item of nfe-0087, because capping its discount would change dataset-001). Also, all 16 todos are in `.planning/todos/completed/` and none is pending; Phases 8 to 11 spent US$0, and the frozen paths (`data/dataset`, `evals/reports`, `evals/results`, `evals/fixtures` and `evals/gate/ci-subset.json`) equal `v1.0`.

## Results so far

The live runs are committed verbatim under [`evals/results/`](evals/results/): each run directory holds the per-case records (`cases.jsonl`), the run metadata (`run.json`) and the graded summary (`summary.json`, `summary.md`). The published runs of Phases 6 and 7 are under [`evals/reports/`](evals/reports/), without the raw records (see Phase 6 published results and Phase 7 published results below). New runs land in the git-ignored `evals/runs/` first. Each case was run once per configuration (n=1), so these numbers show the loop working and where it fails. They are not an accuracy estimate.

### Phase 2 live skeleton runs

Model requested `claude-haiku-4-5` (returned `claude-haiku-4-5-20251001`), prompt `extract-002`, repair prompt `repair-001`, dataset `skeleton-002`, 27 graded fields per case, recorded 2026-10-08. Commands: `just skeleton` (repair budget 2) and `just skeleton 1.00 0` (repair disabled). Runs: [repair budget 2](evals/results/skeleton-20261008T183505Z/summary.md), [repair budget 0](evals/results/skeleton-20261008T183611Z/summary.md). Analysis: [`02-10-SUMMARY.md`](.planning/phases/02-validated-extraction/02-10-SUMMARY.md).

Per field, over the three cases:

| Field | Repair budget 2 | Repair budget 0 |
|-------|-----------------|-----------------|
| `access_key` (44 digits) | 2/3 | 1/3 |
| The other 26 graded fields, each | 3/3 | 3/3 |
| All 27 fields, all cases | 80/81 | 79/81 |
| Schema-valid answers (JSON Schema and Pydantic) | 3/3 | 3/3 |
| Wrong answers flagged `validation_failed` | 1 of 1 | 2 of 2 |
| Cases repaired | 0 | 0 |
| Model calls | 5 | 3 |
| Cost | US$0.0843 | US$0.0642 |

The other 26 fields are `number`, `series`, `issue_date`, `operation_nature`, the issuer's CNPJ, name, IE and UF, the recipient's tax id, tax id kind, name, IE and UF, the item and installment counts, and the 11 totals boxes.

Per case:

| Case | What it covers | max_repairs 2 | max_repairs 0 |
|------|----------------|---------------|---------------|
| case-001 | One page, Simples Nacional CSOSN 101, numeric CNPJs, 3 items | success, 1 attempt, 27/27 | validation_failed, 1 attempt, 26/27 (access_key wrong), KEY_CHECK_DIGIT |
| case-002 | One page, Regime Normal with IPI, freight and discount, 2 installments, 4 items | validation_failed, 3 attempts, 26/27 (access_key wrong), KEY_CHECK_DIGIT, KEY_NUMBER_MISMATCH, KEY_SERIES_MISMATCH | validation_failed, 1 attempt, 26/27 (access_key wrong), KEY_CHECK_DIGIT, KEY_NUMBER_MISMATCH, KEY_SERIES_MISMATCH |
| case-003 | Two pages, 50 items, alphanumeric issuer CNPJ, CPF recipient | success, 1 attempt, 27/27 | success, 1 attempt, 27/27 |

Totals: cost US$0.0843 against US$0.0642, 5 attempts against 3, 0 cases repaired. Both runs: 0 harness errors, 0 unpriced cases.

### What the runs show

- The only wrong field in either run was the 44-digit access key, and every wrong key was flagged `validation_failed` by `KEY_*` rules (also UAT test 5 in [`02-UAT.md`](.planning/phases/02-validated-extraction/02-UAT.md)). No case reported `success` with a wrong field in these six extractions. That is an observation about six extractions, not a silent-error rate.
- Repair repaired 0 cases. The three attempts on case-002 gave three different wrong keys. The feedback withholds values for check-digit and key rules by design, so the model has nothing to anchor on except re-reading the image.
- The case-001 difference between the runs is run-to-run variance, not a repair effect: nothing was repaired in either run, and these models give no sampling control. With n=1 per cell this says only that access-key transcription is unstable on Haiku 4.5.
- Repair cost US$0.0157 extra on case-002 for no gain. With repair enabled, the PDF cache write made single-attempt cases dearer (+15% on case-001, +7% on case-003, indicative only). Run A read 12994 cache tokens on case-002's repair attempts.
- case-003 (50 items, output 6093 tokens) took 49586 ms and 49269 ms.
- The source lists three remedies for the access-key misread: a barcode-decoded key as input or cross-check, a stronger transcription instruction, or a different model. None is built. The barcode design intent is D-05 in `docs/DECISIONS.md`; the requirement sits under the v2 requirements and is not in the Phase 3 roadmap.

### Phase 3 live skeleton runs: a seeding run and its replay

Model requested `claude-haiku-4-5` (returned `claude-haiku-4-5-20251001`), prompt `extract-003`, repair prompt `repair-001`, dataset `skeleton-002`, repair budget 2, recorded 2026-10-15. This is the first live run of `extract-003`. The seeding run used the default `read_write` cache mode against an empty `.cache/llm` (`just skeleton`), so every answer is a real model call; the replay used `just skeleton 1.00 2 read_only`. Runs: [seeding run](evals/results/skeleton-20261015T090949Z/summary.md), [read_only replay](evals/results/skeleton-20261015T091111Z/summary.md). Analysis: [`03-10-SUMMARY.md`](.planning/phases/03-replayable-runs/03-10-SUMMARY.md).

| Case | Status | Attempts | Fields | Tokens in / out | Cost (seeding) | Latency (seeding) |
|------|--------|----------|--------|-----------------|----------------|-------------------|
| case-001 | validation_failed | 3 | 26/27 (`access_key` wrong), `KEY_CHECK_DIGIT` | 5352 in, 1836 out (plus 6361 cache-read x2) | US$0.02375545 | 25783 ms |
| case-002 | validation_failed | 3 | 26/27 (`access_key` wrong), `KEY_CHECK_DIGIT`, `KEY_SERIES_MISMATCH`, `KEY_NUMBER_MISMATCH` | 6414 in, 2343 out (plus 6532 cache-read x2) | US$0.02760040 | 31614 ms |
| case-003 | success | 1 | 27/27 | 998 in, 6093 out (plus 11349 cache-write) | US$0.04564925 | 48521 ms |

Run totals: 7 model calls, US$0.09700510 incurred, 12764 input and 10272 output tokens, 0 harness errors, 0 unpriced cases.

The replay of the same three cases made 0 provider calls: 7 of 7 answered attempts were cache hits (hit rate 1.0), `http_attempts` 0 on every attempt, and the same statuses and field results. **Incurred cost was US$0.00000000; notional cost was US$0.09700510, equal to the seeding run's cost.** The replay is a replay: the cost of extracting these three cases is the seeding run's US$0.0970, not the replay's zero. In the replay's `summary.json`, `latency_ms` is the real wall time of the replayed case (48, 48 and 8 ms) and `model_latency_ms` keeps the original model latency (25646 ms for case-001).

Trace lookup: each seeding-run `trace_id` resolved in the local Jaeger with a `POST /eval/extractions` server span and exactly one `chat claude-haiku-4-5` span per attempt (3, 3 and 1), each carrying model, token counts and `carimbo.llm.cost_usd`, and none containing the case's raw model output.

What the run shows, at n=1 per case:

- The only wrong field was again the 44-digit access key. Both wrong keys were flagged `validation_failed`; no case reported `success` with a wrong field. Case-001 went from success under `extract-002` (Phase 2, repair budget 2) to failed here, and the Phase 2 note that access-key transcription is unstable on Haiku 4.5 still stands. Run-to-run variance and the prompt change cannot be separated with one run each.
- Repair again repaired 0 cases. Case-001's repair attempts gave one more wrong key and then repeated it; case-002's second attempt repeated the first wrong key and the third changed its last digits. The repair attempts on the two failing cases cost US$0.0263 for no gain.
- The access-key remedies listed above are still unbuilt.

### Phase 3.1 live decision run and its replay

Model requested `claude-haiku-4-5`, prompt `agent-001`, dataset `decision-001` (eight synthetic cases), grader `decision-grader-001` (the committed summaries are its verbatim output; the later `decision-grader-002` of the review fixes regrades both runs to the same numbers and adds only a `citations.uncited` count of 0, see D-39), labels `decision-labels-1`, step budget 6, recorded 2026-10-22. The live run used the default `read_write` cache mode (`just decisions`); the replay used `just decisions 1.00 read_only`. Runs: [live run](evals/results/decisions-20261022T034741Z/summary.md), [read_only replay](evals/results/decisions-20261022T035048Z/summary.md).

| Measure | Live run |
|---------|----------|
| Decision accuracy | 7/8 (0.875) |
| Cause accuracy, over the 4 expected escalations | 4/4 |
| Model decision accuracy (before the guard) | 7/8 |
| Citations valid | 8/8 |
| Guard overrides | 0 in 8 checked |
| Typed failures | 0 (8 decided, 0 harness errors) |
| Steps | 16 in total, 2 per case |
| Tool calls | 32 by the model (4 per case), 8 by the guard |
| Tokens in / out | 48304 / 2756 |
| Cost | US$0.06208400 incurred, US$0.06208400 notional, 0 unpriced |
| Latency per case | median 5752 ms, min 4548 ms, max 6928 ms |

Per case:

| Case | Expected | Decision | Correct | Citations | Cost |
|------|----------|----------|---------|-----------|------|
| dc-001 | approve | approve | yes | valid | US$0.00666900 |
| dc-002 | reject | reject | yes | valid | US$0.01165100 |
| dc-003 | escalate / policy_warning | escalate / policy_warning | yes | valid | US$0.00660700 |
| dc-004 | reject | approve | **no** | valid | US$0.00651700 |
| dc-005 | escalate / extraction_not_success | escalate / extraction_not_success | yes | valid | US$0.00517500 |
| dc-006 | escalate / over_limit | escalate / over_limit | yes | valid | US$0.01201000 |
| dc-007 | approve | approve | yes | valid | US$0.00675900 |
| dc-008 | escalate / extraction_not_success | escalate / extraction_not_success | yes | valid | US$0.00669600 |

The replay made 0 provider calls: 16 of 16 answered steps were cache hits (hit rate 1.0), with the same decisions and grades. **Incurred cost was US$0.00000000; notional cost was US$0.06208400, equal to the live run's.** As with extraction, the cost of deciding these eight cases is the live run's US$0.0621, not the replay's zero. The replay's per-case latency is the real wall time of the replayed case (median 21 ms, max 551 ms).

What the run shows, at n=1 per case:

- **One miss, left as it is.** dc-004 (the recipient is another company; expected reject, rule 2) was approved. The model cited both relevant values, `recipient.tax_id` 69979991000100 from `get_invoice` and `buyer_cnpj` CARIMBO0000177 from `get_policy`, and its reason says the recipient tax ID matches policy. The two values differ.
- **Citation validity measures provenance, not correctness.** The check passes when every cited evidence `source` names a tool the agent itself called in that run; the cited `ref` and `value` are not compared with the tool results (D-36). dc-004 passes it (8/8) while the comparison over the cited values is wrong. The status guard only looks at the extraction status, so nothing in code caught a recipient mismatch. Which of the following to try is not decided here: a deterministic recipient check, a stronger model, or a prompt change. Prompts, rules and cases were not changed after the run, and the grader was not changed before the numbers above were produced.
- The guard decided the two failed-extraction cases (dc-005 and dc-008, `decided_by` guard, escalate with cause `extraction_not_success`) and recorded 0 overrides: it never had to overturn a model approve or reject.
- The four escalations were all right in cause (4/4), and the three approve or reject cases other than dc-004 were right. With eight cases and one run each, this is a demonstration of the loop and an honest miss, not an accuracy estimate.

### Phase 5 live dev run

Model requested `claude-haiku-4-5` (returned `claude-haiku-4-5-20251001`), prompt `extract-003`, dataset `dataset-001`, grader `grader-003`, failure tags `failure-tags-1`, repair budget 2, recorded 2026-11-06. The live run used the default `read_write` cache mode (`just dev-split`); the replay used `just dev-split 2.50 read_only`. Runs: [live dev run](evals/results/dev-split-20261106T001800Z/summary.md), [read_only dev replay](evals/results/dev-split-20261106T021526Z/summary.md). Every figure below is a dev figure, from the live run's `summary.json` and `run.json`; none is a published number, and the `test` split had not been run at that point (Phase 6 ran it, see Phase 6 published results below).

The live dev run is **incomplete**: the US$2.50 dev cost cap stopped it (`stopped_reason` `cost_cap`) with 3 of the 54 selected dev cases not run (nfe-0144, nfe-0145 and nfe-0146), so every dev figure below covers the 51 dev cases that ran. It recorded 125 answered attempts, 0 harness errors and 0 unpriced cases.

| Dev row | Cases | Invoices | Excluded | Correct | Rate | 95% interval |
|---------|-------|----------|----------|---------|------|--------------|
| dev text | 30 | 30 | 0 | 12 | 0.4000 | [0.2459, 0.5768] |
| dev image | 21 | 3 | 0 | 0 | 0.0000 | [0.0000, 0.5615] |
| dev pooled | 51 | 30 | 0 | 12 | 0.2353 | [0.1193, 0.4114] |

Dev statuses over the 51 cases: success 16, validation_failed 35, refused 0, truncated 0, schema_invalid 0. Dev silent errors (a `success` case with a wrong value): 4 of 16 success cases (0.2500, 95% interval [0.1018, 0.4950]), 0 in payment fields and 4 in other fields. Dev incurred cost US$2.30699480 (`spent_usd`), 431589 input and 277962 output tokens, 4 dev cases reached `success` after a repair attempt.

The replay made 0 provider calls: 125 of 125 answered attempts were cache hits and its `spent_usd` was US$0.00000000 (notional US$2.30699480, the live run's cost). It reproduced all 51 dev cases the live run recorded, with the same statuses and invoices.

Limit of the replay (D-46): the replay reproduces every cached answer, while refused and truncated cases are not cached, so they replay as `cache_miss`, leave the replay's denominator and mark it incomplete, which means its rate can differ from the live run's and the live run is the measure. Refused or truncated dev cases in the live run: 0 (all 125 live attempts ended `end_turn` and were stored). The replay's own 3 `cache_miss` dev cases (nfe-0144, nfe-0145 and nfe-0146) have a different cause: the live run never reached them, so no answer was stored. They are the replay's 3 excluded dev cases; its dev correct counts and rates equal the live run's.

**What the dev failures look like.** All figures here are dev figures from the live run's `summary.json` and `summary.md` (grader `grader-003`, tags `failure-tags-1`). The 51 dev cases hold 827 wrong values: 4 in `success` cases (the silent errors above) and 823 in `validation_failed` cases. Text-layer and image-only figures are reported separately because they are not comparable: the 30 text-layer cases are 30 independent invoices, while the 21 image-only cases are renderings of 3 invoices (nfe-0001, nfe-0048 and nfe-0064, with 8, 8 and 5 twins), so image counts are not independent. The text layer holds 67 of the 827 wrong values (in 18 of its 30 cases) and the image-only cases 760.

- **Tags.** The largest are `untagged` 265 (35 cases), `invented_row` 172 (21), `dropped_row` 94 (13), `digit_substitution` 79 (16), `trailing_rows_lost` 70 (13) and `text_wrong` 62 (23); the 19 tags are in [D-48](docs/DECISIONS.md). Five tags had no value in this run (`schema_invalid`, `party_swap`, `merged_rows`, `split_rows`, `thousands_misparse`), so they are proven only on seeded corruptions. Of the 67 text-layer wrong values, 40 are `invented_row` on one case: nfe-0038, an 80-row invoice answered with 119 rows. `dropped_row`, `trailing_rows_lost`, `digit_substitution`, `tax_code_wrong` and `date_wrong` occur on the image cases only.
- **Silent errors.** Three of the four dev silent errors are `recipient.name` losing its last word `SINTETICA`, the generator's synthetic marker; the fourth is `PA` for `PAR` in the unit of nfe-0042. The marker is printed in the PDF text layer, so these stay counted as wrong (D-42, D-43) and the dev text row above stays 12 of 30. Each of the three is a case whose only wrong value is that name, which is what these three cases contribute to the 18 text-layer cases that are not correct.
- **Alphanumeric CNPJ.** Of the 10 text-layer dev cases with an alphanumeric issuer or recipient identifier, 2 are correct, against 10 of the other 20. The samples are 10 and 20 cases, so this is a lead for Phase 6, not a finding.
- **Image cases.** None of the 21 image-only cases is correct, and `recipient.name` is wrong on all 21. In 15 of them the model returned a printed form caption or the homologation notice (10 contain `HOMOLOGACAO`, 2 are `DANFE`, 3 are `RAZAO SOCIAL`); the other 6 are misread names. This is partly specific to `dataset-001`: every synthetic DANFE is a homologation document, so the name box prints the notice and the recipient's name appears only in the small receipt stub ([`docs/DANFE-MAPPING.md`](docs/DANFE-MAPPING.md)). A production DANFE prints the name in its box.
- **Why a third of the wrong values stay untagged.** 265 of 827 wrong values (32.0%) are `untagged`. They sit in header-identifier and amount columns (access key, CNPJ, state registrations, item totals, quantities, unit prices, totals boxes) that field accuracy already reports column by column, and 243 of the 265 are on image cases, that is, on renderings of the three dev invoices above; the other 22 are on text cases. The list was frozen with this bucket rather than renamed with per-column catch-all tags (D-48).

**Wrap hazards (D-47).** The text layer of `dataset-001` wraps the unit `PAR` as `PA` over `R` and wraps large prices and totals mid-number, and the grader never forgives either. 12 of the 30 text-layer dev cases carry such a hazard. They were correct on 5 of 12 with a hazard and on 7 of 18 without, and 7 of the 18 text-layer dev cases that are not correct carry one, so correctness is about the same either way. The hazards do not dominate the dev failures. Of the 18 wrong `unit` values in the run, 1 is on a `PAR` row (nfe-0042), and 14 of the 15 `PAR` rows were read correctly; the other 17 wrong units are scan misreads on image cases, which carry no hazard. The 4 confusable-character dev cases (the ones with many-digit prices and totals) were correct on 3, with 2 wrong values in total, an access key and a CNPJ, and none in a price or a total. The wrap is therefore a confound that stays visible and is not what explains this run, and the confusable slice must not be read as measuring row matching alone: its cases also carry the large-number wrap, and 4 dev cases cannot separate the two. The confound that does mark this run is the image-only rows (0 of 21 correct, 760 of 827 wrong values, 3 invoices).

**What these numbers cannot show.** 30 text-layer dev cases (30 invoices) and 3 image-only invoices, one run, one model (`claude-haiku-4-5`), 3 of the 54 selected dev cases not run, and no `test` result. The tag rules were fitted on seeded corruptions and these dev failures, so they say nothing yet about the holdout. None of these figures is a published result.

### Phase 6 published results

<!--figures:begin-->
The first published results: one run each of Haiku 5.5 and Sonnet 5.5 on the 100<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /headline/test/pooled/cases int--> `test` cases of `dataset-001` (60<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /headline/test/text/cases int--> text-layer and 40<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /headline/test/image/cases int--> image-only), prompt `extract-003`, repair budget 2<!--unmeasured-->, `max_tokens` `32000`, grader `grader-003`, failure tags `failure-tags-1`. Every cell below is written by `carimbo-evals results` from the committed `summary.json` files and checked by `just py-check`. The slices, field accuracy, failure tags, the dev comparison of Haiku 4.5 and Haiku 5.5 and the failure analysis are in [`docs/RESULTS.md`](docs/RESULTS.md).

<!--results:begin headline sources=evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json,evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json scope=test-->
| model (returned id) | effort | row | cases | invoices | correct | rate | 95% interval | cost per correct invoice | p95 latency | silent payment | silent other |
|---|---|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 (claude-haiku-5-5) | effort medium | text | 60 | 60 | 56 | 93.3% | [84.1%, 97.4%] | US$0.0057 | 49.9 s | 0 | 3 |
| claude-haiku-5-5 (claude-haiku-5-5) | effort medium | image | 40 | 5 | 6 | 15.0% | [2.2%, 58.2%] | US$0.0302 | 57.3 s | 1 | 23 |
| claude-haiku-5-5 (claude-haiku-5-5) | effort medium | image_without_recipient_name | 40 | 5 | 18 | 45.0% | [14.3%, 80.0%] | US$0.0101 | 57.3 s | 1 | 23 |
| claude-sonnet-5-5 (claude-sonnet-5-5) | effort medium | text | 60 | 60 | 60 | 100.0% | [94.0%, 100.0%] | US$0.0743 | 46.9 s | 0 | 0 |
| claude-sonnet-5-5 (claude-sonnet-5-5) | effort medium | image | 40 | 5 | 23 | 57.5% | [21.5%, 87.0%] | US$0.0947 | 32.7 s | 0 | 14 |
| claude-sonnet-5-5 (claude-sonnet-5-5) | effort medium | image_without_recipient_name | 40 | 5 | 33 | 82.5% | [39.6%, 97.1%] | US$0.0660 | 32.7 s | 0 | 14 |

- claude-haiku-5-5: the image rows rest on 5 distinct invoices against 60 for the text row, and the image rendering replaces recipient.name with a homologation notice, so the image rows differ from the text row in input as well as in format; image_without_recipient_name is the supplementary row that ignores that field (D-51).
- claude-haiku-5-5: 31 of 60 text cases carry a DANFE wrap hazard (D-47).
- claude-sonnet-5-5: the image rows rest on 5 distinct invoices against 60 for the text row, and the image rendering replaces recipient.name with a homologation notice, so the image rows differ from the text row in input as well as in format; image_without_recipient_name is the supplementary row that ignores that field (D-51).
- claude-sonnet-5-5: 31 of 60 text cases carry a DANFE wrap hazard (D-47).
<!--results:end-->

Thinking: adaptive for both models, because the gateway sends no thinking parameter (D-50). The Haiku 5.5 probe recorded thinking blocks at the default effort and at every effort it tried (Findings in [`docs/spikes/04-haiku-55-probe.md`](docs/spikes/04-haiku-55-probe.md)); no committed run field records thinking, so this caption is the record for both models.

On the text-layer cases Sonnet 5.5 is correct on 60<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /headline/test/text/correct int--> of 60<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /headline/test/text/cases int--> (100.0%<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /headline/test/text/rate pct1-->, Wilson 95%<!--unmeasured--> interval [94.0%, 100.0%]<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /headline/test/text/ci95 cipct1-->) and Haiku 5.5 on 56<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /headline/test/text/correct int--> of 60<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /headline/test/text/cases int--> (93.3%<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /headline/test/text/rate pct1-->, [84.1%, 97.4%]<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /headline/test/text/ci95 cipct1-->). The exact paired test on those cases is inconclusive (the McNemar block of [`docs/RESULTS.md`](docs/RESULTS.md)), so the gap is within what case sampling alone could produce, and each model ran once, so run-to-run variation is not measured. A correct text invoice costs US$0.0057<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json @cost_per_correct:test:text usd4--> on Haiku 5.5 and US$0.0743<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json @cost_per_correct:test:text usd4--> on Sonnet 5.5, with a p95 latency of 49.9 s<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json @p95_latency_ms:test:text sec1--> and 46.9 s<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json @p95_latency_ms:test:text sec1-->. Over the whole run, 27<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /silent_errors/test/silent int--> of 89<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /silent_errors/test/success_cases int--> `success` cases of Haiku 5.5 carry a wrong value (a silent error, 1<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /silent_errors/test/payment int--> in a payment value), against 14<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /silent_errors/test/silent int--> of 97<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /silent_errors/test/success_cases int--> for Sonnet 5.5 (0<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /silent_errors/test/payment int--> in a payment value).

The image-only rows are renderings of 5<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /headline/test/image/invoices int--> invoices, so they are a confound and not a second text row: Haiku 5.5 is correct on 6<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /headline/test/image/correct int--> of 40<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /headline/test/image/cases int--> image cases and Sonnet 5.5 on 23<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /headline/test/image/correct int--> of 40<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /headline/test/image/cases int-->, with overlapping intervals, and the rendering replaces recipient.name with a homologation notice. The supplementary row without recipient.name (D-51) reads 18<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /supplementary_rows/rows/test/image_without_recipient_name/correct int--> and 33<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /supplementary_rows/rows/test/image_without_recipient_name/correct int--> of 40<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /supplementary_rows/rows/test/image_without_recipient_name/cases int-->; it is read beside the primary row and is not a primary metric. The DANFE wrap hazard (D-47) is on 31<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json @hazard_cases:test:text int--> of 60<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json @row_cases:test:text int--> text cases, and Haiku 5.5 is correct on 29<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /render_hazards/test/any/correct int--> of 31<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /render_hazards/test/any/cases int--> of them against 27<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /render_hazards/test/none/correct int--> of 29<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /render_hazards/test/none/cases int--> without one, so the hazard does not explain its text failures.

The Sonnet 5.5 run is the second attempt at the test split: the first stopped on a provider workspace spend limit, not on the model, and no case that had an answer was asked again (D-61).

Published runs, each replayable keyless with `just replay <run>` and listed with its fixtures under `evals/fixtures`:

- Haiku 5.5, test: [`claude-haiku-5-5-test-20261129t163716z`](evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.md)
- Sonnet 5.5, test: [`claude-sonnet-5-5-test-20261129t181259z`](evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.md)
- Haiku 5.5, dev: [`claude-haiku-5-5-dev-20261129t032614z`](evals/reports/claude-haiku-5-5-dev-20261129t032614z/summary.md)
<!--figures:end-->

### Phase 7 published results

<!--figures:begin-->
Phase 7 re-ran the extraction pipeline with the barcode-first access key on the Haiku 5.5 `dev` split and, as the one further look at the held-out `test` split that D-52 pre-declared, on both models against their Phase 6 reports; it also ran the decision cases with the recipient guard on. The tables below are written by `carimbo-evals results` from the committed `summary.json` files and checked by `just py-check`. The key-source tables for the test split, the repair effect, the image-row discussion and the decision figures are in [`docs/RESULTS.md`](docs/RESULTS.md), and D-68 in [`docs/DECISIONS.md`](docs/DECISIONS.md) records the runs and their spend. Both comparisons are null results, reported as measured.

**Haiku 5.5, `test` text row, Phase 6 against Phase 7.**

<!--results:begin paired first=evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json second=evals/reports/claude-haiku-5-5-test-20261203t151033z/summary.json scope=test row=text-->
| row | cases | b | c | exact p | verdict |
|---|---|---|---|---|---|
| test text | 60 | 0 | 1 | 1 (about 1.0000) | inconclusive |

b: correct in the first run only; c: correct in the second run only; exact McNemar test, alpha 0.05.

This covers case sampling only, not run-to-run model variation.
<!--results:end-->

**Sonnet 5.5, `test` text row, Phase 6 against Phase 7.**

<!--results:begin paired first=evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json second=evals/reports/claude-sonnet-5-5-test-20261203t153815z/summary.json scope=test row=text-->
| row | cases | b | c | exact p | verdict |
|---|---|---|---|---|---|
| test text | 60 | 0 | 0 | 1 (about 1.0000) | no change |

b: correct in the first run only; c: correct in the second run only; exact McNemar test, alpha 0.05.

This covers case sampling only, not run-to-run model variation.
<!--results:end-->

**Haiku 5.5, `dev`: where the access key came from.**

<!--results:begin key_source source=evals/reports/claude-haiku-5-5-dev-20261203t123038z/summary.json scope=dev-->
| key source | cases | invoices | correct | rate | 95% CI |
|---|---|---|---|---|---|
| barcode_agreed | 38 | 30 | 29 | 76.3% | [58.7%, 88.0%] |
| model_fallback | 16 | 3 | 3 | 18.8% | [2.2%, 70.4%] |

Unassigned: 0 cases ran with the barcode on and have no key source.
The model's own key correct on 54 of 54 cases that carry one.
<!--results:end-->

`schema_valid_jsonschema` and `schema_valid_pydantic` grade the model's raw text, which the barcode substitution never edits (DECISIONS D-64), so a case that ends `success` after its key was substituted can show `schema_valid` false. The 16<!--fig evals/reports/claude-haiku-5-5-dev-20261203t123038z/summary.json /key_source/dev/rows/model_fallback/cases int--> `model_fallback` cases are those whose barcode was unreadable; they are their own row and rest on 3<!--fig evals/reports/claude-haiku-5-5-dev-20261203t123038z/summary.json /key_source/dev/rows/model_fallback/invoices int--> invoices.

On the text row, Haiku 5.5 is correct on 57<!--fig evals/reports/claude-haiku-5-5-test-20261203t151033z/summary.json /headline/test/text/correct int--> of 60<!--fig evals/reports/claude-haiku-5-5-test-20261203t151033z/summary.json /headline/test/text/cases int--> test cases with the barcode on, against 56<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /headline/test/text/correct int--> of 60<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /headline/test/text/cases int--> in Phase 6, and the exact paired test is **inconclusive** (`b = 0`, `c = 1`, exact `p = 1`). The one flipped case, nfe-0081, became correct on a new third attempt in a unit price the barcode does not touch, so it is model variation and not a barcode gain. Sonnet 5.5 is correct on 60<!--fig evals/reports/claude-sonnet-5-5-test-20261203t153815z/summary.json /headline/test/text/correct int--> of 60<!--fig evals/reports/claude-sonnet-5-5-test-20261203t153815z/summary.json /headline/test/text/cases int--> in both runs, and the verdict is **no change** (`b = 0`, `c = 0`, exact `p = 1`). Both verdicts cover case sampling only, not run-to-run model variation, and there are no replicates. The barcode shows in answered attempts, 130<!--fig evals/reports/claude-haiku-5-5-test-20261203t151033z/summary.json /attempts/total int--> against 132<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /attempts/total int--> for Haiku 5.5 and 141<!--fig evals/reports/claude-sonnet-5-5-test-20261203t153815z/summary.json /attempts/total int--> against 150<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /attempts/total int--> for Sonnet 5.5, which is a count of the runs and not a tested effect.

The image rows have no test: they are renderings of 5<!--fig evals/reports/claude-haiku-5-5-test-20261203t151033z/summary.json /headline/test/image/invoices int--> invoices and are not independent samples, so image-row evidence is `compare`'s descriptive lists only (D-67). Haiku 5.5 is correct on 6<!--fig evals/reports/claude-haiku-5-5-test-20261203t151033z/summary.json /headline/test/image/correct int--> of 40<!--fig evals/reports/claude-haiku-5-5-test-20261203t151033z/summary.json /headline/test/image/cases int--> image cases in both runs and Sonnet 5.5 on 23<!--fig evals/reports/claude-sonnet-5-5-test-20261203t153815z/summary.json /headline/test/image/correct int--> of 40<!--fig evals/reports/claude-sonnet-5-5-test-20261203t153815z/summary.json /headline/test/image/cases int--> in both, and the lists show no image case that improved or regressed.

On the repair budget, the first-pass view of the same Haiku 5.5 dev run (the first attempt graded like the final answer, which is what repair budget 0<!--unmeasured--> would have returned on those answers) is correct on 30<!--fig evals/reports/claude-haiku-5-5-dev-20261203t123038z/summary.json /repair_effect/dev/first_pass/correct int--> of 54<!--fig evals/reports/claude-haiku-5-5-dev-20261203t123038z/summary.json /repair_effect/dev/first_pass/cases int--> dev cases and the final answer on 32<!--fig evals/reports/claude-haiku-5-5-dev-20261203t123038z/summary.json /repair_effect/dev/final/correct int-->, with 2<!--fig evals/reports/claude-haiku-5-5-dev-20261203t123038z/summary.json /repair_effect/dev/repair_fixed int--> cases fixed and 1<!--fig evals/reports/claude-haiku-5-5-dev-20261203t123038z/summary.json /repair_effect/dev/repair_damaged_cases int--> damaged by repair (D-66). The optional literal repair-0 run is an independent sample, correct on 30<!--fig evals/reports/claude-haiku-5-5-dev-repair0-20261203t174116z/summary.json /headline/dev/pooled/correct int--> of 54<!--fig evals/reports/claude-haiku-5-5-dev-repair0-20261203t174116z/summary.json /headline/dev/pooled/cases int--> cases, and its comparison with the repair-2 dev run is inconclusive.

The decision run: on the eight decision cases Haiku 5.5 with the recipient guard is right on 8<!--fig evals/reports/decisions-claude-haiku-5-5-20261203t144003z/summary.json /accuracy/correct int--> of 8<!--fig evals/reports/decisions-claude-haiku-5-5-20261203t144003z/summary.json /accuracy/n int--> final decisions and the model alone on 8<!--fig evals/reports/decisions-claude-haiku-5-5-20261203t144003z/summary.json /model_accuracy/correct int--> of 8<!--fig evals/reports/decisions-claude-haiku-5-5-20261203t144003z/summary.json /model_accuracy/n int-->. The guard checked 2<!--fig evals/reports/decisions-claude-haiku-5-5-20261203t144003z/summary.json /recipient_guard/checked int--> model approvals and overrode 0<!--fig evals/reports/decisions-claude-haiku-5-5-20261203t144003z/summary.json /recipient_guard/overridden int-->. The model itself rejected dc-004, so the branch taken was "a model reject stands": the guard overrides approvals only (dc-004 is never approved, a model approve becomes reject, a model reject or escalate stands), and the live run does not show an override, which only the scripted end-to-end test and the golden responses show. The guard's limit: a recipient misread as exactly the buyer's id passes it.

Published Phase 7 runs, each replayable keyless with `just replay <run>` and listed with its fixtures under `evals/fixtures`:

- Haiku 5.5, dev, barcode on: [`claude-haiku-5-5-dev-20261203t123038z`](evals/reports/claude-haiku-5-5-dev-20261203t123038z/summary.md), the Phase 6 answers reused through the cache (D-64).
- Haiku 5.5, decision cases, recipient guard on: [`decisions-claude-haiku-5-5-20261203t144003z`](evals/reports/decisions-claude-haiku-5-5-20261203t144003z/summary.md) (D-65).
- Haiku 5.5, test, barcode on: [`claude-haiku-5-5-test-20261203t151033z`](evals/reports/claude-haiku-5-5-test-20261203t151033z/summary.md), the pre-declared look (D-67).
- Sonnet 5.5, test, barcode on: [`claude-sonnet-5-5-test-20261203t153815z`](evals/reports/claude-sonnet-5-5-test-20261203t153815z/summary.md), the pre-declared look (D-67).
- Haiku 5.5, dev, repair budget 0<!--unmeasured-->, an independent sample: [`claude-haiku-5-5-dev-repair0-20261203t174116z`](evals/reports/claude-haiku-5-5-dev-repair0-20261203t174116z/summary.md) (D-66).
<!--figures:end-->

### Before validators

Phase 1 ran the same three cases on the first, smaller target (prompt `extract-001`, dataset `skeleton-001`, 9 graded fields per case): 3 of 3 `success`, but access_key was wrong on case-001 and case-002 (8/9 each) and case-003 was 9/9. Cost US$0.0195. Phase 1 had no check-digit validation, so those two wrong keys were reported as `success`. This is not like-for-like with Phase 2 (different dataset version, target and prompt). Run: [`skeleton-20261008T001300Z`](evals/results/skeleton-20261008T001300Z/summary.md). Analysis: [`01-13-SUMMARY.md`](.planning/phases/01-walking-skeleton/01-13-SUMMARY.md).

### Spikes

- [`docs/spikes/01-llm-gateway.md`](docs/spikes/01-llm-gateway.md) (2026-10-07): the direct Anthropic SDK behind `ILlmGateway` was chosen because the `IChatClient` path is not lossless on usage decomposition or stop details (D-21). `thinking: disabled` and a non-default `temperature` return HTTP 400 on Sonnet 5.5. A cache write followed by a read was observed on Haiku 4.5 and Sonnet 5.5. Spend US$0.2551 across four runs of the tool. Its per-case field counts are not a model comparison.
- [`docs/spikes/02-schema-probe.md`](docs/spikes/02-schema-probe.md) (2026-10-08): the v2 model-facing schema was accepted unchanged (HTTP 200, schema-valid invoice, 0 pattern violations). A two-turn conversation with a cached PDF block read 6321 cache tokens on the repair turn. US$0.0151 for the recorded run, US$0.0526 across three runs ([`02-03-SUMMARY.md`](.planning/phases/02-validated-extraction/02-03-SUMMARY.md)).
- [`docs/spikes/03-agent-probe.md`](docs/spikes/03-agent-probe.md) (2026-10-22): both `claude-haiku-4-5` runs (dc-001 and dc-003) called all four tools before answering and returned a parsed decision through structured output (path `structured_output`), so the planned agent loop was kept (D-38); the thinking-block echo stayed unverified, because the step-1 answer of the `claude-sonnet-5-5` echo check carried no thinking block. Spend US$0.0287 against the US$0.10 cap.

### Spend

Phase 1: US$0.2788. Phase 2: US$0.2011 (probe US$0.0526 plus the two skeleton runs). Phase 3: US$0.0970 (the one seeding run; the replay spent nothing). Phase 3.1: US$0.0908 (the agent probe US$0.0287 plus the one live decision run US$0.0621; the replay spent nothing). Phase 4: US$0 (the dataset is generated offline and no model was called). Phase 5: US$2.3070 (the one live dev run: `run.json` `spent_usd` 2.30699480 against the US$2.50 cap, which stopped it at 51 of 54 dev cases; the replay's `spent_usd` is 0.00000000; the offline proofs and the tag freeze called no model). Each is under the US$5 phase cap. Every live run is capped at US$1.00 (US$0.25 for the schema probe, US$2.50 for the dev split).

Phase 6: US$8.10559960<!--unmeasured--> billed, against the one-time US$12 cap of D-50 (the US$5 per-phase rule stays for every other phase). The parts, each with its source: the Haiku 5.5 probe US$0.0378<!--unmeasured--> (the Spend section of [`docs/spikes/04-haiku-55-probe.md`](docs/spikes/04-haiku-55-probe.md)); the Haiku 5.5 dev run US$0.29505769<!--fig evals/reports/claude-haiku-5-5-dev-20261129t032614z/run.json /spent_usd usd8--> (`run.json` of [its published report](evals/reports/claude-haiku-5-5-dev-20261129t032614z/summary.md)); the Sonnet 5.5 check on ten dev cases US$0.63785890<!--unmeasured--> (an unpublished run, recorded in [`06-15-SUMMARY.md`](.planning/phases/06-gated-ci-and-results/06-15-SUMMARY.md)); the Haiku 5.5 test run US$0.50004651<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/run.json /spent_usd usd8--> (`run.json` of [its published report](evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.md)); and the Sonnet 5.5 test run US$6.63483650<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/run.json /notional_usd usd8-->, the notional cost in the `run.json` of [its published report](evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.md), which equals what its two attempts billed together (the second attempt's `spent_usd` is US$5.12896090<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/run.json /spent_usd usd8-->, because 27<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /cache/hits int--> of its answered attempts were served from the cache at no cost). By the recorded `spent_usd` convention the total is US$7.96697310<!--unmeasured-->. The US$0.13862650<!--unmeasured--> difference is one request of the first Sonnet attempt that reached the model and was billed, while its case ended as an infrastructure failure, which the runner did not count in the runs that were measured; the runner counts such an attempt from now on, and the published runs are not recomputed (D-61, D-62). Marked figures come from plan summaries and the probe document, not from a committed run file, so no anchor can check them. The replays cost US$0. The Anthropic Console figure of the workspace was not used to settle the two totals. After verification, UAT dispatched the live tier twice from `main` on its dedicated workspace key: run 46321129041, capped at US$0.01, stopped before its first model call and spent US$0, and run 46321908752, capped at US$0.25, spent US$0.10776439<!--unmeasured--> on the 20 CI-subset dev cases (its `run.json` is in that run's `live-run` artifact on GitHub, not committed). With it the phase billed US$8.21336399<!--unmeasured-->, within the US$12 cap.

Phase 7: US$0.69386321<!--unmeasured--> billed, against the US$5 per-phase cap (D-68): the sum of the five paid steps, each read from the `run.json` of its published report. The dev re-run with the barcode on spent nothing (its `run.json` `spent_usd` is zero and its notional cost is US$0.29505769<!--fig evals/reports/claude-haiku-5-5-dev-20261203t123038z/run.json /notional_usd usd8-->, all of it served from the Phase 6 cache), the decision run US$0.00822860<!--fig evals/reports/decisions-claude-haiku-5-5-20261203t144003z/run.json /spent_usd usd8-->, the Haiku 5.5 test look US$0.01543561<!--fig evals/reports/claude-haiku-5-5-test-20261203t151033z/run.json /spent_usd usd8-->, the Sonnet 5.5 test look US$0.45110010<!--fig evals/reports/claude-sonnet-5-5-test-20261203t153815z/run.json /spent_usd usd8--> and the optional repair-0 dev run US$0.21909890<!--fig evals/reports/claude-haiku-5-5-dev-repair0-20261203t174116z/run.json /spent_usd usd8-->. A first attempt at the decision run stopped at its cost cap before its first case and spent nothing, because `just decisions` did not forward the approved reserve (fixed in plan 07-11); that attempt is not published. The provider workspace limit and month-to-date spend were not stated at any approval, so no workspace figure is cited. The replays cost US$0.

Phase 8: US$0 (no model was called; every check ran offline or from the replay fixtures).

Phase 9: US$0 (no model was called; the generator and every check ran offline).

Phase 10: US$0 (no model was called; every check ran offline or replayed committed fixtures).

Phase 11: US$0 (no model was called; every check ran offline or replayed committed fixtures).

### Verification and UAT

- Phase 11: verification passed, 4/4 must-have truths verified, with DEBT-15, DEBT-17 and DEBT-18 accounted for ([`11-VERIFICATION.md`](.planning/phases/11-agent-findings-and-closeout/11-VERIFICATION.md)). The 18 Phase 3.1 info findings are fixed and its ledger reads open 0 of 29; all five carried-over ledgers read open 0 and all 16 carried-over todos are completed. `just check`, `just replay-all` (8 runs, 0 mismatches) and `just replay-gate` (20 of 20 cases) passed on the final tree, the frozen paths and `docs/spikes` equal `v1.0`, and no `live-eval.yml` run was created after the `v1.0` tag. The code review ([`11-REVIEW.md`](.planning/phases/11-agent-findings-and-closeout/11-REVIEW.md)) found 0 critical issues, 4 warnings and 2 info findings on the Phase 11 code ([`11-REVIEW-DISPOSITION.md`](.planning/phases/11-agent-findings-and-closeout/11-REVIEW-DISPOSITION.md)). The Nyquist map is validated, 25 tasks with no gaps ([`11-VALIDATION.md`](.planning/phases/11-agent-findings-and-closeout/11-VALIDATION.md)), and all 27 threats in the register are closed ([`11-SECURITY.md`](.planning/phases/11-agent-findings-and-closeout/11-SECURITY.md)).
- Phase 10: verification passed, 5/5 must-have truths verified, with DEBT-08 to DEBT-12 and DEBT-14 accounted for ([`10-VERIFICATION.md`](.planning/phases/10-pipeline-findings/10-VERIFICATION.md)). The criterion that a may-be-billed failure "charges the reserve" is read through D-04: such a failure is charged `max(reserve_usd, largest)`, of which the reserve is the floor (D-71). `just check`, `just replay-all` (8 runs, 0 mismatches) and `just replay-gate` (20 of 20 cases) passed on the final tree, and the frozen paths equal `v1.0`. The code review ([`10-REVIEW.md`](.planning/phases/10-pipeline-findings/10-REVIEW.md)) found 0 critical issues, 2 warnings and 5 info findings over two rounds, all 7 fixed: round 1 found 2 warnings and 2 info findings (fix report in commit `00cb82f`): WR-01 (a run started without `--cases` recorded an absolute `cases_dir` in `run.json`; it is now relative to the repository root), WR-02 (the three `ci.yml` jobs had no `timeout-minutes`; each now has 30), IN-01 (the reported spent plus assumed total can exceed the cap the running total was checked against; the `--max-cost-usd` help and the Reserve bullet above now say so, and `run.json` is unchanged) and IN-02 (the never-sent rule was unit-tested for one of its four connection errors; all four are now tested, with the errors that must not count as unbilled and a refused-then-timeout sequence); round 2 found 3 info findings: IN-03 (this bullet cited the round-1 counts of `10-REVIEW.md`, which each round overwrites; it now names the rounds), IN-04 (the decision spec's repository-relative `cases_dir` had no test; one now pins `data/decision`) and IN-05 (the never-sent negative theory covered 4 of the other 8 `HttpRequestError` values and one case duplicated another test; it now covers every value outside the handler's list, and the `--max-cost-usd` help and the Reserve bullet also name the in-flight overshoot) ([`10-REVIEW-FIX.md`](.planning/phases/10-pipeline-findings/10-REVIEW-FIX.md) reports round 2 only, [`10-REVIEW-DISPOSITION.md`](.planning/phases/10-pipeline-findings/10-REVIEW-DISPOSITION.md), open 0). The Nyquist map is validated, 22 tasks with no gaps ([`10-VALIDATION.md`](.planning/phases/10-pipeline-findings/10-VALIDATION.md)), and all 36 threats in the register are closed ([`10-SECURITY.md`](.planning/phases/10-pipeline-findings/10-SECURITY.md)).
- Phase 9: verification passed, 6/6 must-have truths verified (the 5 ROADMAP success criteria plus the gap-closure truth of plan 09-07), with DEBT-05 to DEBT-07 and DEBT-16 accounted for, re-verified after the gap-closure plan 09-07 ([`09-VERIFICATION.md`](.planning/phases/09-generator-findings/09-VERIFICATION.md)). UAT is complete: the first round read the README Phase 9 section and D-70 and found one issue, G-09-1: "twin renderings" counted 8 rendering and severity slices that the manifest's `rendering` field spreads over 5 values, and the Phase 4 bullet below called IN-06 and IN-07 fixed while the Phase 9 section and D-70 close them by notes. Plan 09-07 corrected both without moving a figure, and the re-test round passed 1 of 1 ([`09-UAT.md`](.planning/phases/09-generator-findings/09-UAT.md)). `just datagen-check` and `just dataset-check` regenerate `data/skeleton` and `data/dataset` byte for byte, the frozen paths equal `v1.0`, and `just replay-gate` matched 20 of 20 cases. The code review ([`09-REVIEW.md`](.planning/phases/09-generator-findings/09-REVIEW.md)) found 0 critical issues, 2 warnings and 6 info findings over three rounds, all 8 fixed: round 1 found 1 warning and 3 info findings, round 2 found 1 info finding, round 3 found 1 warning and 2 info findings. Plan 09-07 fixed IN-01 and IN-02; the fix reports fixed WR-01 (the recipient guard now also refuses a name ending in ` -`), IN-03 and IN-04, then WR-02 (it also refuses a name starting with `- `), IN-05 and IN-06 ([`09-REVIEW-FIX.md`](.planning/phases/09-generator-findings/09-REVIEW-FIX.md), [`09-REVIEW-DISPOSITION.md`](.planning/phases/09-generator-findings/09-REVIEW-DISPOSITION.md), open 0). The Nyquist map is validated, 14 tasks with no gaps ([`09-VALIDATION.md`](.planning/phases/09-generator-findings/09-VALIDATION.md)), and all 20 threats in the register are closed ([`09-SECURITY.md`](.planning/phases/09-generator-findings/09-SECURITY.md)).
- Phase 8: verification passed, 5/5 ROADMAP success criteria verified, with DEBT-01 to DEBT-04 and DEBT-13 accounted for, re-verified after the gap-closure plan 08-10 ([`08-VERIFICATION.md`](.planning/phases/08-grader-and-test-findings/08-VERIFICATION.md)). UAT is complete: the first round read the README Phase 8 section and found one issue, G-08-1: its opening sentence claimed parity with .NET without naming the decimal-range difference. Plan 08-10 rewrote that sentence, and the re-test round passed 2 of 2 ([`08-UAT.md`](.planning/phases/08-grader-and-test-findings/08-UAT.md)). The regrade of all 14 published extraction runs ended `regrade: runs=14 cases=682 published_diff=3 old_diff=0`; the three differences are the Phase 1 run `skeleton-20261008T001300Z`, which the pre-phase grader reproduces, recorded as pre-existing by the human (D-03, D-69), and `just replay-gate` and `just replay-all` matched. The code review ([`08-REVIEW.md`](.planning/phases/08-grader-and-test-findings/08-REVIEW.md)) found 0 critical issues, 3 warnings and 8 info findings over three rounds, all 11 fixed: round 1 found 2 warnings and 4 info findings, all six fixed, round 2 found 1 warning and 3 info findings, all four fixed, and round 3 found 1 info finding, fixed ([`08-REVIEW-FIX.md`](.planning/phases/08-grader-and-test-findings/08-REVIEW-FIX.md), [`08-REVIEW-DISPOSITION.md`](.planning/phases/08-grader-and-test-findings/08-REVIEW-DISPOSITION.md)). The Nyquist map is validated, 22 tasks with no gaps ([`08-VALIDATION.md`](.planning/phases/08-grader-and-test-findings/08-VALIDATION.md)), and all 23 threats in the register are closed ([`08-SECURITY.md`](.planning/phases/08-grader-and-test-findings/08-SECURITY.md)).
- Phase 7: verification passed, 5/5 ROADMAP success criteria verified, with DGEN-01, AGT-07 and MEAS-01 accounted for ([`07-VERIFICATION.md`](.planning/phases/07-deterministic-checks/07-VERIFICATION.md)). The code review ([`07-REVIEW.md`](.planning/phases/07-deterministic-checks/07-REVIEW.md)) found 0 critical issues, 5 warnings and 8 info findings over three rounds, and all 13 were fixed: round 1 found 3 warnings and 5 info findings (fix reports in commits `ca919ba` and `e21701e`), round 2 found 1 warning and 3 info findings (`ecbfc97`) and round 3 found 1 warning. [`07-REVIEW-FIX.md`](.planning/phases/07-deterministic-checks/07-REVIEW-FIX.md) reports only round 3, and [`07-REVIEW-DISPOSITION.md`](.planning/phases/07-deterministic-checks/07-REVIEW-DISPOSITION.md) lists 9 rows rather than 13, because round 2 reused four round-1 ids; the other fix reports are in the git history. None of them undermines a success criterion. The Nyquist map is validated, 43 tasks with no gaps ([`07-VALIDATION.md`](.planning/phases/07-deterministic-checks/07-VALIDATION.md)), and all 49 threats in the register are closed, 3 of them as accepted risks ([`07-SECURITY.md`](.planning/phases/07-deterministic-checks/07-SECURITY.md)). CI (dotnet, python and contract) was green on the phase branch before verification.
- Phase 6: verification passed, 4/4 ROADMAP success criteria verified, with EVAL-09, CI-02 to CI-04, RES-01 and RES-02 accounted for, re-verified after the code review fixes ([`06-VERIFICATION.md`](.planning/phases/06-gated-ci-and-results/06-VERIFICATION.md)). The code review ([`06-REVIEW.md`](.planning/phases/06-gated-ci-and-results/06-REVIEW.md)) found 0 critical issues, 6 warnings and 3 info findings over two rounds, and all 9 were fixed ([`06-REVIEW-FIX.md`](.planning/phases/06-gated-ci-and-results/06-REVIEW-FIX.md), [`06-REVIEW-DISPOSITION.md`](.planning/phases/06-gated-ci-and-results/06-REVIEW-DISPOSITION.md)). UAT is complete, 3 of 3 passed ([`06-UAT.md`](.planning/phases/06-gated-ci-and-results/06-UAT.md)): the first CI run of the phase pull request (run 46319733360) was green on all three jobs, and its `just replay-gate` step read no provider key and ended `gate: OK: 20 cases equal gate-baseline-1`; the `Live eval` dispatch capped at US$0.01 (run 46321129041) stopped at its budget with exit 3 and an INCOMPLETE job summary, spending nothing; and the dispatch capped at US$0.25 (run 46321908752) completed the 20 CI-subset dev cases and compared them with the published Haiku 5.5 dev run (the exact McNemar test on the 12 text-layer cases: no change). All 59 threats in the register are closed, 2 of them as accepted risks ([`06-SECURITY.md`](.planning/phases/06-gated-ci-and-results/06-SECURITY.md)).
- Phase 5: verification passed, 4/4 ROADMAP success criteria verified at the fixed code, with EVAL-03 to EVAL-08 accounted for ([`05-VERIFICATION.md`](.planning/phases/05-comparable-measurement/05-VERIFICATION.md)). The code review ([`05-REVIEW.md`](.planning/phases/05-comparable-measurement/05-REVIEW.md)) found 1 critical issue, 4 warnings and 8 info findings. The critical issue (a killed run, or one resumed on a narrower selection, could grade as complete), all 4 warnings and 7 of the info findings were fixed ([`05-REVIEW-FIX.md`](.planning/phases/05-comparable-measurement/05-REVIEW-FIX.md)). The eighth, IN-07, is an observation about the frozen tag list and was skipped by choice ([`05-REVIEW-DISPOSITION.md`](.planning/phases/05-comparable-measurement/05-REVIEW-DISPOSITION.md)). A run with a missing or damaged `run.json` now grades as incomplete, and `carimbo-evals run` refuses `test` cases without `--allow-test-split`, a flag no recipe passes (D-49). After the fixes, both published dev runs regrade to the same grades, rates and intervals: only `graded_at`, the two primary-metric pointers, a `cache_miss` count on the replay and the wording of two summary lines differ. All 30 threats in the register are closed, 2 of them as accepted risks ([`05-SECURITY.md`](.planning/phases/05-comparable-measurement/05-SECURITY.md)).
- Phase 4: verification passed with 4/5 must-have truths verified automatically, re-verified after the gap-closure plans 04-10 to 04-12 ([`04-VERIFICATION.md`](.planning/phases/04-synthetic-dataset/04-VERIFICATION.md)). The fifth (severe renderings are hard but still human-readable) is a visual judgement and was settled by UAT. UAT is complete: the first round ran 3 tests, 1 passed (renderer fidelity against a reference DANFE) and 2 issues were found. G-04-1: at sigma 2.4 the severe blur turned small item-table digits into misreads (code D00137 read as D00132, NCM 39191010 as 39198890). G-04-2: the twin PDF bytes depended on `SOURCE_DATE_EPOCH`, so CI run 40915848246 failed two twin determinism tests on ubuntu-latest. Plan 04-11 lowered the severe blur to sigma 1.8 and plan 04-10 pinned the twin PDF date in code (D-41), and the re-test round passed 2 of 2: read cold at native 220 DPI, every item code, NCM and quantity of the blur-severe twins nfe-0095 and nfe-0127, and the access key of nfe-0127, matched the XML, and CI run 40950655793 was green on ubuntu-latest without `SOURCE_DATE_EPOCH` (`just py-check` 2810 tests passed, `just dataset-check` in 63 s) ([`04-UAT.md`](.planning/phases/04-synthetic-dataset/04-UAT.md)). The code review ([`04-REVIEW.md`](.planning/phases/04-synthetic-dataset/04-REVIEW.md)) found 0 critical issues, 4 warnings and 8 info findings. WR-01 (quick task 261203-upp, commit 21c4a29), WR-02 (Phase 8), and WR-03, WR-04, IN-01 to IN-03, IN-05 and IN-08 (Phase 9) are fixed, IN-06 and IN-07 are closed by notes in D-70, IN-04 is closed won't-fix (D-70), and the ledger in [`04-REVIEW-DISPOSITION.md`](.planning/phases/04-synthetic-dataset/04-REVIEW-DISPOSITION.md) reads open 0. IN-07 noted that the severe blur level rests on one reader, who transcribed the mild blur just as correctly, so the contrast between mild and severe blur is thin; it is now documented against the published blur slices in D-70.
- Phase 3.1: verification passed, 5/5 must-haves verified ([`03.1-VERIFICATION.md`](.planning/phases/03.1-thin-agent-slice/03.1-VERIFICATION.md)). It records two documented limitations: the dc-004 miss described above, and the live echo of thinking blocks in a tool conversation, which is unverified (D-38) because no live step-1 answer has carried a thinking block yet. The echo is pinned only offline, by the adapter tests and cache v2 entries, and the default `claude-haiku-4-5` does not think. The code review ([`03.1-REVIEW.md`](.planning/phases/03.1-thin-agent-slice/03.1-REVIEW.md)) found 0 critical issues, 11 warnings and 18 info findings. All 11 warnings were fixed ([`03.1-REVIEW-FIX.md`](.planning/phases/03.1-thin-agent-slice/03.1-REVIEW-FIX.md)), and the 18 info findings were settled in Phase 11 (D-72), so its ledger ([`03.1-REVIEW-DISPOSITION.md`](.planning/phases/03.1-thin-agent-slice/03.1-REVIEW-DISPOSITION.md)) reads open 0.
- Phase 3: verification passed, 7/7 must-have truths verified, re-verified after the gap-closure plan 03-11 and the UAT ([`03-VERIFICATION.md`](.planning/phases/03-replayable-runs/03-VERIFICATION.md)). UAT is complete: the first round ran 5 tests, 3 passed and 2 issues were found. G-03-1: in Jaeger, repair-call spans could not be told apart from the initial extraction call. G-03-2: the README's response-cache key list did not match the key. Plan 03-11 closed both, and the re-test round passed 2 of 2 ([`03-UAT.md`](.planning/phases/03-replayable-runs/03-UAT.md)). After Phase 10 its review ledger ([`03-REVIEW-DISPOSITION.md`](.planning/phases/03-replayable-runs/03-REVIEW-DISPOSITION.md)) reads open 0.
- Phase 2: verification passed, 5/5 ROADMAP success criteria, re-verified after the UAT gap-closure plan 02-13 ([`02-VERIFICATION.md`](.planning/phases/02-validated-extraction/02-VERIFICATION.md)). UAT ran 56 checks: 54 passed and 2 issues were found. G-02-1: the mapping doc pointed `recipient.name` at a box that prints the homologation notice. G-02-2: prompt `extract-002` used three totals labels and a column header that differ from the printed DANFE. Plan 02-13 closed both and introduced prompt `extract-003` ([`02-UAT.md`](.planning/phases/02-validated-extraction/02-UAT.md)).
- Phase 1: verification passed with 4/5 criteria verified automatically ([`01-VERIFICATION.md`](.planning/phases/01-walking-skeleton/01-VERIFICATION.md)). The fifth (fresh clone, non-Nix path, both agent runtimes, CI on the first PR) was confirmed by UAT, 3 of 3 passed. After Phase 10 its review ledger ([`01-REVIEW-DISPOSITION.md`](.planning/phases/01-walking-skeleton/01-REVIEW-DISPOSITION.md)) reads open 0.
- Phase 2 review warnings WR-04 and WR-05 are fixed in Phase 10, WR-01 (Phase 8), WR-02 (Phase 9), WR-03 and WR-06 are fixed, and the ledger in [`02-REVIEW-DISPOSITION.md`](.planning/phases/02-validated-extraction/02-REVIEW-DISPOSITION.md) reads open 0, and its info findings IN-01 to IN-08 were settled in Phase 8. An export recipient's UF `EX` is still flagged `UF_UNKNOWN`: the first Phase 2 review reported it as WR-02, and the 02-13 re-review reused that id for another finding.

### Not measured yet

- Whether Anthropic bills a 529 or a 5xx response from the Messages API is not documented: the nine documentation pages checked on 2026-12-14 are silent on it (D-71). Such failures stay charged the reserve, so the true cost of an overloaded provider is not measured; only a call that provably never reached the provider, or got a 4xx other than 408 and 499, is counted as US$0, and the free-4xx rule is a reasoned decision, not a documented one.
- The recipient-name rule of `extract-003` would cut short a real legal name that contains ` - `; the synthetic dataset never holds one, because the generator refuses it, so that failure is not measured ([`docs/DANFE-MAPPING.md`](docs/DANFE-MAPPING.md), D-70).
- The grader and the .NET extractor still differ on an amount beyond the .NET `decimal` range: the money pattern has no length bound, so the grader calls it schema-valid and .NET calls it `schema_invalid`. Bounding the pattern would change the committed schemas and every recorded cache key, so it is stated and not fixed (D-69).
- The Phase 6 results are one run per model: Haiku 5.5 and Sonnet 5.5 at effort medium, on the 100 `test` cases, and the Phase 7 runs are one run each too. There are no replicates and no noise floor (MEAS-02), so the paired test and `compare` cover case sampling only, not run-to-run model variation. The earlier results above used `claude-haiku-4-5` and older prompts, so they are not like for like with these.
- The three skeleton cases are one run per configuration on one model: they give no accuracy estimate. The Phase 5 dev figures are dev figures from an incomplete run of one model.
- The two-model table, the cost per correct invoice and the PR gate on regressions now exist (Phase 6). The gate is an exact baseline over 20 dev cases and checks the code, not the model: it replays recorded answers. The live tier reports scores against the published Haiku 5.5 dev run and never fails on them.
- The `test` split has been looked at twice per model, once in Phase 6 and once in Phase 7 (D-52, D-67), and no further look is declared. Neither look is a tuning input, and the Phase 7 look showed no gain for either model: a null result is reported as measured.
- The image rows of both splits rest on a few invoices (3 on dev, 5 on `test`) and on a rendering that replaces recipient.name with a homologation notice, so they are a confound next to the text rows, not a second text row. Several of the 19 tags still have no real occurrence in either `test` run.
- The barcode access key and the recipient guard now exist (Phase 7) and are measured, with null results on the held-out split. The model-fallback cases, where the barcode was unreadable, keep the model's key and are reported as their own row. The guard's limit stands: a recipient misread as exactly the buyer's id passes it. The live decision run did not exercise the guard's override, because the model rejected dc-004 itself; the override is shown only by the scripted end-to-end test and the golden responses. The earlier results sections above were measured before these checks existed.
- Sonnet 5.5 has a ten-case dev cost check (unpublished) and the `test` run, and no full dev run. Haiku 4.5 has no `test` run.
- The figures of the older results sections (Phases 1 to 5) are not checked by the every-number lint, which covers `docs/RESULTS.md` and the Phase 6 region only (D-56); the links of those sections to `evals/results` are checked.
- Whether repair improves accuracy is only partly answered (MEAS-01). On the Haiku 5.5 dev run of Phase 7 the first-pass view differs from the final answer by two cases (see Phase 7 published results), a descriptive count on one model and one run, not a tested effect, and the independent repair-0 run is inconclusive. Before Phase 7, on the Haiku 4.5 dev run, 4 cases reached `success` after a repair attempt, 3 of them fully correct, while 35 cases used all three attempts and stayed `validation_failed`, with no run without repair to compare with.
- Decisions: eight cases and one live run per model (`claude-haiku-4-5` in Phase 3.1, `claude-haiku-5-5` with the recipient guard in Phase 7). No decision evals at scale, no replicates, no LLM-as-judge for the reasons, and no second model family on the agent.


## Quick start without Nix

You need three tools. Nothing else is installed globally.

- The .NET SDK that `global.json` pins (10.0.100, or a later 10.0 feature band).
- [uv](https://docs.astral.sh/uv/) 0.8.17 or newer. It provisions Python 3.12 and the locked ruff, pyright and pytest.
- [just](https://github.com/casey/just). If you do not want to install it, `uv tool run --from rust-just just` runs it.

Then, from the repo root:

```sh
just check
```

`just check` runs every offline gate: both stacks, the contract chain (JSON Schema and generated Pydantic models), byte identity of the synthetic dataset, the end-to-end test against a scripted model, the docs check and the secrets check. It needs no API key and no network beyond the package registries.

The pyright package on PyPI is a wrapper around the Node tool and fetches a Node runtime on first use when none is installed. That is expected on a fresh machine.

A minimal Linux image also lacks two system libraries: the ICU library (a .NET runtime prerequisite; the UAT image needed `libicu74`) and `libatomic1` (for the Node runtime that pyright downloads). Desktop distributions and GitHub runners ship both.

CI runs this same path (the same recipes, on a clean Ubuntu runner without Nix) on every pull request.

## With Nix

On NixOS or any machine with [devenv](https://devenv.sh):

```sh
devenv shell
just check
```

or one-shot: `devenv shell -- just dotnet-check py-check`. The shell provides the .NET 10 SDK, uv, just, Python 3.12, Node (for pyright), git, curl and the secretspec CLI. It runs no services, and ruff and pyright still come from the uv lock, not from nixpkgs.

## Commands

| Command | What it does |
|---------|--------------|
| `just dotnet-check` | Build with warnings as errors, verify formatting, run the xUnit v3 tests |
| `just py-check` | `uv sync --locked`, ruff check and format check, pyright, pytest |
| `just schema` | Export `schema/*.json` from the .NET Domain, then regenerate the Pydantic models |
| `just schema-check` | Regenerate, then fail if the committed schema or models differ |
| `just datagen` | Regenerate the seeded synthetic dataset in `data/skeleton` |
| `just datagen-check` | Fail unless a regeneration is byte-identical to the committed dataset |
| `just dataset` | Regenerate the Phase 4 dataset in `data/dataset` from the quota table and the seed |
| `just dataset-check` | Fail unless a regeneration is byte-identical to `data/dataset` (Linux x64) |
| `just decision-cases` | Regenerate `data/decision`, the eight decision cases, from the skeleton cases and the specs in `dotnet/tools/DecisionCases` |
| `just decision-cases-check` | Fail unless a regeneration is byte-identical to `data/decision` |
| `just golden` | Regenerate the golden eval and decision responses from the .NET tests; the compare-mode test fails `just dotnet-check` when they are stale |
| `just e2e` | Committed cases over real HTTP to a graded summary, against a scripted model |
| `just docs-check` | Fail unless decision records D-18 to D-72, the gateway spike recommendation and the schema-probe and agent-probe results exist |
| `just secrets-check` | Fail when a tracked file holds a provider-key-shaped string |
| `just check` | All of the above, offline |
| `just skeleton` | Live: extract the three skeleton cases with Claude and grade them (paid, capped at US$1.00 per run) |
| `just skeleton 1.00 0` | Same with repair disabled (`Extraction:MaxRepairs` 0); the default budget is 2 |
| `just skeleton 1.00 2 read_only` | Replay the last recorded skeleton answers from `.cache/llm`: zero model calls, US$0 incurred |
| `just decisions` | Live: decide the eight decision cases with Claude through the agent loop and grade them (paid, capped at US$1.00 per run; starts the Tools host and the Api; the optional third argument is the model id sent with every request, the optional fourth the reserve in US$, default 0.25) |
| `just decisions 0.20 read_write claude-haiku-5-5 0.03` | Live with a small cap: the runner dispatches a case only while spent + assumed + reserve is within the cap, so a cap below 0.25 needs a smaller reserve; a reserve above the cap is refused before anything starts |
| `just decisions 1.00 read_only` | Replay the last recorded decision answers from `.cache/llm`: zero model calls, US$0 incurred |
| `CARIMBO_REPLAY_CACHE_DIR=evals/fixtures/NAME just decisions 1.00 read_only MODEL` | Replay a published decision run's fixtures through the recipe, keyless, with the model it was recorded with |
| `just dev-split` | Live: extract the 54 `dev` cases of `data/dataset` with Claude and grade them (paid, capped at US$2.50 per run; this recipe only) |
| `just dev-split 2.50 read_only` | Replay the last recorded dev-split answers from `.cache/llm`: zero model calls, US$0 incurred |
| `just agent-probe` | Live: probe tools plus structured output on the agent conversation (paid, capped at US$0.10, rewrites `docs/spikes/03-agent-probe.md`) |
| `just model-probe` | Live: probe `claude-haiku-5-5` on PDF plus structured output at several efforts (paid, capped at US$0.25, rewrites `docs/spikes/04-haiku-55-probe.md`) |
| `just eval-run MODEL EFFORT MAX_COST RESERVE [flags]` | Live: run `data/dataset` with the typed model, effort, cost cap and reserve, then grade (paid; the Phase 6 runs, each capped within the US$12 Phase 6 total) |
| `just live-ci` | Live: the manually dispatched live tier, 20 CI-subset `dev` cases with the cache off (paid, capped at US$0.25 per run; GitHub runs it as the `Live eval` workflow in the `live-eval` environment; it reports scores against the published Haiku 5.5 dev run and never fails on them) |
| `just replay REPORT` | Keyless: replay the published run `evals/reports/REPORT` from its fixtures in `evals/fixtures/REPORT`, then check that its scores equal the published ones; no provider key is read. A decision report is replayed over `data/decision` and also starts the Tools host behind the Api |
| `just count-misses REPORT` | Keyless: re-send the graded cases of `evals/reports/REPORT` with the access-key barcode on and `read_only` to the replay-mode Api and print one line of counts (cases, cases with a cache miss, first-miss attempt counts, new attempts at most); it prints no grade or case id and writes nothing under `evals/` |
| `just replay-all` | Keyless: replay every published run under `evals/reports`, one result line per run and a final count; non-zero if any run did not match |
| `just replay-gate` | The CI gate, keyless: replay the CI subset from the fixtures `evals/gate/ci-subset.json` names and fail unless every counted score equals that baseline (a cache miss, an incomplete replay or an improvement fails too; there is no waiver) |
| `just replay-gate update` | Rewrite the baseline's metrics from that replay after an intended change; commit the file in the same pull request |
| `just spike-live` | Live: re-run the LLM gateway spike (paid, rewrites `docs/spikes/01-llm-gateway.md`) |
| `just schema-probe` | Live: probe the v2 schema and a cached two-turn conversation (paid, rewrites `docs/spikes/02-schema-probe.md`) |

The grading and comparison commands behind these recipes are `carimbo-evals run`, `grade` (with `--out` to regrade into a new directory) and `compare --first A --second B`, run from the repo root through `uv run --project python`. `compare` reads two `summary.json` files, exits 0 when it ran and 2 when it refuses (a different dataset manifest, grader version or tolerance, or a decision summary). `publish` copies a graded run and its cache entries into `evals/reports` and `evals/fixtures`, `replay` replays a published run on a replay-only Api, and `results --write PATH` and `results --check PATH` render and check the tables and figures of `docs/RESULTS.md` and this file.

## Trace viewer

```sh
docker compose up -d
```

starts Jaeger v2 from `compose.yaml` (pinned image tag). The UI is at http://localhost:16686 and the OTLP gRPC receiver at `127.0.0.1:4317`. Every port is bound to loopback only, because the UI has no authentication. Storage is in memory: `docker compose down` stops the viewer and drops every trace.

To send spans from a skeleton run, point the exporter at that receiver: `OTEL_EXPORTER_OTLP_ENDPOINT=http://127.0.0.1:4317 just skeleton`, or set `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` to name a traces-specific destination (the traces variable wins when both are set, and the startup line names the variable it used). The Api exports nothing when neither variable is set. To look a case up, take its `trace_id` from `evals/runs/<run>/cases.jsonl` or `summary.md` and open `http://localhost:16686/trace/<trace_id>`. Each model call is one `chat <model>` span carrying the model, the token counts and `carimbo.llm.cost_usd`, and never the prompt, the answer or the document content. The first call of a case carries `carimbo.llm.prompt_version` (the extraction prompt) and each repair call also carries `carimbo.llm.repair_prompt_version` (`repair-001`), the version that call's `attempts[].prompt_version` reports.

devenv does not provide Docker. Any Docker engine with compose v2 works, and it is needed for this step only: nothing in `just check` needs Docker.

## Secrets and live calls

The provider key is optional. Without it, `just check` runs everything against the fake model client, and `just replay REPORT`, `just replay-all` and `just replay-gate` replay committed fixtures without ever reading a key, and neither do the `read_only` modes of `just skeleton`, `just decisions` and `just dev-split` (replay-only Api, both key variables unset, even when one is exported). The live recipes (`just skeleton`, `just decisions`, `just dev-split`, `just eval-run`, `just live-ci`, `just spike-live`, `just schema-probe`, `just agent-probe`, `just model-probe`) exit 2 without calling the model when no key is available, with that `read_only` exception.

**Without secretspec (any reviewer).** Export `CARIMBO_ANTHROPIC_API_KEY` in the shell that runs just. To keep the value out of your shell history:

```sh
read -rs CARIMBO_ANTHROPIC_API_KEY
export CARIMBO_ANTHROPIC_API_KEY
```

`ANTHROPIC_API_KEY` works as a fallback. carimbo prefers its own name because Claude Code uses `ANTHROPIC_API_KEY` for its own authentication.

**With secretspec (optional; the author's dev setup).** [secretspec](https://secretspec.dev) keeps the key in the OS keyring instead of your shell. The repo's `secretspec.toml` declares the key as optional.

1. Run `secretspec config global init` once per machine and pick a provider such as the OS keyring. The `development` profile that init selects is already declared in `secretspec.toml`.
2. Run `secretspec set CARIMBO_ANTHROPIC_API_KEY` without `--profile` and paste the value at the prompt. Never pass the value as an argument.
3. Run `just skeleton`, `just decisions`, `just dev-split`, `just spike-live`, `just schema-probe` or `just agent-probe` directly. When the variable is not exported they call `secretspec run` themselves. Or launch the agent session as `secretspec run -- claude --continue` (or `secretspec run -- opencode`). A session sees only the variables present when it was launched, so restart it after setting the key.

An agent that calls secretspec itself must pass `--reason` or set `SECRETSPEC_REASON`; the recipes already set one. If secretspec is installed but not configured for this repo, exporting the variable bypasses it.

`just skeleton` costs at most US$1.00 per run (the runner stops at the cap). Its second argument is the repair budget (default 2); `just skeleton 1.00 0` runs without repair. Its third argument is the cache mode. In Development the Api caches eval requests by default at `.cache/llm` (D-27, git-ignored), so repeating `just skeleton` with the same settings is answered from the cache. `just skeleton 1.00 2 read_only` replays the last recorded answers with zero model calls and needs no provider key (the Api runs in replay-only mode with both key variables unset; `CARIMBO_REPLAY_CACHE_DIR` names another directory to replay, for `read_only` only), `just skeleton 1.00 2 refresh` calls the model again and records the new answers, and `just skeleton 1.00 2 off` bypasses the cache for that run (a per-request override, so it works while the host cache stays on). Read the result in `evals/runs/<run>/summary.md`; that directory is git-ignored, and a run worth keeping is copied verbatim to `evals/results/<run>/`.

`just decisions` costs at most US$1.00 per run (the runner stops at the cap). It starts the Tools host (`127.0.0.1:5090`) and the Api (`127.0.0.1:5080`), runs the eight decision cases and grades them. Its second argument is the cache mode, with the same meaning as for `just skeleton`: `just decisions 1.00 read_only` replays the last recorded answers with zero model calls (the Tools host still runs, because tool definitions and results are part of the cache key; no provider key is needed, the Api runs in replay-only mode with both key variables unset). A run worth keeping is copied verbatim to `evals/results/<run>/`.

`just dev-split` costs at most US$2.50 per run (the runner stops at the cap; no other recipe has that cap, and the phase total stays US$5). It extracts the 54 `dev` cases of `data/dataset` and grades them against that dataset. Its second argument is the cache mode, as for `just skeleton`: `just dev-split 2.50 read_only` replays the last recorded answers with zero model calls and needs no provider key (replay-only Api, both key variables unset). The `test` split has no recipe in this phase. Regrade a kept run with `carimbo-evals grade --run RUN --cases data/dataset --out DIR`; a directory under `evals/results` is never rewritten.

Never print, log or commit the key. Use a dedicated key with a low spend limit.

## Layout

```
dotnet/            .NET 10 solution (Carimbo.slnx)
  src/             Carimbo.Domain, .Llm, .Extraction, .Validation, .GroundTruth, .Decisions, .Tools, .Agent, .Api
  tests/           xUnit v3 test projects and the scripted host used by the e2e test; tests/Shared holds linked test-support files, not a project
  tools/           SchemaExport (writes schema/), DecisionCases (writes data/decision), LlmSpike (live gateway spike)
python/            one uv project: carimbo_datagen, carimbo_evals, carimbo_models (generated)
schema/            canonical and model-facing JSON Schema, exported from the Domain
data/skeleton/     seeded synthetic NF-e cases (XML ground truth + DANFE PDF) and a manifest
data/dataset/      the Phase 4 dataset: 154 synthetic cases (XML ground truth, text-layer and image-only PDFs) and a manifest
data/decision/     generated decision cases, buyer policy, manifest and expected labels
data/vectors/      validator-vectors.json (shared oracle) and the shared valid-invoice.json fixture
data/contract/     golden extraction and decision responses (generated) and the two hand-written request examples
evals/runs/        run output (git-ignored)
evals/results/     committed copies of the live runs the README cites
evals/reports/     the published extraction and decision runs of Phases 6 and 7: summary.json, summary.md, run.json and scores.csv (no raw JSONL)
evals/fixtures/    each published run's cache entries and MANIFEST.json, for keyless replay
evals/gate/        ci-subset.json, the exact baseline of the PR gate
docs/              DECISIONS.md, RESULTS.md, DANFE-MAPPING.md and the spike records
.github/workflows/ the CI workflow (the same just recipes)
.planning/         GSD planning artifacts: plan summaries, verification and UAT reports
```

All data in this repository is synthetic: fictitious companies, generated CNPJs with valid check digits, no real taxpayer data (DECISIONS D-14).

Agent instructions for Claude Code and OpenCode live in `AGENTS.md`.
