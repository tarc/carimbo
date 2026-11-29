---
phase: "06"
slug: "gated-ci-and-results"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
created: "2026-11-29"
---

# Phase 06 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.
> The register is merged from the `<threat_model>` blocks of plans 06-01 to 06-21 (79 rows, 59 unique IDs; T-06-SC appears once per plan and is merged with every clause kept). The gsd-security-auditor verified it on 2026-11-29 at ASVS level 1, block_on high.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| Api → Anthropic API | The gateway sends requests with the provider key; only the paid recipes reach it | Provider key (secret), synthetic DANFE PDFs, model answers |
| Replay host | The replay-only Api holds no provider client and reads no key; cache locked to read_only | Committed fixtures (hash-verified), no secret |
| PR CI (`ci.yml`) | Runs on every PR, including forks; no secrets; gate replays committed fixtures | Public repo content only |
| Live tier (`live-eval.yml`, environment `live-eval`) | Dispatch-only, required reviewer, `main` only, dedicated workspace key with a US$5 monthly limit | Provider key (environment secret), dispatch inputs (validated) |
| Human ↔ agent (spend and holdout) | Only the human runs paid recipes and types the D-49 test-split flag; approvals are recorded verbatim before commands are shown | Spend approvals, caps, holdout looks |
| Committed artifacts | `evals/reports`, `evals/fixtures`, `evals/gate` are written only by `publish`/`gate`; figures in docs are checked against them | Model answers on synthetic data, no secrets |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-06-01 | Tampering | overrides.effort | medium | mitigate | Ordinal allow-list (LlmEfforts.TryParse), fixed 400 message, value never echoed (EvalEndpoint.cs) | closed |
| T-06-02 | Tampering | response cache | high | mitigate | Effort keyed in llm-cache-key-3/-4; old keys unchanged (LlmCacheKey.cs, CacheKeyTests) | closed |
| T-06-03 | Repudiation | cost accounting | medium | mitigate | pricing.json anthropic-2026-11-12 with Haiku 5.5 and corrected Sonnet cache read (PricingTests) | closed |
| T-06-04 | Repudiation | holdout declared after the fact | high | mitigate | D-51/D-52 committed in 4e8ec59 before any paid commit; unseen check before the approval | closed |
| T-06-05 | Repudiation | spend beyond cap | medium | mitigate | US$12 total and per-step caps in D-50 and AGENTS.md | closed |
| T-06-06 | Repudiation | results prose/tables | high | mitigate | results.py block_problems and figure_problems in py-check; `results --check` exits 0 | closed |
| T-06-07 | Tampering | marker/anchor paths | low | mitigate | Sources confined to evals/results or evals/reports summary.json/run.json (results.py) | closed |
| T-06-08 | Denial of service | oversized summary | low | accept | load_summary refuses files over 64 MB; see Accepted Risks Log | closed |
| T-06-09 | Tampering | summary grades | high | mitigate | Regrade equality test; SUMMARY_VERSION 4 and grader-003 unchanged | closed |
| T-06-10 | Tampering | test-split barrier | high | mitigate | ci-subset applied before the D-49 refusal; refusal block byte-identical to the phase base | closed |
| T-06-11 | Tampering | --effort | low | mitigate | CLI choice list; the endpoint validates again | closed |
| T-06-12 | Information disclosure | key on replay path | high | mitigate | Replay branch returns before ProviderKey.Resolve; test with both keys set sees no connection | closed |
| T-06-13 | Elevation of privilege | cache-mode override | high | mitigate | Locked read_only rejects other modes on both routes (ReplayModeTests) | closed |
| T-06-14 | Tampering | replay reported as live | medium | mitigate | Hits carry HttpAttempts 0; /eval/mode; replay refuses a live host | closed |
| T-06-15 | Tampering | malformed fixture | low | accept | Malformed entry is a cache miss, which fails the gate; see Accepted Risks Log | closed |
| T-06-16 | Denial of wallet | model-probe / eval-run | high | mitigate | Probe per-call reserve and US$0.25 cap; eval-run requires cap and reserve | closed |
| T-06-17 | Tampering | holdout via recipe | high | mitigate | No test-split literal in the justfile; `_test_split_leaks` asserted | closed |
| T-06-18 | Information disclosure | key in recipe output | high | mitigate | KEY_ECHO scan over the whole justfile (test_repo_layout) | closed |
| T-06-19 | Tampering | fixture files | high | mitigate | SHA-256 per entry in MANIFEST, verified before any replay request | closed |
| T-06-20 | Elevation of privilege | test split via replay | high | mitigate | Host mode checked first; cap and reserve 0; host structurally keyless | closed |
| T-06-21 | Tampering | published directories | medium | mitigate | publish refuses an existing target, atomic rename; grade --out refuses report dirs | closed |
| T-06-22 | Information disclosure | secrets in cache entries | high | mitigate | Entry keys hold no headers; secrets-check clean over evals/ | closed |
| T-06-23 | Tampering | baseline edited | medium | mitigate | Baseline updates only from a complete replay with matching identity and case set | closed |
| T-06-24 | Repudiation | silent cache miss | high | mitigate | Cache miss is a gate violation naming the re-record path; no waiver option | closed |
| T-06-25 | Information disclosure | key in replay recipes | high | mitigate | Replay recipes run under `env -u` for both key variables | closed |
| T-06-26 | Denial of wallet | unapproved/repeated probe | high | mitigate | Approval af369ac precedes the probe; one probe; 8/8 calls within US$0.25 | closed |
| T-06-27 | Information disclosure | key in probe doc | high | mitigate | secrets-check clean on docs/spikes/04-haiku-55-probe.md | closed |
| T-06-28 | Repudiation | effort picked silently | medium | mitigate | Blocking-human gate; verbatim `matched-medium` recorded (3b51071) | closed |
| T-06-29 | Denial of wallet | dev run | high | mitigate | Approval f67056c before the run; cap US$1.00 in run.json | closed |
| T-06-30 | Information disclosure | key-shaped strings in fixtures | high | mitigate | secrets-check clean over evals/fixtures and evals/reports | closed |
| T-06-31 | Tampering | wrong run configuration | medium | mitigate | Every case of the three reports shows the expected model, effort, prompt, repairs, max_tokens, cache mode | closed |
| T-06-32 | Information disclosure | secrets in PR CI | high | mitigate | ci.yml has no `secrets.` and no pull_request_target (test_repo_layout) | closed |
| T-06-33 | Tampering | hand-edited baseline | medium | mitigate | ci-subset.json written once by the gate (eeafa8a); check is equality against a replay | closed |
| T-06-34 | Repudiation | exclusions hiding failures | medium | mitigate | declared_exclusions empty; exclusions printed first by every gate command | closed |
| T-06-35 | Denial of wallet | Sonnet check | high | mitigate | Approval 0340baa before the run; cap US$1.50 | closed |
| T-06-36 | Tampering | holdout in the check | high | mitigate | Check run holds 10 dev ids only | closed |
| T-06-37 | Denial of wallet | test-split spend | high | mitigate | Human caps recorded verbatim; run caps 0.70, 7.90, 6.53; re-run approved under D-61 | closed |
| T-06-38 | Tampering | holdout before declarations | high | mitigate | Unseen check b5cc11b right before approval e1a2884; D-51/D-52 earlier | closed |
| T-06-39 | Elevation of privilege | test split by automation | high | mitigate | No flag in the justfile; CLI refuses; the human typed the flag | closed |
| T-06-40 | Denial of wallet | Sonnet test or resume | high | mitigate | Separate recorded approvals; Sonnet test spend 6.50 recorded / 6.63 billed, within US$7.90 | closed |
| T-06-41 | Repudiation | selective publication | high | mitigate | Both test runs published; attempt 1 listed in 06-20 and D-61; cache-key equality verified | closed |
| T-06-42 | Information disclosure | key-shaped strings in test fixtures | high | mitigate | secrets-check clean | closed |
| T-06-43 | Information disclosure | fork-PR key exfiltration | high | mitigate | live-eval.yml dispatch-only; reviewer and main-only policy confirmed by API; no repo-level secrets | closed |
| T-06-44 | Tampering | dispatch-input injection | high | mitigate | `${{` only in env; bare `just live-ci`; allow-list and Decimal check via argv | closed |
| T-06-45 | Information disclosure | branch-edited workflow prints key | high | mitigate | Branch policy `main` and required reviewer confirmed by API; Console limit attested by the maintainer | closed |
| T-06-46 | Denial of wallet | runaway live spend | medium | mitigate | Cap ≤ US$0.25, reserves, concurrency group; budget abort e2e passes | closed |
| T-06-47 | Elevation of privilege | holdout from live tier | high | mitigate | Recipe fixes `--split dev --ci-subset`; workflow has no split input | closed |
| T-06-48 | Repudiation | figure drift | high | mitigate | RESULTS.md 9 blocks and 13 anchors, README 1 block and 4 anchors, all checked | closed |
| T-06-49 | Repudiation | dev read as holdout | medium | mitigate | Headline sources are test reports; dev section labelled "Dev evidence (not a result)" | closed |
| T-06-50 | Repudiation | unlinked runs | medium | mitigate | RUN_LINK covers evals/reports with negative tests (test_readme_drift) | closed |
| T-06-51 | Tampering | stored refusal served to read_write | medium | mitigate | IsServable excludes refusal/max_tokens outside read_only (CachingLlmGateway) | closed |
| T-06-52 | Repudiation | resume bundled with approval | medium | mitigate | 06-17 resume record 61a95b5 precedes the Sonnet approval f3cea08 | closed |
| T-06-53 | Information disclosure | key on read_only path | high | mitigate | read_only recipes skip the key and unset both variables; recipe e2e with a placeholder key | closed |
| T-06-54 | Denial of wallet | paid mode loses key check/cap | medium | mitigate | Paid modes keep `_with-provider-key` and caps (test_repo_layout) | closed |
| T-06-55 | Tampering | tests pollute .cache | low | mitigate | Recipe e2e snapshots .cache and uses CARIMBO_REPLAY_CACHE_DIR | closed |
| T-06-56 | Tampering | overrides.max_tokens | medium | mitigate | 1..128000 integer check with fixed message; defensive check in the extractor; CLI bounds | closed |
| T-06-57 | Denial of wallet | 32000 output cost | medium | mitigate | Pinned in eval-run and live-ci; D-59 worst-case figures; 06-15 per-case ceilings | closed |
| T-06-58 | Repudiation | replay at another cap | medium | mitigate | max_tokens keyed in the cache; part of the gate identity; recorded in config.max_tokens | closed |
| T-06-SC | Tampering | packages and actions | high | mitigate | No change to Directory.Packages.props, csproj, pyproject.toml, uv.lock or devenv files; only new action actions/upload-artifact@v7 | closed |

*Status: open · closed · open — below high threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| AR-06-01 | T-06-08 | Summaries are committed, reviewed files; `compare.load_summary` refuses files over 64 MB and the results tool loads through it | Plan 06-04 threat model; verified by gsd-security-auditor | 2026-11-29 |
| AR-06-02 | T-06-15 | A malformed cache entry is read as a miss, never an exception, and a miss fails the gate as a cache-miss violation | Plan 06-07 threat model; verified by gsd-security-auditor | 2026-11-29 |

*Accepted risks do not resurface in future audit runs.*

---

## Informational Notes (not open threats)

- **06-11 process incident.** An executor ran `just live-ci` twice with valid inputs against the rule that agents never run a paid recipe. The code controls held (inputs validated before the key, cap ≤ US$0.25, the secretspec fallback failed with exit 1); no `evals/runs/live-*` directory exists and nothing was spent. Residual: `_with-provider-key` sets SECRETSPEC_REASON itself, so an agent that runs a paid recipe could fetch a stored key (pre-existing D-10 design).
- **D-61 departures.** The no-rerun clauses of T-06-37/T-06-40 and the capped-run clause of T-06-41 were set aside for the Sonnet test run under the human's recorded `approve-rerun`; the no-second-look property was re-verified by cache key.
- **Runner accounting gap (known defect, D-61).** A billed attempt whose case ends as `infrastructure_failure` is left out of `spent_usd`; cap enforcement still charged the reserve as assumed spend, so the caps held.
- **Reserve not recorded.** `reserve_usd` is not stored in run.json; the typed reserve is evidenced by the SUMMARYs and the justfile's required argument.
- **Pending post-merge checks.** The two live dispatches and the first CI run of `just replay-gate` are UAT items, not security gaps.

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-11-29 | 59 | 59 | 0 | gsd-security-auditor (opus), ASVS L1, block_on high |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-11-29
