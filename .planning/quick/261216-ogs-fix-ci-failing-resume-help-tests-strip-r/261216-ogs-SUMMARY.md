---
phase: quick-261216-ogs
plan: 01
subsystem: python-tests
tags: [ci, rich, typer, tests]
status: complete
key-files:
  modified:
    - python/tests/test_runner.py
    - python/tests/test_decision_runner.py
decisions:
  - "Blank Unicode box-drawing characters (U+2500 to U+257F) before whitespace flattening in the two resume-help tests; no CLI or help text change"
actuals:
  tokens: 1500
  tasks: 2
  commits: 2
plan_head_before: c2629b6fb9dee3a6c58ffda6bf093429985d4431
plan_head_after: 4ef59e33b34e9d9794d3889a88a0a897442945d2
completed: 2026-12-16
---

# Quick 261216-ogs Plan 01: Resume-help tests under GitHub Actions Summary

The two resume-help tests no longer depend on Rich's terminal width: each blanks U+2500 to U+257F with `re.sub(r"[─-╿]", " ", ...)` before flattening, so a panel border that wraps into the asserted phrase cannot break the match.

## Commits

- 793efeb: test(quick-261216-ogs): run help test blanks Rich box-drawing borders before flattening (python/tests/test_runner.py)
- 4ef59e3: test(quick-261216-ogs): decisions help test blanks Rich box-drawing borders before flattening (python/tests/test_decision_runner.py, adds `import re`)

## Verification

- Both tests pass with GITHUB_ACTIONS=true and with it unset.
- `GITHUB_ACTIONS=true pytest python/tests -q`: 3993 passed, 1 skipped, 42 deselected, 0 failed (was 2 failed at c2629b6).
- `just py-check` exit 0.
- `git diff --quiet c2629b6 HEAD -- python/src` exit 0; asserts unchanged.

## Deviations from Plan

None. The Edit tool wrote the glyphs literally instead of the `\u` escapes; that was corrected to the escape form before the first commit.

## Known Stubs

None.

## Self-Check: PASSED

Commits 793efeb and 4ef59e3 exist on gsd/phase-10-pipeline-findings; both test files modified; nothing pushed.
