---
phase: 06-gated-ci-and-results
plan: 10
subsystem: tooling
tags: [llm-spike, justfile, paid-recipes, haiku-5-5, effort, holdout-safety]

requires:
  - phase: 06-gated-ci-and-results
    provides: "plan 06-01 LlmRequest.Effort and output_config.effort; 06-02 claude-haiku-5-5 pricing; 06-05 carimbo-evals run --effort and --ci-subset"
provides:
  - "LlmSpike --model-probe: eight budgeted first-extraction calls on claude-haiku-5-5 across effort levels, with a --dry-run that needs no key"
  - "just model-probe: paid probe capped at US$0.25, writes docs/spikes/04-haiku-55-probe.md (Setup, Result, Verdict, Findings, Spend)"
  - "just eval-run MODEL EFFORT MAX_COST RESERVE [flags]: the one paid recipe for the Phase 6 runs, configuration pinned, EVAL_RUN_DIR resume"
  - "layout tests for both recipes and for the unchanged held-out split leak scan"
affects: [06-11, 06-16, 06-17, results-table]

actuals:
  tokens: 9500
  tasks: 2
  commits: 2
plan_head_before: c88e3bb52b7bdb8f93b5a13666c20bc98c26a7ae
plan_head_after: 9a8ef13b9bbe9258c21bf8a237810fa9ab76eb4d

tech-stack:
  added: []
  patterns:
    - "A probe plans its calls as data, builds each request with the real contract, and a dry run replays the same builder through a recording handler"
    - "A paid recipe fixes the configuration (prompt, repair budget, cache mode) in the justfile and takes only model, effort, cap and reserve as typed positionals, with case selection as trailing flags passed as typed"

key-files:
  created:
    - dotnet/tools/LlmSpike/ModelProbe.cs
  modified:
    - dotnet/tools/LlmSpike/Program.cs
    - justfile
    - python/tests/test_repo_layout.py
    - AGENTS.md
    - README.md

key-decisions:
  - "Probe verdict PASS needs the medium calls on nfe-0002 and nfe-0094 to be HTTP 200, end_turn and schema-valid, and each of low, medium and high to have at least one returned call and no 400"
  - "A skipped call (budget) leaves its effort undetermined, so the verdict falls to FAIL rather than passing on missing evidence"
  - "The probe sends no HTTP retries (MaxRetries 0) and no document cache breakpoint, so each call is the plain first extraction request"
  - "docs-check is not extended with the probe doc in this plan; plan 06-11 does that after the paid probe has written it"

patterns-established:
  - "The held-out split is reachable through eval-run only by a flag the person types after the reserve; the justfile text never contains it (_test_split_leaks stays empty)"

requirements-completed: [RES-01]

coverage:
  - id: D1
    description: "LlmSpike --model-probe --dry-run needs no key, sends nothing and prints eight planned calls, each with output_config.format and output_config.effort only where an effort is set"
    requirement: RES-01
    verification:
      - kind: other
        ref: "dotnet run --project dotnet/tools/LlmSpike -- --model-probe --dry-run --cases data/dataset (8 lines naming output_config.format; effort absent on call 1)"
        status: pass
    human_judgment: false
  - id: D2
    description: "just model-probe runs the paid Haiku 5.5 probe through _with-provider-key at a US$0.25 cap and writes docs/spikes/04-haiku-55-probe.md; the live run is not executed here"
    requirement: RES-01
    verification:
      - kind: unit
        ref: "python/tests/test_repo_layout.py#test_model_probe_recipe_is_capped_and_writes_its_spike_doc"
        status: pass
    human_judgment: true
    rationale: "The recipe and probe are verified offline only; whether Haiku 5.5 accepts every effort and returns schema-valid invoices is a paid result a person must run and read (D-06 step 1)"
  - id: D3
    description: "just eval-run pins prompt extract-003, repair budget 2 and read_write cache, takes typed model, effort, cap and reserve, passes trailing flags as typed, resumes through EVAL_RUN_DIR, and holds no held-out split literal"
    requirement: RES-01
    verification:
      - kind: unit
        ref: "python/tests/test_repo_layout.py#test_eval_run_is_the_one_capped_recipe_that_pins_the_run_configuration"
        status: pass
      - kind: unit
        ref: "python/tests/test_repo_layout.py#test_live_recipes_resolve_the_key_through_secretspec_and_never_echo_it"
        status: pass
    human_judgment: false

duration: 33min
completed: 2026-11-28
status: complete
---

# Phase 6 Plan 10: the Haiku 5.5 probe and the one capped recipe for every paid run Summary

**A budgeted eight-call Haiku 5.5 probe (effort grid, per-call reserve, verdict and findings doc) proven offline by a keyless dry run, and `just eval-run`, one configuration-pinned paid recipe that takes a typed model, effort, cap and reserve and cannot name the held-out split by itself.**

## Performance

- **Duration:** 33 min
- **Tasks:** 2
- **Files:** 1 created, 5 modified

## Accomplishments

- `ModelProbe.cs` plans eight calls as data (nfe-0002 at unset/low/medium/high, nfe-0094 at medium, nfe-0038 at low/medium/high), builds each as the real first extraction request (extract-003, committed model-facing schema, PDF, MaxTokens 16000, no follow-ups, no cache) and sends it through `AnthropicLlmGateway` inside `CostAccountingLlmGateway`. A US$0.03 reserve is checked against the budget before every call and skips are recorded. The document gets Setup, Result (one row per call with tokens, thinking blocks, schema validity, cost, latency, returned model), a `**Verdict:** PASS|FAIL` line, Findings (default-effort thinking, output tokens per effort, truncation on the 80-item case, pricing source) and Spend.
- `--model-probe --dry-run` prints eight planned-call lines from a recording handler: `output_config.format` on all eight, `output_config.effort` absent on call 1 and `low`/`medium`/`high` elsewhere. It runs with both key variables unset.
- `just model-probe` (cap US$0.25, through `_with-provider-key`) and `just eval-run model effort max_cost reserve *flags`, with a private `_eval-run` derived from `_dev-split-run`: key presence check, ephemeral eval key, `dataset-check`, Api on loopback with `Llm__Cache__Directory`, `/healthz` wait, then `carimbo-evals run --cases data/dataset` with the typed model, effort, cap and reserve, `--prompt-version extract-003 --max-repairs 2 --cache-mode read_write`, trailing flags as typed, then grade. `EVAL_RUN_DIR` reuses a run directory so a paid run can resume.
- Layout tests: both recipes in the live-recipe tuple, a model-probe test, an eval-run test asserting each pinned fragment once, and the whole-justfile `_test_split_leaks` still `[]`. AGENTS.md and README.md list both recipes, and the live-recipe sentences name them with their caps.

## Task Commits

1. **Task 1 (tracer): the Haiku 5.5 model probe, dry run and recipe** - `8be2ffc` (feat)
2. **Task 2: `just eval-run` and its docs** - `9a8ef13` (feat)

## Verification

- Dry run, keys unset: 8 planned calls, effort absent on the unset call.
- `pytest python/tests/test_repo_layout.py python/tests/test_readme_drift.py`: 46 passed.
- `just --show eval-run` and `just --show _eval-run` parse; `just --dry-run eval-run claude-haiku-5-5 medium 1.00 0.05 --split dev --ci-subset` passes the trailing flags through verbatim.
- `carimbo-evals run --help` lists `--effort` and `--ci-subset`.
- `just dotnet-check`: build with warnings as errors, format clean, 2252 tests passed. `just py-check`: ruff, pyright and 3422 tests passed.
- No paid recipe was run and no key was read.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Plan inconsistency] `--cases data/dataset` cannot appear exactly once in `_eval-run`**
- **Found during:** Task 2
- **Issue:** the plan's test list asks for `--cases data/dataset` once, and also for `grade --run "${run_dir}" --cases data/dataset`, whose text contains the same fragment, so the bare count is two by construction.
- **Fix:** the test asserts `carimbo-evals run --cases data/dataset --out "${run_dir}"` once and the grade fragment once.
- **Files modified:** python/tests/test_repo_layout.py
- **Commit:** 9a8ef13

**Total deviations:** 1 auto-fixed (plan wording). **Impact:** none on behaviour.

## Known Stubs

None.

## Threat Flags

None. The new surface is the two paid recipes the threat model already covers (T-06-16 to T-06-18): a probe budget guard with a per-call reserve and a US$0.25 recipe cap, typed cap and reserve on every `eval-run`, key presence checks only, and no held-out split literal in the justfile.

## Issues Encountered

None.

## Next Phase Readiness

Ready for plan 06-11, which adds `docs/spikes/04-haiku-55-probe.md` to `docs-check` once a person has run `just model-probe` with a key. Nothing paid has been run for this plan.

## Self-Check: PASSED

- FOUND: dotnet/tools/LlmSpike/ModelProbe.cs
- FOUND: commit 8be2ffc, commit 9a8ef13
- `model-probe:` and `eval-run model effort max_cost reserve *flags:` present in justfile
