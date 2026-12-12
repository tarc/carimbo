---
created: 2026-12-03T23:30:44.657Z
title: Phase 1 WR-06: grader schema verdict is more lenient than .NET for newlines and dates
area: general
resolves_phase: 8
severity: minor
source: .planning/phases/01-walking-skeleton/01-REVIEW-DISPOSITION.md
findings:
  - WR-06
files:
  - python/src/carimbo_evals/grader.py:121-140
  - python/tests/test_e2e_fake.py:701-705
audit_acknowledged:
  milestone: v1.0
  at: 2026-12-03
completed: 2026-12-09
status: completed
---

Phase 1 review WR-06 (warning, open): grader accepts trailing newlines and impossible dates

## Problem

Ledger: `.planning/phases/01-walking-skeleton/01-REVIEW-DISPOSITION.md`, id WR-06, severity warning, disposition open.
Ledger title: The grader's jsonschema verdict is more lenient than .NET for trailing newlines and dates, which contradicts the comment in the e2e test
Source: `.planning/phases/01-walking-skeleton/01-REVIEW.md`, heading `### WR-06: ...` at line 52.
Current location: `python/src/carimbo_evals/grader.py:121-124` (`load_schema_validator`) and `:127-140` (`_schema_grades`); the e2e comment at `python/tests/test_e2e_fake.py:701-705` (the review cites `grader.py:120-139` and `test_e2e_fake.py:418-422`). Re-read: `load_schema_validator` still returns a bare `Draft202012Validator(schema)`, with no `FormatChecker` and no full-match `pattern` override, and the e2e comment still says the grader's schema verdict agrees with .NET for the pattern violation, so the finding still holds as written.

**File:** `python/src/carimbo_evals/grader.py:120-139` (comment at `python/tests/test_e2e_fake.py:418-422`)
**Issue:** `load_schema_validator` builds a bare `Draft202012Validator`, which has two gaps relative to the .NET extractor that WR-03 just made strict.
1. Patterns. `jsonschema` evaluates `pattern` with Python `re.search`. Python's `$` also matches before a final newline, so `access_key = "<44 valid chars>\n"` is schema-valid for jsonschema. Verified: an instance with trailing newlines on `access_key` and `recipient.cnpj` gives `is_valid == True`. The same value is `schema_invalid` in .NET (`Patterns.IsFullMatch`, the exact quirk the new .NET test pins down) and invalid for Pydantic (its Rust regex has no such quirk). So `schema_valid_jsonschema` and `schema_valid_pydantic` can disagree with each other and with the endpoint's `status`.
2. Formats. No `FormatChecker` is passed, so `"format": "date"` is only an annotation. `issue_date = "2026-02-30"` is valid for jsonschema but rejected by .NET `DateOnly` and by Pydantic.

The e2e comment says "the grader's own schema verdict agrees with .NET for the pattern violation", which is true only for the space-grouped key it tests, not in general. This is distinct from the deferred missing length bound.

## Solution

**Fix:**

```python
from jsonschema import Draft202012Validator, FormatChecker, validators
import re

def _full_match_pattern(validator, patrn, instance, schema):
    if validator.is_type(instance, "string") and re.fullmatch(patrn, instance) is None:
        yield ValidationError(f"{instance!r} does not match {patrn!r}")

Validator = validators.extend(Draft202012Validator, {"pattern": _full_match_pattern})
return Validator(schema, format_checker=FormatChecker())
```

`re.fullmatch` rejects `"...\n"` because the trailing newline is not consumed. Add grader tests for a trailing-newline key and for a calendar-invalid date.

When fixed, set the ledger entry to `fixed` with the commit, and move this file to `.planning/todos/completed/`.
