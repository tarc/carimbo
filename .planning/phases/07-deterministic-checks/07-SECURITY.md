---
phase: "07"
slug: "deterministic-checks"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
created: "2026-12-03"
---

# Phase 07 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.
> The register is merged from the `<threat_model>` blocks of plans 07-01 to 07-15 (63 rows, 49 distinct threats: T-07-01 to T-07-48 plus T-07-SC, which appears once per plan and is merged here). The gsd-security-auditor verified it on 2026-12-03 at ASVS level 1, block_on high, against code and committed artifacts at HEAD a755ec5.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| DANFE PDF → barcode reader | The Api renders page 1 of a caller-supplied PDF with PDFium and decodes the Code 128 key with ZXingCpp; a pixel budget and a fixed set of reason strings bound what crosses back | Untrusted PDF bytes in; a 44-digit key or one of five fixed reason codes out |
| Agent → Tools host (recipient guard) | The guard reads `get_invoice` and `get_policy` itself and compares `recipient.tax_id` with `buyer_cnpj`; results never enter the model conversation | Synthetic invoice and policy data |
| Api → Anthropic API | Only the human-run paid recipes reach the provider with a key; the request bytes carry no barcode input | Provider key (secret), synthetic DANFE PDFs, model answers |
| Replay host | The replay-only Api holds no provider client and reads no key; `count-misses` and every replay refuse a host that does not answer `replay` | Committed fixtures (hash-verified), no secret |
| Human ↔ agent (spend and holdout) | Only the human runs paid recipes and types the D-49 test-split flag; each approval is recorded verbatim before the command is shown | Spend approvals, caps, the two test looks |
| Branch → GitHub | The branch was pushed and draft PR #14 opened after the human's `push-and-pr`; CI conclusions were read with `GH_TOKEN=$GITHUB_TOKEN` | Repository content; the token stays in the environment |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-07-01 | Repudiation | D-64, D-67 recorded after test contact | high | mitigate | D-64 and D-67 committed in 3ec9365 before the first reader commit, any spend or any test contact; D-67 names FREEZE_SHA and the counts-only `count-misses` | closed |
| T-07-02 | Tampering | docs-check range | low | mitigate | justfile:79 loops D-18..D-68; `docs_range_drift` in test_readme_drift.py | closed |
| T-07-03 | Denial of service | PdfiumZxingKeyReader on a huge MediaBox | high | mitigate | MaxPixels 25,000,000 checked before `Render` on page 0 only; one decode per request; 10 MiB body cap; BarcodeKeyReaderTests asserts `page_too_large` with 0 decodes | closed |
| T-07-04 | Elevation of privilege | PDFium parser bug on a hostile file | medium | accept | exact pins (Directory.Packages.props:9-10), narrow `PdfException` catch; see Accepted Risks Log | closed |
| T-07-05 | Spoofing | a barcode that differs from the printed key | medium | mitigate | key substituted before the strict parse; validator runs on the substituted invoice; KEY_ISSUER_CNPJ_MISMATCH test; trust assumption in D-64 | closed |
| T-07-06 | Tampering | cache identity of first attempts and repairs | high | mitigate | request built without barcode input; RawOutput and follow-ups use `response.Text`; BarcodeOverrideTests pins byte equality | closed |
| T-07-07 | Information disclosure | exception text from PDFium on the wire | low | mitigate | five fixed reason constants; the only catch returns `pdf_unreadable` | closed |
| T-07-48 | Tampering | decode seam of PdfiumZxingKeyReader | low | mitigate | delegate constructor is `internal`, visible to Carimbo.Extraction.Tests only; the Api uses the public constructor | closed |
| T-07-08 | Tampering | overrides.access_key_barcode | medium | mitigate | only JSON true/false accepted; fixed 400 text, no echo; EvalEndpointTests with sentinel payloads | closed |
| T-07-09 | Information disclosure | golden responses | low | mitigate | `AssertNoSecretsOrPaths` per scenario including `barcode_corrected` | closed |
| T-07-45 | Tampering | paid run sent with the barcode off through `--test-split-barcode-off` | medium | mitigate | the flag exists only in the CLI and the scripted e2e, not in the justfile; every published Phase 7 extraction summary records `access_key_barcodes: ["true"]` | closed |
| T-07-10 | Denial of service | concurrent decodes on the Api | low | accept | 10 MiB cap, fixed-time key auth, loopback binding; see Accepted Risks Log | closed |
| T-07-11 | Tampering | grades, headline rows and slices | high | mitigate | `grader-003` unchanged; grades independent of key evidence (test_key_source.py); `replay-all` 8/8 | closed |
| T-07-12 | Repudiation | key_source rows that do not add up | medium | mitigate | reconciliation tests in test_key_source.py and test_e2e_full_dataset.py | closed |
| T-07-43 | Tampering | test-split reader outcomes reaching the design or a gate before FREEZE_SHA | high | mitigate | every whole-dataset e2e passes `FULL_RUN_FLAGS` with `_assert_test_split_barcode_off`; reader tests use dev and skeleton PDFs only; D-64 hygiene rule | closed |
| T-07-13 | Information disclosure | count-misses over test fixtures | high | mitigate | temporary directory, one counts line, no grading, no case id, status or score (test_count_misses.py) | closed |
| T-07-14 | Denial of wallet | count-misses pointed at a paying host | high | mitigate | `check_replay_host` before any send; cap and reserve 0; `_with-replay-api` unsets both key variables and requires `replay-only` | closed |
| T-07-15 | Tampering | edited fixtures | medium | mitigate | `verify_fixtures` (MANIFEST sha256, key pattern, extra files) before any request | closed |
| T-07-16 | Tampering | an approve for an invoice addressed to another buyer | high | mitigate | ordinal comparison, as in DecisionRules rule 2; mismatch becomes a code-made reject with `decided_by recipient_guard`; RecipientGuardTests | closed |
| T-07-17 | Elevation of privilege | a guard call that fails or returns garbage | high | mitigate | failure or unreadable result becomes `tool_failed` escalate, never approve; RecipientGuardTests | closed |
| T-07-18 | Spoofing | a recipient misread as exactly the buyer's id | medium | accept | limit stated in D-65, README and docs/RESULTS.md; see Accepted Risks Log | closed |
| T-07-19 | Repudiation | a guard-made decision reported as the model's | medium | mitigate | `model_decision`, `decided_by` and `recipient_guard` on every response; golden `recipient_guard_override.json` | closed |
| T-07-20 | Information disclosure | decision golden files | low | mitigate | `AssertNoSecretsOrPaths` on every decision scenario | closed |
| T-07-21 | Information disclosure | key-shaped strings in exported decision entries | high | mitigate | entries copied verbatim with no headers; `just secrets-check` ok | closed |
| T-07-22 | Denial of wallet | a decision replay against a paying host | high | mitigate | same controls as T-07-14; Tools host started with keys unset | closed |
| T-07-23 | Tampering | edited decision fixtures | medium | mitigate | `verify_fixtures` before any case is sent | closed |
| T-07-24 | Repudiation | first pass read as an independent repair-0 run | medium | mitigate | definition and table labels carry "same first answers; not an independent run (D-66)" | closed |
| T-07-25 | Denial of wallet | an unapproved, repeated or uncapped dev re-run | high | mitigate | miss count, `approve-spend 0.10 0.03` recorded (d920d33) before the run, `tree-unchanged`; spent US$0 | closed |
| T-07-26 | Information disclosure | key-shaped strings in exported dev entries | high | mitigate | `secrets ok`; entries have no headers | closed |
| T-07-27 | Tampering | a run recorded with the wrong configuration or the barcode off | medium | mitigate | committed summary config single-valued (haiku-5-5, medium, extract-003, repairs 2, 32000, read_write, barcode true) | closed |
| T-07-44 | Tampering | a gate baseline rebuilt from a partial run | medium | mitigate | gate.py refuses an incomplete summary; ci-subset.json names the complete dev report | closed |
| T-07-28 | Denial of wallet | an unapproved, repeated or uncapped decision run | high | mitigate | approvals recorded before each attempt (49cad54, 944a679); attempt 1 stopped at US$0; reserve argument added (38dc9aa) with validation; spent US$0.00822860 of US$0.20. Recorded deviation below | closed |
| T-07-29 | Information disclosure | key-shaped strings in exported decision entries | high | mitigate | `secrets ok` | closed |
| T-07-30 | Denial of wallet | an unapproved or uncapped test run | high | mitigate | count, `approve-look 0.10 0.03` (bfbba29), tree check against FREEZE_SHA, D-49 flag typed by the human; spent US$0.01543561 | closed |
| T-07-31 | Repudiation | a second look or a post-look tweak | high | mitigate | FREEZE_SHA 1fa2eaf before count, approval and run; one Phase 7 test report per model; no code change since FREEZE_SHA | closed |
| T-07-32 | Information disclosure | key-shaped strings in Haiku test entries | high | mitigate | `secrets ok` | closed |
| T-07-33 | Tampering | a look run with another configuration | medium | mitigate | test summary config single-valued and identical to dev | closed |
| T-07-34 | Denial of wallet | an unapproved or uncapped Sonnet test run, or a workspace-limit stop | high | mitigate | cap from the count (US$2.04), `approve-look 2.04 0.18` (700ab0f), tree and freeze checks, D-49 flag typed by the human; spent US$0.45110010, no infrastructure stop. Recorded gap below | closed |
| T-07-35 | Repudiation | a change between the two looks | high | mitigate | `git diff --quiet FREEZE_SHA HEAD -- dotnet python justfile` exit 0; `replay-all` 8/8 | closed |
| T-07-36 | Information disclosure | key-shaped strings in Sonnet test entries | high | mitigate | `secrets ok` | closed |
| T-07-37 | Tampering | a look run with another configuration (Sonnet) | medium | mitigate | summary config single-valued (claude-sonnet-5-5, barcode true) | closed |
| T-07-38 | Denial of wallet | an unapproved run, or one past the US$5 phase cap | high | mitigate | budget check and `approve-spend 0.40 0.03`; spent US$0.21909890; Phase 7 total US$0.69386321 | closed |
| T-07-39 | Repudiation | the literal run read as paired with repair-2 | medium | mitigate | README and 07-14-SUMMARY label it an independent sample (D-66) | closed |
| T-07-40 | Information disclosure | key-shaped strings in repair-0 entries | high | mitigate | `secrets ok` | closed |
| T-07-41 | Tampering | a figure that drifted from its summary | medium | mitigate | `results --check README.md --check docs/RESULTS.md` exit 0; test_results_drift passes | closed |
| T-07-42 | Repudiation | an overclaimed gain or a hidden limit | medium | mitigate | RESULTS shows "inconclusive" and "no change" verdicts, the image caveat and the D-07 limit; README matches | closed |
| T-07-46 | Repudiation | phase marked verified on a local run only | medium | mitigate | check runs contract, dotnet, python completed/success on f9317d5; remote SHA equals f9317d5; later commits touch .planning only | closed |
| T-07-47 | Information disclosure | the GitHub token used for the check-run read | low | mitigate | token never in a tracked file; passed only via `GH_TOKEN`. Recorded deviation below | closed |
| T-07-SC | Tampering | npm/pip/cargo installs; NuGet packages with native assets | high | mitigate | no change to pyproject, uv.lock or workflows; PDFtoImage 5.4.0 and ZXingCpp 0.5.3 pinned exactly and referenced only by Carimbo.Extraction; no ZXing.Net SkiaSharp binding | closed |

*Status: open · closed · open — below high threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

### Recorded deviations and gaps

1. **T-07-28.** 07-11-PLAN.md says an exit-3 cap stop is kept and not rerun. Attempt 1 exited 3 with US$0 spent because `just decisions` did not forward the approved reserve and the runner used its US$0.25 default (above the US$0.20 cap). The human chose "Add reserve arg"; commit 38dc9aa added the argument with a decimal check and a reserve-at-most-cap check, and a new approval was typed before attempt 2. Caps and approvals held throughout.
2. **T-07-34.** The register expects the workspace monthly limit to be stated before the Sonnet look. The checkpoint asked for it at every Phase 7 approval and advised confirming at least the cap's headroom; the human never stated the limit or the month-to-date spend. No workspace-limit stop occurred and nothing paid is pending. The remaining controls are present, so the threat is closed with this gap on record.
3. **T-07-47.** The register says Claude runs no push, pull request or dispatch. The orchestrator pushed the branch and opened draft PR #14 after the human replied `push-and-pr` (07-15-SUMMARY.md). This is a human-authorized deviation from the register text; the disclosure threat itself is mitigated.
4. 07-12-SUMMARY.md and 07-13-SUMMARY.md have no `## Threat Flags` section. The auditor confirmed directly that no .NET or Python code changed after FREEZE_SHA and the only justfile change is the docs-check range (D-68).

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| AR-07-01 | T-07-04 | A PDFium parser bug on a hostile PDF cannot be mitigated in this repo; the natives are pinned exactly, the catch is narrow and returns a fixed reason, and all inputs are synthetic (D-14) | plan-time disposition `accept` in the 07-02 threat register | 2026-11-30 |
| AR-07-02 | T-07-10 | Concurrent decodes on the Api are bounded by the 10 MiB body cap, key auth and loopback binding; the eval endpoint is not a public service | plan-time disposition `accept` in the 07-03 threat register | 2026-11-30 |
| AR-07-03 | T-07-18 | A recipient tax id misread as exactly the buyer's id passes the guard; the limit is stated in D-65, README and docs/RESULTS.md and was measured only on synthetic data | plan-time disposition `accept` in the 07-06 threat register | 2026-11-30 |

*Accepted risks do not resurface in future audit runs.*

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-12-03 | 49 | 49 | 0 | gsd-security-auditor (ASVS 1, block_on high) |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-12-03

## Security Audit 2026-12-03

| Metric | Count |
|---|---|
| Threats found | 49 |
| Closed | 49 |
| Open | 0 |

Re-checked at L1 after the eight code review fixes, at 3047776: the pixel budget still runs before `Render` in PdfiumZxingKeyReader (T-07-03), a failed gray conversion now returns `no_symbol` (IN-05), and a recipient guard tool failure is still a fail-closed `tool_failed` escalate that now keeps the status guard record (WR-02, T-07-16/17). Register unchanged.
