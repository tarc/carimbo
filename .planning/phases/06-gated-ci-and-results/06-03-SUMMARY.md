---
phase: 06-gated-ci-and-results
plan: 03
subsystem: docs
tags: [decisions, holdout, spend-cap, replay, gate, docs-check]
requires:
  - phase: 05-comparable-measurement
    provides: D-42 to D-49 (grader, tags, test-split barrier, US$5 phase rule) that D-50 to D-58 refine
provides:
  - "D-50 to D-58 in docs/DECISIONS.md: the US$12 Phase 6 cap and run order, the supplementary image row, the pre-declared Phase 7 holdout look, keyless replay, stored refusals, the exact gate baseline, published artifacts and the every-number rule, the live tier, effort in the cache key"
  - "docs-check range D-18 to D-58 in the justfile, README.md and AGENTS.md"
  - "LLM-05 and CI-02 in REQUIREMENTS.md point at D-54 and D-55"
  - "AGENTS.md states the one-time US$12 Phase 6 total and per-step caps decided at checkpoints"
affects: [06-04, 06-05, 06-11, 06-12, 06-16, 06-17, 06-19]

actuals:
  tokens: 6200
  tasks: 2
  commits: 2
plan_head_before: fbedfd485f718964e5071da394355e4b1ff74374
plan_head_after: bdc0a306cb29f9a5e352658b58d1d3fd31539798

tech-stack:
  added: []
  patterns:
    - "Decision records fixed before the implementing plans and before any paid step (D-27 to D-32 precedent)"
    - "Refined-by lines on every record the new decisions change"

key-files:
  created: []
  modified:
    - docs/DECISIONS.md
    - justfile
    - README.md
    - AGENTS.md
    - .planning/REQUIREMENTS.md

key-decisions:
  - "D-50: one-time US$12 cap for Phase 6; per-step caps at approval checkpoints; spend so far plus step cap must not exceed US$12; a resume of the same test-split run under its own approval completes the one look, a second run of a model is forbidden (user decision 2026-11-13)"
  - "D-51: supplementary_rows key with image_without_recipient_name, declared before the first test run, never a primary metric"
  - "D-52: exactly one more test-split look, in Phase 7, designed from dev evidence and measured with compare and McNemar"
  - "D-53: Llm:Replay keyless mode; replay selects summary.cases; read_only of skeleton, dev-split and decisions needs no provider key (user decision 2026-11-13)"
  - "D-54: refused and truncated answers stored (llm-cache-entry-3), served in read_only only"
  - "D-55: PR gate is an exact integer baseline in the contract job, no waiver"
  - "D-56: evals/reports and evals/fixtures layout; every-number rule with anchors and DIGIT_EXCLUSIONS (user decision 2026-11-13)"
  - "D-57: manual-dispatch live tier in the live-eval environment, report only"
  - "D-58: effort in request and cache key (llm-cache-key-3 and -4), Haiku 5.5 pricing anthropic-2026-11-12"

patterns-established:
  - "A one-way declaration (row, holdout look, spend rule) is committed in a docs-only plan of wave 1, ahead of every paid plan by dependency order"

requirements-completed: [CI-02, CI-03, CI-04, EVAL-09, RES-01]

coverage:
  - id: D1
    description: "D-50 to D-58 are present exactly once above the Open questions section, with the strings the plan names (supplementary_rows, McNemar, US$12, per-step cap, summary.cases, _test_split_leaks, DIGIT_EXCLUSIONS, unmeasured marks)"
    requirement: RES-01
    verification:
      - kind: other
        ref: "just docs-check"
        status: pass
      - kind: other
        ref: "uv run --project python python -c (headings D-50 to D-58 each present once)"
        status: pass
    human_judgment: false
  - id: D2
    description: "The docs range reads D-18 to D-58 in the justfile comment and loop, README.md and AGENTS.md"
    requirement: CI-03
    verification:
      - kind: unit
        ref: "python/tests/test_readme_drift.py (docs_range_drift)"
        status: pass
    human_judgment: false
  - id: D3
    description: "LLM-05 points at D-54, CI-02 at D-55, and AGENTS.md names the US$12 Phase 6 total and per-step caps"
    requirement: CI-02
    verification:
      - kind: unit
        ref: "python/tests/test_repo_layout.py, python/tests/test_readme_drift.py"
        status: pass
    human_judgment: false
  - id: D4
    description: "The decision wording (cap, model pair, run order, resume rule, every-number rule) states what the user agreed to"
    verification: []
    human_judgment: true
    rationale: "Whether the prose faithfully records the user's decisions is a reading judgment no test asserts"

duration: 5min
completed: 2026-11-28
status: complete
---

# Phase 6 Plan 03: the phase's decisions on record before the code and the holdout Summary

**D-50 to D-58 committed in docs/DECISIONS.md before any paid step or test-split look: the US$12 Phase 6 cap with per-step caps and the resume rule, the image row without recipient.name, the pre-declared Phase 7 holdout look, keyless replay, stored refusals, the exact-baseline PR gate, published artifacts and the every-number rule, the live tier, and effort in the cache key.**

## Performance

- **Duration:** 5 min
- **Started:** 2026-11-28T21:59:56Z
- **Completed:** 2026-11-28T22:04Z
- **Tasks:** 2
- **Files modified:** 5

## Accomplishments
- Nine decision records (D-50 to D-58), each with a reading guide, Decision, Rationale and Rejected, using the names later plans implement verbatim (`Llm:Replay`, `supplementary_rows`, `gate-baseline-1`, `llm-cache-key-3` and `-4`, `anthropic-2026-11-12`, `live-eval`).
- D-51 and D-52, the two one-way declarations, are on record before any `test`-split run exists, closing threat T-06-04.
- D-50 states the US$12 total and the per-step rule each later approval checks (threat T-06-05), the 2026-11-13 resume rule, and the Haiku 5.5 versus Sonnet 5.5 pair with its stop-and-ask fallback.
- Refined-by lines added on D-20, D-21, D-27, D-37, D-46 and D-49; `just docs-check` and the three texts that name the range now read D-18 to D-58.
- LLM-05 and CI-02 point at D-54 and D-55; AGENTS.md names the Phase 6 cap. CI-02 stays unchecked.

## Task Commits

1. **Task 1 (tracer): D-50 to D-58 recorded and the docs gate covers them end to end** - `4e8ec59` (docs)
2. **Task 2: LLM-05 and CI-02 point at D-54 and D-55, and AGENTS.md names the Phase 6 cap** - `bdc0a30` (docs)

**Plan metadata:** committed with this SUMMARY (docs: complete plan)

## Files Created/Modified
- `docs/DECISIONS.md` - D-50 to D-58 and Refined-by lines on six older records
- `justfile` - docs-check comment and loop extended to D-58
- `README.md` - `just docs-check` row names D-18 to D-58
- `AGENTS.md` - docs-check row to D-58; Phase 6 US$12 total and per-step caps in "Secrets and live calls"
- `.planning/REQUIREMENTS.md` - LLM-05 and CI-02 pointers to D-54 and D-55

## Decisions Made
The nine records themselves; see key-decisions. The tracer gate re-ran `just docs-check`, the drift and layout tests and the heading check end to end before Task 2; all passed, so the tracer was verified and the plan continued.

## Deviations from Plan

None - plan executed exactly as written. Two additions beyond the named four "Refined by" lines are inside the plan's own wording: D-20 gains D-56 and D-37 gains D-58, because D-56 and D-58 state that they refine those records.

## Issues Encountered
None. The `devenv shell --` wrapper was not needed: `just`, `uv` and the toolchain were on PATH, and the commands ran unchanged otherwise.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Wave 1 siblings and every later plan can cite D-50 to D-58. Plan 06-05 must implement D-51's row before any test run, and plan 06-16 re-checks that no test-split answer exists before the first test run.
- No paid or live step was taken; no provider key was read.

## Self-Check: PASSED

- docs/DECISIONS.md headings D-50 to D-58 each present once above `## Open questions`: FOUND
- `just docs-check` prints `docs ok`; `test_readme_drift.py` and `test_repo_layout.py`: 44 passed
- Commits `4e8ec59` and `bdc0a30` are ancestors of HEAD: FOUND

---
*Phase: 06-gated-ci-and-results*
*Completed: 2026-11-28*
