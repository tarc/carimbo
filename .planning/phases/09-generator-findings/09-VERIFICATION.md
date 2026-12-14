---
phase: 09-generator-findings
verified: 2026-12-14T17:30:00Z
status: human_needed
score: 6/6 must-haves verified
covered_files:
  - ".planning/phases/09-generator-findings/09-01-PLAN.md"
  - ".planning/phases/09-generator-findings/09-01-SUMMARY.md"
  - ".planning/phases/09-generator-findings/09-02-PLAN.md"
  - ".planning/phases/09-generator-findings/09-02-SUMMARY.md"
  - ".planning/phases/09-generator-findings/09-03-PLAN.md"
  - ".planning/phases/09-generator-findings/09-03-SUMMARY.md"
  - ".planning/phases/09-generator-findings/09-04-PLAN.md"
  - ".planning/phases/09-generator-findings/09-04-SUMMARY.md"
  - ".planning/phases/09-generator-findings/09-05-PLAN.md"
  - ".planning/phases/09-generator-findings/09-05-SUMMARY.md"
  - ".planning/phases/09-generator-findings/09-06-PLAN.md"
  - ".planning/phases/09-generator-findings/09-06-SUMMARY.md"
  - ".planning/phases/09-generator-findings/09-07-PLAN.md"
  - ".planning/phases/09-generator-findings/09-07-SUMMARY.md"
  - "README.md"
  - "docs/DANFE-MAPPING.md"
  - "docs/DECISIONS.md"
  - "python/src/carimbo_datagen/cli.py"
  - "python/src/carimbo_datagen/common.py"
  - "python/src/carimbo_datagen/dataset.py"
  - "python/src/carimbo_datagen/dataset_spec.py"
  - "python/src/carimbo_datagen/quota.py"
  - "python/src/carimbo_datagen/scan.py"
  - "python/src/carimbo_datagen/spec.py"
  - "python/tests/test_datagen_imports.py"
  - "python/tests/test_dataset_tags.py"
  - "python/tests/test_recipient_name_guard.py"
covered_digest: "v4:sha256:034bdeba0aa5af29d3a2cce26d21ce4fe2320bdf9e5ca0dbb1b9421b5afab36f"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: human_needed
  previous_score: 5/5
  gaps_closed:
    - "G-09-1 (09-UAT.md): README and D-70 called the 8 rendering and severity slices 'twin renderings' (point A); README Phase 4 bullet said IN-06 and IN-07 were 'fixed' while D-70 says 'closed by notes' (point B)"
  gaps_remaining: []
  regressions: []
advisory:
  - finding: "WR-01 (09-REVIEW round 1, still open in 09-REVIEW-DISPOSITION.md): ensure_recipient_name tests only for ' - ', so a name ending in ' -' would still be cut by the stub rule"
    category: other
    reason: "Latent: every generated name ends in the synthetic marker or LTDA suffix (spec.py _NAME_SUFFIX, _PERSON_SUFFIX), and all 3 + 154 committed names pass. Success criterion 1 says 'contains  - ', which the guard enforces. Does not block a must-have. Triage (fix or skip with reason) before ship."
    evidence_status: "reviewer reasoning; spec.py:378-388 read; no failing test"
  - finding: "IN-03 (09-REVIEW round 1, open): the import-isolation test also asserts the committed skeleton is current (exit code 0)"
    category: other
    reason: "Couples the isolation test to skeleton drift; the isolation assertion itself (none of pypdfium2, zxing-cpp, reportlab in sys.modules, plus a positive control) is intact. Does not block criterion 3."
    evidence_status: "reviewer reasoning; test passes"
  - finding: "IN-04 (09-REVIEW round 2, open): D-70 reading-guide clause names plan 09-07 without a commit sha, against the stated 'plan 09-0N (sha)' convention"
    category: other
    reason: "Convention slip only. The 09-07 must_have for the clause is 'names plan 09-07 and 09-REVIEW IN-01 and says no figure changed', which holds (grep count 1). The commit is traceable in 09-REVIEW-DISPOSITION.md (392bd76). No figure is affected."
    evidence_status: "grep of D-70; git show 392bd76 changes exactly README.md and docs/DECISIONS.md"
behavior_unverified_items: []
human_verification:
  - test: "Re-test of UAT test 1 for G-09-1: read the README `### Generator findings (Phase 9)` bullet \"Phase 4 info findings (D-70)\", D-70's reading-guide and IN-06 bullets in docs/DECISIONS.md, and the README `- Phase 4:` bullet under `### Verification and UAT`."
    expected: "The count names 8 rendering and severity slices of the twins, D-70 says that among the 64 twins the manifest's `rendering` field takes 5 values, with `text` on the 90 text bases. A reader who groups the twins by rendering and severity finds those 8 slices, and one who groups the whole manifest by rendering finds the 5 twin values plus `text`. Every figure is as before (7 of 8 constant, rotation severe 4 of 8). D-70 says plan 09-07 made the correction and that no figure changed. The Phase 4 bullet now matches the Phase 9 section and D-70: WR-03, WR-04, IN-01 to IN-03, IN-05 and IN-08 fixed, IN-06 and IN-07 closed by notes in D-70, IN-04 closed won't-fix, ledger open 0."
    why_human: "The UAT issue was a judgement on prose accuracy against the manifest and the ledgers; no test reads the prose. Harvested from 09-07-PLAN.md Task 2 verify/human-check (human_verify_mode: end-of-phase). Verifier pre-check: every mechanical element of this expectation was confirmed (see truth 6), so the remaining human step is reading for sense."
---

# Phase 9: Generator findings Verification Report

**Phase Goal:** As a reviewer, I want the data generator's open findings settled so that its names, tags and comments say what the code does, while `just datagen-check` and `just dataset-check` still reproduce the skeleton and dataset-001 byte for byte.
**Verified:** 2026-12-14T17:30:00Z
**Status:** human_needed
**Re-verification:** Yes, after gap closure (plan 09-07, gap G-09-1). The whole phase was re-checked, with the five roadmap criteria re-run rather than carried over.

## Goal Achievement

### Observable Truths

ROADMAP success criteria 1 to 5 plus the gap-closure truth set by 09-07 (G-09-1).

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | The generator cannot produce a recipient name containing ` - `; a test asserts no skeleton or dataset name contains it; `docs/DANFE-MAPPING.md` records the limit; `extract-003` unchanged | VERIFIED | `spec.ensure_recipient_name` (spec.py:378) raises `ValueError` on `STUB_SEPARATOR in name`; called at spec.py:497 and dataset_spec.py:246. `test_recipient_name_guard.py` runs in the 69-test re-run (pass). DANFE-MAPPING.md line 83 records the limit and why it is not fixed (D-70). `git diff --quiet v1.0 -- prompts` exit 0. Caveat: advisory WR-01. |
| 2 | A twin's `barcode_unreadable` tag follows its own `barcode_readable` flag, shown by a test with an unreadable base and a readable twin | VERIFIED | `dataset._twin_tags` (dataset.py:89) and `_with_barcode_tag` (dataset.py:98), applied at dataset.py:255 and 304. `test_dataset_tags.py` passes in the re-run. |
| 3 | `build` and `check` run without importing pypdfium2, zxing-cpp or reportlab, as a test shows, and the cli.py docstring says only what holds | VERIFIED | `test_datagen_imports.py` passes (fresh interpreter, positive control). cli.py docstring (lines 1-14) claims exactly that and says numpy and Pillow still load via fpdf2. Caveat: advisory IN-03. |
| 4 | Phase 4 IN-01 to IN-08 each fixed or closed won't-fix with reason in `04-REVIEW-DISPOSITION.md`; ledger reads `open: 0` | VERIFIED | Ledger frontmatter `open: 0`, `total: 12`. IN-01, 02, 03, 05, 06, 07, 08 `fixed` with commit or D-70 in Source; IN-04 `skipped` with the reason (capping the discount would change nfe-0087 and dataset-001 bytes, DEBT-17). `04-REVIEW-DISPOSITION.md` is unchanged since 6f7ac10. `just docs-check` prints `docs ok`. |
| 5 | `just datagen-check` and `just dataset-check` pass; `data/skeleton` and `data/dataset` byte-identical to `v1.0` | VERIFIED | Ran both: `ok: data/skeleton matches a regeneration from seed 20261004`, `ok: data/dataset matches a regeneration from seed 20261022`. `git diff --quiet v1.0 -- data evals schema python/src/carimbo_models dotnet/src/Carimbo.Extraction/PromptCatalog.cs dotnet/src/Carimbo.Decisions/AgentPromptCatalog.cs` exit 0. |
| 6 | (09-07, G-09-1) D-70 and the README Phase 9 bullet count `barcode_readable` over the 8 rendering and severity slices of the twins; D-70 says the manifest's `rendering` takes 5 values among the 64 twins; README Phase 4 bullet gives the same account of IN-06 and IN-07 as the Phase 9 section and D-70; the old wrong term is gone; no figure, rule or record changed; ledger marks IN-01 and IN-02 fixed with their commits | VERIFIED (prose reading routed to human) | `grep -c 'twin renderings'` is 0 in README.md, docs/DECISIONS.md and .planning/STATE.md. In D-70: the new "7 of the 8 rendering and severity slices of the twins" sentence, the scoped "Among the 64 twins, the manifest's `rendering` field takes 5 values (the 90 text bases carry `text`)" sentence, the 09-07 trace clause, the unchanged covariate sentence and the unchanged slice list each count 1; `grep -c '^## D-' docs/DECISIONS.md` is 70 (no new record). README: the new unit sentence count 1; "IN-06 and IN-07 are closed by notes in D-70" count 2 (line 123 and line 384); line 384 reads "WR-03, WR-04, IN-01 to IN-03, IN-05 and IN-08 (Phase 9) are fixed, IN-06 and IN-07 are closed by notes in D-70, IN-04 is closed won't-fix (D-70), and the ledger ... reads open 0"; the 09-06 narrative parts (`### Generator findings (Phase 9)`, the `Phase 9: US$0` spend line, the Not-measured-yet recipient-name bullet) each count 1. Manifest check with jq over the 64 twins: 5 `rendering` values, 8 (rendering, severity) slices of 8 twins, readable 8 / 0 / 0 / 8 / 0 / 0 / 8 / 4 (image_clean, barcode_damaged, blur mild, blur severe, low_dpi mild, low_dpi severe, rotation mild, rotation severe), so 7 of 8 constant and rotation severe 4 of 8, as D-70 states; 6 `rendering` values over all 154 cases, so the scope "Among the 64 twins" is required and present. Commit scope: 392bd76 changes exactly README.md and docs/DECISIONS.md; 07a57f8 exactly README.md; 1192c36 and d75a1e7 only the ledger (and STATE.md). `git diff --numstat 6f7ac10 HEAD -- . ':!.planning'` is README.md 2/2 and docs/DECISIONS.md 2/2, no other file outside .planning/. 09-01 to 09-06 PLAN and SUMMARY files, 09-UAT.md, 09-VERIFICATION.md (before this rewrite) and 04-REVIEW-DISPOSITION.md equal 6f7ac10. |

**Score:** 6/6 truths verified (0 behavior-unverified, 0 overrides)

Note on the 09-07 prohibition (no edit to 09-REVIEW.md): 09-REVIEW.md differs from 6f7ac10 because the round-2 code review (0454a4c) rewrote it after the plan ran. That is the review's single writer producing a new review, not a 09-07 edit; 09-07's own commits (392bd76, 1192c36, 07a57f8, d75a1e7) do not touch it.

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `python/src/carimbo_datagen/common.py` | light shared module | VERIFIED | holds DATASET_SEED and helpers; the import test proves no scan stack loads |
| `spec.py` `ensure_recipient_name` | guard | VERIFIED | substantive, wired in both builders |
| `dataset.py` `_twin_tags`, `_with_barcode_tag` | tag derivation | VERIFIED | wired at dataset.py:255, 304 |
| `scan.py` `_pinned_pdf_state` | pinned global state restore | VERIFIED (carried from round 1; scan tests passed in round 1, unchanged since) | |
| `python/tests/test_datagen_imports.py`, `test_recipient_name_guard.py`, `test_dataset_tags.py` | guard tests | VERIFIED | run and pass in this round (69 passed with test_readme_drift and test_dataset_check) |
| `docs/DECISIONS.md` D-70, `docs/DANFE-MAPPING.md` limit | records | VERIFIED | `just docs-check` ok; D-70 corrected in place with a visible trace clause |
| `09-REVIEW-DISPOSITION.md` | IN-01, IN-02 fixed with commits | VERIFIED | IN-01 `plan 09-07 (392bd76)`, IN-02 `plan 09-07 (07a57f8)`; both resolve to the commits that changed the fixed files |

### Key Link Verification

| From | To | Via | Status |
|------|----|-----|--------|
| `build_case_spec` / `build_dataset_spec` | `ensure_recipient_name` | direct call (spec.py:497, dataset_spec.py:246) | WIRED |
| `_entry` | `_with_barcode_tag` | direct call (dataset.py:304) | WIRED |
| `cli.py` | `dataset` module | imported inside command bodies only | WIRED (import test) |
| README Phase 9 bullet | D-70 IN-06 bullet | same unit and count | WIRED (both read "7 of the 8 rendering and severity slices of the twins") |
| README Phase 4 bullet | 04 ledger | still states `open 0`, ledger frontmatter `open: 0` | WIRED |
| 09-REVIEW-DISPOSITION IN-01 / IN-02 rows | fixing commits | `plan 09-07 (392bd76)`, `plan 09-07 (07a57f8)` | WIRED |

### Data-Flow Trace (Level 4)

Not applicable: generator code and documentation; the byte-identity gates are the data-flow evidence and pass.

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Skeleton regenerates identically | `just datagen-check` | `ok: data/skeleton matches a regeneration from seed 20261004` | PASS |
| Dataset regenerates identically | `just dataset-check` | `ok: data/dataset matches a regeneration from seed 20261022` | PASS |
| Docs gate | `just docs-check` | `docs ok` | PASS |
| Guard, tag, import, readme-drift and dataset-check tests | `uv run --project python pytest test_datagen_imports test_recipient_name_guard test_dataset_tags test_readme_drift test_dataset_check -q` | 69 passed | PASS |
| Frozen evidence equals v1.0 | `git diff --quiet v1.0 -- data evals schema python/src/carimbo_models PromptCatalog.cs AgentPromptCatalog.cs` | exit 0 | PASS |
| Manifest slice counts | jq over `data/dataset/manifest.json` | 5 twin renderings, 8 slices x 8, readable 8/0/0/8/0/0/8/4 | PASS |

`just py-check` (3857 passed) and `just docs-check` were run by the orchestrator at this code state; only `.planning/` files changed since, so `py-check` was not rerun here. No paid or live recipe was run, nothing was pushed, no key was read.

### Probe Execution

Step 7c: no probe scripts declared by this phase. SKIPPED.

### Requirements Coverage

| Requirement | Source Plan(s) | Description | Status | Evidence |
|-------------|----------------|-------------|--------|----------|
| DEBT-05 | 09-02, 09-05, 09-06 | recipient names never contain ` - `, test, DANFE-MAPPING limit | SATISFIED | truth 1; REQUIREMENTS.md `[x]` and traceability row Complete |
| DEBT-06 | 09-03, 09-05, 09-06 | twin `barcode_unreadable` follows own flag | SATISFIED | truth 2 |
| DEBT-07 | 09-01, 09-05, 09-06 | skeleton commands do not load the scan stack, or docstring honest | SATISFIED | truth 3 |
| DEBT-16 | 09-01, 09-03, 09-04, 09-05, 09-06, 09-07 | Phase 4 info findings fixed or closed with reason | SATISFIED | truths 4 and 6 |

All four phase requirement IDs (DEBT-05, DEBT-06, DEBT-07, DEBT-16) appear in PLAN frontmatter and in REQUIREMENTS.md (lines 21-23, 38; traceability rows 97-99, 108); no orphaned requirement is mapped to Phase 9. DEBT-17 (dataset-001 bytes frozen) is the constraint honoured by truth 5 and belongs to another phase.

### Anti-Patterns Found

No TBD, FIXME or XXX in the phase's changed generator and test files. No stubs. Open review findings, weighed against must-haves:

| Finding | Severity | Blocks a must-have or the goal? |
|---------|----------|---------------------------------|
| WR-01 `ensure_recipient_name` accepts a trailing ` -` (open) | Warning | No. Criterion 1 is as written about ` - `; every generated name ends in a fixed suffix, so a trailing ` -` is unreachable today; all committed names pass. A guard narrower than its rationale, small fix. Does not block ship on its own, but the ledger must end triaged or the README must state it open. |
| IN-03 import test also asserts skeleton current (open) | Info | No. The isolation assertions and positive control are intact. |
| IN-04 D-70 clause lacks a sha for plan 09-07 (open, new in round 2) | Info | No. The 09-07 must-have asks the clause to name plan 09-07 and IN-01 and say no figure changed; it does. The sha is recorded in the ledger. Convention slip. |
| IN-01, IN-02 (round 1) | Info | Fixed by 09-07 (392bd76, 07a57f8); the round-2 review confirms every changed sentence against the manifest and found no factual defect. |

The ledger reads `open: 3` of 5 (WR-01, IN-03, IN-04). None of the three blocks the phase goal. The phase goal concerns the generator's names, tags and comments, and the byte-identity gates; the review ledger is a quality record. AGENTS.md requires the README `- Phase 9:` bullet, written at completion, to state the ledger as it then reads (3 open unless triaged first).

### Human Verification Required

#### 1. G-09-1 re-test: README and D-70 prose

**Test:** Read the README `### Generator findings (Phase 9)` bullet "Phase 4 info findings (D-70)", D-70's reading-guide and IN-06 bullets in `docs/DECISIONS.md`, and the README `- Phase 4:` bullet under `### Verification and UAT`.
**Expected:** The count names 8 rendering and severity slices of the twins, and D-70 says that among the 64 twins the manifest's `rendering` field takes 5 values, with `text` on the 90 text bases. Every figure is as before (7 of 8 constant, rotation severe 4 of 8). D-70 says plan 09-07 made the correction and that no figure changed. The Phase 4 bullet now matches the Phase 9 section and D-70: WR-03, WR-04, IN-01 to IN-03, IN-05 and IN-08 fixed, IN-06 and IN-07 closed by notes in D-70, IN-04 closed won't-fix, ledger open 0.
**Why human:** the original UAT issue was a judgement on prose accuracy; no test reads the prose. Every mechanical element was confirmed above (grep counts, manifest slices, commit scopes), so the remaining step is a read for sense.

Expected and not a gap: README's Phase 9 Status row stays `In progress` and the `- Phase 9:` Verification bullet is absent until after verification and UAT (AGENTS.md; `test_readme_drift.py` passes).

### Gaps Summary

No gaps. Gap G-09-1 is closed in the codebase: both wording defects are corrected, nothing outside README.md, docs/DECISIONS.md and `.planning/` moved, the frozen evidence equals `v1.0`, and both byte-identity gates pass. All five roadmap criteria still hold on re-run. Status is `human_needed` solely for the harvested G-09-1 re-test. None of the three open review findings (WR-01, IN-03, IN-04) blocks a must-have; they should be triaged in `09-REVIEW-DISPOSITION.md` or reported as open in the completion README bullet.

---

_Verified: 2026-12-14T17:30:00Z_
_Verifier: Claude (gsd-verifier)_
