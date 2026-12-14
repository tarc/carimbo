---
phase: 09-generator-findings
plan: 01
subsystem: data-generator
status: complete
tags: [datagen, import-isolation, typer, cli, tdd]

requires:
  - phase: 04-synthetic-dataset
    provides: "the datagen CLI, quota table and dataset build whose findings WR-03 and IN-01 this plan settles"
provides:
  - "common.py, the light shared module holding DATASET_SEED"
  - "a fresh-interpreter test that check and build load none of pypdfium2, zxingcpp, reportlab, with a positive control"
  - "dataset-check and check exit 2 with an error line on a generation ValueError"
affects: [09-02, 09-04, 09-05]

actuals:
  tokens: 6500
  tasks: 2
  commits: 4
plan_head_before: c03fa6bfd3016156837c42649f46483958b1e6cf
plan_head_after: eb31911c064ed89efb1fc430f893e05746f7b13c

tech-stack:
  added: []
  patterns:
    - "Shared constants the CLI needs at decoration time live in common.py, which imports nothing from quota, scan, dataset or dataset_spec"
    - "Import isolation is proved by a subprocess that prints sys.modules, plus a positive control that loads the same names"

key-files:
  created:
    - python/src/carimbo_datagen/common.py
    - python/tests/test_datagen_imports.py
  modified:
    - python/src/carimbo_datagen/cli.py
    - python/src/carimbo_datagen/quota.py
    - python/tests/test_dataset_check.py
    - python/tests/test_dataset_ground_truth.py
    - python/tests/test_synthetic_only.py
    - python/tests/test_dataset_manifest.py
    - python/tests/test_dataset_spec.py

key-decisions:
  - "DATASET_SEED lives in common.py (D-01); quota.py no longer defines it"
  - "The cli.py docstring claims only what the test shows: no pypdfium2, zxing-cpp or reportlab for build and check; numpy and Pillow load through fpdf2 for every command (D-02)"
  - "check maps a ValueError from build_dataset to exit 2 as well, for parity with dataset-check (RESEARCH open question 3)"

requirements-completed:
  - DEBT-07
  - DEBT-16

coverage:
  - id: D1
    description: "build and check run in a fresh interpreter without loading pypdfium2, zxingcpp or reportlab"
    requirement: DEBT-07
    verification:
      - kind: unit
        ref: "python/tests/test_datagen_imports.py#test_a_skeleton_command_loads_no_twin_only_package"
        status: pass
    human_judgment: false
  - id: D2
    description: "A positive control shows the probe sees all three packages after importing carimbo_datagen.dataset"
    requirement: DEBT-07
    verification:
      - kind: unit
        ref: "python/tests/test_datagen_imports.py#test_importing_the_dataset_module_loads_every_twin_only_package"
        status: pass
    human_judgment: false
  - id: D3
    description: "dataset-check and check print error: <message> and exit 2 on a generation ValueError"
    requirement: DEBT-16
    verification:
      - kind: unit
        ref: "python/tests/test_dataset_check.py#test_dataset_check_exits_2_with_an_error_line_when_generation_raises"
        status: pass
      - kind: unit
        ref: "python/tests/test_dataset_check.py#test_check_exits_2_with_an_error_line_when_generation_raises"
        status: pass
    human_judgment: false
  - id: D4
    description: "data/skeleton and data/dataset still regenerate byte-identical and data/ is unchanged since v1.0"
    verification:
      - kind: other
        ref: "just datagen-check; just dataset-check; git diff --quiet v1.0 -- data"
        status: pass
    human_judgment: false

duration: "about 20 min (start time was not recorded; approximate)"
completed: 2026-12-14
---

# Phase 9 Plan 01: the skeleton commands stop loading the scan stack, and both check commands exit 2 on a generation error

**DATASET_SEED moved to a new light `common.py`, so `carimbo-datagen build` and `check` no longer load pypdfium2, zxing-cpp or reportlab, and both check commands turn a generation `ValueError` into `error: ...` and exit 2.**

## Accomplishments

- DEBT-07 (Phase 4 WR-03), fixed in the code and not only the docstring: `cli.py` had one module-level path to the scan stack, the import of `DATASET_SEED` from `quota` (which imports `scan`). The constant now lives in `common.py`, which imports nothing from `quota`, `scan`, `dataset` or `dataset_spec`. The dataset modules load only inside `dataset_build` and `dataset_check`.
- The `cli.py` docstring says exactly what the test shows, and names the fpdf2 caveat (numpy and Pillow load for every command), so it claims no isolation the test does not show (D-02, threat T-9-04).
- A fresh-interpreter test covers `check` and `build`, with a positive control that imports `carimbo_datagen.dataset` and sees all three twin-only packages, so the probe cannot pass vacuously.
- DEBT-16 (Phase 4 IN-01): `dataset-check` wraps `dataset.check_dataset` in the same `except ValueError` as `dataset-build`; `check` does the same around `build_dataset`, because plan 09-02's recipient-name guard makes that error reachable during `check`.

## TDD

- **RED 1** (`e563509`): `test_a_skeleton_command_loads_no_twin_only_package[check]` and `[build]` failed on the assertion that the twin-only list is empty (all three packages loaded); the positive control passed. `gsd_run check tdd-red-evidence` returned `RED_EVIDENCE_OK` (`target_test_failed`). Semantic assessment: the target tests executed and failed on the planned assertion, not on an import, fixture or collection fault.
- **GREEN 1** (`99d5c24`): `common.py`, the import swaps and the docstring. 3 passed.
- **RED 2** (`5a397c0`): both new CLI tests failed on `assert result.exit_code == 2` (observed 1, the `ValueError` escaped). Semantic assessment: the planned assertion, for the intended reason.
- **GREEN 2** (`eb31911`): the two `try`/`except ValueError` blocks. 10 passed in `test_dataset_check.py`.
- No REFACTOR commit was needed.

## Module lists the isolation test printed

For `check --dir data/skeleton` in a fresh interpreter (exit code 0), the top-level names present among `numpy`, `PIL`, `fpdf`, `pypdfium2`, `zxingcpp`, `reportlab` were `numpy`, `PIL`, `fpdf`. None of `pypdfium2`, `zxingcpp`, `reportlab` was loaded. The positive control (`import carimbo_datagen.dataset`) loaded all three.

## Task Commits

| Task | Commit | Type |
|------|--------|------|
| 1 (tracer) RED | `e563509` | test |
| 1 (tracer) GREEN | `99d5c24` | feat |
| 2 RED | `5a397c0` | test |
| 2 GREEN | `eb31911` | fix |

Measured with the plan ledger: `plan_head_before` `c03fa6b`, 4 commits, `plan_head_after` `eb31911`.

## Verification

- `just py-check`: ruff, format, pyright and pytest passed (3828 passed, 40 deselected, 1 warning: the existing dataset size-budget warning at 19,562,414 of 20,000,000 bytes).
- `just datagen-check`: `ok: data/skeleton matches a regeneration from seed 20261004`.
- `just dataset-check`: `ok: data/dataset matches a regeneration from seed 20261022`.
- `git diff --quiet v1.0 -- data` exits 0.
- All acceptance criteria of Task 1 and Task 2 hold (grep counts as the plan states them).

## Deviations from Plan

None - plan executed exactly as written.

**Total deviations:** 0. **Impact:** none.

## Known Stubs

None.

## Threat Flags

None. No network, auth or file-access surface was added.

## Issues Encountered

None.

## Self-Check: PASSED

- FOUND: python/src/carimbo_datagen/common.py
- FOUND: python/tests/test_datagen_imports.py
- FOUND commits: e563509, 99d5c24, 5a397c0, eb31911
