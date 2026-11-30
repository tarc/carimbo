---
phase: 07-deterministic-checks
plan: 05
subsystem: eval-replay
tags: [replay, barcode-switch, count-misses, keyless, fixtures]

requires:
  - phase: 07-deterministic-checks
    provides: summary config access_key_barcodes and contract 4 key evidence (plan 07-04), per-case overrides (plan 07-03)
provides:
  - replay.build_overrides sends overrides.access_key_barcode from config.access_key_barcodes, false when absent (D-64)
  - replay.count_misses, MissCount and MissCountIncomplete
  - carimbo-evals count-misses and just count-misses REPORT (counts only, keyless, D-67)
  - The recorded dev miss count of the Haiku 5.5 dev run
affects: [07-09, 07-10, 07-12, 07-13, 07-14]

actuals:
  tokens: 14500
  tasks: 3
  commits: 4

plan_head_before: 8626cd42a7884c8f762095bbbb186f39e7501b71
plan_head_after: 7cbdd3e24b6bd890fb6f1133f792965f6a896fdf

tech-stack:
  added: []
  patterns:
    - "A published report with no record of a new request switch replays with that switch off, so its fixtures still hit"
    - "A keyless count command whose only output is one line of integers, run inside a temporary directory it removes"

key-files:
  created:
    - python/tests/test_count_misses.py
  modified:
    - python/src/carimbo_evals/replay.py
    - python/src/carimbo_evals/cli.py
    - justfile
    - AGENTS.md
    - README.md
    - python/tests/test_replay.py

key-decisions:
  - "A report whose summary config has no access_key_barcodes entry (or an empty one) replays with access_key_barcode false; one value true/false is sent as that boolean; two values or any other value is refused (D-64)"
  - "count_misses shares the case check, host proof and run_cases call with the replay through a new _send helper and never calls the grader"
  - "A harness error or a stop leaves no count: count_misses raises MissCountIncomplete and the command exits 4 with no counts line"

requirements-completed: [DGEN-01]

coverage:
  - id: D1
    description: "build_overrides sends access_key_barcode false for a Phase 6 summary, true or false from a single-valued entry, refuses two values and another value, keeps a recorded override, and replay_report and replay_baseline send the same value"
    requirement: "DGEN-01"
    verification:
      - kind: unit
        ref: "python/tests/test_replay.py (barcode switch tests, 11 cases)"
        status: pass
    human_judgment: false
  - id: D2
    description: "Every published run and the PR gate replay green on the new code with no cache miss and no baseline change"
    requirement: "DGEN-01"
    verification:
      - kind: command
        ref: "just replay claude-haiku-5-5-dev-20261129t032614z; just replay-all; just replay-gate"
        status: pass
      - kind: unit
        ref: "python/tests/test_replay.py#test_every_committed_report_without_access_key_barcodes_replays_with_the_barcode_off"
        status: pass
    human_judgment: false
  - id: D3
    description: "count-misses counts cases, cases with a miss, first-miss attempt counts and new attempts at most; sends the barcode on and read_only with cost cap and reserve 0; refuses a non-replay host and failing fixtures before any case; prints one counts line with no case id, status or score; removes its working directory; writes nothing under evals/; exits 4 on harness errors"
    requirement: "DGEN-01"
    verification:
      - kind: unit
        ref: "python/tests/test_count_misses.py (14 tests)"
        status: pass
      - kind: command
        ref: "just count-misses claude-haiku-5-5-dev-20261129t032614z"
        status: pass
    human_judgment: false

duration: 11min
completed: 2026-11-30
status: complete
---

# Phase 7 Plan 05: old reports keep replaying, and the misses of the new pipeline can be counted for free

**A report graded before Phase 7 replays with the access-key barcode off, so all three Phase 6 reports and the gate still replay byte-for-score on the Phase 7 code, and `just count-misses REPORT` counts keyless, in one line of integers, which recorded requests the barcode-on pipeline would re-ask; on the Haiku 5.5 dev run it counts none.**

## Performance

- **Duration:** 11 min
- **Started:** 2026-11-30T18:30:00Z
- **Completed:** 2026-11-30T18:41:33Z
- **Tasks:** 3
- **Files modified:** 7 (1 created, 6 modified)

## Accomplishments

- `replay.build_overrides` fills `access_key_barcode` after the other fills: a run.json value is kept, else `config.access_key_barcodes` decides (absent or empty is false, a single "true"/"false" is that boolean, two values or another value is a `ReplayRefusal` naming the config key). `replay_report` and `replay_baseline` both go through it.
- `replay.count_misses(...)` and frozen `MissCount(cases, with_miss, first_miss_at, new_attempts_at_most)`: verifies fixtures, builds the overrides, sets `access_key_barcode` true, sends the graded cases through the shared `_send` (case files checked and the replay host proved before the first request, cost cap and reserve 0, no `on_record`), reads the stored records for `cache_miss` infrastructure failures, and never grades. A miss's attempt index is the last attempt of the record; new attempts at most adds `max_repairs + 1 - index` per missed case.
- `carimbo-evals count-misses` prints exactly `count-misses NAME: cases=N with_miss=K first_miss_at=0:A,1:B,2:C new_attempts_at_most=M`, reads the eval key only from `CARIMBO_EVAL_API_KEY`, runs inside a `TemporaryDirectory`, exits 0, 2 (refusal or missing key) or 4 (harness errors, no line).
- `just count-misses REPORT` over `_with-replay-api` (both provider-key variables unset, refuses unless the log says `model gateway: replay-only`); rows in the AGENTS.md and README.md command tables and a sentence in the AGENTS.md replay paragraph.
- A guard test reads every committed `evals/reports/*/summary.json` and requires `false` for any report without `access_key_barcodes`, so a future report directory cannot replay with the barcode on by accident.

## Measured results (keyless)

- Dev count, recorded verbatim: `count-misses claude-haiku-5-5-dev-20261129t032614z: cases=54 with_miss=0 first_miss_at=0:0,1:0,2:0 new_attempts_at_most=0`. This equals RESEARCH's prediction (0 cases with a miss), so plan 07-10's cap has no re-asked attempts to add for the dev cases. (Counted against the dev fixtures only; no count was run on a test report.)
- `just replay claude-haiku-5-5-dev-20261129t032614z` ended `replay matches claude-haiku-5-5-dev-20261129t032614z: 54 cases`.
- `just replay-all`, every line, rc 0:
  - `replay-all: claude-haiku-5-5-dev-20261129t032614z: match` (`replay matches ...: 54 cases`)
  - `replay-all: claude-haiku-5-5-test-20261129t163716z: match` (`replay matches ...: 100 cases`)
  - `replay-all: claude-sonnet-5-5-test-20261129t181259z: match` (`replay matches ...: 100 cases`)
  - `replay-all: 3 run(s), 0 did not match`
- `just replay-gate`, rc 0: `gate: declared exclusions: 0` then `gate: OK: 20 cases equal gate-baseline-1`.
- `git status --porcelain -- evals/` printed nothing after the task (the replay run directories under `evals/runs/` are git-ignored). No test-split fixture, report content or failure analysis was opened; the test reports were processed only by the replay recipes and the guard test, which reads their summary config.
- Verification: `test_replay` (54), `test_count_misses`, `test_repo_layout`, `test_readme_drift`, ruff, pyright (0 errors) and `just py-check` (3678 passed, 36 deselected).

## Task Commits

1. **Task 1 (tracer): the Phase 6 dev report replays on the new code with the barcode off** - `ace04f6` (feat)
2. **Task 2 (TDD) RED: count-misses counts re-asked requests and prints nothing else** - `f3f0ce8` (test)
3. **Task 2 (TDD) GREEN: count-misses command, recipe and docs** - `9d20c1a` (feat)
4. **Task 3: a committed report without access_key_barcodes replays barcode-off** - `7cbdd3e` (test)

**Plan metadata:** the docs commit that follows this SUMMARY (STATE.md, ROADMAP.md).

## Tracer feedback gate

Task 1 is `type="tracer"` with the default gate. `HUMAN_VERIFY_MODE` is `end-of-phase` and the `<verify>` is automated-only, so it was verified before expansion: `test_replay.py` (53 passed) and `just replay claude-haiku-5-5-dev-20261129t032614z` (`replay matches ...: 54 cases`). Logged: tracer verified end-to-end, expanding.

## Files Created/Modified

- `python/src/carimbo_evals/replay.py` - barcode rule, `_send` split out of `_send_and_grade`, `count_misses`, `MissCount`, `MissCountIncomplete`.
- `python/src/carimbo_evals/cli.py` - the `count-misses` command and module docstring line.
- `justfile`, `AGENTS.md`, `README.md` - recipe, rows, paragraph.
- `python/tests/test_count_misses.py` (new, 14 tests), `python/tests/test_replay.py` (existing exact-override assertions gain `access_key_barcode`, 11 new tests).

## Decisions Made

See `key-decisions`. The design is D-64 and D-67 (plan 07-01) and CONTEXT D-08, D-10, D-11.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Existing exact-override assertions in test_replay.py moved with the new key**
- **Found during:** Task 1
- **Issue:** Three tests pinned the exact `build_overrides` dict; the new rule always adds `access_key_barcode`.
- **Fix:** Added `"access_key_barcode": False` to their expected dicts.
- **Files modified:** `python/tests/test_replay.py`
- **Committed in:** `ace04f6`

**2. [Rule 1 - Bug in own test] The report/baseline equality test first expected false**
- **Found during:** Task 1
- **Issue:** The mock host's stored body echoes the barcode switch as true, so the test's own published summary carries `access_key_barcodes ["true"]` and replays with true, which is correct.
- **Fix:** The test asserts both replays send the value the published summary records.
- **Committed in:** `ace04f6`

**3. [Rule 1 - Format] ruff format wanted single quotes in one refusal string**
- **Fix:** Reformatted and amended into the Task 1 commit before any push.
- **Committed in:** `ace04f6`

---

**Total deviations:** 3 auto-fixed (1 blocking, 2 own-code corrections).
**Impact on plan:** No scope change.

## TDD Gate Compliance

Task 2 is `tdd="true"`. RED `f3f0ce8` (`test(07-05)`): the new test module failed to import (`MissCount` missing), so every test failed. GREEN `9d20c1a` (`feat(07-05)`): all pass with `test_replay`, `test_repo_layout` and `test_readme_drift`. No REFACTOR commit was needed. The `_send` split was part of GREEN.

## Issues Encountered

- `python/tests/test_dataset_manifest.py` still warns the dataset is 19.5 MB of its 20 MB hard limit; pre-existing, untouched.

## Known Stubs

None.

## Threat Flags

None beyond the plan's register. T-07-13 (counts-only line, no on_record, temporary directory removed, nothing under evals/, tested with test-split case ids absent from the output), T-07-14 (host proof before any case, cost cap and reserve 0, recipe unsets both provider-key variables, no option waives a check), T-07-15 (`verify_fixtures` before any request, tested). T-07-SC: no package added.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

Plan 07-06 onward can rely on Phase 6 reports and the PR gate replaying unchanged. Before each paid step, run `just count-misses` on the published report it will reuse; the dev count is 0 re-asked requests. Do not run it on a test report before D-67's freeze (plans 07-12 and 07-13). `REQUIREMENTS.md` was not touched: DGEN-01 is ticked by verification.

## Self-Check: PASSED

- FOUND: `python/tests/test_count_misses.py`, `def count_misses` in `python/src/carimbo_evals/replay.py`, `count-misses report:` in `justfile`, `just count-misses` in `AGENTS.md`
- FOUND: commits ace04f6, f3f0ce8, 9d20c1a, 7cbdd3e on gsd/phase-07-deterministic-checks
- PASSED: acceptance greps (`access_key_barcodes` 4 in replay.py, `^count-misses report:` 1, `def count_misses` 1, `just count-misses` 1 in AGENTS.md), `git status --porcelain -- evals/` empty, all task verifies, `just py-check`
