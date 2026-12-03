---
phase: quick-261203-wao
plan: 01
subsystem: planning
tags: [review-findings, todos, audit-open, milestone-close]
requires: []
provides:
  - 16 pending todos covering the 57 open review findings of phases 1, 2, 3, 3.1 and 4
  - check-open-findings.py, a committed check of todo format, finding fidelity and the 57-count
  - the Phase 7 usd8 deferred item recorded as resolved
affects: [complete-milestone, audit-open]
actuals:
  tokens: 28783
  tasks: 3
  commits: 3
plan_head_before: efd9427ba1163b9532edb80ae6c00f95a2154fd7
plan_head_after: 82a47074d3584d317cbdb580360163cd9fdf1a85
commits: 3
tech-stack:
  added: []
  patterns: ["one minor todo per open warning, one cosmetic roll-up per phase for info findings"]
key-files:
  created:
    - .planning/quick/261203-wao-capture-the-57-open-review-findings-of-p/check-open-findings.py
    - .planning/todos/pending/ (16 todo files)
  modified:
    - .planning/phases/07-deterministic-checks/deferred-items.md
    - .planning/STATE.md
key-decisions:
  - "Severities as the user confirmed: warnings minor, per-phase info roll-ups cosmetic"
status: complete
---

# Phase quick-261203-wao Plan 01: Capture the 57 open review findings as todos Summary

Sixteen pending todos (11 `minor` warnings with their full finding text, 5 `cosmetic` per-phase info roll-ups) now make `audit-open` report 16 todos, so the milestone close will ask about the 57 open review findings; a committed script proves the count against the five disposition ledgers.

## Tasks

| Task | Name | Commit |
| ---- | ---- | ------ |
| 1 | Tracer: open-findings check, Phase 1 WR-06 todo, STATE.md from init.todos | 8da1dad |
| 2 | The ten other open warnings as minor todos | 122c0a8 |
| 3 | Five info roll-ups, the Phase 7 usd8 resolution, the full 57-count check | 82a4707 |

## Verification (measured)

- `python3 -I .../check-open-findings.py --complete` printed, verbatim: `OK: 16 todos cover 57 of 57 open findings (10+12+6+18+11)`.
- `audit-open --json` counts: `todos` 16, `deferred_items` 0, `quick_tasks` 1 (this task, until its SUMMARY is committed), every other count 0.
- Ledger open counts read 10, 12, 6, 18 and 11 at execution time, equal to the planning-time values; no ledger had changed.
- `parseDeferredItemsWithStatus` on `deferred-items.md` returns one entry with status `resolved`; the original paragraph is byte-identical (`grep -c 'Fix when next touching the results tool'` = 1) and the diff removes no line.
- `uv run --project python pytest python/tests/test_readme_drift.py -q`: 30 passed. (`uv` was on PATH, so `devenv shell --` was not needed.)
- `git diff --quiet efd9427 HEAD -- ':!.planning'` exits 0: nothing outside `.planning/` changed. The plan's three commits touch `.planning/STATE.md`, `.planning/phases/07-deterministic-checks/deferred-items.md`, the check script and the 16 todo files only.
- STATE.md: only the Pending Todos body changed (now the 16 `init.todos` bullets). The two misplaced `[Phase 03]` bullets that were in that section were dropped as the plan expected; their content stays in the Decisions section (`D-27 to D-32 recorded in docs/DECISIONS.md` still present). The Deferred Items table and frontmatter were not touched.

## Status notes written into the warning todos

**Phase 2 WR-04** (measured against `IncurredCost` in `dotnet/src/Carimbo.Api/EvalEndpoint.cs` and commits 4cc5247 and 9b24e82):

> partly fixed since the review. `IncurredCost.Of` (EvalEndpoint.cs:737-758) now returns US$0 incurred, through `EvalAttempt.IncurredAmount`, for a cache miss that made no provider call and for a failed call with no response whose HTTP status is a 4xx other than 408 and 499 when that was the call's only HTTP attempt (`httpAttempts == 1`); commit 4cc5247 added the single-attempt condition (the SDK retries inside one call, so after a retry an earlier attempt may have been billed) and commit 9b24e82 keeps 408 and 499 unknown (D-62). Still unknown (`incurred_cost_usd` null), so the runner's `account()` charges `reserve_usd` times the number of unknown calls (at least one) and `_totals` counts an `unpriced_incurred_cases` case: a 5xx, a timeout, a connection error, a failure with no HTTP status, a 4xx after a retry, and 408 and 499. A systemic outage of that kind still trips the cap after a few cases. The fix the review asks for, treating a failure with no answered attempt as cost 0 unless a timeout or a `cost_warning` says otherwise, is not applied to those kinds.

**Phase 3 WR-04** (measured with the plan's `grep -rhoE '"pricing_version"...'` loop over `evals/reports`, `evals/results` and `evals/fixtures`):

> latent, not live. The current pricing table is `anthropic-2026-11-12` (`dotnet/src/Carimbo.Llm/pricing.json`). Measured on 2026-12-03 with `grep -rhoE '"pricing_version": *"[^"]*"'` over every committed run: each run under `evals/reports` and each entry under `evals/fixtures` carries `anthropic-2026-11-12` throughout (the decisions report directory has none in its report files, its fixtures carry `anthropic-2026-11-12`), and every run under `evals/results` carries `anthropic-2026-10-04` throughout. Each committed run carries a single version, so no committed number is mislabelled today; the defect shows on the next pricing-version change, when a replayed entry priced under `anthropic-2026-11-12` would be reported under the new version.

**Phase 2 WR-02** also gained a status note: the rule moved from `InvoiceExtractor.cs:55` to `PromptCatalog.cs:94` and `docs/DANFE-MAPPING.md:29` still says "up to the ` - ` that starts the address"; the `Recipient.Name` schema description in `Invoice.cs:203` no longer carries a ` - ` bound; `test_danfe_labels.py:94` still builds the expected string with ` - ` and nothing asserts `" - " not in recipient`. The finding still holds.

The other eight warnings were re-read against current code with no status note needed: each one's `Current location:` line says the finding still holds as written, with today's file:line ranges (Phase 1 WR-06, 2 WR-01 and WR-05, 3 WR-02 and WR-03, 4 WR-02, WR-03 and WR-04).

## STATE.md Blockers/Concerns lines left untouched (out of date)

The plan said to leave these alone; they are stale or partly stale now and the milestone close can reconcile them:

- `[Phase 7]: \`usd8\` in python/src/carimbo_evals/results.py prints a zero as \`0E-8\` ...` (fixed by 01b2511, now recorded as resolved in deferred-items.md).
- `[Phase 7]: Code review warnings WR-01 to WR-03 and info items IN-01 to IN-05 stay open (07-REVIEW-DISPOSITION.md) ...` (the plan states the Phase 7 ledger reads `open: 0`).
- `[Phase 2]: Code review warnings WR-02 to WR-06 and info items IN-01 to IN-08 stay open ...` (WR-03 and WR-06 are fixed; the ledger's open warnings are WR-01, WR-02, WR-04, WR-05 of the current numbering) and `[Phase 2]: The 02-13 re-review ... adds WR-01 ... and WR-02 ...`.
- `[Phase 03]: Code review warnings WR-01 to WR-05 and info items IN-01 to IN-03 stay open ...` (WR-01 and WR-05 are fixed; WR-02, WR-03, WR-04 stay open).
- `[Phase 04]: Code review warnings WR-01 to WR-04 and info items IN-01 to IN-08 stay open ...` (WR-01 is fixed; it also names WR-01 as one of the two likeliest to matter).
- `[Phase 03.1]: ... all 11 warnings were fixed ... dc-004 ... resolved in Phase 7` is still accurate for the open info items IN-01 to IN-18.

## Deviations from Plan

### Auto-fixed Issues

None for code. One method deviation, no output deviation:

**1. [Method] Todo files written by a generator run, not by hand-typed Write calls**
- **Found during:** Tasks 1 to 3
- **Issue:** the plan says to write each todo with the Write tool so backslashes in finding text survive. Copying 11 finding blocks by hand is the error-prone path that rule guards against.
- **Fix:** the generator scripts were written with the Write tool (in the scratchpad, not committed) and take each finding block from the review file or commit through the check script's own functions, so the text is verbatim by construction; the summary line, current location, status notes and file lists are hand-written in the script. Output was checked by `check-open-findings.py`, which compares every non-heading finding line against the todo body, and the Phase 1 WR-06 todo was read in full (its `\n` escapes are intact).
- **Files modified:** the 16 todo files (as planned).

No Rule 1 to 4 deviations. No stubs, no threat flags, no paid step, no provider key read.

## Known Stubs

None.

## Self-Check: PASSED

- FOUND: `.planning/quick/261203-wao-capture-the-57-open-review-findings-of-p/check-open-findings.py`
- FOUND: 16 files under `.planning/todos/pending/`
- FOUND commits 8da1dad, 122c0a8, 82a4707 (ancestors of HEAD)
