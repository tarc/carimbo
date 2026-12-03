---
phase: 07-deterministic-checks
plan: 11
subsystem: eval-decision-run
tags: [decision-run, recipient-guard, paid-step, approval-gate]
status: blocked
requires:
  - phase: 07-deterministic-checks
    provides: the recipient guard (07-06, 07-07), the decision publish and replay recipes (07-08), the dev evidence (07-10)
provides: []
affects: [07-12, 07-15]
key-files:
  created: []
  modified: []
key-decisions: []
requirements-completed: []
metrics:
  completed: pending
---

# Phase 7 Plan 11: the recipient guard measured on a live Haiku 5.5 decision run

Status: blocked at Task 2 (blocking-human human-action: the human runs the paid decision run). Task 1 approval is recorded. Nothing is spent. Task 3 (verify, publish, replay) has not started.

## Offline gate

- 07-10-SUMMARY.md records no stop: its `## Deviation` entry does not exist ("Deviations from Plan: None"), the human approved the spend there (`approve-spend 0.10 0.03`), and its dev run completed. The deviation exit of this plan does not apply.
- `devenv shell -- just check` at HEAD: passed (rc 0; schema, datagen, dataset and decision-case staleness checks, py-check, dotnet-check, 40 e2e passed, `docs ok`, `secrets ok`).
- CHECK_SHA: `eed77e437c8c4081f5e8aa5224096efa554a970e`. `git status --porcelain` was empty after the check.
- No provider key is set in the agent's shell (checked by presence only).

## Spend approval

Consumed by Task 2 attempt 1 with nothing spent (see `## Task 2 attempt 1`). A new approval is needed before attempt 2.

- Reply (verbatim, typed by the human): `approve-spend 0.20 0.03`
- Decision: `approve-spend`
- CAP: US$0.20
- RESERVE: US$0.03
- Approved at (UTC): 2026-12-03T13:17:15Z
- The executor proposed CAP US$0.10 / RESERVE US$0.02; the orchestrator recommended US$0.20 / US$0.03 (a cap stop cannot be rerun, and 0.10 left only about 60% headroom over the Phase 3.1 Haiku 4.5 cost of US$0.062), and the human approved that.
- Verify commands against CHECK_SHA `eed77e437c8c4081f5e8aa5224096efa554a970e`: `git diff --quiet CHECK_SHA HEAD -- . ':(exclude).planning'` exit 0; `test -z "$(git status --porcelain -- . ':(exclude).planning')"` exit 0.
- Workspace limit and month-to-date spend (D-61): not stated in the approval reply (also not stated at 07-10).

## Phase 7 spend

Phase 7 spend so far: US$0 (from 07-10-SUMMARY.md `## Phase 7 spend`; the 07-10 dev run was served entirely from the cache, US$0.29505769 notional). Spend so far plus the approved cap is US$0.20, at most the Phase 7 cap of US$5. Workspace limit and month-to-date spend (D-61): not stated in the approval reply (also not stated at 07-10).

## Task 2 attempt 1

Treated by Task 2's "stopped" path: nothing spent, return to Task 1 after a fresh `just check`.

- Command (run by the human): `secretspec run -- just decisions 0.20 read_write claude-haiku-5-5`, after the tree check printed `tree-unchanged`.
- Final run line (verbatim): `run 20261203T132151Z-0fc844: completed=0 harness_errors=0 skipped=0 spent=0 notional=0 assumed=0 unpriced=0 stopped_reason=cost_cap  -> evals/runs/decisions-20261203T132150Z`. The recipe exited 3.
- Run directory: `evals/runs/decisions-20261203T132150Z` (git-ignored; holds cases.jsonl, run.json with `spent_usd` "0", completed 0 and `max_cost_usd` "0.20", summary.json, summary.md). 0 cases, US$0. Not published and not to be published.
- Root cause (verified by the orchestrator): `_decisions-run` called `carimbo-evals decisions` with `--max-cost-usd {{ max_cost }}` and no `--reserve-usd`, so the runner used `DEFAULT_RESERVE_USD = Decimal("0.25")` (`python/src/carimbo_evals/runner.py:38`). The runner dispatches a case only while spent + assumed + reserve <= cap, and 0 + 0.25 > 0.20, so it stopped before the first case. The approved reserve US$0.03 never reached the runner because the recipe had no argument for it. This was not a genuine cap stop; no model call was made.
- Human decision (AskUserQuestion answer, verbatim): `Add reserve arg (Recommended)`: add a reserve argument to `just decisions` so `--reserve-usd` is passed, with a test and doc rows; then `just check`, record the new commit, and the human re-approves and reruns at 0.20 / 0.03.
- Decision recorded at (UTC): 2026-12-03T13:23:59Z.
- Phase 7 spend after attempt 1: unchanged, US$0.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] `just decisions` had no reserve argument (human-decided)**
- **Found during:** Task 2 attempt 1 (the human's run; see `## Task 2 attempt 1`)
- **Issue:** `_decisions-run` never passed `--reserve-usd`, so a cap below the runner's default reserve (US$0.25) stopped the run before the first case with nothing spent, and the approved reserve US$0.03 could not take effect.
- **Fix (human decision "Add reserve arg (Recommended)", 2026-12-03T13:23:59Z):** `decisions max_cost cache_mode model reserve` and `_decisions-run` take `reserve` (default 0.25, so existing invocations keep working) and always pass `--reserve-usd "${reserve}"`. MODEL and RESERVE are forwarded quoted, so an empty MODEL keeps RESERVE in its place. The recipe refuses, with exit 2 and before any host is built, a reserve that is not a plain decimal or is above the cap (the failure of attempt 1 now stops early with a message instead of a silent zero-spend cap stop). `carimbo-evals decisions` still validates both amounts. Paid modes stay on `_with-provider-key`; `read_only` stays keyless.
- **Tests:** `python/tests/test_repo_layout.py` (signatures, `--reserve-usd` passed once, quoted forwarding, `just --dry-run` argument order with and without MODEL, refusal of a reserve above the cap, non-decimal and negative reserves). `test_e2e_recipe_replay.py -k decisions` (the read_only recipe over HTTP) passes.
- **Docs:** the `just decisions` rows of AGENTS.md and README.md and a new row for `just decisions 0.20 read_write claude-haiku-5-5 0.03`.
- **Files modified:** justfile, python/tests/test_repo_layout.py, README.md, AGENTS.md
- **Commit:** 38dc9aa
- **Not changed (reported only):** `just skeleton` and `just dev-split` also call the runner without `--reserve-usd` (default 0.25). Their default caps (US$1.00, US$2.50) are above it, so only a typed cap below US$0.25 would hit the same stop. The read_only paths of `decisions` replay over a cache and are not affected at the default cap of 1.00.

## Offline gate (attempt 2)

- `devenv shell -- just check` at HEAD after the fix: passed (rc 0; schema, datagen, dataset and decision-case staleness checks, py-check, dotnet-check, 40 e2e passed, `docs ok`, `secrets ok`). `git status --porcelain` was empty after the check.
- CHECK_SHA (new): `38dc9aa21ad6052b4c368ba53f178d4d5725a519` (replaces `eed77e437c8c4081f5e8aa5224096efa554a970e`, which is superseded: the tree outside .planning changed).
- Recorded at (UTC): 2026-12-03T13:32:08Z. No provider key is set in the agent's shell (checked by presence only).
- A new `approve-spend` is required against this CHECK_SHA; the earlier one (`approve-spend 0.20 0.03`, 2026-12-03T13:17:15Z) is consumed.

## Spend approval (attempt 2)

- Reply (verbatim, typed by the human): `approve-spend 0.20 0.03`
- Decision: `approve-spend`
- CAP: US$0.20
- RESERVE: US$0.03
- Approved at (UTC): 2026-12-03T14:38:18Z
- Verify commands against CHECK_SHA `38dc9aa21ad6052b4c368ba53f178d4d5725a519`: `git diff --quiet CHECK_SHA HEAD -- . ':(exclude).planning'` exit 0; `test -z "$(git status --porcelain -- . ':(exclude).planning')"` exit 0.
- Phase 7 spend so far: US$0. Spend so far plus the cap is US$0.20, at most the Phase 7 cap of US$5.
- Workspace limit and month-to-date spend (D-61): not stated in the approval reply (not stated at 07-10 or the first 07-11 approval either).

## Task 2 attempt 2

- Command (run by the human, step 1 printed `tree-unchanged`): `secretspec run -- just decisions 0.20 read_write claude-haiku-5-5 0.03`. The recipe printed `decision cases are up to date` and the gateway line `model gateway: anthropic (key from CARIMBO_ANTHROPIC_API_KEY), timeout 300s per attempt, max retries 2`.
- Final run line (verbatim): `run 20261203T144003Z-cfabd0: completed=8 harness_errors=0 skipped=0 spent=0.00822860 notional=0.00822860 assumed=0 unpriced=0 stopped_reason=None  -> evals/runs/decisions-20261203T144003Z`.
- Human reply: the full terminal output pasted, taken as `done decisions-20261203T144003Z`.
- DEC_RUN: `decisions-20261203T144003Z`.
- Directory verified on disk by the executor (not from the paste alone): `cases.jsonl`, `run.json`, `summary.json` and `summary.md` exist; `run.json` has `spent_usd` "0.00822860" (at most CAP 0.20), `completed` 8, `stopped_reason` null, `max_cost_usd` "0.20", `overrides.model` `claude-haiku-5-5`, `overrides.cache_mode` `read_write`.
- Workspace limit and month-to-date spend (D-61): not stated in the human's reply. This step incurred US$0.00822860.
- Phase 7 spend after attempt 2: US$0.00822860 (see `## Phase 7 spend`).
