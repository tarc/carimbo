---
phase: "08"
slug: "grader-and-test-findings"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
created: "2026-12-09"
---

# Phase 08 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.
> The register is merged from the `<threat_model>` blocks of plans 08-01 to 08-09 (31 rows, 23 distinct threats: T-08-01 to T-08-22 plus T-08-SC, which appears once per plan and is merged here). Every threat was authored at plan time with disposition `mitigate`; at ASVS level 1 the orchestrator verified each mitigation at grep depth on the final tree (8044e72) and found none open, so the auditor short-circuit applied. No SUMMARY raised a threat flag.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| model raw output → offline grader | the grader's schema verdict is published evidence | untrusted model JSON text |
| model output → `Wire.Options` parse boundary | untrusted JSON becomes a typed Invoice only through this options object | untrusted model JSON text |
| configuration → Api startup | a misconfigured model id must stop the host, not reach the provider | configuration values |
| prompt texts → cache keys and published runs | a silent prompt edit would invalidate frozen evidence | prompt source, SHA-256 pins |
| committed DANFE text and prompt source → label guard | the guard must fail when what it names is missing | synthetic DANFE text |
| committed DANFE text → ground-truth guarantee (D-05) | the guarantee holds only if the guard can see a missing or truncated value | synthetic DANFE text and XML |
| local services → network | the Jaeger UI and OTLP receivers have no authentication (REPO-05) | traces (no secrets, no PDF content) |
| package registry → dev environment | a new direct dependency enters the lock | `pyyaml==6.0.3` wheels and sdist |
| published summaries → reviewer | the published verdicts must not move silently | committed summaries |
| committed fixtures → replay-mode Api | recorded answers replayed without a provider | committed fixtures, no secret |
| plan summaries and tests → decision record, ledgers and README | readers trust the stated closures, figures and review states | documentation |
| planning state → todo bookkeeping | later planners read Pending Todos to see what is still open | planning files |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Evidence | Status |
|-----------|----------|-----------|----------|-------------|------------|----------|--------|
| T-08-01 | Tampering | `load_schema_validator` pattern check | medium | mitigate | `re.fullmatch` pattern keyword and `FormatChecker()` date check; newline and impossible-date tests (Tasks 1 and 2) | `re.fullmatch` pattern keyword and `FormatChecker()` in `grader.py`; newline and impossible-date tests (31c7549, 2a686f1) | closed |
| T-08-02 | Tampering | duplicate-key smuggling in a raw answer | medium | mitigate | `_reject_duplicate_keys` hook grades it (False, False) in both orders (Task 2, D-13) | `_reject_duplicate_keys` hook in `grader.py`; both-order tests (2a686f1) | closed |
| T-08-03 | Repudiation | a silently moved published verdict or a label bump | low | mitigate | label guard in Task 1; plan 08-07 regrades every published run and stops for the human on any difference (D-02, D-03) | `GRADER_VERSION = "grader-003"` unchanged in `summary.py`; 08-07 regrade `published_diff=3 old_diff=0`, D-03 `accept-preexisting` recorded | closed |
| T-08-04 | Tampering | a totals label satisfied by a longer label (VALOR DO ICMS by VALOR DO ICMS ST) | low | mitigate | anchored match at a cursor plus the value check; negative tests (Tasks 1 and 2, D-08, D-09) | `totals_block_problems` cursor walk with values; 9 `totals_walk` negatives (84b366f, c9e10f9) | closed |
| T-08-05 | Tampering | a render test writing under data/ | low | mitigate | render into tmp_path only; `git diff --quiet v1.0 -- data` in Task 3 | render into `tmp_path`; `git diff --quiet v1.0 -- data` exits 0 (11b8244) | closed |
| T-08-06 | Tampering | a short item value proven by another row's text | low | mitigate | region equality plus line-start walk; negative tests with a repeated unit and quantity (Tasks 1 and 2, D-08) | region equality plus line-start walk; repeated unit/quantity negatives (b97f820, 3325b48) | closed |
| T-08-07 | Repudiation | a non-printing value silently excluded | medium | mitigate | no exclusion list; Task 3 human checkpoint (D-07) | no exclusion list; `## D-07 check` in 08-03-SUMMARY (90 of 90 text cases) | closed |
| T-08-08 | Information disclosure | a compose port published off loopback or `network_mode: host` | medium | mitigate | parsed-port check with the `127.0.0.1` literal only, every D-12 form as a negative test (Tasks 1 and 3) | `compose_exposure_problems` over `yaml.safe_load`; 14 off-loopback forms and 2 `network_mode: host` negatives (33f9b0d, 9105af6) | closed |
| T-08-09 | Elevation of privilege | unsafe YAML loading | low | mitigate | `yaml.safe_load` only; guard grep for the unsafe loader (Task 3) | `yaml.safe_load` only; 0 occurrences of `yaml.load(` in `test_repo_layout.py` | closed |
| T-08-10 | Tampering | duplicate-property smuggling (first value invalid, last valid) | medium | mitigate | `AllowDuplicateProperties = false`; Domain and extractor tests in both orders (Task 1, IN-07) | `AllowDuplicateProperties = false` in `Wire.cs`; Domain and extractor tests in both orders (964e025) | closed |
| T-08-11 | Tampering | an aliased or flags enum silently drifting the parser from the schema | low | mitigate | fail fast in `EnumNames` and `CreateConverter`; tests with test-local enums (Task 2, IN-05) | `EnumNames`/`CreateConverter` throw `InvalidOperationException` for `[Flags]` and aliased enums; test-local enums (d25db6d) | closed |
| T-08-12 | Information disclosure | a parse error echoing the model's value | low | mitigate | no-echo assertion over the whole spelling matrix (Task 2, IN-08); the duplicate message names a schema property only | no-echo Theory over `TaxIdKindSpellings` (d25db6d) and the extractor loop (b24b9b3) | closed |
| T-08-13 | Denial of service | blank `Extraction:Model` reaching requests | low | mitigate | startup refusal naming the key; Theory rows (Task 1, IN-04) | `Extraction:Model must not be blank.` in `Program.cs`; empty and whitespace Theory rows (37137fe) | closed |
| T-08-14 | Tampering | a prompt text or hash edited under an existing version | low | mitigate | version-keyed pins with completeness (Task 2, IN-02); residual: an edited hash value is visible only in review, accepted because no test can read history | `PinnedPromptSha256` dictionary plus `Every_prompt_version_has_exactly_one_pin` (b24b9b3); residual stated in the plan | closed |
| T-08-15 | Information disclosure | repair feedback echoing a value for NULL_VALUE | low | mitigate | exact-sentence and no-marker test (Task 2, IN-06) | `The_null_value_rule_has_its_fixed_sentence_and_echoes_no_value` in `RepairLoopTests.cs` (b24b9b3) | closed |
| T-08-16 | Repudiation | a moved schema-validity count hidden by the replay projection | medium | mitigate | regrade of every published run against both graders; human checkpoint on any difference (Tasks 2 and 3, D-02, D-03) | regrade of 14 runs with both graders (01958fe, 84f3ce0); `## D-03 decision` recorded verbatim (7c3c3f0) | closed |
| T-08-17 | Information disclosure | a provider key read during the regrade | low | mitigate | replays only through `_with-replay-api` (replay-only Api, both key variables unset, D-53); no secretspec, no live recipe | replays only through the replay-only Api; the driver names no key variable and no secretspec | closed |
| T-08-18 | Tampering | a regrade or replay writing into evals/ | low | mitigate | every `--out` is a `mktemp -d` scratch path; `grade` refuses published directories; `git diff --quiet v1.0 -- evals data/dataset` (Task 2) | every output under a `mktemp -d` scratch path; `git diff --quiet v1.0 -- evals data/dataset` exits 0 | closed |
| T-08-19 | Repudiation | a ledger row closed without its fixing commit, or a D-69 claim beyond the evidence | low | mitigate | ledger check requires a commit SHA per fixed row and agreeing counts (Task 2); D-69's regrade evidence and D-03 outcome copied verbatim from 08-07-SUMMARY.md (Task 1) | ledger check printed `ledgers ok` (0deda61); D-69 copies the 08-07 regrade line and D-03 outcome (e089e4c) | closed |
| T-08-20 | Tampering | a docs-check range that misses D-69 | low | mitigate | `just docs-check` and `docs_range_drift` (Task 1) | docs-check range D-18 to D-69 in justfile, AGENTS.md and README.md; `just docs-check` prints `docs ok` | closed |
| T-08-21 | Repudiation | a README claim beyond the evidence, or a Phase 8 Status row or verification bullet written before verification | low | mitigate | figures copied from 08-07-SUMMARY.md and D-69, the printed-text claim tied to 08-03's D-07 outcome, `test_readme_drift.py` status and verification drift checks, human-check in Task 2's verify, harvested at end of phase (`human_verify_mode: end-of-phase`) | README figures copied from 08-07-SUMMARY and D-69 (b07193e); Status row `In progress`, no Phase 8 verification bullet before verification | closed |
| T-08-22 | Tampering | a todo completed while its finding is still open, or another pending todo line dropped from STATE.md | low | mitigate | Task 2 starts only after 08-08-SUMMARY.md shows `ledgers ok`; the STATE.md check requires 0 folded links and exactly 11 remaining pending links (Task 2) | five todos in `todos/completed`; STATE.md check `linked 11 present 11` (411aa7b) | closed |
| T-08-SC | Tampering | npm/pip/cargo installs (one row per plan, merged) | high | mitigate | Eight plans add no package; 08-04 adds `pyyaml==6.0.3`: package-legitimacy gate: blocking human checkpoint (Task 2), exact pin, hashes already in the lock, two-line lock diff checked (Task 3) | `## Package check` in 08-04-SUMMARY ("approved", 2026-12-09T23:03:34Z, PyPI sdist sha256 equal to `uv.lock`) recorded before the pin (eea0431); `uv.lock` diff vs v1.0 is 2 added lines (9105af6) | closed |

*Status: open · closed · open — below high threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on (high) count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Accepted Risks Log

No accepted risks. T-08-14 keeps the residual its plan states (an edited hash value under an existing prompt version is visible only in review, because no test can read history); the threat itself is mitigated by the version-keyed pins and the completeness test.

*Accepted risks do not resurface in future audit runs.*

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-12-09 | 23 | 23 | 0 | secure-phase (orchestrator, ASVS 1 grep-depth short-circuit) |
| 2026-12-10 | 23 | 23 | 0 | secure-phase re-run on 484f34e after the review fixes (orchestrator, ASVS 1 grep-depth short-circuit; T-08-01, T-08-02, T-08-06 and T-08-10 re-checked in the touched files) |
| 2026-12-11 | 23 | 23 | 0 | secure-phase re-run on 56ef067 after the round-2 review fixes IN-05, IN-06, IN-07 (orchestrator, ASVS 1 grep-depth short-circuit; T-08-01, T-08-02, T-08-06 and T-08-10 re-checked: `re.fullmatch`, `FormatChecker()`, `_reject_duplicate_keys` and the new `_in_int32` bound in `grader.py`, `AllowDuplicateProperties = false` in `Wire.cs`; their tests green) |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-12-09

## Security Audit 2026-12-10

| Metric | Count |
|---|---|
| Threats found | 23 |
| Closed | 23 |
| Open | 0 |
