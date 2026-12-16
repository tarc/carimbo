---
phase: "10"
slug: "pipeline-findings"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
created: "2026-12-15"
---

# Phase 10 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| provider transport → gateway handler | the handler classifies how each HTTP attempt ended; a wrong "never sent" makes a billed call free | plan 10-01 |
| gateway exception → cost rule | `ProvablyUnbilled` is the single fact the endpoints (plan 10-07) turn into US$0 | plan 10-01 |
| process environment → host startup | endpoint variables decide where spans go and what the startup line prints | plan 10-02 |
| host → OTLP collector | span data leaves the process only when an endpoint is set | plan 10-02 |
| DI container → gateway lifetime | the container decides what it disposes | plan 10-02 |
| cache entry on disk → response provenance | the stored cost decides the label a replay reports | plan 10-03 |
| eval endpoint response → runner cap | the runner trusts `incurred_cost_usd` and charges the bound for what is unknown | plan 10-04 |
| cases.jsonl on disk → resume | earlier records rebuild spend and assumed money | plan 10-04 |
| model answer → validator and repair turn | model-controlled amounts are checked and described back to the model | plan 10-05 |
| model answer → failure.message | parse errors travel to the run record | plan 10-05 |
| command line → recipe shell | recipe arguments typed by a person or a workflow reach bash | plan 10-06 |
| gateway exception → wire | `incurred_cost_usd` is the value the runner charges or not | plan 10-07 |
| scripted host script → e2e | test-only failure evidence, never in the Api project | plan 10-07 |
| runner → eval endpoint | the eval key travels in a header on every request | plan 10-08 |
| working directory → default inputs | relative defaults could read the wrong schema or cases | plan 10-08 |
| plan summaries and committed files → decision record and ledgers | readers trust the stated closures, figures, documentation claims and commits | plan 10-09 |
| D-71, ledgers and plan summaries → README | readers trust the stated changes, figures and review states | plan 10-10 |
| planning state → todo bookkeeping | later planners read Pending Todos to see what is still open | plan 10-10 |
| GitHub Actions marketplace → CI runner | third-party action code runs with the job's token, and in live-eval.yml next to the dedicated workspace key | plan 10-11 |
| working tree → git index | env files may hold real keys and must stay out of commits | plan 10-11 |

---

## Threat Register

Built from the `<threat_model>` blocks of plans 10-01 to 10-11 (register authored at plan time). Every SUMMARY's `## Threat Flags` section reports no new surface. Verified at ASVS level 1 (grep depth) on the tree at 1362898; the full suite (`just check`, `just replay-all`, `just replay-gate`) was green on that tree.

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-10-01 | Repudiation (spend) | AttemptCountingHandler classification | high | mitigate | NotSent only for the four connection-establishment `HttpRequestError` values; every other exception stays MaybeSent; tests for ResponseEnded and a timeout (Task 2). Evidence: AnthropicLlmGateway.cs NotSent classification; AnthropicGatewayTests matrix (6b74210, cb6ed2e) | closed |
| T-10-02 | Repudiation (spend) | LlmGatewayException.ProvablyUnbilled | high | mitigate | an empty evidence list is never proof; no status of 500 or above qualifies (D-02, docs silent); 408 and 499 excluded; matrix tests (Task 2). Evidence: LlmContracts.cs ProvablyUnbilled; matrix rows (e76923d, cb6ed2e) | closed |
| T-10-03 | Information disclosure | exception messages built by Classify | low | accept | messages stay the exception type name and status only, unchanged by this plan (accepted, see log) | closed |
| T-10-04 | Information disclosure | startup line from an endpoint with userinfo, path or query | medium | mitigate | line built from `Scheme`, `Host` and `Port` only; test with `user:pass@...?token=` (Task 1). Evidence: Program.cs scheme/host/port line; TracingWiringTests (a4eeb82) | closed |
| T-10-05 | Information disclosure | spans sent to an endpoint the line does not name | medium | mitigate | traces variable applied to `o.Endpoint`; loopback receiver test asserting that the listener the line names is the one that received the POST (Task 1). Evidence: Program.cs options.Endpoint from the traces variable; loopback receiver tests (a4eeb82) | closed |
| T-10-06 | Information disclosure | logs and metrics exported by a cross-signal helper | medium | mitigate | `AddOtlpExporter` on the tracing builder only, no `UseOtlpExporter` (grep guard, Task 1). Evidence: UseOtlpExporter count 0 in Program.cs | closed |
| T-10-07 | Information disclosure | malformed endpoint value printed in a startup error | low | mitigate | message names the variable only; test asserts the value is absent (Task 1). Evidence: TracingWiringTests malformed-value cases (a4eeb82) | closed |
| T-10-08 | Denial of service | an undisposed HttpClient and SDK client across host restarts | low | mitigate | keyed re-registration makes the container dispose the inner gateway (Task 2). Evidence: GetRequiredKeyedService keyed re-registration; GatewayDisposalTests (fe42287) | closed |
| T-10-09 | Tampering | a test's supplied gateway disposed by the host | low | mitigate | instance stays an instance registration; test asserts no Dispose (Task 2). Evidence: GatewayDisposalTests supplied-instance case (fe42287) | closed |
| T-10-10 | Repudiation | effective.pricing_version on a replay | medium | mitigate | label derived from the answered attempts' stored `Cost.PricingVersion`; replay and mixed tests for both endpoints (Tasks 1, 2). Evidence: LlmPricingVersions.Label in both endpoints; PricingVersionReplayTests (7a83d81, e9c960e) | closed |
| T-10-11 | Tampering | a hand-edited cache entry changes the label | low | accept | the cache is a local, git-ignored dev and eval store; published fixtures are committed and checked by `just replay-gate` and `just replay-all` (accepted, see log) | closed |
| T-10-12 | Tampering | published evidence moved by the label change | medium | mitigate | `git diff --quiet a637094 -- data/contract evals` and `just replay-gate` (Task 2). Evidence: git diff --quiet v1.0 over frozen paths; replay-gate OK | closed |
| T-10-13 | Repudiation (spend) | the cap under-counting a possibly-paid failure after a costly case | medium | mitigate | each unknown call and possibly-paid harness error charged `max(reserve_usd, largest)`: in the running total with the records seen so far, and in the reported total by `tally_records` over every record (Task 1, harness-error-first test). Evidence: runner.py tally_records and bound; test_runner (6871465) | closed |
| T-10-14 | Repudiation (spend) | a reported assumed_usd that depends on record order, or a resume that reports a different total than the run it continues | low | mitigate | the reported total and the resume seed both come from `tally_records`; order tests and the fresh-versus-resume CLI test (Tasks 1, 2). Evidence: resume parity tests (bc1c72d) | closed |
| T-10-15 | Tampering | published run.json or summaries rewritten | medium | mitigate | new keys only in new runs; `git diff --quiet a637094 -- evals data` (Task 2). Evidence: frozen-path diff vs v1.0 clean | closed |
| T-10-16 | Tampering | the validator moving a published verdict | medium | mitigate | D-12 precondition scan and the committed guard test; findings appended last so existing outputs are unchanged (Tasks 1, 2). Evidence: NegativeAmountRules.cs; test_negative_amounts.py, 0 negatives in 4 stores (5a734c4, 539f461) | closed |
| T-10-17 | Information disclosure | model-controlled text echoed in failure.message | low | mitigate | parse messages carry no input; tests assert absence (Task 2). Evidence: Wire.cs messages without input; DomainTests (7e3c536, 539f461) | closed |
| T-10-18 | Tampering | repair feedback handing the model a value to copy | low | mitigate | fixed sentence without values; RepairLoopTests enforces it (Task 1). Evidence: RepairFeedback fixed sentence (5a734c4) | closed |
| T-10-19 | Elevation of privilege | shell injection through a recipe argument | high | mitigate | `[arg(pattern)]` refuses before the body runs; values travel as quoted positionals; guard test in py-check (Tasks 1, 2). Evidence: 32 [arg(pattern)] lines, 0 interpolated params; test_justfile_args.py (9d6aa85, f9765c7) | closed |
| T-10-20 | Tampering | a mutable action tag repointed upstream | medium | mitigate | full commit SHAs with version comments; `test_workflow_pins.py` in `just py-check` fails on any unpinned `uses:` (Task 1). Evidence: 15 uses: lines at 40-hex SHA with version comment, 0 tag refs; test_workflow_pins.py (b17f997) | closed |
| T-10-21 | Tampering | CI running a just without `[arg(pattern)]`, or a different one than devenv | low | mitigate | `just-version: '1.58.0'` on every setup-just step, guarded by the same test (Task 1). Evidence: just-version '1.58.0' on all 4 setup-just steps (b17f997) | closed |
| T-10-22 | Elevation of privilege | a recipe change opening the test split or a keyed path | medium | mitigate | `_test_split_leaks` and the read_only key tests stay green (Task 2). Evidence: _test_split_leaks and read_only key tests green in just check | closed |
| T-10-23 | Repudiation (spend) | incurred_cost_usd for a failure | high | mitigate | US$0 only from `ProvablyUnbilled` (all attempts provably unbilled) or a cache miss; endpoint evidence tests for both endpoints (Task 2); e2e may-be-billed branch still stops on cap (Task 1). Evidence: IncurredCost.Of provablyUnbilled; endpoint evidence rows; unbilled-outage e2e (21debf1, c670fd8) | closed |
| T-10-24 | Tampering | golden responses or published runs moved | medium | mitigate | `git diff --quiet v1.0 -- data`; golden compare in `just dotnet-check` (Tasks 1, 2). Evidence: frozen-path diff vs v1.0 clean; golden compare in dotnet-check | closed |
| T-10-25 | Elevation of privilege | scripted evidence reaching production | low | accept | `ScriptedLlmGateway` lives under tests and is never referenced by the Api project (existing rule) (accepted, see log) | closed |
| T-10-26 | Information disclosure | eval key sent in clear to a remote host | high | mitigate | http only to loopback, refused before the key is read; tests for all four commands (Task 1). Evidence: _require_local_or_https in run/replay/count-misses/decisions; test_cli_inputs.py (42e0721) | closed |
| T-10-27 | Information disclosure | credentials in a refused URL printed | low | mitigate | the refusal message omits the URL; test asserts it (Task 1). Evidence: refusal message omits URL; test_cli_inputs.py (42e0721) | closed |
| T-10-28 | Tampering | grading against a schema or case set from the working directory | low | mitigate | defaults anchored to the repository (Task 2). Evidence: paths.py anchored defaults (7d99164) | closed |
| T-10-29 | Repudiation | a D-71 figure typed from memory, or a claim that the documentation calls 5xx unbilled | low | mitigate | the D-71 check recomputes every figure from committed files and requires the page URLs (Task 1). Evidence: D-71 check recomputes figures (e684815) | closed |
| T-10-30 | Repudiation | a ledger row closed without its commit, or open counts that disagree | low | mitigate | ledger check: plan 10 commit per row, d3262e2 for IN-04, shared commit for P1 IN-03 and P2 WR-05, four cells, three agreeing counts (Task 2). Evidence: ledger check, open 0 (2109118) | closed |
| T-10-31 | Tampering | a docs-check range that misses D-71 | low | mitigate | `just docs-check` and `docs_range_drift` (Task 1). Evidence: just docs-check docs ok (D-18 to D-71) | closed |
| T-10-32 | Repudiation | a README claim beyond the evidence, or a Phase 10 Status row or verification bullet written before verification | low | mitigate | figures copied from D-71, `test_readme_drift.py` status and verification drift checks, human-check in Task 2's verify, harvested at end of phase. Evidence: test_readme_drift.py; Status row In progress (3f57e85) | closed |
| T-10-33 | Tampering | a todo completed while its finding is still open, or the Phase 3.1 todo dropped from STATE.md | low | mitigate | Task 2 starts only after 10-09-SUMMARY.md shows `ledgers ok`; the STATE.md check requires exactly the one remaining pending link. Evidence: one pending todo left (3.1), 6 moved (0960bcb) | closed |
| T-10-34 | Tampering | any frozen evidence moved by the phase | medium | mitigate | `just check` (dataset-check, datagen-check), `just replay-all`, `just replay-gate` and the frozen-path `git diff --quiet v1.0` on the final tree (Task 2). Evidence: just check, replay-all (8 runs match), replay-gate OK on 1362898 | closed |
| T-10-35 | Information disclosure | a real key committed in a now-committable `.env.example` | medium | mitigate | only `.env.example` is excepted, and `.env` and `.env.local` stay ignored (the `git check-ignore` check, Task 2); `just secrets-check`, in `just check` and in CI's contract job, fails on a key-shaped string in any tracked file. Evidence: check-ignore: .env.example not ignored, .env and .env.local ignored; secrets ok (21f93b7) | closed |
| T-10-SC | Tampering | npm/pip/cargo installs | high | mitigate | No package is added or changed in this plan. Evidence: no change to Directory.Packages.props, pyproject.toml, uv.lock or any csproj/package.json since 84cf8f4 | closed |

*Status: open · closed · open — below high threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| AR-10-01 | T-10-03 | messages stay the exception type name and status only, unchanged by this plan | plan 10-01 threat model (accepted at planning) | 2026-12-14 |
| AR-10-02 | T-10-11 | the cache is a local, git-ignored dev and eval store; published fixtures are committed and checked by `just replay-gate` and `just replay-all` | plan 10-03 threat model (accepted at planning) | 2026-12-14 |
| AR-10-03 | T-10-25 | `ScriptedLlmGateway` lives under tests and is never referenced by the Api project (existing rule) | plan 10-07 threat model (accepted at planning) | 2026-12-14 |

*Accepted risks do not resurface in future audit runs.*

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-12-15 | 36 | 36 | 0 | secure-phase (orchestrator, L1 grep evidence; short-circuit: register at plan time, threats_open 0, ASVS 1) |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-12-15

## Security Audit 2026-12-16

| Metric | Count |
|---|---|
| Threats found | 36 |
| Closed | 36 |
| Open | 0 |
