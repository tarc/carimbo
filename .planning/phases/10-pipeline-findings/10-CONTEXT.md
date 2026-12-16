# Phase 10: Pipeline findings - Context

**Gathered:** 2026-12-14
**Status:** Ready for planning

<domain>
## Phase Boundary

Settle the .NET pipeline's and the eval runner's open review findings so that the spend and provenance a run reports stay true. They are Phase 2 WR-04 (DEBT-08, unbilled outages charged the reserve), Phase 2 WR-05 (DEBT-09, undisposed gateway), Phase 3 WR-02 (DEBT-10, OTLP endpoint precedence and redaction), Phase 3 WR-04 (DEBT-11, replay labelled with the host's pricing version), Phase 1 IN-01 to IN-09 (DEBT-12) and Phase 3 IN-01 to IN-03 (DEBT-14). At the end the review ledgers of Phases 1, 2 and 3 read `open: 0`.

Frozen evidence stays byte-identical to `v1.0`: `data/dataset`, prompt `extract-003` and its pin, `evals/reports`, `evals/results`, `evals/fixtures` and `evals/gate/ci-subset.json` (DEBT-17). `just replay-all` and `just replay-gate` keep matching. No live recipe runs and no paid call is made.

Ships from `gsd/phase-10-pipeline-findings` (already created from `origin/main` at `c01c13b`) as one pull request. The last plan carries the README task: the Status row reads `Complete (YYYY-MM-DD)`, and a `- Phase 10:` Verification bullet links `10-VERIFICATION.md`.

</domain>

<decisions>
## Implementation Decisions

### Outage cost rule (DEBT-08, Phase 2 WR-04)
- **D-01:** Billing evidence is recorded per HTTP attempt, not read from the last status. The gateway's HTTP handler (`AttemptCountingHandler` in `AnthropicLlmGateway.cs`, or its successor) records how every attempt of a call ended, SDK retries included. The categories are: an HTTP status; a failure before the request reached the provider (name resolution, connection refused, a TLS failure before any request bytes were sent); or a failure after the request may have been sent (timeout, connection reset mid-exchange). The evidence travels on `LlmGatewayException`, as `HttpAttempts` does today, and is not on the wire. `IncurredCost.Of` returns 0 only when every attempt of the call is provably unbilled, and null as soon as one attempt's billing is unknown. This generalizes D-62's `httpAttempts == 1` rule: a lone 4xx rejection stays free, and a 4xx after a retry is free when the earlier attempts are provably unbilled too.
- **D-02:** Provably unbilled means one of two things: the attempt never reached the provider, or it got a 4xx other than 408 and 499. A 529 or 5xx counts as unbilled only if Anthropic's official documentation states that such error responses are not billed. Research must find and cite the page, and D-71 quotes it. If the documentation is silent or ambiguous, 529 and 5xx stay unknown and D-71 records that the documentation was checked and found silent. Timeouts, 408, 499, failures after the request may have been sent, and failures with no status stay unknown under D-62 in every case.
- **D-03:** The wire contract is unchanged. Only the value of `incurred_cost_usd` moves, from null to `"0.00000000"`, for an attempt or step the rule now proves free. There is no contract bump. Decision steps go through the same `IncurredCost.Of`, so the decision endpoint follows automatically. If a golden response moves, it is regenerated with `just golden`, never hand-edited.

### Harness-error and unknown-call reserve (Phase 1 IN-08)
- **D-04:** Every possibly-paid harness-error record and every call of unknown cost in a completed record is charged `max(reserve_usd, largest)`. That is the bound dispatch already assumes per case, where `largest` is the largest known case cost. Completed records are accounted first, so the bound does not depend on record order. Each record is still charged on its own, with no per-case cap, because each was a separate request that may have been billed. `may_have_reached_provider` keeps deciding whether a harness error is charged at all.
- **D-05:** The breakdown of `assumed_usd` is reported. The CLI's run line and `run.json` say how many records make it up, at least split into harness errors and unknown calls. The new `run.json` keys appear only in new runs, and every reader (grader, summary, compare, replay) tolerates their absence in published `run.json` files. The `--resume` help text explains that `assumed_usd` is rebuilt from every earlier record in `cases.jsonl`, and that a fresh run directory starts from zero.

### Proof for DEBT-08 and IN-08
- **D-06:** The proof has three layers:
  1. .NET unit tests drive the HTTP handler through fake attempt sequences: connection refused on every attempt gives 0; one 4xx gives 0; 4xx then 5xx gives null; a timeout gives null; 408 gives null; 529 and 5xx follow the outcome of D-02.
  2. Python runner and summary tests (`summary.py` and `decision_summary.py`) cover both branches. An unbilled failure is accounted at 0, is not unpriced and gives no `cost_cap`. A may-be-billed failure charges the D-04 bound and can stop on `cost_cap`.
  3. An e2e pair (pytest marker `e2e`, part of `just e2e`) runs through the scripted host and the real runner over HTTP with a small cap. In the first, every case scripts an unbilled outage: the run completes with `spent_usd` 0, every case is an infrastructure failure and nothing stops on `cost_cap`. In the second, the cases script a may-be-billed failure and the run stops on `cost_cap`.

  `Carimbo.ScriptedHost` gains a way to script the per-attempt evidence in its `failure` object.

### Pricing-version marker (DEBT-11, Phase 3 WR-04)
- **D-07:** `effective.pricing_version` is derived from the `Cost.PricingVersion` of the answered attempts that carry one, cache hits included (the version stored in the entry). One distinct version is reported as is. Several are reported as `mixed:` followed by the distinct versions, sorted ordinally and joined by `,` with no spaces, for example `mixed:anthropic-2026-10-04,anthropic-2026-11-12`.
- **D-08:** When no answered attempt carries a pricing version (every attempt failed, a `read_only` cache miss, or unpriced answers only), the host's current `pricing.Version` is reported, as today.
- **D-09:** The decision endpoint follows the same rule over its steps (`DecisionEndpoint.cs:130` passes `pricing.Version` today), through one shared helper. The value stays a string: no contract bump and no Python model change. `summary.config.pricing_versions` and `compare` show it as it comes.
- **D-10:** Tests: a replay of a cache entry priced under another table reports that table, and a case whose attempts were priced under two tables reports the `mixed:` value. Every published fixture carries `anthropic-2026-11-12`, which is the current table, so `just replay-all` and `just replay-gate` must still match with nothing moved.

### Negative amounts (Phase 1 IN-05)
- **D-11:** Close IN-05 with a validator rule, not a schema change. `Patterns.Money`, the exported schemas, the prompt and every cache key (`schema_sha256` is in the key) stay unchanged. A new rule in `Carimbo.Validation` flags any negative money amount on the invoice: item amounts, the totals block and installments. NF-e amounts are never negative. The signed pattern stays, since the schema cannot change.
- **D-12:** Before the rule lands, planning measures that no published or cached model answer carries a negative money value in any attempt, repairs included. The places to check are `evals/fixtures`, `evals/results`, `data/contract` and the local `.cache/llm` if present. The count goes into verification. A pre-discussion grep found negatives only in the grader's `total_delta` fields, which are not model answers; planning re-establishes the count properly and does not cite that grep. If any answer carries a negative, execution stops and asks the user, as in Phase 8 D-03. `just replay-all` and `just replay-gate` must still match.

### Runner base URL and default paths (Phase 1 IN-07)
- **D-13:** Every runner CLI command that takes `--base-url` refuses with exit 2 when the scheme is `http` and the host is not `127.0.0.1`, `::1` or `localhost`. `https` is allowed to any host. The check runs before the eval key is read. There is no override flag.
- **D-14:** The default schema path and the default case directories (`data/skeleton`, `data/dataset`, `data/decision`) are anchored to the repository the way `_REPO_SCHEMA_PATH` is, so the CLI works from any working directory. The two schema defaults in `grader.py` (`DEFAULT_SCHEMA_PATH` and `_REPO_SCHEMA_PATH`) become one.

### Justfile arguments (Phase 3 IN-03)
- **D-15:** The fix covers every recipe that takes arguments: `skeleton`, `dev-split`, `eval-run`, `decisions`, `live-ci`, `replay`, `count-misses`, `replay-gate`, and their private `_*-run` recipes. Arguments reach bash only as quoted positional parameters, with `"$@"` for `eval-run`'s trailing flags. Each public recipe validates its numeric arguments (cap, reserve, repairs) and its fixed-set arguments (cache mode, effort, report name) before it starts a process or reads the key. A pytest guard, which runs in `just py-check`, fails on an unquoted `{{ arg }}` in a shell line of the justfile.

### Failure kinds (Phase 1 IN-01, IN-02)
- **D-16:** Delete `LlmFailureKind.NotConfigured`. Nothing produces it, no record carries it, and the startup checks already cover a missing key. Map 408 to `Timeout` and 409 to `ServerError`, with cases added to `AnthropicGatewayTests`. The kind is a label only: the cost rule keys on the per-attempt evidence (D-01), and 408 stays unknown (D-62).

### Remaining info findings (review's fix, no discussion needed)
- **D-17:** **P1 IN-06:** every action in `.github/workflows/ci.yml` and `.github/workflows/live-eval.yml` is pinned to a full commit SHA with a `# vX.Y.Z` comment, and `!.env.example` follows `.env.*` in `.gitignore`. The job names stay the same, because the `main` ruleset requires the checks `dotnet`, `python` and `contract`.
- **D-18:** **P1 IN-09:** the `FormatException` messages of `Wire.cs` (`Money.Parse` at lines 36 and 48, and `Decimal4.Parse` and any other parse that echoes its input) no longer include the input text, so no model-controlled value reaches `failure.message` that way. The value stays in `raw_output`. Tests that pin the old message fragment are updated.
- **D-19:** **P1 IN-04:** the .NET duplicate is already gone, because `EvalResponse.From` receives `ContractVersion` (`EvalEndpoint.cs:257`). The ledger row closes as fixed, citing the commit that removed the literal (find it with `git log -S`). The Python copy (`runner.py` `CONTRACT_VERSION`) is tied to the hand-written `data/contract/eval-request.json` and the golden responses by a test, if none exists yet.
- **D-20:** **P1 IN-03** is the DEBT-09 fix (D-22). Both ledger rows close with the same commit.
- **D-21:** **P3 IN-01:** remove both `Task.Delay(2, Ct)` calls in `TracingGatewayTests.cs` (lines 229 and 363), and look the spans up by tag instead of by index. **P3 IN-02:** D-31 gains a `**Refined by:** D-33 (<D-33's date>)` line, the convention D-29 already uses (`docs/DECISIONS.md:644`). D-31 is not otherwise changed.

### Gateway disposal (DEBT-09, Phase 2 WR-05)
- **D-22:** `CostAccountingLlmGateway` (`LlmPricing.cs:107`) disposes its inner gateway only when it owns it. Ownership is settled where `DecorateGateway` (`Program.cs:372`) wraps the original registration: a factory or type registration that the decorator instantiates is owned, and an `ImplementationInstance` supplied by a test is not. Two tests: disposing the Api host disposes the gateway the decorator created, and never disposes a test-supplied instance.

### OTLP endpoint (DEBT-10, Phase 3 WR-02)
- **D-23:** `RegisterTracing` (`Program.cs:193`) resolves the endpoint as the exporter does: `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` first, then `OTEL_EXPORTER_OTLP_ENDPOINT`. Research confirms the precedence against `OpenTelemetry.Exporter.OpenTelemetryProtocol` 1.19.1. The exporter is added when either is set. The startup line shows only scheme, host and port, never userinfo, path or query. Tests cover the four cases (traces only, generic only, both, neither) in `TracingWiringTests.cs`. The code comment and the AR-03-03 wording in `.planning/phases/03-replayable-runs/03-SECURITY.md` ("only when `OTEL_EXPORTER_OTLP_ENDPOINT` is set") are updated to match.
- **D-24:** A set endpoint variable whose value is not an absolute http(s) URI stops startup. The error names the variable and does not print its value.

### Where the notes live
- **D-25:** One new decision record, **D-71 "Pipeline findings (refines D-29, D-31 and D-62)"**, Phase 10, in `docs/DECISIONS.md`, in the style of D-69 and D-70. It records:
  - the per-attempt billing rule, with the documentation citation for 529 and 5xx or the recorded absence of one (D-01, D-02);
  - the D-04 bound and the `assumed_usd` breakdown;
  - the pricing-version rule and its `mixed:` form (D-07, D-08);
  - the negative-amount validator rule and its replay-safety count (D-11, D-12);
  - the `--base-url` refusal (D-13), the justfile argument rule (D-15) and the 408/409 mapping (D-16).

  Each item cites its commit. The record states that published runs are not recomputed, as D-62 did, and that the frozen evidence is byte-identical to `v1.0`. The refined records gain a `**Refined by:** D-71` line.
- **D-26:** Adding D-71 moves the `just docs-check` range to "D-18 to D-71" in the justfile, AGENTS.md and README.md together; `python/tests/test_readme_drift.py` enforces that they match. AGENTS.md text that describes a changed behaviour (the `--base-url` default and the cost-accounting rule, if it describes them) is updated in the same plan.
- **D-27:** The ledgers close with a plan and commit per row, in the `plan NN-MM (sha)` form Phase 8 used:
  - `01-REVIEW-DISPOSITION.md`: IN-01 to IN-09;
  - `02-REVIEW-DISPOSITION.md`: WR-04 and WR-05;
  - `03-REVIEW-DISPOSITION.md`: WR-02, WR-04 and IN-01 to IN-03.

  All three end at `open: 0`. Each todo in Folded Todos moves to `.planning/todos/completed/` when its rows close.

### Process steps
- **D-28 [informational]:** No paid call and no live recipe in this phase. Verification runs `just check`, `just e2e`, `just replay-all`, `just replay-gate` and `just dataset-check`, and shows `git diff v1.0` empty over the frozen paths.

### Claude's Discretion
- The shape of the per-attempt evidence type and how pre-send connection failures are distinguished, for example `HttpRequestException.HttpRequestError` or `SocketException` codes, as research finds reliable on .NET 10.
- How `account` makes the D-04 bound independent of record order (a two-pass accounting on resume or equivalent), and the exact `run.json` key names for the D-05 breakdown.
- The rule id and severity of the negative-amount rule (D-11). The default is error, which triggers repair like the other arithmetic errors. Also whether a Python-side rule-id list needs the new id.
- The ownership mechanism in `DecorateGateway` (D-22): a flag on the wrapper, a keyed inner registration, or another approach.
- How the scripted host's `failure` object expresses per-attempt evidence (D-06).
- Plan split and ordering, within one PR and with the README task in the last plan.

### Folded Todos
The six pending todos tagged `resolves_phase: 10`, assigned by the v1.1 roadmap:
- `2026-12-03-phase-2-wr-04-infrastructure-failures-with-no-answered-attem.md`: DEBT-08, ledger `02-REVIEW-DISPOSITION.md` WR-04.
- `2026-12-03-phase-2-wr-05-cost-accounting-decorator-never-disposes-the-i.md`: DEBT-09, ledger `02-REVIEW-DISPOSITION.md` WR-05.
- `2026-12-03-phase-3-wr-02-exporter-switch-reads-only-otel-exporter-otlp.md`: DEBT-10, ledger `03-REVIEW-DISPOSITION.md` WR-02.
- `2026-12-03-phase-3-wr-04-cache-replay-labelled-with-the-current-pricing.md`: DEBT-11, ledger `03-REVIEW-DISPOSITION.md` WR-04.
- `2026-12-03-phase-1-open-review-info-findings-in-01-to-in-09.md`: DEBT-12, ledger `01-REVIEW-DISPOSITION.md` IN-01 to IN-09.
- `2026-12-03-phase-3-open-review-info-findings-in-01-to-in-03.md`: DEBT-14, ledger `03-REVIEW-DISPOSITION.md` IN-01 to IN-03.

Each closed ledger row carries its fixing commit or its won't-fix reason, per the done rule in `.planning/REQUIREMENTS.md`.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Scope and rules
- `.planning/ROADMAP.md` § Phase 10: goal, five success criteria, the phase-end README task
- `.planning/REQUIREMENTS.md`: DEBT-08 to DEBT-12, DEBT-14, the done rule, DEBT-17 (frozen evidence)
- `AGENTS.md`: recipes (`just check`, `just e2e`, `just golden`, `just replay-all`, `just replay-gate`), generated-file rules, secrets and live-call rules, branching and README-before-ship rules, the `just docs-check` range

### Review texts and todos
- `.planning/phases/01-walking-skeleton/01-REVIEW.md` § IN-08, IN-09 (current text)
- `git show c459e72:.planning/phases/01-walking-skeleton/01-REVIEW.md` § Info (lines ~200-240): IN-01 to IN-07
- `git show 28162c7:.planning/phases/02-validated-extraction/02-REVIEW.md` lines ~61 and ~67: WR-04, WR-05
- `git show 16b0195:.planning/phases/03-replayable-runs/03-REVIEW.md` lines ~92, ~128 and ~165: WR-02, WR-04, IN-03
- `.planning/phases/03-replayable-runs/03-REVIEW.md` § IN-01, IN-02 (current text)
- The six todos under `.planning/todos/pending/` listed in Folded Todos (each carries a status note re-read against current code)

### Ledgers to close
- `.planning/phases/01-walking-skeleton/01-REVIEW-DISPOSITION.md` (IN-01 to IN-09 open)
- `.planning/phases/02-validated-extraction/02-REVIEW-DISPOSITION.md` (WR-04, WR-05 open)
- `.planning/phases/03-replayable-runs/03-REVIEW-DISPOSITION.md` (WR-02, WR-04, IN-01 to IN-03 open; `open: 5`)

### Decision records and docs touched
- `docs/DECISIONS.md` § D-29 (incurred cost), § D-61, § D-62 (attempt-level cost accounting, 408/499 unknown; refined by D-71), § D-63 (dispatch bound `max(reserve, largest)`), § D-31 and § D-33 (span attributes; P3 IN-02), § D-69 and § D-70 (the shape for the phase record)
- `.planning/phases/03-replayable-runs/03-SECURITY.md` AR-03-03 (line ~114): the exporter wording to update (D-23)
- Anthropic API documentation on errors and billing: research must find and cite the page for D-02 (no URL is known yet)
- `OpenTelemetry.Exporter.OpenTelemetryProtocol` 1.19.1 `OtlpExporterOptions` endpoint precedence (D-23)

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `dotnet/src/Carimbo.Api/EvalEndpoint.cs`: `IncurredCost.Of` (~737-758), the single cost rule shared with `DecisionEndpoint.cs` (`IncurredAmount` ~314); `EvalAttempt.IncurredAmount` (~645); `EvalResponse.From` (~481-554) takes `pricingVersion` (~487) and computes `answered`; `pricingVersion = pricing.Version` (~254).
- `dotnet/src/Carimbo.Api/DecisionEndpoint.cs`: `pricing.Version` passed at ~130, carried at ~168, ~216.
- `dotnet/src/Carimbo.Llm/AnthropicLlmGateway.cs`: `Classify` (~536-562) maps exceptions to `LlmGatewayException`; `KindOf` (~566-574) holds the 408/409 arm; `CallState` and `AttemptCountingHandler` (~576-610) already count attempts and keep the request id, so they are where the per-attempt evidence is recorded.
- `dotnet/src/Carimbo.Llm/LlmContracts.cs`: `LlmFailureKind` (~319, `NotConfigured` at 321), `LlmGatewayException` (~340-356, `HttpAttempts`), `LlmResponse` with `Cost` and `Cache`.
- `dotnet/src/Carimbo.Llm/LlmPricing.cs:107` `CostAccountingLlmGateway`; `dotnet/src/Carimbo.Api/Program.cs` `DecorateGateway` (~372), `RegisterTracing` (~193-215), `NullIfBlank` (~364).
- `dotnet/src/Carimbo.Domain/Wire.cs` `Money.Parse` (~28-48), `Decimal4.Parse` (~114).
- `dotnet/src/Carimbo.Validation/` (`ArithmeticRules.cs`, `Findings.cs`, `InvoiceValidator.cs`, `RuleIds`): where the negative-amount rule goes.
- `dotnet/tests/Carimbo.ScriptedHost/Program.cs` (~45-71): already scripts a `failure` with `kind` and `http_status`; extend for per-attempt evidence.
- `python/src/carimbo_evals/runner.py`: `account` (~618-654), `charge_harness_error` (~656), `may_have_reached_provider` (~397), dispatch `reserve = max(reserve_usd, largest)` (~757), `write_run_json`, `CONTRACT_VERSION` (~31); `summary.py` `_totals` (~142-175); `decision_summary.py` `_totals` (~90-122); `grader.py` `DEFAULT_SCHEMA_PATH` / `_REPO_SCHEMA_PATH` (~45-46); `cli.py` `--base-url` options (~201, ~546, ~699, ~924) and the `Path("data/...")` defaults (~610, ~923, ~1047).
- Tests to extend: `dotnet/tests/Carimbo.Api.Tests/TracingWiringTests.cs`, `dotnet/tests/Carimbo.Llm.Tests/TracingGatewayTests.cs` (Task.Delay at 229, 363), `AnthropicGatewayTests`, the runner, summary and e2e tests under `python/tests/`.

### Established Patterns
- Cost accounting is attempt-level (D-62): spend counts known attempts, and the reserve covers unknown ones. Published runs are never recomputed.
- Wire changes that move only values (not shape) need no contract bump. Golden responses are regenerated with `just golden`, never hand-edited.
- `score_projection` leaves out costs, cache and `pricing_versions`, so replays and the gate are insensitive to D-01 to D-10. The negative-amount rule is the one change that could move a verdict, which is why D-12 exists.
- Decision records refine older ones and never rewrite them. A refined record gains a `**Refined by:**` line, and a new D-id extends the docs-check range in three files.
- Ledger rows cite `plan NN-MM (sha)`, as in Phase 8 and Phase 9.

### Integration Points
- .NET: `Carimbo.Llm` (gateway, contracts, pricing decorator), `Carimbo.Api` (Program, EvalEndpoint, DecisionEndpoint), `Carimbo.Domain` (Wire messages), `Carimbo.Validation` (new rule), `Carimbo.ScriptedHost`.
- Python: `carimbo_evals` runner, CLI, summaries, grader defaults; tests and e2e.
- Repo: `justfile` (every argument-taking recipe), `.github/workflows/*.yml`, `.gitignore`, `docs/DECISIONS.md` (D-71, Refined-by lines), AGENTS.md and README.md (docs-check range, README task), the three ledgers and six todos.

</code_context>

<specifics>
## Specific Ideas

- The `mixed:` marker keeps the version list, so a reader of `summary.md` can tell which tables priced a run without opening cache entries.
- For 529 and 5xx the user wants evidence, not reasoning: they become free only on a cited Anthropic statement. Otherwise D-62's caution stands.

</specifics>

<deferred>
## Deferred Ideas

- An `--allow-insecure-remote` override for a remote plain-http Api. Not needed by anything in the repo today, so add it only when a real need appears (D-13).

### Reviewed Todos (not folded)
- `todo.match-phase 10` also matched, by keyword only, the Phase 3.1 info-findings todo (`2026-12-03-phase-3-1-open-review-info-findings-in-01-to-in-18.md`). It carries `resolves_phase: 11` and belongs to Phase 11 (DEBT-15).

</deferred>

---

*Phase: 10-pipeline-findings*
*Context gathered: 2026-12-14*
