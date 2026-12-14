---
phase: 09-generator-findings
verified: 2026-12-14T19:10:00Z
status: passed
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
covered_digest: "v4:sha256:d86738aa6095445157f445a29cc288a648ebd3daafbbb7b83231c6147d62346f"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 6/6
  gaps_closed: []
  gaps_remaining: []
  regressions: []
advisory:
  - finding: "README.md line 7 said 'Phase 9, Generator findings, is in progress until its verification' while the Status row read Complete"
    category: other
    reason: "RESOLVED in 728667c: README.md:7 now reads 'Phase 9, Generator findings, is complete (2026-12-14).', matching the Status row (line 22). One-line change, README.md only; test_readme_drift.py passes."
    evidence_status: "resolved; README.md:7 and git show 728667c read"
behavior_unverified_items: []
---

# Phase 9: Generator findings Verification Report

**Phase Goal:** As a reviewer, I want the data generator's open findings settled so that its names, tags and comments say what the code does, while `just datagen-check` and `just dataset-check` still reproduce the skeleton and dataset-001 byte for byte.
**Verified:** 2026-12-14T19:10:00Z
**Status:** passed
**Re-verification:** Yes. The previous report went stale because covered files changed (review rounds 2 and 3: WR-01, IN-03, IN-04, WR-02, IN-05, IN-06, README review counts). Every must-have was re-checked against the current tree; criterion 1 (the recipient-name guard and its documentation) was re-read in full.

## Goal Achievement

### Observable Truths

ROADMAP success criteria 1 to 5 plus the gap-closure truth of plan 09-07 (G-09-1).

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | The generator cannot produce a recipient name that contains ` - `; a test asserts no skeleton or dataset name contains it; `docs/DANFE-MAPPING.md` records the limit; `extract-003` unchanged | VERIFIED | `spec.ensure_recipient_name` (spec.py:380-392) builds `stub = STUB_LABEL + name + STUB_SEPARATOR` (`"DESTINATARIO: "`, `" - "`, spec.py:38,40) and raises `ValueError` naming the case unless `stub.find(" - ")` is the last position, i.e. unless the first separator is the one after the name. That refuses a name containing ` - `, ending in ` -`, and starting with `- ` (the WR-02 leading-edge case, which the earlier trailing-only check missed); I traced `"-"` (`"DESTINATARIO: - - "` finds the separator at the label's trailing space, refused) and `""` (accepted, still correct). Called after the last name rewrite in both builders (spec.py:501, dataset_spec.py:246); it raises only, draws no random number. `test_recipient_name_guard.py` calls the guard itself over all committed skeleton and dataset XML names (IN-05), refuses `"ACME - COMERCIO LTDA"`, `"ANA - SILVA SINTETICA"`, `" - "`, `"ACME -"`, `"-"`, `"- ACME"`, accepts hyphenated, en-dash and empty names, and both builders refuse a monkeypatched drawn name; 62 tests passed with its three sibling test files. DANFE-MAPPING.md:83, D-70 (DECISIONS.md:1643) and README:120 all state the same rule (any name the stub's first separator would cut short, including trailing ` -` and leading `- `) and say the limit is a production gap that needs a new prompt version. `git diff --quiet v1.0 -- prompts ...PromptCatalog.cs` exit 0. The two open advisories of the previous report (WR-01 trailing ` -`, and the leading edge) are now closed in code and tests. |
| 2 | A twin's `barcode_unreadable` tag follows its own `barcode_readable` flag, shown by a test with an unreadable base and a readable twin | VERIFIED | `dataset._twin_tags` and `_with_barcode_tag` present and used in the twin and entry paths; `test_dataset_tags.py` passes. |
| 3 | `build` and `check` run without importing pypdfium2, zxing-cpp or reportlab, as a test shows; the cli.py docstring says only what holds | VERIFIED | `test_datagen_imports.py` passes (fresh interpreter, positive control; IN-03 decoupled it from skeleton drift); `common.py` holds `DATASET_SEED` and shared helpers; cli.py docstring claims exactly that and notes numpy and Pillow load via fpdf2. |
| 4 | Phase 4 IN-01 to IN-08 each fixed or closed won't-fix with reason in `04-REVIEW-DISPOSITION.md`; ledger reads `open: 0` | VERIFIED | `just docs-check` prints `docs ok`; README:385 and D-70 give the same dispositions (WR-03, WR-04, IN-01 to IN-03, IN-05, IN-08 fixed; IN-06, IN-07 closed by notes; IN-04 won't-fix with the dataset-001 byte reason); `test_readme_drift.py` passes. Frontmatter claim `open: 0` is the ledger's own and was unchanged this round. |
| 5 | `just datagen-check` and `just dataset-check` pass; `data/skeleton` and `data/dataset` byte-identical to `v1.0` | VERIFIED | Ran both: `ok: data/skeleton matches a regeneration from seed 20261004`, `ok: data/dataset matches a regeneration from seed 20261022`. `git diff --quiet v1.0 -- data evals schema python/src/carimbo_models PromptCatalog.cs AgentPromptCatalog.cs prompts` exit 0. |
| 6 | (09-07, G-09-1) D-70 and README Phase 9 bullet count the 8 rendering and severity slices of the twins; README Phase 4 bullet gives the same account of IN-06 and IN-07 as D-70 | VERIFIED | README:385 reads "IN-06 and IN-07 are closed by notes in D-70"; README:123 and D-70 carry the slice wording (09-UAT.md re-test round passed 1 of 1, G-09-1 `resolved`). No data, eval or schema file moved (previous check, and the v1.0 diff above is still empty). |

**Score:** 6/6 truths verified (0 behavior-unverified, 0 overrides)

The recipient-guard truth is behavior-dependent; it is backed by passing tests that exercise the guard on negative and positive inputs, not by symbol presence alone.

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `python/src/carimbo_datagen/spec.py` `ensure_recipient_name` | one-condition guard, one message, one-property docstring (IN-06) | VERIFIED | substantive, wired in both builders |
| `python/src/carimbo_datagen/common.py` | light shared module | VERIFIED | import test passes |
| `python/src/carimbo_datagen/dataset.py` `_twin_tags`, `_with_barcode_tag` | tag derivation | VERIFIED | wired |
| `python/tests/test_recipient_name_guard.py`, `test_dataset_tags.py`, `test_datagen_imports.py` | guard tests | VERIFIED | pass |
| `docs/DANFE-MAPPING.md`, `docs/DECISIONS.md` D-70, `README.md` | records agree on the guard | VERIFIED | line 83, 1643 and 120 say the same rule |
| `09-REVIEW-DISPOSITION.md` | all findings dispositioned | VERIFIED | `open: 0`, `total: 8`, all `fixed` |

### Key Link Verification

| From | To | Via | Status |
|------|----|-----|--------|
| `build_case_spec` / `build_dataset_spec` | `ensure_recipient_name` | direct call (spec.py:501, dataset_spec.py:246) | WIRED |
| committed-data test | `ensure_recipient_name` | calls the guard over every XML `dest/xNome` | WIRED |
| README, D-70, DANFE-MAPPING | the guard's rule | same wording | WIRED |
| `cli.py` | `dataset` module | imported inside command bodies only | WIRED (import test) |

### Data-Flow Trace (Level 4)

Not applicable: generator code and documentation; the byte-identity gates are the data-flow evidence and pass.

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Skeleton regenerates identically | `just datagen-check` | ok, seed 20261004 | PASS |
| Dataset regenerates identically | `just dataset-check` | ok, seed 20261022 | PASS |
| Docs gate | `just docs-check` | `docs ok` | PASS |
| Guard, tag, import and readme-drift tests | `pytest test_recipient_name_guard test_dataset_tags test_datagen_imports test_readme_drift -q` | 62 passed | PASS |
| Frozen evidence equals v1.0 | `git diff --quiet v1.0 -- data evals schema models prompts catalogs` | exit 0 | PASS |

The orchestrator's `just check` at HEAD (exit 0, 3860 pytest, 40 e2e, .NET tests, ruff, pyright) was not re-run here. No paid or live recipe was run and no key was read.

### Probe Execution

No probe scripts declared by this phase. SKIPPED.

### Requirements Coverage

| Requirement | Source Plan(s) | Description | Status | Evidence |
|-------------|----------------|-------------|--------|----------|
| DEBT-05 | 09-02, 09-05, 09-06 | recipient names never contain ` - `, test, DANFE-MAPPING limit | SATISFIED | truth 1 |
| DEBT-06 | 09-03, 09-05, 09-06 | twin `barcode_unreadable` follows own flag | SATISFIED | truth 2 |
| DEBT-07 | 09-01, 09-05, 09-06 | skeleton commands do not load the scan stack, or docstring honest | SATISFIED | truth 3 |
| DEBT-16 | 09-01, 09-03, 09-04, 09-05, 09-06, 09-07 | Phase 4 info findings fixed or closed with reason | SATISFIED | truths 4 and 6 |

All four IDs appear in REQUIREMENTS.md (lines 21-23, 38, `[x]`; traceability rows 97-99, 108, Complete) and in the plans' frontmatter. No orphaned requirement maps to Phase 9.

### Anti-Patterns Found

No TBD, FIXME or XXX in the phase's generator and test files. No stubs. All 8 review findings across three rounds are `fixed` in `09-REVIEW-DISPOSITION.md` (`open: 0`).

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| README.md | 7 | stale "in progress" sentence | Info | Resolved in 728667c; line 7 now says complete (2026-12-14) |

### Human Verification Required

None. The G-09-1 prose re-test was completed in `09-UAT.md` (test 2, pass; gap `resolved`). The README Phase 9 Status row reads `Complete (2026-12-14)` and the `- Phase 9:` bullet is present, so the AGENTS.md pre-ship README conditions hold.

### Gaps Summary

No gaps. The round-3 changes (WR-02 two-edge guard, IN-06 single condition, IN-05 committed-data test running the guard itself with D-70, DANFE-MAPPING and README aligned) hold in the tree and are exercised by passing tests. Both byte-identity gates pass and the frozen evidence still equals `v1.0`. The one cosmetic advisory (README line 7) was resolved in 728667c.

---

_Verified: 2026-12-14T19:10:00Z_
_Verifier: Claude (gsd-verifier)_
