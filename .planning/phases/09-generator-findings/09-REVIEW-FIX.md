---
phase: 09-generator-findings
fixed_at: 2026-12-14T00:00:00Z
review_path: /home/tarci/projects/carimbo/.planning/phases/09-generator-findings/09-REVIEW.md
iteration: 1
findings_in_scope: 3
fixed: 3
skipped: 0
status: all_fixed
---

# Phase 9: Code Review Fix Report

**Fixed at:** 2026-12-14
**Source review:** /home/tarci/projects/carimbo/.planning/phases/09-generator-findings/09-REVIEW.md
**Iteration:** 1

**Summary:**
- Findings in scope: 3
- Fixed: 3
- Skipped: 0

This is round 3 of the phase's review. The fixes ran in an isolated worktree, were fast-forwarded onto `gsd/phase-09-generator-findings`, and the verification below ran in the main checkout after the fast-forward.

## Fixed Issues

### WR-02: The guard fixes the trailing edge of the stub name but not the leading edge, and the test accepts `"-"`

**Files modified:** `python/src/carimbo_datagen/spec.py`, `python/tests/test_recipient_name_guard.py`
**Commit:** 85fee13
**Applied fix:** `ensure_recipient_name` builds the printed stub text from the real label (`STUB_LABEL = "DESTINATARIO: "`, then the name, then `STUB_SEPARATOR`) and refuses the name unless the first separator in that text is the one after the name. The label was taken from the stub as printed (`DESTINATARIO: <name> - <address>`, asserted in `test_danfe_labels.py`). The check refuses `"ACME - COMERCIO LTDA"`, `" - "`, `"ACME -"`, `"-"` and `"- ACME"`, and accepts `"SANTA-RITA COMERCIO LTDA"`, `"ACME -COMERCIO LTDA"`, `"ACME- COMERCIO LTDA"`, `"-ACME"`, `""` and the en-dash name. In the test, `"-"` moved to the refused cases and `"- ACME"` was added; `"-ACME"` replaced `"-"` among the accepted cases. The guard still only raises, so it draws no random number. The logic was exercised on the listed inputs, and `datagen-check` and `dataset-check` still regenerate the committed data byte for byte. Status: fixed: requires human verification (logic change).

### IN-05: README and D-70 describe the guard differently, and the committed-data test checks less than the README says

**Files modified:** `python/tests/test_recipient_name_guard.py`, `docs/DECISIONS.md`, `docs/DANFE-MAPPING.md`, `README.md`
**Commit:** 046fb0b
**Applied fix:** `test_no_committed_recipient_name_contains_the_stub_separator` now calls `spec.ensure_recipient_name(path.stem, node.text)` in place of the bare `in` check (its other assertions are kept, and the unused `_SEPARATOR` constant was removed). The D-70 guard bullet and the recipient-name bullet in `docs/DANFE-MAPPING.md` say the guard refuses any name the stub's first separator would cut short, including one that ends with ` -` or starts with `- `; D-70 also says the test calls the guard itself. README.md:120 was reworded to the same statement.

### IN-06: The guard's error message and docstring call the trailing case a separator "start" without saying it is the label side that matters

**Files modified:** `python/src/carimbo_datagen/spec.py`
**Commit:** b7469c9
**Applied fix:** one condition, one message, naming the case id: "the receipt stub would print the separator ' - ' inside or next to the name". The docstring states the single property (the stub's first separator is the one after the name) and that the guard only raises.

## Skipped Issues

None. All three findings were fixed.

## Other change (not a finding)

README.md states the phase's review counts. Commit d435d5a (`docs(09): add the third review round's counts to the README Phase 9 bullet`) updated that sentence to "0 critical issues, 2 warnings and 6 info findings over three rounds, all 8 fixed", with per-round counts (round 1: 1 warning and 3 info; round 2: 1 info; round 3: 1 warning and 2 info) and the three round 3 findings named.

## Verification

Ran in the main checkout (not the worktree), after the fast-forward, from the repo root:

- `devenv shell -- uv run --project python pytest python/tests/test_recipient_name_guard.py python/tests/test_danfe_labels.py python/tests/test_readme_drift.py -q`: `85 passed in 0.59s`
- `devenv shell -- just datagen-check`: `ok: data/skeleton matches a regeneration from seed 20261004`
- `devenv shell -- just dataset-check`: `ok: data/dataset matches a regeneration from seed 20261022`
- `devenv shell -- just docs-check`: `docs ok`
- `ruff check python`: `All checks passed!`
- `ruff format --check python`: `86 files already formatted`
- `pyright -p python`: `0 errors, 0 warnings, 0 informations`

---

_Fixed: 2026-12-14_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 1_
