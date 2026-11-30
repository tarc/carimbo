---
phase: 07-deterministic-checks
plan: 10
subsystem: eval-dev-run
tags: [dev-rerun, barcode-on, paid-step, approval-gate]
status: blocked
blocked_at: Task 1 (spend approval, blocking-human)
plan_head_before: 9de8ff1040bed9e9d8c0cd8c34b8bf367622d7dc
---

# Phase 7 Plan 10: the dev evidence, re-run with the barcode on and published (blocked at Task 1)

Task 1 pre-pause work is done and recorded. The plan is paused at the blocking-human spend approval; nothing has been spent.

## Offline gate

- Cache seed: `find evals/fixtures/claude-haiku-5-5-dev-20261129t032614z -maxdepth 1 -name '[0-9a-f]*.json' -exec cp -n {} .cache/llm/ \;`. The fixtures hold 75 entries; `.cache/llm` held 519 entries before and after (every fixture entry was already present, `cp -n` copied none). `.cache/llm` is git-ignored.
- DEV_MISSES (verbatim, from `just count-misses claude-haiku-5-5-dev-20261129t032614z`, rc 0, replay-only gateway, no provider key read):
  `count-misses claude-haiku-5-5-dev-20261129t032614z: cases=54 with_miss=0 first_miss_at=0:0,1:0,2:0 new_attempts_at_most=0`
- `just check` at HEAD: passed (rc 0; schema and datagen and dataset and decision-case staleness checks, py-check, dotnet-check, 40 e2e, docs ok, secrets ok).
- CHECK_SHA: `9de8ff1040bed9e9d8c0cd8c34b8bf367622d7dc`. The tree was clean (`git status --porcelain` empty) after the check.

## Proposed spend (awaiting the human)

- Cap rule: with_miss 0, so cap US$0.10 and reserve US$0.03.
- Phase 7 spend so far: US$0. Spend plus cap is US$0.10, at most the Phase 7 cap of US$5.

## Spend approval

Not yet recorded. Awaiting the human's reply ("approve-spend CAP RESERVE" or "stop") and the workspace's monthly limit and month-to-date spend (D-61).
