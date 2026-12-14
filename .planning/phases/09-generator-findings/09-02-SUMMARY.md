---
phase: 09-generator-findings
plan: 02
subsystem: data-generator
status: complete
tags: [datagen, recipient-name, receipt-stub, guard, tdd]

requires:
  - phase: 02-validated-extraction
    provides: "WR-02: the receipt-stub rule reads the recipient name up to the first ' - '"
provides:
  - "STUB_SEPARATOR and ensure_recipient_name in spec.py, called by build_case_spec and build_dataset_spec"
  - "python/tests/test_recipient_name_guard.py: committed-names scan, guard edges, both builders refusing"
  - "a DANFE-MAPPING.md bullet that records the stub rule's limit as a production gap"
affects: [09-05]

actuals:
  tokens: 2000
  tasks: 2
  commits: 4
plan_head_before: 2d1e82125e26949b3515c1e046e7c03bb9b9cf9b
plan_head_after: 0e3500eb574c4d0c565bd27362806c12b857296c

tech-stack:
  added: []
  patterns:
    - "A generator guard raises instead of redrawing, so it draws no random number and no committed byte moves"
    - "Tests reference a not-yet-existing function inside the test body (spec.ensure_recipient_name), so RED is an assertion failure and not a collection error"

key-files:
  created:
    - python/tests/test_recipient_name_guard.py
  modified:
    - python/src/carimbo_datagen/spec.py
    - python/src/carimbo_datagen/dataset_spec.py
    - python/tests/test_danfe_labels.py
    - docs/DANFE-MAPPING.md

key-decisions:
  - "The guard refuses and raises ValueError naming the case; it never redraws or rewrites a name (D-04), so dataset-001 and extract-003 stay byte-identical to v1.0"
  - "The dataset call site sits after the last rewrite of the name (draw, confusable, long_text) and before _plain_cep (D-04)"
  - "DANFE-MAPPING.md states the limit as a gap the synthetic dataset does not exercise, not as a claim that real DANFEs never carry ' - ' (D-06)"

requirements-completed:
  - DEBT-05

coverage:
  - id: D1
    description: "No committed recipient name (3 skeleton and 154 dataset XMLs) contains ' - '"
    requirement: DEBT-05
    verification:
      - kind: unit
        ref: "python/tests/test_recipient_name_guard.py#test_no_committed_recipient_name_contains_the_stub_separator"
        status: pass
    human_judgment: false
  - id: D2
    description: "ensure_recipient_name refuses ' - ' (naming the case) and accepts the boundary, empty and en-dash inputs"
    requirement: DEBT-05
    verification:
      - kind: unit
        ref: "python/tests/test_recipient_name_guard.py#test_the_guard_refuses_the_separator_and_names_the_case"
        status: pass
      - kind: unit
        ref: "python/tests/test_recipient_name_guard.py#test_the_guard_accepts_names_without_the_separator"
        status: pass
    human_judgment: false
  - id: D3
    description: "Both spec builders refuse a drawn recipient name containing ' - '"
    requirement: DEBT-05
    verification:
      - kind: unit
        ref: "python/tests/test_recipient_name_guard.py#test_build_case_spec_refuses_a_drawn_recipient_name_with_the_separator"
        status: pass
      - kind: unit
        ref: "python/tests/test_recipient_name_guard.py#test_build_dataset_spec_refuses_a_drawn_recipient_name_with_the_separator"
        status: pass
    human_judgment: false
  - id: D4
    description: "Committed bytes and the prompt are unchanged: datagen-check, dataset-check and git diff v1.0 over data and PromptCatalog.cs"
    requirement: DEBT-05
    verification:
      - kind: command
        ref: "just datagen-check; just dataset-check; git diff --quiet v1.0 -- data dotnet/src/Carimbo.Extraction/PromptCatalog.cs"
        status: pass
    human_judgment: false
  - id: D5
    description: "DANFE-MAPPING.md records the limit under the receipt-stub assumption"
    requirement: DEBT-05
    verification: []
    human_judgment: true
    rationale: "Wording of a documented limit; the grep checks prove the bullet exists, a reviewer judges that it is honest"

duration: 12 min
completed: 2026-12-14
---

# Phase 9 Plan 02: the generator refuses a recipient name that contains ` - `

**`ensure_recipient_name` raises `ValueError` naming the case when a drawn recipient name contains the receipt stub's ` - `, in both spec builders, with no random draw and no committed byte moved.**

## What was built

- `spec.py`: public `STUB_SEPARATOR = " - "` and `ensure_recipient_name(case_id, name)`; `build_case_spec` calls it right after the redraw loop.
- `dataset_spec.py`: `build_dataset_spec` calls it once after the `long_text` block and before `_plain_cep`, so it sees the last rewrite of the name.
- `python/tests/test_recipient_name_guard.py`: 12 tests at the end of Task 1 plus 1 in Task 2 (13 in all):
  - the committed-names scan, parametrized over both directories: 3 XML files under data/skeleton (manifest lists 3 cases) and 154 under data/dataset (manifest lists 154), each with a `dest/xNome` and none containing the separator;
  - 3 refusals (`ACME - COMERCIO LTDA`, `ANA - SILVA SINTETICA`, the bare ` - `) and 6 accepted names (hyphen without a space on either side, empty, `-`, an en dash between spaces);
  - one builder test per builder, with `spec._person_name` monkeypatched.
- `test_danfe_labels.py`: the receipt-stub test also asserts `" - " not in recipient`.
- `docs/DANFE-MAPPING.md`: one nested bullet under the receipt-stub assumption (the limit, the synthetic refusal, the `, CNPJ:` / `, CPF:` anchor idea that needs a new prompt version while `extract-003` is frozen).

## TDD record

| Cycle | RED | GREEN |
|-------|-----|-------|
| Task 1 (skeleton) | `9599e4b` test(09-02): 10 of 12 failed (AttributeError in the test body for the guard tests, `DID NOT RAISE` for the builder test); `gsd_run check tdd-red-evidence` returned `RED_EVIDENCE_OK` (`target_test_failed`) for the builder test over the JUnit report; semantic assessment: the target executed and failed on `pytest.raises` because the call site did not exist, not on an import or fixture fault | `b859ed9` feat(09-02): 12 passed |
| Task 2 (dataset) | `353795c` test(09-02): exactly 1 failed (`DID NOT RAISE ValueError`), 12 passed; semantic assessment as above, for the dataset builder | `0e3500e` feat(09-02): call site, stub assertion, docs bullet |

No REFACTOR commit was needed. The Task 2 RED was checked by reading the pytest output; only the Task 1 RED went through the classifier.

## Verification

- `pytest python/tests/test_recipient_name_guard.py python/tests/test_danfe_labels.py`: 52 passed.
- `just datagen-check`: `ok: data/skeleton matches a regeneration from seed 20261004`.
- `just dataset-check`: `ok: data/dataset matches a regeneration from seed 20261022`.
- `git diff --quiet v1.0 -- data dotnet/src/Carimbo.Extraction/PromptCatalog.cs`: exit 0.
- `just py-check`: 3841 passed, 40 deselected, 1 warning (the existing dataset size-budget warning, 19,562,414 bytes against the 18,000,000 line; not touched by this plan).
- Acceptance greps: all of them at 1.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Ruff RUF001 on a literal en dash in the test**
- **Found during:** Task 1 GREEN lint
- **Issue:** The en-dash test input appeared as a literal character in the test file and ruff flagged it as an ambiguous character.
- **Fix:** Built it with `EN_DASH = chr(0x2013)` and an f-string. The tested code points are unchanged.
- **Files modified:** python/tests/test_recipient_name_guard.py
- **Commit:** `b859ed9`

### Plan wording

- The committed-names scan is parametrized over the two directories, so it runs as 2 tests and the file has 12 tests after Task 1 (the plan's "11" counted the scan once). The `fails_when` floor of 11 is met.

**Total deviations:** 1 auto-fixed (lint). **Impact:** none on behavior or committed bytes.

## Issues Encountered

None.

## Known Stubs

None.

## Threat Flags

None. No network endpoint, auth path or file access was added; nothing is written under data/.

## Self-Check: PASSED

- python/tests/test_recipient_name_guard.py: FOUND
- Commits `9599e4b`, `b859ed9`, `353795c`, `0e3500e`: FOUND on the branch
- `commits:` measured from the ledger: 4 (`2d1e821..0e3500e`)
