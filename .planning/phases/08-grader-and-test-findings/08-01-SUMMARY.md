---
phase: 08-grader-and-test-findings
plan: 01
subsystem: evals
tags: [jsonschema, grader, pydantic, schema-validity, tdd]

requires:
  - phase: 07
    provides: the frozen gate baseline pinned to grader-003
provides:
  - "load_schema_validator full-matches every pattern and checks format: date"
  - "duplicate JSON keys in a raw answer grade (False, False)"
  - "grader tests pinning newline, impossible date, leap day, duplicate keys and the committed case ids"
affects: [08-07 regrade of every published run, 08-08 ledgers]

actuals:
  tokens: 4500
  tasks: 2
  commits: 2

plan_head_before: 2dcee10b4e17634f27714acd69767f6dadde312a
plan_head_after: 2a686f161f7ec05baee9107f4ce02868238f96f6

tech-stack:
  added: []
  patterns:
    - "jsonschema validators.extend with a fullmatch pattern keyword, FormatChecker for format: date"
    - "json.loads object_pairs_hook for duplicate-key rejection"

key-files:
  created: []
  modified:
    - python/src/carimbo_evals/grader.py
    - python/tests/test_grader.py
    - python/tests/test_e2e_fake.py

key-decisions:
  - "The label stays grader-003 and summary_version is unchanged; the stricter verdict is a code change that plan 08-07 regrades against (D-01, D-02)"
  - "The oversized-amount difference with .NET stays known and unfixed; the e2e comment says so without a phase promise (D-05)"

requirements-completed: [DEBT-01, DEBT-13]

duration: 25min
completed: 2026-12-09
status: complete

coverage:
  - id: D1
    description: "A trailing-newline access key or CNPJ and the date 2026-02-30 grade schema-invalid under both checks; a real leap day stays valid"
    requirement: DEBT-01
    verification:
      - kind: unit
        ref: "python/tests/test_grader.py#test_a_trailing_newline_access_key_is_schema_invalid_under_both_checks"
        status: pass
      - kind: unit
        ref: "python/tests/test_grader.py#test_an_impossible_issue_date_is_schema_invalid_under_both_checks"
        status: pass
    human_judgment: false
  - id: D2
    description: "A raw answer with a repeated JSON key grades (False, False) in either order"
    requirement: DEBT-01
    verification:
      - kind: unit
        ref: "python/tests/test_grader.py#test_a_duplicate_json_key_is_schema_invalid_under_both_checks"
        status: pass
    human_judgment: false
  - id: D3
    description: "Every committed case id of the three manifests matches CASE_ID_RE (IN-04 Python half)"
    requirement: DEBT-13
    verification:
      - kind: unit
        ref: "python/tests/test_grader.py#test_every_committed_case_id_matches_the_grader_alphabet"
        status: pass
    human_judgment: false
  - id: D4
    description: "The e2e comment claims agreement with .NET only where its test asserts it"
    requirement: DEBT-01
    verification: []
    human_judgment: true
    rationale: "A wording claim: no test can assert that prose claims no more than it checks"
---

# Phase 8 Plan 01: the grader's schema verdict rejects what .NET rejects Summary

**The offline grader's jsonschema verdict now full-matches every pattern, checks `format: date` and rejects repeated JSON keys, so it agrees with the .NET parse boundary on trailing newlines, impossible dates and duplicates, under the unchanged label `grader-003`.**

## Performance

- **Duration:** about 25 min
- **Tasks:** 2 (a tracer, then the remaining cases)
- **Files modified:** 3 (grader.py, test_grader.py, test_e2e_fake.py)

## Accomplishments

- `load_schema_validator` returns a `validators.extend(Draft202012Validator, ...)` class whose `pattern` keyword uses `re.fullmatch`, built with `FormatChecker()`; return and parameter annotations moved to `jsonschema.protocols.Validator`. Committed schema files, generated models and `summary.py` are byte-identical to v1.0.
- `_schema_grades` parses with `object_pairs_hook=_reject_duplicate_keys`; the existing `except ValueError` grades it `(False, False)`, while the field grades of the parsed invoice are untouched.
- Tests: access key newline (watched failing first), CNPJ newline, `2026-02-30`, leap day `2028-02-29` stays valid, duplicate key invalid-first and invalid-last, non-string / empty / not-JSON raw output stays `(False, False)`, and the committed case ids.
- The e2e comment above the case-003 assertions no longer promises a later-phase bound and names the grader tests and the known oversized-amount difference.

## Case-id counts (IN-04 Python half)

| Manifest | Case ids | Outside `CASE_ID_RE` |
|----------|----------|----------------------|
| data/skeleton | 3 | 0 |
| data/dataset | 154 | 0 |
| data/decision | 8 | 0 |

## Commits

- `31c7549` feat(08-01): grade a trailing-newline key schema-invalid under both checks (Task 1)
- `2a686f1` feat(08-01): reject duplicate JSON keys and pin the grader's strict verdicts (Task 2)

## Verification

- `just py-check` exit 0 (3751 passed, 40 deselected); pyright 0 errors; ruff and format clean.
- Mutation checks: with the duplicate-key hook removed, the invalid-first test fails; with `format_checker` removed, the impossible-date test fails. (The invalid-last order is also rejected by plain `json.loads` keeping the last value; the test pins both orders regardless.)
- `git diff --quiet v1.0 -- schema python/src/carimbo_models python/src/carimbo_evals/summary.py` exits 0; `GRADER_VERSION = "grader-003"` still present.

## Deviations from Plan

**1. [Rule 3 - Blocking] Plan's `-k` selector misses one test name**
- **Found during:** Task 2 verification
- **Issue:** the plan's `-k "... impossible_date ..."` does not match `test_an_impossible_issue_date_is_schema_invalid_under_both_checks` (the name the plan itself gives), so the selector shows 6 passed, not 7.
- **Fix:** none needed in code; selecting with `impossible` gives 7. The test name is kept as the plan specifies.
- **Commit:** n/a

**2. [Addition] Extra parametrized test for non-JSON raw output**
- `test_a_raw_output_that_is_not_json_text_grades_false_false` pins the plan's "empty edge" truth (None, int, empty, not JSON, truncated JSON). Test-only.

**Total deviations:** 1 selector mismatch, 1 test-only addition. **Impact:** none on behavior.

## Known Stubs

None.

## Threat Flags

None. No new network, auth or file-access surface.

## Next Phase Readiness

Plan 08-07 regrades every published run against this code and stops for the human on any moved verdict (D-02, D-03). `.planning/STATE.md` carried an uncommitted modification before this plan started; it is updated by the close-out step.

## Self-Check: PASSED

- FOUND: python/src/carimbo_evals/grader.py, python/tests/test_grader.py, python/tests/test_e2e_fake.py
- FOUND commits 31c7549 and 2a686f1 (ancestors of HEAD)
