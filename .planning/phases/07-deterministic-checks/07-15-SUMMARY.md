---
phase: 07-deterministic-checks
plan: 15
subsystem: results-docs
tags: [decisions, results, readme, docs-check, null-results, ci-check]
status: halted
requires:
  - phase: 07-deterministic-checks
    provides: the published Phase 7 reports and their spend (07-10 to 07-14), the results tool kinds key_source and repair_effect (07-04, 07-09)
provides:
  - D-68, the Phase 7 published results and the gate baseline, and the docs-check range D-18 to D-68
  - the Phase 7 section of docs/RESULTS.md from generated blocks and anchored figures
  - the README narrative for Phase 7 (what works today, results region, spend, not measured yet)
affects: [phase-verification, ship]
key-files:
  created: []
  modified:
    - docs/DECISIONS.md
    - docs/RESULTS.md
    - README.md
    - AGENTS.md
    - justfile
key-decisions:
  - "D-68 records the Phase 7 outcome as null results: Haiku 5.5 test text row inconclusive (b 0, c 1, exact p 1, nfe-0081), Sonnet 5.5 no change (b 0, c 0, exact p 1); image rows by compare's descriptive lists only"
  - "Phase 7 spend is US$0.69386321 of the US$5 cap, summed from the run.json spent_usd of the five published reports; the D-61 workspace figures are not cited because they were never stated"
requirements-completed: []
metrics:
  duration: n/a (docs plan, paused at a blocking-human CI checkpoint)
  completed: 2026-12-03
actuals:
  tokens: 11870
  tasks: 3
  commits: 3
plan_head_before: 7b2bdffd6159adcf2a168adae9029d5dba0ff7b0
plan_head_after: 33e05ffde2703b33e522a2fcd10ad0e6c2037bc6
commits: 3
---

# Phase 7 Plan 15: results, decisions and the README for Phase 7

D-68, the Phase 7 section of docs/RESULTS.md and the README narrative are written from committed summaries only, `just check` passes, and the plan is paused at Task 4 (the blocking-human CI check) because the phase branch is not on origin. (`commits: 3` and `plan_head_after` are measured before this SUMMARY commit; `status: halted` here means paused at the checkpoint, to be set to `complete` when Task 4 passes.)

## Task 4 status

Task 4 is a `checkpoint:human-action` with `gate="blocking-human"`. It was not auto-approved. See `## CI on GitHub`: the pushed check failed, so the plan pauses. STATE.md and ROADMAP.md were deliberately not advanced (see `## Close-out not run`).

## Tasks

1. **Task 1 (tracer): D-68 and the docs gate**, `1d6a8ec`. `## D-68 Phase 7 published results and the gate baseline (refines D-60 and D-64)` after D-67: the five reports by name with fixtures, each step's `spent_usd` and approved cap and reserve, the Phase 7 total US$0.69386321 against US$5, both test verdicts as compare recorded them, the dev `key_source` outcome and the MEAS-01 first-pass result, the decision run and the D-65 branch dc-004 took, the raw-text `schema_valid` caveat, the gate rebuilt from the Phase 7 dev report, and the statement that the test split has been looked at twice per model with no further look declared. Both looks and the decision run were taken, so no deviation entry from CONTEXT D-09, D-06 or ROADMAP success criterion 4 applies. D-60 and D-64 carry `Refined by: D-68`. The docs-check loop, its comment, the README and AGENTS.md docs-check rows read D-18 to D-68, and the AGENTS.md and README layout lines for `evals/reports` name the Phase 6 and 7 extraction and decision runs. Tracer gate: `HUMAN_VERIFY_MODE` end-of-phase with an automated-only verify, so the verify was re-run (`just docs-check` printed `docs ok`; `test_readme_drift.py` and `test_repo_layout.py` 65 passed) and the plan expanded.
2. **Task 2: docs/RESULTS.md `## Phase 7: deterministic checks`**, `e6c7beb`. Three `key_source` blocks (dev, Haiku 5.5 test, Sonnet 5.5 test) with model fallback as its own row and the raw-text `schema_valid_jsonschema` sentence after them; two `paired` blocks (Phase 6 test report first, Phase 7 test report second, scope test, row text) with verdict sentences giving the exact p and the flipped case by id; one paragraph on the image rows from compare's lists, said to be descriptive only; a `repair_effect` block for the Phase 7 dev report plus a `paired` block for the repair-0 run labelled an independent sample; the decision run with anchored final (8 of 8) and model-alone (8 of 8) accuracy, the recipient guard's 2 checked and 0 overridden, dc-004 stated by the D-05 rule with the branch taken (a model reject stands), and the limit sentence. The two stale Phase 6 "What is not measured" bullets (repair ablation, Phase 7 checks) now point to the Phase 7 section, and the Phase 7 runs are listed beside the Phase 6 runs. Verify: `results --check` rc 0; `test_results.py` and `test_results_drift.py` 128 passed.
3. **Task 3: README narrative**, `33e05ff`. Intro (Phase 7 in progress, null result), `### Deterministic checks (Phase 7)` under What works today, `### Phase 7 published results` as a figures region placed after the Phase 6 results (two `paired` blocks, the dev `key_source` block, the raw-text `schema_valid` sentence beside it, anchored paragraphs for the verdicts, image rows, repair view and decision run, links to every Phase 7 report and `just replay`), Spend for Phase 7 (each step from `run.json`, total against US$5), and Not measured yet rewritten (test split looked at twice per model, no further look; guard limit; override shown only offline). The Status row reads `In progress`; there is no Phase 7 verification bullet. Verify: `test_readme_drift.py` and `test_results_drift.py` 119 passed; `just check` passed (exit 0; schema, datagen, dataset and decision-case staleness checks, py-check, dotnet-check, 40 e2e passed in 184.33 s, `docs ok`, `secrets ok`). Acceptance greps: `### Deterministic checks (Phase 7)` 1, `### Phase 7 published results` 1, `schema_valid_jsonschema` 1, Status row Complete 0, `^- Phase 7:` 0.

## CI on GitHub

- HEAD: `33e05ffde2703b33e522a2fcd10ad0e6c2037bc6` (the last task commit; this SUMMARY commit follows it and the branch must be pushed at the final HEAD before CI is read).
- Read at (UTC): 2026-12-03T18:17:23Z.
- Pushed check: `git ls-remote origin refs/heads/gsd/phase-07-deterministic-checks` exited 0 with empty output, so the branch is **not on origin**. The remote is reachable (`git ls-remote origin refs/heads/main` returned `ed62300addc4d035e8d1388d8bb08f238458188a`, and `refs/heads/gsd/*` has no branch). No check run can exist for HEAD, so the verify command was not run.
- Result: contract, dotnet and python are **not read** (no check runs). The phase is not to be marked verified.
- Claude ran no `git push`, opened no pull request and dispatched no workflow.

To clear Task 4 (human): push the phase branch bare and check its exit code (`git push origin gsd/phase-07-deterministic-checks`, then `git ls-remote origin gsd/phase-07-deterministic-checks`), open a draft pull request into main or dispatch CI on the branch, and reply `ci-done` when the three runs finish (or `ci-red JOB`). The continuation then re-runs the verify command and records `contract=completed/success dotnet=completed/success python=completed/success`, HEAD and the UTC time here.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] The plan's `results` commands pass two paths to one flag**
- **Found during:** Task 2
- **Issue:** The plan writes `carimbo-evals results --write README.md docs/RESULTS.md` and `results --check README.md docs/RESULTS.md`. The command takes repeatable flags with one path each, so the second path is "unexpected extra argument" and exits 2 before rendering.
- **Fix:** Ran `results --write README.md --write docs/RESULTS.md` and `results --check README.md --check docs/RESULTS.md`; both pass. The plan's `<automated>` text for Task 2 should read the same way.
- **Files modified:** none (command form only)

**2. [Rule 1 - Bug, worked around, not fixed] `usd8` renders a zero as `US$0E-8`**
- **Found during:** Task 3
- **Issue:** A figure anchor with format `usd8` on the dev re-run's `run.json` `spent_usd` (`0.00000000`) expects `US$0E-8`, because `Decimal.quantize` of zero stringifies in scientific notation, so the anchor cannot sit after `US$0.00000000`.
- **Fix:** The README states that the dev re-run spent nothing and anchors its notional cost instead. The formatter itself was not changed: it lives in `python/src/carimbo_evals/results.py`, outside this plan's files. Logged in `deferred-items.md`.
- **Files modified:** README.md (wording only)

**Total deviations:** 2 (one blocking command-form defect, one formatter bug worked around). **Impact:** none on content; every figure is anchored or in an excluded class and `results --check` passes.

## Authentication Gates

None. The CI check is a read-only `git ls-remote`; no token was printed or written.

## Close-out not run

`roadmap update-plan-progress`, `state advance-plan`, `state update-progress`, `requirements mark-complete` and the final `docs(07-15)` metadata commit of STATE.md, ROADMAP.md and REQUIREMENTS.md were not run. Running them now would count 15 of 15 summaries and mark Phase 7 Complete in the ROADMAP, while the README Status row must stay off Complete until verification (`test_readme_drift.py` fails on that mismatch), and DGEN-01, AGT-07 and MEAS-01 are ticked by phase verification. The orchestrator or the continuation runs them after Task 4 passes.

## Known Stubs

None.

## Threat Flags

None. No new endpoint, auth path or trust boundary; T-07-41 and T-07-42 are mitigated by the generated blocks, anchors and `results --check`, T-07-46 stays open until Task 4 passes, T-07-47 held (no token used), and no package was added (T-07-SC).

## Self-Check: PASSED

- FOUND: `## D-68 ` in docs/DECISIONS.md; `D-67 D-68; do` in justfile; `D-18 to D-68` in AGENTS.md, README.md and justfile.
- FOUND: three `results:begin key_source`, five `results:begin paired` and one `results:begin repair_effect` blocks in docs/RESULTS.md; `### Deterministic checks (Phase 7)` and `### Phase 7 published results` in README.md.
- FOUND commits: 1d6a8ec, e6c7beb, 33e05ff (ancestors of HEAD).
- `just check`, `results --check`, `test_readme_drift.py`, `test_results_drift.py`, `test_repo_layout.py` passed. Task 4 is open by design.
