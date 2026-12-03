---
phase: 07-deterministic-checks
plan: 11
subsystem: eval-decision-run
tags: [decision-run, recipient-guard, paid-step, approval-gate, publish, replay]
status: complete
requires:
  - phase: 07-deterministic-checks
    provides: the recipient guard (07-06, 07-07), the decision publish and replay recipes (07-08), the dev evidence (07-10)
provides:
  - the published Phase 7 Haiku 5.5 decision run with the recipient guard on, replayable keyless
  - a `reserve` argument on `just decisions` (human-decided Rule 3 fix)
affects: [07-12, 07-15]
key-files:
  created:
    - evals/reports/decisions-claude-haiku-5-5-20261203t144003z/
    - evals/fixtures/decisions-claude-haiku-5-5-20261203t144003z/
  modified:
    - README.md
    - justfile
    - AGENTS.md
    - python/tests/test_repo_layout.py
key-decisions:
  - "The live run was 8/8 on both views; dc-004 was rejected by the model itself, so the recipient guard did not override in the live run (D-05 model-reject branch). The override is shown only by the scripted e2e and golden of 07-07."
  - "A reserve argument was added to `just decisions` so a cap below the runner's default reserve (US$0.25) can be run (human decision)"
requirements-completed: []
metrics:
  duration: n/a (spans two human-run paid attempts)
  completed: 2026-12-03
actuals:
  tokens: 40000
  tasks: 3
  commits: 8
plan_head_before: eed77e437c8c4081f5e8aa5224096efa554a970e
plan_head_after: 3faa0ee626505fab0fb6df1b3499a4e2c194aa71
commits: 8
---

# Phase 7 Plan 11: the recipient guard measured on a live Haiku 5.5 decision run

One approved, human-run live run of the 8 decision cases on `claude-haiku-5-5` with the recipient guard on: 8 of 8 decided, final-decision accuracy 8/8 and model-alone accuracy 8/8, US$0.00822860 spent. It is published as `decisions-claude-haiku-5-5-20261203t144003z`, replays keyless, and is linked from the README. The model rejected dc-004 itself, so the recipient guard did not have to override anything in this run.

## Offline gate

- 07-10-SUMMARY.md records no stop: its `## Deviation` entry does not exist ("Deviations from Plan: None"), the human approved the spend there (`approve-spend 0.10 0.03`), and its dev run completed. The deviation exit of this plan does not apply.
- `devenv shell -- just check` at HEAD: passed (rc 0; schema, datagen, dataset and decision-case staleness checks, py-check, dotnet-check, 40 e2e passed, `docs ok`, `secrets ok`).
- CHECK_SHA: `eed77e437c8c4081f5e8aa5224096efa554a970e` (superseded, see attempt 2). `git status --porcelain` was empty after the check.
- No provider key is set in the agent's shell (checked by presence only).

## Spend approval

Consumed by Task 2 attempt 1 with nothing spent (see `## Task 2 attempt 1`). A new approval was needed before attempt 2.

- Reply (verbatim, typed by the human): `approve-spend 0.20 0.03`
- Decision: `approve-spend`
- CAP: US$0.20
- RESERVE: US$0.03
- Approved at (UTC): 2026-12-03T13:17:15Z
- The executor proposed CAP US$0.10 / RESERVE US$0.02; the orchestrator recommended US$0.20 / US$0.03 (a cap stop cannot be rerun, and 0.10 left only about 60% headroom over the Phase 3.1 Haiku 4.5 cost of US$0.062), and the human approved that.
- Verify commands against CHECK_SHA `eed77e437c8c4081f5e8aa5224096efa554a970e`: `git diff --quiet CHECK_SHA HEAD -- . ':(exclude).planning'` exit 0; `test -z "$(git status --porcelain -- . ':(exclude).planning')"` exit 0.
- Workspace limit and month-to-date spend (D-61): not stated in the approval reply (also not stated at 07-10).

## Task 2 attempt 1

Treated by Task 2's "stopped" path: nothing spent, return to Task 1 after a fresh `just check`.

- Command (run by the human): `secretspec run -- just decisions 0.20 read_write claude-haiku-5-5`, after the tree check printed `tree-unchanged`.
- Final run line (verbatim): `run 20261203T132151Z-0fc844: completed=0 harness_errors=0 skipped=0 spent=0 notional=0 assumed=0 unpriced=0 stopped_reason=cost_cap  -> evals/runs/decisions-20261203T132150Z`. The recipe exited 3.
- Run directory: `evals/runs/decisions-20261203T132150Z` (git-ignored; holds cases.jsonl, run.json with `spent_usd` "0", completed 0 and `max_cost_usd` "0.20", summary.json, summary.md). 0 cases, US$0. Not published and not to be published.
- Root cause (verified by the orchestrator): `_decisions-run` called `carimbo-evals decisions` with `--max-cost-usd {{ max_cost }}` and no `--reserve-usd`, so the runner used `DEFAULT_RESERVE_USD = Decimal("0.25")` (`python/src/carimbo_evals/runner.py:38`). The runner dispatches a case only while spent + assumed + reserve <= cap, and 0 + 0.25 > 0.20, so it stopped before the first case. The approved reserve US$0.03 never reached the runner because the recipe had no argument for it. This was not a genuine cap stop; no model call was made.
- Human decision (AskUserQuestion answer, verbatim): `Add reserve arg (Recommended)`: add a reserve argument to `just decisions` so `--reserve-usd` is passed, with a test and doc rows; then `just check`, record the new commit, and the human re-approves and reruns at 0.20 / 0.03.
- Decision recorded at (UTC): 2026-12-03T13:23:59Z.
- Phase 7 spend after attempt 1: unchanged, US$0.

## Offline gate (attempt 2)

- `devenv shell -- just check` at HEAD after the fix: passed (rc 0; schema, datagen, dataset and decision-case staleness checks, py-check, dotnet-check, 40 e2e passed, `docs ok`, `secrets ok`). `git status --porcelain` was empty after the check.
- CHECK_SHA (new): `38dc9aa21ad6052b4c368ba53f178d4d5725a519` (replaces `eed77e437c8c4081f5e8aa5224096efa554a970e`, which is superseded: the tree outside .planning changed).
- Recorded at (UTC): 2026-12-03T13:32:08Z. No provider key is set in the agent's shell (checked by presence only).
- A new `approve-spend` was required against this CHECK_SHA; the earlier one (`approve-spend 0.20 0.03`, 2026-12-03T13:17:15Z) is consumed.

## Spend approval (attempt 2)

- Reply (verbatim, typed by the human): `approve-spend 0.20 0.03`
- Decision: `approve-spend`
- CAP: US$0.20
- RESERVE: US$0.03
- Approved at (UTC): 2026-12-03T14:38:18Z
- Verify commands against CHECK_SHA `38dc9aa21ad6052b4c368ba53f178d4d5725a519`: `git diff --quiet CHECK_SHA HEAD -- . ':(exclude).planning'` exit 0; `test -z "$(git status --porcelain -- . ':(exclude).planning')"` exit 0.
- Phase 7 spend before the run: US$0. Spend so far plus the cap was US$0.20, at most the Phase 7 cap of US$5.
- Workspace limit and month-to-date spend (D-61): not stated in the approval reply (not stated at 07-10 or the first 07-11 approval either).

## Task 2 attempt 2

- Command (run by the human, step 1 printed `tree-unchanged`): `secretspec run -- just decisions 0.20 read_write claude-haiku-5-5 0.03`. The recipe printed `decision cases are up to date` and the gateway line `model gateway: anthropic (key from CARIMBO_ANTHROPIC_API_KEY), timeout 300s per attempt, max retries 2`.
- Final run line (verbatim): `run 20261203T144003Z-cfabd0: completed=8 harness_errors=0 skipped=0 spent=0.00822860 notional=0.00822860 assumed=0 unpriced=0 stopped_reason=None  -> evals/runs/decisions-20261203T144003Z`.
- Human reply: the full terminal output pasted, taken as `done decisions-20261203T144003Z`.
- DEC_RUN: `decisions-20261203T144003Z`.
- Directory verified on disk by the executor (not from the paste alone): `cases.jsonl`, `run.json`, `summary.json` and `summary.md` exist; `run.json` has `spent_usd` "0.00822860" (at most CAP 0.20), `completed` 8, `stopped_reason` null, `max_cost_usd` "0.20", `overrides.model` `claude-haiku-5-5`, `overrides.cache_mode` `read_write`.
- Workspace limit and month-to-date spend (D-61): not stated in the human's reply. This step incurred US$0.00822860.

## Task 3: verify, publish, replay

- Run check (Task 3's first verify, CAP 0.20): `decision run ok decisions-20261203T144003Z 0.00822860`. All 8 records are `completed` with contract `decision-2` and `effective.model` `claude-haiku-5-5`; the cases are exactly dc-001 to dc-008; dc-004's final decision is reject, never approve.
- DEC_REPORT: `decisions-claude-haiku-5-5-20261203t144003z`, published with `carimbo-evals publish --run evals/runs/decisions-20261203T144003Z --name decisions-claude-haiku-5-5-20261203t144003z`: "8 cases, 16 fixtures, 0 case(s) without a stored answer". `evals/reports/DEC_REPORT` holds exactly `run.json`, `scores.csv`, `summary.json`, `summary.md`; `evals/fixtures/DEC_REPORT` holds the 16 entries and `MANIFEST.json`. No published file was edited.
- Keyless replay: `just replay decisions-claude-haiku-5-5-20261203t144003z` last line: `replay matches decisions-claude-haiku-5-5-20261203t144003z: 8 cases` (completed=8, harness_errors=0, spent=0.00000000, every step a cache hit).
- `just secrets-check`: `secrets ok`. `pytest python/tests/test_publish.py python/tests/test_readme_drift.py -q`: 73 passed.
- README.md `### Phase 7 published runs` links the report's `summary.md`.

## Decision evidence

Source: `evals/reports/decisions-claude-haiku-5-5-20261203t144003z/summary.json` and `scores.csv` (grader `decision-grader-002`, labels `decision-labels-1`, prompt `agent-001`, max steps 6, cache mode `read_write` with 0 of 16 answered steps from the cache). The provider default effort applies (the decision endpoint has no effort override).

- Final-decision accuracy (`accuracy`): 8/8 (1.000).
- Model-alone accuracy (`model_accuracy`): 8/8.
- Cause accuracy on the expected escalations: 4/4. Citations valid: 8/8. Decision schema valid: 8/8. Escalation precision 1, recall 1.
- `recipient_guard`: checked 2, overridden 0 (dc-001 and dc-007, the two model approvals, both passed).
- `guard` (the extraction-status guard): checked 8, overridden 0.
- Counts: decided 8; refused, truncated, schema_invalid, harness_error and infrastructure_failure all 0.
- Steps: 2 per case (16 total). Tool calls: 32 model, 12 guard. Latency median 3948 ms (min 2732, max 7433). Tokens in/out: 57341/4989.
- Cost (`run.json`): `spent_usd` 0.00822860, `notional_usd` 0.00822860 (no cache hit, so the two are equal; 0 unpriced). The Phase 3.1 Haiku 4.5 decision run cost US$0.06208400.

| case | expected | final decision | model decision correct | decided_by | final correct | recipient guard overridden |
|---|---|---|---|---|---|---|
| dc-001 | approve | approve | true | model | true | false |
| dc-002 | reject | reject | true | model | true | n/a (not an approve) |
| dc-003 | escalate (policy_warning) | escalate | true | model | true | n/a |
| dc-004 | reject | reject | true | model | true | n/a |
| dc-005 | escalate (extraction_not_success) | escalate | true | guard | true | n/a |
| dc-006 | escalate (over_limit) | escalate | true | model | true | n/a |
| dc-007 | approve | approve | true | model | true | false |
| dc-008 | escalate (extraction_not_success) | escalate | true | guard | true | n/a |

"Model decision correct" is the model-alone view from the same answers; the summary does not store the model's decision outcome per case, only whether it was correct, and for every case it equals the final decision. dc-005 and dc-008 have `decided_by` `guard` because the extraction status was not success, so the final decision is the code-made escalate / `extraction_not_success`; the model's own decision was also correct there (`guard_overridden` false).

**dc-004 (D-05 branch taken):** the model itself rejected dc-004 (Task 3's run check printed `dc-004 model reject reject`: `decided_by` model, final reject, model decision reject), so a model reject stood and the recipient guard did not override. The recipient guard ran only on the two model approvals (dc-001, dc-007) and passed both. The override of a model approve of dc-004 to reject is therefore not shown by this live run; it is shown only by the scripted dc-004 e2e (07-07) and the golden responses. The live run measured that Haiku 5.5 does not make the dc-004 mistake with this prompt, in one run with no replicates (model output is not reproducible run to run).

## Phase 7 spend

This step: US$0.00822860 spent (US$0.00822860 notional; nothing served from the cache). Phase 7 spend so far: US$0.00822860 (07-10 carried US$0 and attempt 1 of this plan spent US$0), against the Phase 7 cap of US$5. Workspace limit and month-to-date spend (D-61): not stated by the human at either approval or in the run reply.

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
- **Not changed (reported only):** `just skeleton` and `just dev-split` also call the runner without `--reserve-usd` (default 0.25). Their default caps (US$1.00, US$2.50) are above it, so only a typed cap below US$0.25 would hit the same stop.

Otherwise the plan executed as written; the human approved the spend, so the stop path of Task 1 was not taken.

## Known Stubs

None.

## Threat Flags

None. No new network endpoint, auth path or trust boundary; the published fixtures passed `just secrets-check` (T-07-29), the run was approved with a cap before any spend and was not rerun on a stop (T-07-28), and no package was added (T-07-SC).

## Self-Check: PASSED

- evals/reports/decisions-claude-haiku-5-5-20261203t144003z (run.json, scores.csv, summary.json, summary.md) and evals/fixtures/decisions-claude-haiku-5-5-20261203t144003z (16 entries plus MANIFEST.json): present.
- Commits 38dc9aa and 3faa0ee are ancestors of HEAD.
