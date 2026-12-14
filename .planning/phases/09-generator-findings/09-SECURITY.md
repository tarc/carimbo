---
phase: "09"
slug: "generator-findings"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
created: "2026-12-14"
---

# Phase 09 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.
> The register is merged from the `<threat_model>` blocks of plans 09-01 to 09-07 (26 rows, 20 distinct threats: T-9-01 to T-9-19 plus T-9-SC, which appears once per plan and is merged here). Every threat was authored at plan time with disposition `mitigate`; at ASVS level 1 the orchestrator verified each mitigation at grep depth on the final tree (b794228) and found none open, so the auditor short-circuit applied. No SUMMARY raised a threat flag.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| generator code → committed evidence | `data/skeleton` and `data/dataset` are frozen evidence (DEBT-17); a generator change must not move a byte | synthetic XML, PDFs, manifests |
| CLI docstring → reviewer | readers trust the stated import isolation | documentation |
| Faker-drawn text → generated ground truth | a drawn name becomes `dest/xNome`, which the extraction rule reads up to the first ` - ` | synthetic names |
| `write_image_only_pdf` → the rest of the process | reportlab's module global and the environment are shared with any other PDF writer in the process | process state |
| committed evidence and plan summaries → decision record and ledgers | readers trust the stated closures, figures and commits | documentation |
| D-70, ledgers and plan summaries → README | readers trust the stated changes, figures and review states | documentation |
| decision record → readers of main | reviewers trust docs/DECISIONS.md to show how each decision changed | documentation |
| planning state → todo bookkeeping | later planners read Pending Todos to see what is still open | planning files |
| package registry → dev environment | no package is added or changed in this phase | none |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Evidence | Status |
|-----------|----------|-----------|----------|-------------|------------|----------|--------|
| T-9-01 | Tampering | generator refactor (`common.py`, `cli.py`, `quota.py`) silently changing committed bytes | medium | mitigate | `just datagen-check`, `just dataset-check`, `git diff --quiet v1.0 -- data` (09-01) | `git diff --quiet v1.0 -- data evals schema python/src/carimbo_models` exits 0 on the final tree | closed |
| T-9-02 | Tampering | recipient-name input to the generator (a ` - ` in a drawn name) | medium | mitigate | `ensure_recipient_name` raises `ValueError` naming the case in both builders; builder tests (09-02) | `spec.py:380` guard, called at `spec.py:501` and `dataset_spec.py:246`; `test_recipient_name_guard.py` refuses/accepts tests, the committed-data scan through the guard itself, and both builder tests. Review rounds 1 and 3 closed both edges: WR-01 (e5b0fba, trailing ` -`) and WR-02 (85fee13, leading `- `); the guard now refuses any name unless the stub's first separator is the one after it, and `"ACME -"`, `"-"` and `"- ACME"` are among the refused cases (`test_recipient_name_guard.py:42`); `09-REVIEW-DISPOSITION.md` reads `open: 0` | closed |
| T-9-03 | Repudiation | a ledger row closed without its commit or reason, or counts that disagree | low | mitigate | ledger check: SHA per fixed row, IN-04 reason tokens, D-70 for IN-06 and IN-07, agreeing open counts (09-05) | `04-REVIEW-DISPOSITION.md` rows cite a commit per fixed row, IN-04 `skipped` with its reason, `open: 0` | closed |
| T-9-04 | Repudiation | a docstring isolation claim the code does not honour (WR-03) | low | mitigate | fresh-interpreter test of `check` and `build` with a positive control (09-01) | `test_datagen_imports.py`: `sys.executable -c` subprocess, `test_a_skeleton_command_loads_no_twin_only_package` and the positive control `test_importing_the_dataset_module_loads_every_twin_only_package` | closed |
| T-9-05 | Information disclosure | a real taxpayer name added as a test input | low | mitigate | synthetic `ACME - COMERCIO LTDA` and made-up variants only; nothing written under data/ (D-14) | synthetic inputs in `test_recipient_name_guard.py` and `test_dataset_check.py`; data unchanged since v1.0 | closed |
| T-9-06 | Tampering | a twin manifest tag contradicting the twin's own measured flag (WR-04) | low | mitigate | `_twin_tags` drops the inherited tag, `_with_barcode_tag` derives it from the case's own flag; tests both ways (09-03) | `dataset.py:89`, `dataset.py:98`; `test_dataset_tags.py` both directions, `test_barcode_unreadable_is_tagged_exactly_when_the_flag_is_false` | closed |
| T-9-07 | Tampering | `useA85` or `SOURCE_DATE_EPOCH` left changed by a twin write | low | mitigate | `_pinned_pdf_state` restores both on normal and raising exits, tolerant pop (09-03) | `scan.py` `try/finally` restores `rl_config.useA85` and pops or resets `SOURCE_DATE_EPOCH`; `test_writing_a_pdf_restores_source_date_epoch`, `test_writing_a_pdf_restores_the_reportlab_a85_setting` | closed |
| T-9-08 | Tampering | unifying the ST code set on an unordered set, changing the `rng.sample` stream | medium | mitigate | ordered tuple stays the one definition; ordering test and `just dataset-check` (09-04) | `dataset_spec.py:84` `ST_CODES: tuple[str, ...]`; `test_dataset_tags.py` asserts the tuple and no `_ST_CODES` | closed |
| T-9-09 | Repudiation | a D-70 figure typed from memory | low | mitigate | figure check computes every quoted figure from summary.json, manifest.json and nfe-0087.xml (09-05) | re-computed during UAT test 2: slice counts from `manifest.json` and blur figures from both test-split `summary.json` files match D-70 | closed |
| T-9-10 | Tampering | a docs-check range that misses D-70 | low | mitigate | `just docs-check` and `docs_range_drift` (09-05) | `justfile` docs-check loop runs D-18 to D-70 | closed |
| T-9-11 | Repudiation | a README claim beyond the evidence, or a Status row or verification bullet written early | low | mitigate | figures copied from D-70, `test_readme_drift.py`, end-of-phase human check (09-06) | `09-UAT.md` complete (test 2 pass, G-09-1 resolved by 09-07); Phase 9 Status row reads `In progress` | closed |
| T-9-12 | Tampering | a todo completed while its finding is open, or a pending todo dropped | low | mitigate | gated on `ledgers ok`; STATE.md check requires exactly 7 remaining pending links (09-06) | STATE.md `### Pending Todos` lists 7 entries | closed |
| T-9-13 | Tampering | the recipient guard moving committed bytes | medium | mitigate | the guard draws no random number; regeneration checks and frozen-path diff (09-02) | `ensure_recipient_name` only raises; data unchanged since v1.0 | closed |
| T-9-14 | Tampering | the tag or PDF-state change moving committed bytes | medium | mitigate | `just dataset-check` after each task; `git diff --quiet v1.0 -- data` (09-03) | data unchanged since v1.0 | closed |
| T-9-15 | Tampering | the module move changing a manifest's generator block or a written byte | medium | mitigate | `just datagen-check`, `just dataset-check`, `git diff --quiet v1.0 -- data` (09-04) | data unchanged since v1.0; 09-04-SUMMARY threat flags | closed |
| T-9-16 | Tampering | any frozen evidence moved by the phase | medium | mitigate | `just check` and the frozen-path `git diff --quiet v1.0` on the final tree (09-06) | `git diff --quiet v1.0 -- data evals schema python/src/carimbo_models` exits 0 | closed |
| T-9-17 | Repudiation | D-70 corrected in place, so a reader cannot tell the record changed | low | mitigate | D-70 not on origin/main; clause naming plan 09-07 and 09-REVIEW IN-01 and saying no figure changed; ledger cites the commit (09-07) | `origin/main:docs/DECISIONS.md` has no `## D-70`; D-70 reading guide names plan 09-07 and says no figure changed; IN-01 row cites 392bd76 | closed |
| T-9-18 | Tampering | a wording edit moving a figure, adding a record or touching frozen evidence | low | mitigate | guard greps, 70-heading count, numstat limit, `git diff --quiet v1.0` (09-07) | `docs/DECISIONS.md` has 70 `## D-` headings; frozen paths unchanged since v1.0 | closed |
| T-9-19 | Repudiation | a ledger row marked fixed with a sha that does not hold the fix | low | mitigate | sha check requires the commit to change exactly the fixed files (09-07) | `09-REVIEW-DISPOSITION.md` IN-01 → 392bd76, IN-02 → 07a57f8 | closed |
| T-9-SC | Tampering | npm/pip/cargo installs | high | mitigate | no package added or changed in any plan | `git diff` from the merge base with origin/main is empty for `python/pyproject.toml`, `python/uv.lock`, `dotnet/Directory.Packages.props`, `global.json` and the devenv files | closed |

*Status: open · closed · open — below high threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Accepted Risks Log

No accepted risks.

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-12-14 | 20 | 20 | 0 | orchestrator (ASVS L1 grep-depth short-circuit, from /gsd-verify-work 09) |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-12-14

## Security Audit 2026-12-14

| Metric | Count |
|---|---|
| Threats found | 20 |
| Closed | 20 |
| Open | 0 |
