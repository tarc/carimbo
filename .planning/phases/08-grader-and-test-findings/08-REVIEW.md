---
phase: 08-grader-and-test-findings
reviewed: 2026-12-09T00:00:00Z
depth: standard
files_reviewed: 20
files_reviewed_list:
  - AGENTS.md
  - README.md
  - docs/DECISIONS.md
  - dotnet/src/Carimbo.Api/Program.cs
  - dotnet/src/Carimbo.Domain/Wire.cs
  - dotnet/tests/Carimbo.Api.Tests/EvalEndpointTests.cs
  - dotnet/tests/Carimbo.Domain.Tests/DomainTests.cs
  - dotnet/tests/Carimbo.Extraction.Tests/BarcodeOverrideTests.cs
  - dotnet/tests/Carimbo.Extraction.Tests/ExtractorTests.cs
  - dotnet/tests/Carimbo.Extraction.Tests/RepairLoopTests.cs
  - dotnet/tests/Carimbo.Validation.Tests/NeverThrowsTests.cs
  - justfile
  - python/pyproject.toml
  - python/src/carimbo_evals/grader.py
  - python/tests/test_danfe_labels.py
  - python/tests/test_dataset_text_equals_xml.py
  - python/tests/test_e2e_fake.py
  - python/tests/test_grader.py
  - python/tests/test_repo_layout.py
  - python/uv.lock
findings:
  critical: 0
  warning: 2
  info: 4
  total: 6
status: issues_found
---

# Phase 8: Code Review Report

**Reviewed:** 2026-12-09
**Depth:** standard
**Files Reviewed:** 20
**Status:** issues_found

## Summary

I reviewed the diff against `a33fae2` file by file. I also ran the changed suites: the four changed Python test files (375 passed), the Domain, Extraction and Validation .NET tests, the Api startup theory, the readme-drift and e2e-fake tests, and `ruff` and `pyright` (all clean).

The production changes are small and sound. They are the `re.fullmatch` pattern keyword, the `FormatChecker`, the duplicate-key hook, `AllowDuplicateProperties = false`, the `[Flags]` and aliased-enum refusal, and the blank `Extraction:Model` guard. The new guard tests mostly fail when what they guard breaks. I mutation-checked the totals walk, the printed-text walk and the compose exposure check by reading them against their doctored inputs.

Two findings matter:

1. The phase goal and D-69 say the grader now rejects what the .NET extractor rejects, and name one remaining difference. Two more undocumented differences remain: an integral float for an integer field, and an integer outside the int32 range.
2. One parametrization of the new duplicate-key grader test passes on the old lenient grader. I ran it to confirm, so it guards nothing.

## Warnings

### WR-01: Grader jsonschema verdict still accepts integer-field values that .NET rejects, and D-69 does not list them

**File:** `python/src/carimbo_evals/grader.py:132-139` (also `docs/DECISIONS.md` D-69 and `python/tests/test_e2e_fake.py:701-706`)
**Issue:**
- `number` and `series` are `"type": "integer"` in the schema, and `Invoice.Number` and `Invoice.Series` are C# `int`.
- Draft 2020-12 `integer` accepts `1.0` and `1e0`. I confirmed that `JsonSerializer.Deserialize<int>("1.0")` and `("1e0")` both throw `JsonException`. They do under `Wire.Options` too, because the numeric converters are the stock ones.
- Python's `json.loads` also accepts `99999999999`, which overflows `int` in .NET.
- I ran the grader on all three raw answers:
  - `"number": 1.0` gives `schema_valid_jsonschema` True and `schema_valid_pydantic` False.
  - `"series": 2.0` gives the same split.
  - `"number": 99999999999` gives True and True, where .NET reports `schema_invalid`.
- The `jsonschema` flag disagrees with .NET on the first two. Both Python flags disagree with .NET on the third.
- D-69, the README "Not measured yet" bullet and the e2e comment name only the oversized-amount difference as remaining. The stated goal, "a green `just check` must mean the grader rejects what .NET rejects", is therefore overstated.
- Unlike the amount case, this difference is closable without touching the committed schema or any cache key.

**Fix:** Redefine the `integer` type check in `_StrictValidator` so it excludes floats and bounds the value to int32, mirroring the .NET `int`. Add tests next to the other D-69 grader tests. If you do not want to fix it, add both cases to D-69's "known remaining difference" item and to the README bullet.
```python
from jsonschema import Draft202012Validator, validators

def _is_wire_int(checker: object, instance: object) -> bool:
    return (
        isinstance(instance, int)
        and not isinstance(instance, bool)
        and -(2**31) <= instance < 2**31
    )

_StrictValidator = validators.extend(
    Draft202012Validator,
    {"pattern": _full_match_pattern},
    type_checker=Draft202012Validator.TYPE_CHECKER.redefine("integer", _is_wire_int),
)
```
The jsonschema `Validator` is then stricter than pydantic on the int32 bound, but matches .NET. Pydantic's own verdict for 99999999999 stays True, so state that difference in D-69 if only the `jsonschema` flag is fixed.

### WR-02: The "invalid-last" duplicate-key grader test passes on the pre-phase lenient grader

**File:** `python/tests/test_grader.py:~495-510` (`test_a_duplicate_json_key_is_schema_invalid_under_both_checks`, parametrization `invalid-last`)
**Issue:**
- Both `json.loads` and pydantic keep the last value of a repeated key.
- For `invalid_first=False` the raw text is `{"access_key": <valid key>, ..., "access_key": "xxxxxxxx..."}`. The surviving last value is the 44-character non-key, which is schema-invalid under a lenient grader with no duplicate rule.
- I reproduced this by grading both raw texts with a plain `Draft202012Validator` and `json.loads` (no hook, no fullmatch, no format checker):
  - `invalid_first=True` gives (True, True), so the test catches a missing rule.
  - `invalid_first=False` gives (False, False), so the test passes without any duplicate rule.
- The parametrization name suggests that "invalid last" is a separate guarded case, but it only guards against a first-wins implementation, which nothing in the grader is. The test claims more than it checks.
- The .NET twin, `Strict_parsing_rejects_a_duplicate_top_level_access_key_whatever_the_order`, avoids this. It uses `new string('1', 44)`, which matches the access-key pattern, so both orders fail without the rule.

**Fix:** Make the differing value pattern-valid, so the surviving value is accepted when the duplicate rule is absent.
```python
other_key = truth.expected("access_key")[:-1] + ("0" if truth.expected("access_key")[-1] != "0" else "1")
```
Use `other_key` instead of `not_a_key` as the second value in both orders. The two values then differ, both are schema-valid, and only the duplicate rule can produce False, False. In the .NET test, rename the local `invalid`, which is a valid key by pattern, to `otherKey`.

## Info

### IN-01: The no-echo enum theory depends on digits not occurring in a message that carries line numbers and byte positions

**File:** `dotnet/tests/Carimbo.Domain.Tests/DomainTests.cs:~640-660` (`The_enum_parse_error_names_the_json_path_and_never_echoes_the_value`, `CanOccurInTheMessage`)
**Issue:**
- The theory skips only `""` and `"0"`. It asserts that `"1"`, `"7"` and `"-1"` are absent from `ex.Message`, which carries `Path`, `LineNumber` and `BytePositionInLine`.
- It passes today because the measured byte position of the serialized fixture happens to contain no `1` or `7`. Any fixture reshuffle that moves the recipient block can put a `1` or `7` into the byte position and fail a theory row. The rows would then test the fixture layout, not the no-echo rule.
- The comment says "measured", but nothing ties the measurement to the fixture.

**Fix:** Strip the positional tail before asserting, for example `ex.Message[..ex.Message.IndexOf("Path:", StringComparison.Ordinal)]` (check the exact message shape first), or skip all spellings that are purely digits and assert only on non-numeric spellings plus a quoted-form check such as `Assert.DoesNotContain("\"7\"", ex.Message)`.

### IN-02: Installment check has no leading boundary, so a renderer that prefixes extra characters to a number passes

**File:** `python/tests/test_dataset_text_equals_xml.py:~393-408` (`_installment_problems`)
**Issue:**
- The installment triples are matched with `text.find(strip(triple), cursor)` over a whitespace-free concatenation. There is no start or end boundary.
- An expected number `01` is found inside a printed `001`, and `001` is found inside `0001`. A date or amount with extra leading characters passes the same way.
- Every other section is proved tightly: header lines by equality, items by cursor and line start. The module docstring says "every installment, in order", which reads as exact.
- All 90 committed cases are 3-digit numbers, so nothing fails today, but the check is looser than the docstring.

**Fix:** Either note in the docstring that installments are proved as an ordered substring, or anchor each triple, for example by comparing the region as the exact concatenation of the expected triples the way `_item_problems` does.

### IN-03: The missing-block test accepts any single problem, so it cannot tell the two doctored pages apart

**File:** `python/tests/test_danfe_labels.py:~236-243` (`test_the_totals_walk_reports_a_missing_block`)
**Issue:** The test asserts `len(problems) == 1` for both `no_heading` and `no_carrier`. I checked that today each page produces its intended message ("no CÁLCULO DO IMPOSTO heading" and "no TRANSPORTADOR after..."). The assertion does not pin which one. If the heading and carrier branches ever swap or collapse into one message, the test still passes.

**Fix:** Assert the substring for each case, for example `"heading" in problems[0]` and `"TRANSPORTADOR" in problems[0]`.

### IN-04: README Phase 4 verification bullet has a broken sentence

**File:** `README.md` ("Verification and UAT", Phase 4 bullet: "WR-01 is fixed (quick task 261203-upp, commit 21c4a29) and WR-02 (Phase 8) are fixed, and the other 10 stay open")
**Issue:** "WR-01 is fixed ... and WR-02 (Phase 8) are fixed" mixes singular and plural. It is also the one place where "Phase 8" is used as a fix attribution without a commit or link, unlike the neighbouring entries.

**Fix:** Reword to "WR-01 (quick task 261203-upp, commit 21c4a29) and WR-02 (Phase 8) are fixed, and the other 10 stay open".

---

_Reviewed: 2026-12-09_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
