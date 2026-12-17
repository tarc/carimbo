---
phase: "11"
slug: "agent-findings-and-closeout"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
created: "2026-12-16"
---

# Phase 11 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| Tools host output → leak walk | the walk is the control that a tool rendering never reveals the expected label or the case intent to the model | plan 11-01 |
| Tools host (MCP over HTTP) → agent toolbox | the listed tools decide what the model is offered before the first paid call | plan 11-02 |
| tool error text → response record | host text reaches `ToolFailure.ErrorMessage` and the JSON response | plan 11-02 |
| enum values → wire, span tags, generated labels | consumers (the Python grader, Jaeger, the committed cases) read these strings as one vocabulary | plan 11-03 |
| paid provider calls → local evidence | spend that happened must stay on record for the phase budget | plan 11-04 |
| probe process → committed `docs/spikes/` | the committed docs are evidence and must only change on a completed run | plan 11-04 |
| test suite → reviewer | a green test is read as proof of what its name and comments claim | plan 11-05 |
| `data/decision/manifest.json` → file paths | the harness builds a path from each manifest id | plan 11-06 |
| runner read timeout → host agent loop | the client must not give up while the host is still spending | plan 11-06 |
| decision run records → summary a reviewer reads | the summary is the evidence of what a run covered | plan 11-07 |
| recipe exit status → person or CI reading it | 3 means the cost cap stopped the run and 4 means harness errors; a hidden status misreports a paid run | plan 11-08 |
| scripted fixtures → golden responses | the golden files are the committed contract a reviewer compares against | plan 11-09 |
| generator write mode → files a person placed under `data/decision` | the generator must not destroy what it did not create | plan 11-10 |
| plan summaries and committed files → decision record and ledger | readers trust the stated closures, commits and limits | plan 11-11 |
| D-72, ledgers, todos and plan summaries → README | readers trust the stated changes, totals and review states | plan 11-12 |
| phase gate → milestone close | the close claims no measured evidence moved and no live recipe ran | plan 11-12 |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-11-01 | Information disclosure | merged leak walk narrower than one of the three copies, letting a label reach the model | medium | mitigate | `dotnet/tests/Shared/Leaks.cs` merged walk; both walk self-tests keep their expected lists (11-01-SUMMARY) | closed |
| T-11-02 | Tampering | a shared file that silently changes what a project compiles | low | mitigate | shared files linked by `<Compile Include … Link>`; `just dotnet-check` green (11-01, 11-09) | closed |
| T-11-SC | Tampering | npm/pip/cargo installs | high | mitigate | no `PackageReference`, `Directory.Packages.props`, `pyproject.toml` or `uv.lock` change since 8f01bdd; csproj diffs add only Compile/Using links | closed |
| T-11-03 | Spoofing | a Tools URL that reaches a different read-only MCP server, or a host serving a subset | medium | mitigate | `McpAgentToolbox.ConnectAsync` exact-set check against `CaseToolCatalog.Names`, plus a duplicate-name refusal (WR-03) → `protocol_error` (`AgentToolbox.cs:127-150`); subset/extra/empty/duplicate tests | closed |
| T-11-04 | Information disclosure | host-chosen tool names copied into the record | low | mitigate | tool names clipped to 64 chars, message to 300 (`AgentToolbox.cs:61,67,153`, one constant shared with `AgentRunner.Clip` since IN-05; host tool name in the not_read_only message clipped too, WR-02) | closed |
| T-11-05 | Denial of service | a lone high surrogate making `System.Text.Json` throw when the response is written | low | mitigate | `char.IsHighSurrogate` clip in `ClipSafe` (`AgentToolbox.cs:161-164`), now also used for tool names (WR-01); surrogate-at-299 and surrogate-at-63 tests | closed |
| T-11-06 | Tampering | three spellings of one vocabulary drifting apart after a future enum rename | low | mitigate | one `Wire.EnumName<T>`; `WireEnumNameAgreementTests` over every public wire enum | closed |
| T-11-07 | Tampering | a refactor that moves a golden response or a generated decision case | medium | mitigate | `git diff --quiet 8f01bdd HEAD -- data/contract data/decision` exit 0; `just golden` compare mode green | closed |
| T-11-08 | Repudiation | paid spend with no record after Ctrl-C or a crash | medium | mitigate | `ProbeInterruption.RunAsync` writes `evals/runs/probes/<probe>-<utc>.md` on cancel/crash; `ProbeInterruptionTests` (14) | closed |
| T-11-09 | Information disclosure | a key, provider text or an exception message in the sidecar | medium | mitigate | no `.Message` read in `ProbeInterruption.cs` (count 0); exception type names only | closed |
| T-11-10 | Tampering | an abort overwriting a committed spike doc | medium | mitigate | `WriteSidecar` refuses a path equal to `--out` (`ProbeInterruption.cs:84-88`); sidecar git-ignored; `git diff --quiet v1.0 -- docs/spikes` exit 0 | closed |
| T-11-11 | Repudiation | a test that passes for the wrong reason (typoed shape, unasserted server span, port race) | low | mitigate | malformed-conversation theory has explicit arms and a throwing `_` arm (11-05-SUMMARY) | closed |
| T-11-12 | Tampering | the agent prompt or its pins edited while touching the prompt test | medium | mitigate | `AgentPromptCatalog.cs` unchanged since 8f01bdd; SHA-256 pins untouched | closed |
| T-11-13 | Tampering | a manifest id such as `../x` reading a file outside `cases/`, or a duplicate id collapsing two records | medium | mitigate | `_CASE_ID_PATTERN.fullmatch` + duplicate refusal before any path is built (`runner.py:249,276`) | closed |
| T-11-14 | Repudiation | the client recording a harness error while the host keeps spending on a long agent loop | low | mitigate | `DECISION_SPEC.timeout_s` 9000 pinned to C# constants by test (11-06) | closed |
| T-11-15 | Repudiation | a capped or partial run whose summary reads like a complete run | low | mitigate | `counts.labelled_not_run` and its header line (11-07) | closed |
| T-11-16 | Tampering | the new key moving a published score or a replay | medium | mitigate | `SUMMARY_VERSION`/`GRADER_VERSION` unchanged; `just replay decisions-…` matched 8 cases; `just replay-all` 8/8 | closed |
| T-11-17 | Repudiation | a grading failure replacing the run's own exit status and hiding where the summary is | low | mitigate | `grade_rc` captured in four recipe tails; parametrized tail test (11-08) | closed |
| T-11-18 | Tampering | a merged fixture with a different value (usage, id, latency, evidence) moving a golden response | medium | mitigate | golden responses byte-identical after the fixture merge; decision e2e 7 passed (11-09) | closed |
| T-11-19 | Tampering | write mode deleting a person's README or scratch file | low | mitigate | `DecisionDirectory.Write` logs `kept (not generated)` and deletes only owned files; 5 `DecisionDirectoryTests` | closed |
| T-11-20 | Tampering | the refactor changing generated bytes or loosening `--check` | medium | mitigate | `just decision-cases-check` up to date; `data/decision` byte-identical (11-10) | closed |
| T-11-21 | Repudiation | a D-72 claim or commit typed from memory | low | mitigate | D-72 check (`d-72 ok`) with citations copied from summaries (11-11) | closed |
| T-11-22 | Repudiation | a ledger row closed without its commit, out of order, or counts that disagree | low | mitigate | 3.1 ledger check `ledger 03.1 ok`, five-ledger check `five ledgers ok` (11-11) | closed |
| T-11-23 | Tampering | a docs-check range that misses D-72 | low | mitigate | justfile docs-check loop includes D-72 (`justfile:80`); `just docs-check` → `docs ok` | closed |
| T-11-24 | Repudiation | a README total or closure typed from memory, or the Phase 11 Complete row, the v1.1-complete sentence or the verification bullet written before verification | low | mitigate | totals check `todos completed 16 pending 0 carried 57 fixed 56 skipped 1`; `test_readme_drift.py` green (11-12) | closed |
| T-11-25 | Tampering | a frozen path or prompt extract-003 moved during the phase | medium | mitigate | `git diff --quiet v1.0 -- data evals schema python/src/carimbo_models dotnet/src/Carimbo.Extraction/PromptCatalog.cs` exit 0; extract-003 pin equal | closed |
| T-11-26 | Repudiation | a live recipe or paid call during v1.1 going unrecorded | medium | mitigate | 0 `live-eval.yml` runs after 2026-12-04T00:01:13Z; `docs/spikes` equal to v1.0; README US$0 for Phases 8–11 | closed |

*Status: open · closed · open — below high threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

T-11-SC is declared once per plan (12 times); it is one threat, listed once.

---

## Accepted Risks Log

No accepted risks.

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-12-16 | 27 | 27 | 0 | secure-phase (L1 grep-depth; register authored at plan time, auditor skipped by the short-circuit rule) |
| 2026-12-17 | 27 | 27 | 0 | secure-phase re-run after the WR-01..WR-04 review fixes: T-11-03..05 citations refreshed, mitigations still present (L1 grep-depth, short-circuit rule) |
| 2026-12-17 | 27 | 27 | 0 | secure-phase re-run after the IN-01..IN-07 review fixes: T-11-03..05 and T-11-10 citations refreshed, T-11-09 `.Message` count still 0, mitigations still present (L1 grep-depth, short-circuit rule) |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-12-16

## Security Audit 2026-12-17

| Metric | Count |
|---|---|
| Threats found | 27 |
| Closed | 27 |
| Open | 0 |
