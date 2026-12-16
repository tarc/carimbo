---
phase: 10-pipeline-findings
plan: 06
subsystem: tooling
tags: [justfile, shell-injection, positional-arguments, arg-pattern, pytest, guard]

requires:
  - phase: 03-llm-gateway-and-extraction
    provides: the IN-03 finding (recipe parameters pasted into shell text) and the positional-arguments precedent in `decisions`
provides:
  - "[arg('name', pattern='...')] plus [positional-arguments] on every argument-taking recipe: skeleton, dev-split, eval-run, decisions, replay, count-misses, replay-gate and their private _*-run recipes, _live-ci-run, _with-replay-api"
  - "bodies that read $1, $2, ... into named variables; eval-run forwards \"$@\" and _eval-run passes \"${@:5}\" to carimbo-evals run"
  - python/tests/test_justfile_args.py with parameter_interpolations and parameters_without_pattern, run by just py-check
affects: [10-09 documentation, 10-11 CI pins (same just version question), phase verification]

plan_head_before: 56a0bf1462837465beb6daa8f188a9f4a594b276
plan_head_after: f9765c7e553d54b50b0cfb33fce5dcda4394de5c

actuals:
  tokens: 21000
  tasks: 2
  commits: 3

tech-stack:
  added: []
  patterns:
    - "A recipe parameter is never written as {{ param }} in a body: an [arg] pattern line refuses a malformed value in just itself (exit 1), [positional-arguments] delivers the rest as $1.., and the body assigns them to named variables"
    - "A structural guard over the justfile text (pure functions returning problem lists, negative tests on synthetic recipes) runs in py-check so the rule cannot drift"

key-files:
  created:
    - python/tests/test_justfile_args.py
  modified:
    - justfile
    - python/tests/test_repo_layout.py

key-decisions:
  - "Pattern refusals exit 1 from just itself, so the layout tests that expected the recipe's own exit 2 for a bad reserve or model now expect exit 1 with 'does not match pattern'; only the well-formed reserve above the cap still exits 2 from the body"
  - "The in-body checks (reserve decimal, model regex, replay-gate case statement, reserve-at-most-cap) stay as defence in depth for a direct call of a private recipe"
  - "Variadic parameters (*flags, +cmd) carry no pattern; the guard exempts them and they travel as \"$@\""

requirements-completed: [DEBT-12, DEBT-14]

coverage:
  - id: D1
    description: "No recipe parameter is pasted into shell text anywhere in the justfile; the guard flags a mutated --max-cost-usd {{ max_cost }} line and passes {{ just_executable() }}, {{ justfile() }} and {{ codegen }}"
    requirement: DEBT-14
    verification:
      - kind: unit
        ref: "python/tests/test_justfile_args.py (test_the_justfile_pastes_no_recipe_parameter_into_shell_text, test_a_parameter_pasted_into_a_flag_is_flagged, test_functions_variables_and_parameterless_recipes_are_not_flagged)"
        status: pass
    human_judgment: false
  - id: D2
    description: "Every non-variadic parameter has an [arg] pattern and every recipe with parameters has [positional-arguments]"
    requirement: DEBT-12
    verification:
      - kind: unit
        ref: "python/tests/test_justfile_args.py (test_every_parameter_is_checked_by_a_pattern_and_read_as_a_positional, test_the_guard_sees_the_recipes_it_guards, test_a_parameter_without_a_pattern_or_positionals_is_flagged)"
        status: pass
    human_judgment: false
  - id: D3
    description: "A malformed or hostile argument to skeleton, dev-split, eval-run, decisions, replay, count-misses or replay-gate is refused by just (exit 1, 'does not match pattern') and starts nothing; the empty default model passes; a reserve above the cap still exits 2 from the body"
    requirement: DEBT-12
    verification:
      - kind: unit
        ref: "python/tests/test_justfile_args.py (test_just_refuses_a_malformed_argument_before_any_recipe_runs x10, test_a_hostile_argument_starts_nothing x5, test_the_empty_default_model_and_valid_trailing_flags_pass_the_patterns); python/tests/test_repo_layout.py (test_just_decisions_*)"
        status: pass
    human_judgment: false
  - id: D4
    description: "eval-run with no trailing flags forwards no empty argument to carimbo-evals run"
    requirement: DEBT-14
    verification:
      - kind: unit
        ref: "python/tests/test_justfile_args.py#test_eval_run_forwards_no_empty_argument_without_trailing_flags"
        status: pass
    human_judgment: false
  - id: D5
    description: "The keyless gate and the recipe-based e2e tests behave as before the conversion"
    requirement: DEBT-14
    verification:
      - kind: command
        ref: "just replay-gate: gate: OK: 20 cases equal gate-baseline-1; pytest python/tests/test_e2e_live_tier.py python/tests/test_e2e_recipe_replay.py -m e2e: 7 passed; just py-check: 3911 passed, 1 skipped"
        status: pass
    human_judgment: false

duration: 45min
completed: 2026-12-15
status: complete
---

# Phase 10 Plan 06: recipe arguments as data Summary

**Every argument-taking recipe in the justfile now receives its arguments as quoted positional parameters that `just` checks against an `[arg]` pattern before any recipe body runs, and a guard in `just py-check` keeps a `{{ param }}` interpolation or an unpatterned parameter from coming back.**

## Performance

- **Duration:** about 45 min
- **Completed:** 2026-12-15
- **Tasks:** 2 (one tracer, one TDD)
- **Files:** 1 created, 2 modified

## Commits

| Task | Commit | Message |
|------|--------|---------|
| 1 (tracer) | `9d6aa85` | feat(10-06): keyless recipes take pattern-checked positional arguments |
| 2 RED | `7123253` | test(10-06): guard recipe arguments as data |
| 2 GREEN | `f9765c7` | feat(10-06): paid recipes take pattern-checked positional arguments |

## Patterns used

| Parameter | Pattern |
|-----------|---------|
| cap, reserve | `[0-9]+(\.[0-9]+)?` |
| repairs | `[0-5]` |
| cache mode | `off\|read_write\|read_only\|refresh` |
| effort | `low\|medium\|high\|xhigh\|max` |
| eval-run model | `[A-Za-z0-9._-]+` |
| decisions model | `[A-Za-z0-9._-]*` (empty default) |
| `_live-ci-run` model | `claude-haiku-5-5` |
| report | `[A-Za-z0-9][A-Za-z0-9._-]*` |
| replay-gate mode | `check\|update` |
| `_with-replay-api` fixtures | `[A-Za-z0-9][A-Za-z0-9._/-]*` |

## test_repo_layout.py assertions whose expected text or exit code changed

Text pins (interpolated form to positional form):

- `test_skeleton_carries_the_repair_budget_to_the_api_by_configuration`: `Extraction__MaxRepairs={{ max_repairs }}` to `Extraction__MaxRepairs="${max_repairs}"`.
- `test_skeleton_pins_the_cache_directory_and_passes_the_cache_mode`: `--cache-mode {{ cache_mode }}` to `--cache-mode "${cache_mode}"`.
- `test_decisions_recipe_takes_a_cap_and_a_cache_mode_and_starts_the_tools_host`: `--max-cost-usd {{ max_cost }}` and `--cache-mode {{ cache_mode }}` to the quoted `"${max_cost}"` and `"${cache_mode}"` forms.
- `test_decisions_recipe_forwards_the_reserve_after_an_optional_model`: the forwarded text `_decisions-run {{ max_cost }} {{ cache_mode }} "$3" "$4"` to `_decisions-run "${max_cost}" "${cache_mode}" "$3" "$4"`.
- `test_just_decisions_passes_the_reserve_in_the_order_given`: the dry-run text `_decisions-run 0.20 read_write "$3" "$4"` and `_decisions-run 1.00 read_write "$3" "$4"` to the same quoted form for all three calls.
- `test_dev_split_recipe_is_capped_to_the_dev_cases`: `--max-cost-usd {{ max_cost }}` and `--cache-mode {{ cache_mode }}` to the quoted forms.
- `test_eval_run_is_the_one_capped_recipe_that_pins_the_run_configuration`: `--model {{ model }}`, `--effort {{ effort }}`, `--max-cost-usd {{ max_cost }}`, `--reserve-usd {{ reserve }}` to quoted variables, and `{{ flags }}` to `"${@:5}"`.
- `test_read_only_needs_no_key_and_every_other_mode_keeps_the_key_check_and_the_cap`: the `READ_ONLY_BRANCH` regex now matches `if [ "${cache_mode}" = "read_only" ]`, and the `--max-cost-usd` pin is the quoted form.
- `test_replay_recipes_are_keyless_replay_only_and_never_run_a_paid_command` (Task 1): `carimbo-evals gate {{ mode }}` to `carimbo-evals gate "${mode}"`.

Exit codes:

- `test_just_decisions_refuses_a_bad_reserve_before_starting_anything` is now `test_just_decisions_refuses_a_malformed_argument_before_the_recipe_runs`: the four malformed values (`abc`, `-0.03`, `not a model`, `claude-haiku-5-5;`) expect exit 1 and `does not match pattern` instead of exit 2 and the in-body messages.
- The `0.20 read_only "" 0.30` case moved to its own test, `test_just_decisions_refuses_a_reserve_above_the_cap_from_the_recipe_body`, and still expects exit 2 and `above the cost cap`.
- `test_just_decisions_never_executes_a_model_or_reserve_value`: exit 2 to exit 1 with `does not match pattern`; the marker file is still asserted absent.

## Deviations from Plan

**1. [Process - TDD order] The justfile was converted before the guard existed.**
- **Found during:** Task 2
- **Issue:** the conversion and the layout-test updates were written first, so a plain RED commit had no failing run behind it.
- **Fix:** restored the pre-conversion justfile (`git checkout -- justfile`, converted copy kept outside the repo), ran the pure guard tests (3 failed: interpolations, patterns, `"${@:5}"`), committed only the new test file as RED, then restored the converted justfile for GREEN.
- **Commit:** `7123253` (RED), `f9765c7` (GREEN)

**2. [Rule 3 - Blocking] RED run reached a keyed recipe through the subprocess tests.**
- **Found during:** Task 2 RED
- **Issue:** the first RED run also executed the subprocess refusal tests against the unconverted justfile; `just dev-split 2.50 bogus` got past `_with-provider-key` into `secretspec run` and waited.
- **Fix:** killed the run and every child at once. No paid call was made: `evals/runs` gained no directory and no host was built. RED was repeated with `-k "not just_refuses and not hostile and not empty_default"`. The committed RED test file still holds those subprocess tests, so the RED commit alone is not safe to run in full; they are safe from the GREEN commit on, where every case is refused before a body runs.

**Total deviations:** 2 (one process note, one blocking run incident, no code defect).
**Impact:** none on the delivered justfile or tests.

## Verification

- `just replay-gate`: `gate: OK: 20 cases equal gate-baseline-1`.
- `just py-check`: 3911 passed, 1 skipped.
- `pytest python/tests/test_e2e_live_tier.py python/tests/test_e2e_recipe_replay.py -m e2e`: 7 passed.
- `just --dry-run eval-run claude-haiku-5-5 medium 1.00 0.03 --split dev` prints the `_with-provider-key ... _eval-run "$@"` forwarding without running it.
- `git diff --quiet v1.0 -- data evals schema python/src/carimbo_models dotnet/src/Carimbo.Extraction/PromptCatalog.cs` exits 0.
- A mutated `--max-cost-usd {{ max_cost }}` line is reported by `parameter_interpolations`.
- Acceptance greps: `pattern='check|update'` 1, report pattern 2, `{{ max_cost }}` 0, `"${@:5}"` 1, `def parameter_interpolations` 1.

## Known Stubs

None.

## Threat Flags

None. T-10-19 (shell injection through a recipe argument) is mitigated by the patterns, the positional delivery and the guard; T-10-22 holds because `_test_split_leaks` is still empty and the read_only key handling is unchanged.

## Self-Check: PASSED

- `python/tests/test_justfile_args.py` exists; commits `9d6aa85`, `7123253`, `f9765c7` are on the branch.
