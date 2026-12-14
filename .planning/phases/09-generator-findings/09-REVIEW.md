---
phase: 09-generator-findings
reviewed: 2026-12-14T00:00:00Z
depth: standard
files_reviewed: 5
files_reviewed_list:
  - README.md
  - docs/DECISIONS.md
  - python/src/carimbo_datagen/spec.py
  - python/tests/test_datagen_imports.py
  - python/tests/test_recipient_name_guard.py
findings:
  critical: 0
  warning: 1
  info: 2
  total: 3
  necessity: 0
status: issues_found
---

# Phase 9: Code Review Report (round 3, incremental)

**Reviewed:** 2026-12-14
**Depth:** standard
**Files Reviewed:** 5
**Status:** issues_found

## Summary

Incremental re-review of `0454a4c..HEAD`: the WR-01 guard change (e5b0fba), the IN-03 assertion message (89b3d9f), the IN-04 commit sha in D-70 (c96a9d4) and the README Phase 9 completion edit (dbf430a).

Checked and sound:
- `ensure_recipient_name` now refuses `" - "` anywhere and a name ending in `" -"`. I traced the stub string `<name> - <address>` for `"ACME -"`: the first separator lands inside the name, so the refusal is correct. `"ACME-"`, `"-"` (trailing side), `"ACME -COMERCIO"` and the en dash name are not cut short at the end, and the test's accepted and refused lists agree with that. The guard still draws no random number.
- All 157 committed XML files (3 skeleton, 154 dataset) hold a `dest/xNome` that neither ends in `" -"` nor starts with `"- "`, so no committed byte moves. `test_recipient_name_guard.py` and `test_datagen_imports.py` pass (17 passed).
- The IN-03 message is accurate for both parametrised commands (drift for `check`, a generation error for `build`).
- The D-70 sha `392bd76` matches the disposition ledger. The README review counts (0 critical, 1 warning, 4 info over two rounds, 5 fixed) match the ledger rows; they will need a third-round clause if the findings below are accepted.

The guard has a mirror-image gap at the start of the name, and the new trailing-case behaviour is documented and tested unevenly.

## Warnings

### WR-02: The guard fixes the trailing edge of the stub name but not the leading edge, and the test accepts `"-"`

**File:** `python/src/carimbo_datagen/spec.py:386` (and `python/tests/test_recipient_name_guard.py:55`)
**Issue:** WR-01's reasoning is that the separator is matched against the printed stub text, so it can start inside the name. The same holds at the front. The stub prints `DESTINATARIO: <name> - <address>`, and the prompt rule is "the text after `DESTINATARIO:` up to the ` - ` that starts the address". A name that begins with `"- "` (for example `"- ACME"`) or equals `"-"` prints `DESTINATARIO: - ACME - ...` or `DESTINATARIO: - - ...`. The first ` - ` then starts at the space after the colon, and read literally the name is empty. The guard accepts both, and `test_the_guard_accepts_names_without_the_separator` pins `"-"` as accepted. Under a lenient reading (the model strips the space after the colon) `"-"` survives, but the guard's own premise (refuse whatever a literal separator search would cut short) says it should be refused. No committed name is affected (checked), so this is a robustness gap in the guard, not a data defect.
**Fix:**
```python
def ensure_recipient_name(case_id: str, name: str) -> None:
    stub_text = f": {name}{STUB_SEPARATOR}"  # label tail plus name plus separator
    first = stub_text.find(STUB_SEPARATOR)
    if first != len(stub_text) - len(STUB_SEPARATOR):
        raise ValueError(...)
```
This checks the guard's property directly (the first separator in the printed stub is the one after the name) and covers the contained, trailing and leading cases. Move `"-"` to the refused cases of the test, add `"- ACME"`, and keep `"ACME-"` and `"SANTA-RITA ..."` accepted.

## Info

### IN-05: README and D-70 describe the guard differently, and the committed-data test checks less than the README says

**File:** `README.md:120`, `docs/DECISIONS.md:1643`, `python/tests/test_recipient_name_guard.py:34`
**Issue:** README now says the generator refuses a name "containing ` - `, or ending in ` -`" and then "A test finds none in the 3 skeleton and 154 dataset XML files". D-70, which README cites as the record, still says the guard refuses a name "containing" the separator and that the test "proves that none of the 3 skeleton and 154 dataset XML files holds the separator". `docs/DANFE-MAPPING.md:83` says the same. So the decision record and the mapping doc omit the trailing-edge rule that e5b0fba added. Separately, `test_no_committed_recipient_name_contains_the_stub_separator` asserts only `_SEPARATOR not in node.text`; it does not assert the trailing-edge condition, so the README sentence reads as covering a check the test does not make. The fix report chose not to touch D-70 because "refuses such a name" was still true, but "such a name" is defined as one containing the separator.
**Fix:** Either add `or node.text.endswith(" -")` (and, if WR-02 is accepted, a leading check) to the committed-data test by calling `spec.ensure_recipient_name(path.stem, node.text)` instead of the bare `in` check, which keeps the test and the guard from drifting, and add one clause to the D-70 guard bullet and the DANFE-MAPPING bullet saying a name ending in ` -` is refused too. Or narrow the README sentence to what the test checks.

### IN-06: The guard's error message and docstring call the trailing case a separator "start" without saying it is the label side that matters

**File:** `python/src/carimbo_datagen/spec.py:379-391`
**Issue:** The message says the name "contains the separator or ends with ' -'". If WR-02 is fixed, the leading case needs the same words, and the message hard-codes two conditions that duplicate the docstring. Deriving the message from the single stub-text check proposed in WR-02 (one condition, one message) removes the duplication. Minor.
**Fix:** After the WR-02 change, use one message: "the receipt stub would print the separator inside or next to the name".

---

_Reviewed: 2026-12-14_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
