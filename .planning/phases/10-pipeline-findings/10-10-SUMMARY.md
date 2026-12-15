---
phase: 10-pipeline-findings
plan: 10
subsystem: readme-and-phase-gate
tags: [readme, todos, phase-gate, d-71]

requires:
  - phase: 10-pipeline-findings
    provides: "D-71 and the three ledgers at open 0 (plan 10-09), and every earlier Phase 10 plan the README cites"
provides:
  - "README `### Pipeline findings (Phase 10)` section citing D-71, the Phase 10 spend line, the trace-viewer text, the updated review-state sentences and the 529/5xx not-measured bullet"
  - "The six folded Phase 1, 2 and 3 todos in .planning/todos/completed with status completed"
  - "STATE.md Pending Todos linking only the Phase 3.1 todo"
  - "The Phase 10 gate on the final tree, all green"
affects: [phase verification, Phase 10 completion step]

plan_head_before: 391a419618290882aed7b8fda75cc23bbcc55482
plan_head_after: 0960bcb021722e3dfe85367d3f374af1ae385a95

actuals:
  tokens: 6000
  tasks: 2
  commits: 2

tech-stack:
  added: []
  patterns:
    - "A README phase section copies every figure from the decision record and says what stays unmeasured"

key-files:
  created: []
  modified:
    - README.md
    - .planning/STATE.md
    - .planning/todos/completed/2026-12-03-phase-1-open-review-info-findings-in-01-to-in-09.md
    - .planning/todos/completed/2026-12-03-phase-2-wr-04-infrastructure-failures-with-no-answered-attem.md
    - .planning/todos/completed/2026-12-03-phase-2-wr-05-cost-accounting-decorator-never-disposes-the-i.md
    - .planning/todos/completed/2026-12-03-phase-3-open-review-info-findings-in-01-to-in-03.md
    - .planning/todos/completed/2026-12-03-phase-3-wr-02-exporter-switch-reads-only-otel-exporter-otlp.md
    - .planning/todos/completed/2026-12-03-phase-3-wr-04-cache-replay-labelled-with-the-current-pricing.md

key-decisions:
  - "README keeps the Phase 10 Status row at In progress and adds no `- Phase 10:` verification bullet; both are written by the phase-completion step with the ROADMAP completion (AGENTS.md README rule)"

requirements-completed: [DEBT-08, DEBT-09, DEBT-10, DEBT-11, DEBT-12, DEBT-14]

coverage:
  - id: R1
    description: "README Phase 10 section, spend, trace-viewer text, review-state updates and the not-measured 529/5xx bullet, every figure copied from D-71"
    requirement: DEBT-12
    verification:
      - kind: command
        ref: "pytest python/tests/test_readme_drift.py python/tests/test_repo_layout.py: 97 passed"
        status: pass
    human_judgment: true
    rationale: "Whether each README claim matches D-71 and the ledgers is a reading judgment; the drift test checks only status rows, links and ranges"
  - id: R2
    description: "Six folded todos completed and unlinked from Pending Todos"
    requirement: DEBT-14
    verification:
      - kind: command
        ref: "STATE.md consistency check prints `linked 1 present 1`, exit 0"
        status: pass
    human_judgment: false
  - id: R3
    description: "Phase gate green on the final tree"
    requirement: DEBT-12
    verification:
      - kind: command
        ref: "just check, just replay-all, just replay-gate, git diff --quiet v1.0 -- <frozen paths>, negative-amount scan"
        status: pass
    human_judgment: false

duration: 45 min
completed: 2026-12-15
status: complete
---

# Phase 10 Plan 10: the README for Phase 10, the folded todos and the phase gate Summary

**The README now tells a reviewer what Phase 10 changed (unbilled outages at US$0, the reserve bound, gateway disposal, the trace endpoint, the replay pricing version, AMOUNT_NEGATIVE, runner inputs, recipe and CI hardening, the three ledgers at open 0) and what stays unmeasured (whether Anthropic bills a 529 or 5xx); the six folded todos are completed; the phase gate is green and the frozen paths equal v1.0.**

## Commits

| Task | Commit | Message |
|------|--------|---------|
| 1 (tracer) | `3f57e85` | docs(10-10): README narrative for Phase 10 pipeline findings |
| 2 | `0960bcb` | chore(10-10): complete the six folded Phase 1, 2 and 3 todos |

## README changes

- Line 7 gains "Phase 10, Pipeline findings, is in progress until its verification." and the Phase 10 Status row reads `In progress`, mirroring the ROADMAP row (`10/11`, `In Progress`). No `- Phase 10:` verification bullet exists and no Complete row was written.
- `### Pipeline findings (Phase 10)` sits between the Phase 9 section and `## Results so far`, with nine bullets; every figure is copied from D-71 (773 fixture entries at `anthropic-2026-11-12`, 16 AMOUNT_NEGATIVE field paths, 805 scan answers = 773 entries + 32 tool-call blocks, 663 answers in 599 local cache entries, 10 + 5 pinned actions, just 1.58.0).
- `### Spend` gains "Phase 10: US$0". The Phase 9 ledger bullet now gives the Phase 2 state after Phase 9 in the past tense. The last Verification bullet says WR-04 and WR-05 are fixed in Phase 10 and the Phase 2 ledger reads open 0; the Phase 1 and Phase 3 bullets each say their ledger reads open 0. `### Not measured yet` gains the 529/5xx billing bullet, and `## Trace viewer` names both endpoint variables, the traces variable winning.

## Todo and STATE.md checks

- `find .planning/todos/pending` for the six patterns: empty. `find .planning/todos/completed -name '2026-12-03-*' | wc -l`: 15. Each completed file carries `status: completed`.
- STATE.md consistency check: `linked 1 present 1`, exit 0. The `## Deferred Items` table is unchanged.

## Phase gate results (final tree, 0960bcb)

- `just check`: exit 0. .NET tests passed in all 8 projects (`failed: 0`), `All checks passed!` (ruff), `3990 passed, 1 skipped, 42 deselected`, `ok: data/skeleton matches a regeneration from seed 20261004`, `ok: data/dataset matches a regeneration from seed 20261022`, `decision cases are up to date`, e2e `42 passed, 3991 deselected in 215.82s`, `docs ok`, `secrets ok`.
- `just replay-all`: exit 0, `replay-all: 8 run(s), 0 did not match`.
- `just replay-gate`: exit 0, `gate: declared exclusions: 0`, `gate: OK: 20 cases equal gate-baseline-1`.
- `git diff --quiet v1.0 -- data evals schema python/src/carimbo_models dotnet/src/Carimbo.Extraction/PromptCatalog.cs`: exit 0.
- Negative-amount scan with `CARIMBO_NEGSCAN_CACHE_DIR=.cache/llm`: `evals/fixtures: answers=805 ... negative_values=0`, `evals/results: answers=405 ... negative_values=0`, `data/contract: answers=29 ... negative_values=0`, `.cache/llm: answers=663 ... negative_values=0`, `6 passed`.
- `grep -x 'open: 0'` prints the line in each of the 01, 02 and 03 REVIEW-DISPOSITION.md ledgers.
- No live recipe was run and no model was called.

## Acceptance criteria

Task 1: Pipeline findings heading 1, In progress row 1, Complete row 0, `^- Phase 10:` 0, `Phase 10: US$0` 1, `WR-04 and WR-05 stay open` 0, `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` 2; `test_readme_drift.py` and `test_repo_layout.py` 97 passed. Task 2: all listed checks pass.

## Phase completion step (not done here)

After `/gsd-verify-work` passes, the completion step writes the README Complete row, line 7, and the `- Phase 10:` bullet together with the ROADMAP completion, as listed in the plan's `## Phase completion step`.

## Deviations from Plan

None - plan executed exactly as written.

## Known Stubs

None.

## Authentication Gates

None.

## Self-Check: PASSED

README.md edits, the six completed todos, commits `3f57e85` and `0960bcb` verified present.
