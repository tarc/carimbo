---
phase: 07-deterministic-checks
plan: 10
subsystem: eval-dev-run
tags: [dev-rerun, barcode-on, paid-step, approval-gate]
status: blocked
blocked_at: Task 2 (paid dev re-run by the human, blocking-human)
plan_head_before: 9de8ff1040bed9e9d8c0cd8c34b8bf367622d7dc
---

# Phase 7 Plan 10: the dev evidence, re-run with the barcode on and published (blocked at Task 2)

Task 1 is complete: the spend is approved on record (CAP US$0.10, RESERVE US$0.03). The plan is paused at Task 2, the blocking-human dev re-run; nothing has been spent.

## Offline gate

- Cache seed: `find evals/fixtures/claude-haiku-5-5-dev-20261129t032614z -maxdepth 1 -name '[0-9a-f]*.json' -exec cp -n {} .cache/llm/ \;`. The fixtures hold 75 entries; `.cache/llm` held 519 entries before and after (every fixture entry was already present, `cp -n` copied none). `.cache/llm` is git-ignored.
- DEV_MISSES (verbatim, from `just count-misses claude-haiku-5-5-dev-20261129t032614z`, rc 0, replay-only gateway, no provider key read):
  `count-misses claude-haiku-5-5-dev-20261129t032614z: cases=54 with_miss=0 first_miss_at=0:0,1:0,2:0 new_attempts_at_most=0`
- `just check` at HEAD: passed (rc 0; schema and datagen and dataset and decision-case staleness checks, py-check, dotnet-check, 40 e2e, docs ok, secrets ok).
- CHECK_SHA: `9de8ff1040bed9e9d8c0cd8c34b8bf367622d7dc`. The tree was clean (`git status --porcelain` empty) after the check.

## Proposed spend (approved below)

- Cap rule: with_miss 0, so cap US$0.10 and reserve US$0.03.
- Phase 7 spend so far: US$0. Spend plus cap is US$0.10, at most the Phase 7 cap of US$5.

## Spend approval

- Reply (verbatim, typed by the human): `approve-spend 0.10 0.03`
- Decision: approve-spend
- CAP: US$0.10
- RESERVE: US$0.03
- Approved at (UTC): 2026-12-03T12:16:10Z (time of recording)
- CHECK_SHA: `9de8ff1040bed9e9d8c0cd8c34b8bf367622d7dc`. Both Task 1 verify commands passed against it at recording time (no file outside `.planning` differs from CHECK_SHA at HEAD, and no uncommitted or untracked change outside `.planning`).
- Phase 7 spend so far: US$0. Spend plus CAP is US$0.10, at most the Phase 7 cap of US$5.
- Workspace limit and month-to-date spend (D-61): not stated in the approval reply; requested again with the Task 2 instructions.

Status stays `blocked` at Task 2 (human-action: the human runs the paid dev re-run; Claude does not).

## Task 2: the dev re-run (run by the human)

- Reply: the human pasted the full terminal output, equivalent to `done claude-haiku-5-5-20261203T123038Z`.
- DEV7_RUN: `claude-haiku-5-5-20261203T123038Z` (directory `evals/runs/claude-haiku-5-5-20261203T123038Z`, git-ignored).
- Step 1 printed `tree-unchanged` immediately before the paid command. Command: `secretspec run -- just eval-run claude-haiku-5-5 medium 0.10 0.03 --split dev`; dataset-check printed `ok: data/dataset matches a regeneration from seed 20261022`.
- Gateway line: `model gateway: anthropic (key from CARIMBO_ANTHROPIC_API_KEY), timeout 300s per attempt, max retries 2`.
- Final line: `run 20261203T123038Z-bbd1cb: completed=54 harness_errors=0 skipped=0 spent=0.00000000 notional=0.29505769 assumed=0 unpriced=0 stopped_reason=None`.
- Checked by Claude on disk (not from the paste alone): the directory holds cases.jsonl, run.json, summary.json and summary.md; run.json `spent_usd` 0.00000000 (at most CAP 0.10), `notional_usd` 0.29505769, `stopped_reason` null; summary.json `incomplete` false, cases_not_run 0, harness_error 0, infrastructure_failure 0.
- T-07-45 and T-07-27: all 54 records are `completed` and every one carries `effective` model claude-haiku-5-5, effort medium, prompt extract-003, max_repairs 2, max_tokens 32000, cache_mode read_write, access_key_barcode true, and contract_version 4; every case id is a dev-split case.
- Workspace limit and month-to-date spend (D-61): not stated by the human at Task 1 or Task 2; this step incurred US$0.00000000.
- Phase 7 spend so far after this step: US$0.
