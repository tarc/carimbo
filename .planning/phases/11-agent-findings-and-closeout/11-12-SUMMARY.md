---
phase: 11-agent-findings-and-closeout
plan: 12
subsystem: docs
tags: [readme, closeout, phase-gate, frozen-evidence, todos]
requires:
  - phase: 11-agent-findings-and-closeout
    provides: D-72 and the five ledgers at open 0 (plan 11-11)
provides:
  - README `### Agent findings (Phase 11)` section with the v1.1 totals paragraph, the `Phase 11: US$0` line and the Phase 3.1 bullet reading open 0
  - the folded Phase 3.1 todo completed (16 of 16 carried-over todos completed, none pending)
  - the phase-gate proofs for 11-VERIFICATION.md (no live recipe, frozen evidence equal to v1.0)
affects: [11-VERIFICATION.md, phase completion step, /gsd-ship 11]
tech-stack:
  added: []
  patterns: ["README totals recomputed from the todos and ledgers by a script, then required in README"]
key-files:
  created:
    - .planning/todos/completed/2026-12-03-phase-3-1-open-review-info-findings-in-01-to-in-18.md
  modified:
    - README.md
    - .planning/STATE.md
  deleted:
    - .planning/todos/pending/2026-12-03-phase-3-1-open-review-info-findings-in-01-to-in-18.md
key-decisions:
  - "The Phase 11 Complete row, the v1.1-complete sentence and the `- Phase 11:` verification bullet are left to the Phase completion step (acknowledged deviation from D-13)"
requirements-completed: [DEBT-15, DEBT-17, DEBT-18]
actuals:
  tokens: 9000
  tasks: 2
  commits: 1
plan_head_before: 165a909d6d4ca4ac9795bc13cf8d610574a4a57e
plan_head_after: 33245558123b96e96fa28a5b7acab0329956bbfd
duration: 9 min
completed: 2026-12-16
status: complete
---

# Phase 11 Plan 12: the README for Phase 11 and the v1.1 close, the folded todo and the phase gate Summary

The README now tells a reviewer what Phase 11 changed and what v1.1 settled (57 carried findings, 56 fixed, 1 closed won't-fix, 16 of 16 todos completed, US$0 for Phases 8 to 11), the Phase 3.1 todo is completed, and the phase gate is green on the final tree with every frozen path equal to `v1.0`.

## Accomplishments

- **Todo (D-12):** `gsd_run todo complete` moved the Phase 3.1 todo to `.planning/todos/completed/` (`status: completed`); STATE.md `### Pending Todos` reads `None.`; `## Deferred Items` is unchanged.
- **README (D-13):** line 7 gains "Phase 11, Agent findings and closeout, is in progress until its verification."; the Phase 11 Status row reads `In progress`; new `### Agent findings (Phase 11)` section citing D-72 with nine bullets (tool set, decision timeout and its limit, labelled cases not run, probe interruptions, generator, one enum spelling, shared test support, smaller fixes, review ledgers) and the v1.1 totals paragraph; `Phase 11: US$0 (...)` under Spend; the Phase 3.1 Verification bullet now says the 18 info findings were settled in Phase 11 (D-72) and the ledger reads open 0; the Layout block names `tests/Shared`.
- **Phase gate (Task 2):** results below, for the verifier to copy into `11-VERIFICATION.md`.

## Task Commits

1. Task 1 (tracer): `3324555` docs(11-12): README Phase 11 narrative, v1.1 totals and the folded todo completed
2. Task 2: checks only, no source change and no commit.

## Totals check (Task 1)

`todos completed 16 pending 0 carried 57 fixed 56 skipped 1 other 0`, then `totals ok`. The one won't-fix finding is IN-04 of Phase 4 (the fully discounted item of nfe-0087). Ledgers: Phase 1 open 0 of 17, Phase 2 open 0 of 15, Phase 3 open 0 of 8, Phase 3.1 open 0 of 29, Phase 4 open 0 of 12.

Task 1 acceptance: `### Agent findings (Phase 11)` 1; Status row `In progress` 1; Status row `Complete` 0; `^- Phase 11:` 0; `Phase 11: US$0` 1; `stay open` 0; `status: completed` in the completed todo 1. `pytest test_readme_drift.py test_repo_layout.py -q`: 113 passed. ROADMAP progress row: `| 11. Agent findings and closeout | 11/12 | In Progress | - |`.

## Phase gate results (Task 2), run on the final tree at `3324555`

| Check | Result |
|-------|--------|
| STATE.md Pending Todos vs `.planning/todos/pending` | `linked 0 present 0`, exit 0 |
| `devenv shell -- just check` | exit 0: .NET `Test run summary: Passed!` total 2598, succeeded 2598; `4024 passed, 1 skipped, 42 deselected, 1 warning`; `ok: data/skeleton matches a regeneration`; `ok: data/dataset matches a regeneration`; `decision cases are up to date`; e2e `42 passed, 4025 deselected`; `docs ok`; `secrets ok` |
| `devenv shell -- just replay-all` | exit 0: `replay-all: 8 run(s), 0 did not match` (7 extraction runs and the decision run, all `match`) |
| `devenv shell -- just replay-gate` | exit 0: `replayed the gate baseline: 20 of 20 cases`, `gate: declared exclusions: 0`, `gate: OK: 20 cases equal gate-baseline-1` |
| `git diff --quiet v1.0 -- data/dataset evals/reports evals/results evals/fixtures evals/gate/ci-subset.json` | exit 0 (also re-run after the replays: exit 0); `git diff --stat` over the same paths prints nothing |
| `git diff --quiet v1.0 -- data evals schema python/src/carimbo_models dotnet/src/Carimbo.Extraction/PromptCatalog.cs` | exit 0 (also re-run after the replays: exit 0) |
| extract-003 pin by value | `v1.0=be77df54dc23bdec817b572c18c40645bd15370e4b7796b96658f45bc056ac53 now=be77df54dc23bdec817b572c18c40645bd15370e4b7796b96658f45bc056ac53`, exit 0 |
| `gh run list --workflow live-eval.yml` runs created after 2026-12-04T00:01:13Z | count 0 |
| `git diff --quiet v1.0 -- docs/spikes` | exit 0 |
| README US$0 lines | `phases without a US$0 line: []`, exit 0 (Phases 8, 9, 10 and 11) |
| todos | `find .planning/todos/completed -name '2026-12-03-*'` 16; `find .planning/todos/pending -name '2026-12-03-*'` 0 |
| local evidence | `find evals/runs -maxdepth 1 -newermt "2026-12-04 00:01:13" ! -name 'replay-*' ! -name runs` printed nothing |

`just replay-all` and `just replay-gate` wrote only git-ignored `evals/runs/replay-*` directories; `git status --short` was clean afterwards.

## Paid-step reading of the summary grep hits (D-10 item 3)

`grep -rn -i -E 'paid|US\$[0-9]' --include='*-SUMMARY.md'` over the Phase 8 to 11 directories printed 35 hits; none names a paid step that ran. By file:

- `09-06-SUMMARY.md` lines 12, 51, 88, 98: README text "Phase 9 spend US$0" (a zero figure). Line 115: "No live recipe and no paid call ran" (a negation).
- `10-04-SUMMARY.md` lines 43, 50, 58, 105, 118: the phrase "possibly-paid harness error" and "unbilled outage ... charges nothing" (wording about the reserve rule, not a spend). 
- `10-01-SUMMARY.md` line 141: names "the paid probes in `dotnet/tools/LlmSpike`" as readers of fields, not as run.
- `10-06-SUMMARY.md` lines 108, 137, 156: a commit title "paid recipes take pattern-checked positional arguments", a test name containing "never_run_a_paid_command", and "No paid call was made" (a negation).
- `10-07-SUMMARY.md` lines 85, 87, 93, 134: "unbilled outages cost US$0" (a zero figure and a rule).
- `10-10-SUMMARY.md` lines 81, 94, 113: README text "Phase 10: US$0" (a zero figure).
- `08-09-SUMMARY.md` lines 12, 53, 66, 73: README text "Phase 8: US$0" (a zero figure).
- `11-08-SUMMARY.md` line 64: "No paid recipe or live call was run (D-22)" (a negation).
- `11-02-SUMMARY.md` line 46: "before the first paid call" (a description of the gate, not a call).
- `11-04-SUMMARY.md` lines 9, 25, 42, 51, 53, 64, 65, 86, 114: "paid evidence", "paid section" and "first paid call" describe the probes' code path; lines 65 and 114 say no network, no paid call and no key was used.

No hit reports a recipe, a run or a spend other than US$0.

## Deviations from Plan

None to the tasks. Task 1 first wrote "All 16 todos" and the totals check requires the lower-case phrase "all 16 todos"; the sentence was reworded before the commit (a wording fix, not a deviation of substance).

## Decisions Made

- **Acknowledged deviation from D-13:** the Phase 11 Status row `Complete (YYYY-MM-DD)`, the milestone sentence saying v1.1 is complete and the `- Phase 11:` verification bullet were not written by this plan; they are left to the `## Phase completion step`. Reasons: (1) `status_drift` in `test_readme_drift.py` fails a README Complete row before the ROADMAP row, and the ROADMAP is marked Complete only after verification; (2) the bullet reports a verification result and links `11-VERIFICATION.md`, which exist only once the verifier has run; (3) the v1.1 sentence would claim a close that verification has not yet confirmed (AGENTS.md README rule; precedent plans 09-06 and 10-10). Until then the Status row reads `In progress`.

## Known Stubs

None.

## Threat Flags

None. T-11-24 to T-11-26 are mitigated by the totals check, the drift tests and the proofs above; no package was added (T-11-SC).

## Next Phase Readiness

All 12 plans of Phase 11 are executed; the phase is ready for verification. The `## Phase completion step` of `11-12-PLAN.md` runs after verification passes, owned by the session that runs `phase.complete` for Phase 11: `/gsd-execute-phase 11` on a passed verification, or `/gsd-verify-work 11` after a passing UAT. In one commit with the ROADMAP completion it writes the Status row `Complete (YYYY-MM-DD)`, the line-7 sentence "is complete (YYYY-MM-DD), and with it milestone v1.1" and the `- Phase 11:` Verification bullet. It then runs four checks before `/gsd-ship 11`: `test_readme_drift.py` passes; the Complete row grep (`-ge 1`); `grep -c '^- Phase 11: .*11-VERIFICATION.md' README.md` (`-ge 1`); and `grep -c 'is complete (.*), and with it milestone v1.1'` (`-ge 1`) with `grep -c 'is in progress until its verification'` printing 0.

## Self-Check: PASSED

- FOUND: README.md, .planning/STATE.md, `.planning/todos/completed/2026-12-03-phase-3-1-open-review-info-findings-in-01-to-in-18.md`; the pending copy is absent.
- FOUND commit: `3324555` (ancestor of HEAD); `git rev-list --count` from `plan_head_before` is 1.
