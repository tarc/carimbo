---
phase: 09-generator-findings
plan: 04
subsystem: data-generator
status: complete
tags: [datagen, refactor, common-module, st-codes, quota-bands, tdd]

requires:
  - phase: 04-synthetic-dataset
    provides: "IN-02 (dataset.py reaches into the cli module's private names, duplicated constants) and IN-03 (garbled QUOTA comment) of the review"
  - phase: 09-generator-findings
    provides: "09-01 created common.py with DATASET_SEED; 09-03 created test_dataset_tags.py"
provides:
  - "common.py holds MANIFEST_NAME, PYTHON_MAJOR_MINOR, GENERATOR_PACKAGES, SCAN_PACKAGES, file_sha256, write_atomic, render_pdf_atomic, expected_block and compare_directories, with no CLI code and no scan-stack import"
  - "dataset.py imports nothing from the cli module"
  - "dataset_spec.ST_CODES, the one ordered ST code tuple"
  - "quota.SHORT_MAX_ITEMS and quota.MEDIUM_MAX_ITEMS, which the six QUOTA bands and dataset._length_tag are both written with"
  - "the comment above QUOTA as two comments"
affects: [09-05]

actuals:
  tokens: 14000
  tasks: 2
  commits: 3
plan_head_before: f302a87d43ded236a9f217a35ad8dbaf84e69273
plan_head_after: f720e8ebdbd6fd629e2bf51b4b61bac9589e5894

tech-stack:
  added: []
  patterns:
    - "A name two modules need lives once in a module with no CLI code and no heavy import; a private name is made public when it crosses a module boundary"
    - "A constant that rng.sample draws from stays an ordered tuple, and consumers test it with a set operation instead of defining a second collection"
    - "A tag threshold and the table band it mirrors are written from the same named constant"

key-files:
  created: []
  modified:
    - python/src/carimbo_datagen/common.py
    - python/src/carimbo_datagen/cli.py
    - python/src/carimbo_datagen/dataset.py
    - python/src/carimbo_datagen/dataset_spec.py
    - python/src/carimbo_datagen/quota.py
    - python/tests/test_dataset_check.py
    - python/tests/test_dataset_ground_truth.py
    - python/tests/test_ground_truth.py
    - python/tests/test_dataset_tags.py

key-decisions:
  - "The moved helpers take public names (file_sha256, write_atomic, render_pdf_atomic, expected_block, compare_directories) because they now cross a module boundary (D-10)"
  - "The skeleton manifest records GENERATOR_PACKAGES and the dataset manifest records (*GENERATOR_PACKAGES, *SCAN_PACKAGES); both are written with sort_keys=True, so list order never reaches a byte (D-10)"
  - "ST_CODES stays the ordered tuple that rng.sample draws from; dataset.py tests st_deferral with codes.intersection(ST_CODES), so no frozenset copy exists (D-10)"
  - "SHORT_MAX_ITEMS = 8 and MEDIUM_MAX_ITEMS = 25 live in quota.py next to _LENGTHS; the multi_page bands, pinned_items and long_text_item_band keep their literals (D-10)"

requirements-completed:
  - DEBT-16

coverage:
  - id: D1
    description: "dataset.py takes nothing from the cli module; the shared helpers and package lists are defined once in common.py, which has no CLI code and no scan-stack import"
    requirement: DEBT-16
    verification:
      - kind: unit
        ref: "python/tests/test_datagen_imports.py (the skeleton commands load none of pypdfium2, zxing-cpp or reportlab)"
        status: pass
      - kind: unit
        ref: "python/tests/test_dataset_check.py, python/tests/test_ground_truth.py, python/tests/test_dataset_ground_truth.py"
        status: pass
      - kind: command
        ref: "just datagen-check; just dataset-check; git diff --quiet v1.0 -- data"
        status: pass
    human_judgment: false
  - id: D2
    description: "The length tag follows the quota band boundaries (1 and 8 short, 9 and 25 medium, 26 and 80 many_items)"
    requirement: DEBT-16
    verification:
      - kind: unit
        ref: "python/tests/test_dataset_tags.py#test_length_tag_follows_the_quota_band_boundaries"
        status: pass
      - kind: unit
        ref: "python/tests/test_dataset_manifest.py (quota_sha256 equals the committed manifest's)"
        status: pass
    human_judgment: false
  - id: D3
    description: "The ST code set is the one ordered tuple, and dataset.py holds no ST code set of its own"
    requirement: DEBT-16
    verification:
      - kind: unit
        ref: "python/tests/test_dataset_tags.py#test_the_st_code_set_is_the_ordered_tuple_the_spec_rng_samples_from"
        status: pass
      - kind: command
        ref: "just dataset-check"
        status: pass
    human_judgment: false
  - id: D4
    description: "The comment above QUOTA reads as two comments with the reviewed-change and 41-to-49-items sentences in the first and the curve-slot constraint in the second"
    requirement: DEBT-16
    verification: []
    human_judgment: true
    rationale: "Wording of a comment; the acceptance greps prove the curve-slot comment starts its own line and the old garbled line is gone, a reviewer judges that it reads"

duration: 20 min
completed: 2026-12-14
---

# Phase 9 Plan 04: the shared helpers leave cli.py, and each duplicated constant is defined once

**The helpers dataset.py took from cli.py now live in `common.py` under public names, the ST code set and the short/medium item thresholds each have one definition, and the QUOTA comment reads as two comments, with `data/skeleton` and `data/dataset` regenerating byte-identical.**

## What was built

- `common.py`: `MANIFEST_NAME`, `PYTHON_MAJOR_MINOR`, `GENERATOR_PACKAGES` (six), `SCAN_PACKAGES` (five), `file_sha256`, `write_atomic`, `render_pdf_atomic`, `expected_block` and `compare_directories`, moved with their docstrings. It imports only the standard library, `danfe` and `spec`; its docstring lists what it holds.
- `cli.py`: the moved definitions and the skeleton package tuple are gone; it imports them from `common` and writes the skeleton generator block from `GENERATOR_PACKAGES`.
- `dataset.py`: one import from `common` instead of seven private names from the cli module; its eleven-name package tuple is gone and the generator block is `{**{name: version(name) for name in (*GENERATOR_PACKAGES, *SCAN_PACKAGES)}, "scan": scan_parameters()}`; the docstring cites `common.expected_block`.
- The three test modules import `expected_block` and `compare_directories` from `common` (`app` still comes from the cli module).
- `dataset_spec.ST_CODES` replaces the private tuple and the frozenset in dataset.py; `_spec_tags` tests `codes.intersection(ST_CODES)`.
- `quota.py`: `SHORT_MAX_ITEMS = 8` and `MEDIUM_MAX_ITEMS = 25` next to `_LENGTHS`; the six short, medium and many_items bands are written `(1, SHORT_MAX_ITEMS)`, `(SHORT_MAX_ITEMS + 1, MEDIUM_MAX_ITEMS)`, `(MEDIUM_MAX_ITEMS + 1, 40)`; `dataset._length_tag` compares with the two constants.
- Two tests in `test_dataset_tags.py`: the six boundary cases of the length tag, and the ST tuple test.

## TDD record

| Cycle | Commit | Result |
|-------|--------|--------|
| Task 1 (tracer, no RED: a behavior-preserving move, proven by the existing suites and the two regeneration checks) | `add396e` refactor(09-04) | 913 passed in the six named test modules; `just datagen-check` and `just dataset-check` ok; `git diff --quiet v1.0 -- data` exit 0 |
| Task 2 RED | `0872676` test(09-04) | 1 failed, 12 passed. `test_the_st_code_set_is_the_ordered_tuple_the_spec_rng_samples_from` failed on `AttributeError: module 'carimbo_datagen.dataset_spec' has no attribute 'ST_CODES'`, raised inside the test body. The six length-tag cases passed before the change: they pin existing behavior at the band boundaries (the plan's "adjacency" and "empty" edges), so only the ST test is the RED target. Checked from the pytest output and the JUnit report, not through the classifier. Semantic assessment: the target ran and failed on the planned assertion, not on an import or fixture fault. |
| Task 2 GREEN | `f720e8e` refactor(09-04) | 763 passed in test_dataset_tags, test_dataset_spec and test_dataset_manifest; `just dataset-check` ok; every acceptance grep holds |

Tracer feedback gate: the tracer's `<verify>` is automated-only, so it was re-run end to end (913 passed, both checks ok) before Task 2. GREEN carries the `refactor` type rather than `feat`/`fix`, since the plan changes no behavior; the RED commit is a `test(09-04)`.

## Verification

- `just py-check`: 3857 passed, 40 deselected, 1 warning (the existing dataset size-budget warning, 19,562,414 bytes against the 18,000,000 line; not touched here). ruff check, ruff format check and pyright: clean.
- `just datagen-check`: `ok: data/skeleton matches a regeneration from seed 20261004`. `just dataset-check`: `ok: data/dataset matches a regeneration from seed 20261022`. `git diff --quiet v1.0 -- data`: exit 0.
- Task 1 greps: `carimbo_datagen.cli` in dataset.py 0; moved `def _` names in cli.py 0; public defs in common.py 5; `^_GENERATOR_PACKAGES` in dataset.py 0 and in cli.py 0; scan-stack or cli imports in common.py 0.
- Task 2 greps: `^_?ST_CODES` in dataset.py 0; `ST_CODES: tuple[str, ...]` line in dataset_spec.py 1; `item_count <= (8|25)` in dataset.py 0; `SHORT_MAX_ITEMS = 8` 1 and `MEDIUM_MAX_ITEMS = 25` 1; the old `free of those traits):` line 0; the new `# Plan 04-07 fixes the eight curve slots` line 1.

## Deviations from Plan

**1. [Rule 1 - Bug] A blanket rename of `_sha256(` also hit `quota_sha256(` in dataset.py**
- **Found during:** Task 1
- **Issue:** the scripted rename produced `quotafile_sha256()`; caught by a grep before any test ran.
- **Fix:** restored `quota_sha256()`. No commit carried the wrong name.
- **Files modified:** python/src/carimbo_datagen/dataset.py
- **Commit:** `add396e`

**2. [Rule 3 - Blocking] E501 on three docstring lines made longer by the rename**
- **Found during:** Task 1
- **Issue:** the new name `common.expected_block` pushed the dataset.py docstring and the test_ground_truth.py docstring past 100 columns.
- **Fix:** re-wrapped both docstrings (and dataset.py's neighbouring line).
- **Files modified:** python/src/carimbo_datagen/dataset.py, python/tests/test_ground_truth.py
- **Commit:** `add396e`

**Total deviations:** 2 auto-fixed (1 bug in my own scripted edit, 1 lint blocker). **Impact:** none on the delivered code or any committed byte.

The plan named one commit per task; the TDD flag on Task 2 gave a RED and a GREEN commit (3 in all, plus the SUMMARY commit that follows).

## Known Stubs

None.

## Threat Flags

None. No endpoint, auth path, file access pattern or schema changed. T-9-15 and T-9-08 are mitigated: both regeneration checks and `git diff --quiet v1.0 -- data` pass after each task, and `ST_CODES` stays the ordered tuple.

## Issues Encountered

None.

## Next Phase Readiness

Ready for 09-05, which cites these commits (`add396e`, `0872676`, `f720e8e`) in D-70 and the Phase 4 review ledger. IN-02 and IN-03 are the findings to mark fixed there.

## Self-Check: PASSED

- `common.py`, `quota.py` and `dataset_spec.py` exist and hold the named symbols.
- Commits `add396e`, `0872676`, `f720e8e` are ancestors of HEAD.
