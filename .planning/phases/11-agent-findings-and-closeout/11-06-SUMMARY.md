---
phase: 11-agent-findings-and-closeout
plan: 06
subsystem: evals
tags: [python, decision-runner, timeout, case-ids, pydantic, contract]
requires: []
provides:
  - DECISION_SPEC.timeout_s of 9000 s, pinned by a test to the three C# constants
  - discover_decision_cases refuses manifest ids outside the D-36 pattern and repeated ids
  - public carimbo_evals.contract.StrictModel
affects: [11-09]
tech-stack:
  added: []
  patterns: ["pin a cross-stack number by parsing `const int` literals from the C# source in a pytest"]
key-files:
  created: []
  modified:
    - python/src/carimbo_evals/runner.py
    - python/tests/test_decision_runner.py
    - python/src/carimbo_evals/contract.py
    - python/src/carimbo_evals/decision_contract.py
key-decisions:
  - "Decision client timeout is 9000 s (MaxStepsLimit 10 x (DefaultMaxRetries 2 + 1) x DefaultTimeoutSeconds 300); it covers every Agent:MaxSteps value only at the default retries and per-call timeout, and a hung request waits longer before it is recorded as a harness error (D-05)"
  - "Manifest case ids are checked with the server's D-36 pattern before any path is built (D-20)"
requirements-completed: [DEBT-15]
plan_head_before: b78cb68b03a86a335ed18bf60ed8874776e618b9
plan_head_after: 1d5bb5595933d1fb2e3716958302c8576742787c
commits: 3
actuals:
  tokens: 3500
  tasks: 2
  commits: 3
duration: 15 min
completed: 2026-12-16
status: complete
---

# Phase 11 Plan 06: the decision timeout pinned to the host's ceiling, trusted case ids, and the contract module tidy-ups Summary

The decision run's client timeout now covers the host's full agent loop at the default retries and per-call timeout (9000 s) and a test ties it to the C# constants, manifest case ids are validated like the server validates them, and the strict contract base class is public. No request, record or summary format changed.

## Accomplishments

- **Timeout (IN-16, D-05):** `DECISION_SPEC.timeout_s` went from 5400.0 to 9000.0. The runner comment states the formula, that the ceiling holds only at default `MaxRetries` (2) and `TimeoutSeconds` (300), that raising either (`MaxRetriesLimit` 5, `TimeoutSeconds` unbounded) needs a larger value, and the accepted trade-off of a longer wait before a harness error.
- **Cross-stack pin:** `_csharp_int_const` parses `const int <Name> = <digits>;` and fails with the file and the name when absent. `test_decision_timeout_covers_the_host_step_ceiling_at_the_default_retries_and_timeout` asserts `timeout_s == MaxStepsLimit * (DefaultMaxRetries + 1) * DefaultTimeoutSeconds`. Parsed values: `MaxStepsLimit` = 10 (`AgentSettings.cs`), `DefaultMaxRetries` = 2 and `DefaultTimeoutSeconds` = 300 (`Program.cs`); product 9000.
- **Case ids (IN-15, D-20):** `discover_decision_cases` requires `[a-z0-9][a-z0-9-]{0,63}` (full match) before the path is built and refuses a repeated id; both raise `ValueError` naming the manifest. Tests cover `../x`, `DC-001`, `-dc`, the empty string and 65 characters, the one-character id `a`, and a duplicate.
- **Contract module (IN-13, IN-14, D-19):** the stale "written before the endpoint exists" docstring sentence now names `data/contract/decision-responses` and `test_decision_models.py` as the cross-stack check; `_Strict` is now `StrictModel` (one-line docstring) in `contract.py` and imported by `decision_contract.py`. No field, alias or config changed.

## Task Commits

1. Task 1 RED: `7520536` test(11-06): pin the decision timeout to the C# constants and check manifest case ids (8 failed, 43 passed)
2. Task 1 GREEN: `e294354` feat(11-06): raise the decision timeout to 9000 s and check manifest case ids (51 passed)
3. Task 2: `1d5bb55` refactor(11-06): make the strict contract base public and fix the decision_contract docstring

## Verification

- `pytest python/tests/test_decision_runner.py -q`: `51 passed in 1.21s`.
- `just py-check`: ruff, format check, pyright and pytest green: `4001 passed, 1 skipped, 42 deselected, 1 warning in 114.60s` (the warning is the pre-existing dataset size-budget warning).
- Acceptance criteria of both tasks re-run: all pass (`timeout_s=9000.0` 1, `timeout_s=5400` outside comments 0, `MaxRetriesLimit` 1, `5400` in the test file 0, pin test name 1, id pattern 2, `_Strict` 0 in both modules, `class StrictModel(BaseModel)` 1, stale sentence 0, `decision-responses` 1).
- `just replay-gate` and the decision replay were not run: no request, record version or summary was touched, and the only runner behaviour change is the client timeout and the id checks, which the committed manifest ids `dc-001` to `dc-008` satisfy (covered by the existing discovery tests).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] A second test pinned the old timeout**
- **Found during:** Task 1 GREEN
- **Issue:** `test_the_client_read_timeout_covers_a_full_agent_loop` asserted the httpx read timeout as `6 * 3 * 300.0` (5400), so it failed once `timeout_s` became 9000.
- **Fix:** changed the expectation to `10 * 3 * 300.0` in the GREEN commit; the plan's acceptance grep for `5400` in the test file (0) holds.
- **Files modified:** `python/tests/test_decision_runner.py`
- **Commit:** `e294354`

**2. [Rule 3 - Blocking] Import order after the rename**
- **Found during:** Task 2
- **Issue:** `ruff` flagged the `decision_contract.py` import list as unsorted once `_Strict` became `StrictModel`.
- **Fix:** `ruff check --fix` reordered it.
- **Files modified:** `python/src/carimbo_evals/decision_contract.py`
- **Commit:** `1d5bb55`

**Total deviations:** 2 auto-fixed (both Rule 3). **Impact:** none on scope.

## Known Stubs

None.

## Threat Flags

None. T-11-13 (path-like or repeated manifest ids) and T-11-14 (client giving up while the host spends) are mitigated as planned.

## Self-Check: PASSED

- Modified files exist: `runner.py`, `test_decision_runner.py`, `contract.py`, `decision_contract.py`.
- Commits `7520536`, `e294354`, `1d5bb55` are ancestors of HEAD.
