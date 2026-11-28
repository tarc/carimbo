---
phase: 06-gated-ci-and-results
plan: 04
subsystem: testing
tags: [eval-results, markdown-blocks, wilson-interval, drift-check, python, typer]

requires:
  - phase: 05-eval-suite-and-comparison
    provides: committed dev-split summary.json files, compare.py, stats.py, slices.py, tags.py
provides:
  - "carimbo_evals.results: marker grammar, render_block, rewrite, block_problems, FORMATS, DERIVED"
  - "block kinds headline, paired, slices, fields and tags rendered from committed summaries"
  - "figure anchors <!--fig SOURCE KEY FORMAT--> and the every-number lint (DIGIT_EXCLUSIONS)"
  - "carimbo-evals results --write | --check"
affects: [06-05, 06-18, results-document, readme-results]

actuals:
  tokens: 15900
  tasks: 3
  commits: 6
plan_head_before: aafab57c24a2606947aac999740ec8666d27249c
plan_head_after: 683b0ed582eaf0de55bf5324eac5270c5ab37fcd

tech-stack:
  added: []
  patterns:
    - "Generated blocks between <!--results:begin KIND key=value--> and <!--results:end--> markers"
    - "Pure check functions returning list[str] problems, with negative tests (test_readme_drift style)"
    - "Position-preserving blanking of excluded spans so line numbers survive the lint"

key-files:
  created:
    - python/src/carimbo_evals/results.py
    - python/tests/test_results.py
    - python/tests/test_results_drift.py
  modified:
    - python/src/carimbo_evals/cli.py

key-decisions:
  - "Cost per correct invoice sums cost_usd over every case of the row, excluded cases included, and a null cost anywhere in the row makes it n/a (unpriced)"
  - "The tags block puts the tags in TAG_ORDER as columns (one line per source and row), as the plan text says"
  - "results --check reports a refused block as a problem (exit 1); --write exits 2 on a refused block"
  - "The CLI takes a --root option (default the repository root) so tests can render against a temporary tree"

patterns-established:
  - "One derived function per metric in DERIVED, called by both the table renderer and the anchor check, so a block and a figure cannot disagree"
  - "A failed anchor accounts for the figure before it, so the lint reports it once"

requirements-completed: [RES-01, RES-02]

coverage:
  - id: D1
    description: "results --write re-renders marked blocks from committed summaries and leaves every other byte unchanged; --check reports drift"
    requirement: RES-01
    verification:
      - kind: unit
        ref: "python/tests/test_results.py#test_rewrite_fills_the_block_and_keeps_every_byte_outside_it"
        status: pass
      - kind: unit
        ref: "python/tests/test_results.py#test_cli_write_then_check_exits_zero_and_a_drifted_copy_exits_one"
        status: pass
    human_judgment: false
  - id: D2
    description: "Headline table shows model and returned id, effort, n, Wilson interval, cost per correct invoice, nearest-rank p95 latency and silent errors split payment and other, with the confound and wrap-hazard notes"
    requirement: RES-01
    verification:
      - kind: unit
        ref: "python/tests/test_results.py#test_headline_text_row_shows_counts_interval_and_cost_per_correct_invoice"
        status: pass
      - kind: unit
        ref: "python/tests/test_results.py#test_derived_metrics_agree_with_the_grader_and_with_the_headline_block"
        status: pass
    human_judgment: false
  - id: D3
    description: "Paired, slices, fields and tags blocks, and the empty, tie, unpriced, predates and collision edges"
    requirement: RES-02
    verification:
      - kind: unit
        ref: "python/tests/test_results.py"
        status: pass
    human_judgment: false
  - id: D4
    description: "Figure anchors are recomputed from committed summaries and the every-number lint fails on any unaccounted digit in docs/RESULTS.md and the README figures region"
    requirement: RES-01
    verification:
      - kind: unit
        ref: "python/tests/test_results_drift.py"
        status: pass
      - kind: integration
        ref: "just py-check"
        status: pass
    human_judgment: false

duration: 70min
completed: 2026-11-28
status: complete
---

# Phase 6 Plan 04: the results tables and the prose-figure drift check Summary

**`carimbo-evals results` renders the headline, paired, slices, fields and tags tables from committed summaries into marked blocks, and a D-22 check recomputes every `<!--fig ...-->` figure and fails any unanchored digit in the results prose.**

## Performance

- **Duration:** about 70 min
- **Started:** 2026-11-28T21:08:00Z (approximate)
- **Completed:** 2026-11-28T22:20:00Z
- **Tasks:** 3 (one tracer, two auto, all TDD)
- **Files modified:** 4 (3 created, 1 modified)

## Accomplishments

- `python/src/carimbo_evals/results.py`: marker grammar, `render_block`, `rewrite` (every byte outside a block preserved), `block_problems`, ten named `FORMATS`, and sources confined to a `summary.json` under `evals/results` or `evals/reports` (T-06-07).
- Headline block per source and row (text, image, image_without_recipient_name): model with returned id, effort from `config.efforts` or `effort not set`, cases, invoices, correct, rate, Wilson interval, cost per correct invoice, nearest-rank p95 latency, silent errors split payment and other, then generated notes naming the image-row confound (D-51) and the wrap-hazard share (D-47). On the committed dev summary the text row reads 30 cases, 30 invoices, 12 correct, 40.0%, [24.6%, 57.7%].
- `paired` (uses `compare.check_comparable` and `compare_summaries`, with the SCOPE sentence verbatim), `slices` (SLICES order), `fields` (summary order) and `tags` (TAG_ORDER columns, per-row counts from `cases[].wrong[].tag`).
- `DERIVED` holds the six named metrics (`cost_per_correct`, `p95_latency_ms`, `silent`, `tag`, `hazard_cases`, `row_cases`); the block renderers call the same functions, and tests cross-check them against the grader's own `silent_errors`, `failure_tags` and `render_hazards`.
- `figure_problems`: anchors recomputed from `summary.json` or `run.json` (JSON pointer with RFC 6901 escapes, or `@derived:args`), plus the every-number lint with the eleven-class `DIGIT_EXCLUSIONS`, the not-measured marks and the `<!--figures:begin/end-->` README region.
- `carimbo-evals results --write PATH... | --check PATH...`; `--check` runs `block_problems` then `figure_problems`, linting the whole of a file named `RESULTS.md`.

## Task Commits

1. **Task 1 (tracer): headline block rendered and checked back**
   - RED `2349558` test(06-04): add failing tests for the headline results block
   - GREEN `50aa6c0` feat(06-04): render the headline results block from committed summaries
2. **Task 2: paired, slices, fields and tags blocks and the edges**
   - RED `d96373a` test(06-04): add failing tests for paired, slices, fields and tags blocks
   - GREEN `ad7270b` feat(06-04): add paired, slices, fields and tags blocks and the derived metrics
3. **Task 3: figure anchors, the every-number lint and the repo check**
   - RED `6ee96c8` test(06-04): add failing tests for figure anchors and the every-number lint
   - GREEN `683b0ed` feat(06-04): verify figure anchors and lint every number in the results prose

Tracer gate: the Task 1 `<verify>` (pytest on test_results.py and pyright) was re-run after the commit and passed, logged as "Tracer verified end-to-end - expanding" before Task 2.

## TDD Gate Compliance

The plan is `type: execute` with `tdd="true"` tasks, so each task has its own RED then GREEN pair, and every GREEN descends from its RED.

- **RED evidence.** A stub `results.py` (empty `FORMATS`, `render_block` returning `""`, `rewrite` returning its input, `block_problems` and later `figure_problems` returning `[]`) let each RED commit fail on its assertions rather than on an import error. Task 1: 7 failed, 1 passed (the exit-code test passes with the command absent). Task 2: 13 failed, 15 passed. Task 3: 51 failed, 29 passed (the "passes unmarked" cases pass vacuously against the stub). The `gsd_run check tdd-red-evidence` classifier was not run, since the plan is not `type: tdd` and `workflow.tdd_mode` is not in play; I read each failure and confirmed it was on the planned assertion (`KeyError` on an empty `FORMATS`, `assert` on a returned problem list, `AttributeError` on the missing `DERIVED`).
- **Task 2 edge tests that passed at once.** The refusal of two sources of one model, `n/a (0 correct)`, the empty-row dashes, `n/a (unpriced)` and the predates note were built into the Task 1 headline renderer (it needs them to avoid a division by zero), so their Task 2 tests were green in RED. The new kinds, the order checks and `DERIVED` were the genuine RED.

## Files Created/Modified

- `python/src/carimbo_evals/results.py` - the block renderers, derived metrics, figure anchors and lint
- `python/src/carimbo_evals/cli.py` - the `results` command and its exit codes in the module docstring
- `python/tests/test_results.py` - 28 tests on blocks, derived metrics and edges, using the committed dev-split summaries and edited copies under a temporary root
- `python/tests/test_results_drift.py` - 80 tests: anchors, every exclusion class both ways, the figures region, the command, and the two repo checks (docs/RESULTS.md when present, README.md)

## Decisions Made

- Cost per correct invoice counts every case of the row, excluded ones included, as the plan states. A null `cost_usd` on any case of the row (a harness error with no response, for instance) makes it `n/a (unpriced)`; that is conservative and follows the plan text literally.
- The tags block is laid out with TAG_ORDER as columns, one line per source and row, following the plan's action text. It is wide, and a later plan may transpose it if the document reads badly.
- The paired block accepts `row=text` only and a scope equal to the row `compare` actually tested; otherwise it refuses with a message, since `compare_summaries` runs one test and picks the test split's text cases when any exist.
- `results --check` reports a refused block (a missing source, say) as a problem and exits 1, while `--write` exits 2 on it, because it cannot write.
- The command has a `--root` option, defaulting to the repository root, so tests can point block sources at a temporary tree.

## Deviations from Plan

None - plan executed exactly as written. Two small things the plan left open were settled by me and are listed under Decisions Made (null-cost handling, tags orientation). No auto-fix rule was triggered.

## Issues Encountered

- `ruff format` reflowed a snippet while I was patching `cli.py` with a string replace, so one replace missed and the command briefly lacked the figure check; the Task 3 tests caught it at once and it was fixed before the commit.
- The README and `docs/RESULTS.md` carry no results blocks or figures markers yet, so the two repo tests pass trivially today and start to bite when plan 06-18 adds the document.

## Known Stubs

None. The `image_without_recipient_name` row renders as dashes with a "predates" note for the committed Phase 5 summaries because those summaries have no `supplementary_rows` key; plan 06-05 adds the key, and the renderer already reads it (covered by a synthetic summary in `test_supplementary_row_and_efforts_come_from_the_summary`). `config.efforts` is read the same way.

## Threat Flags

None. The only new file reads are the ones the plan's threat model names (T-06-07): markers and anchors resolve only to `summary.json` or `run.json` under `evals/results` or `evals/reports`, tested with `README.md`, `docs/DECISIONS.md`, `../`, an absolute path and a `cases.jsonl` sibling. No package was added (T-06-SC).

## Next Phase Readiness

- Plan 06-05 can add `supplementary_rows` and `config.efforts` to the grader output; the renderer already consumes them.
- Plan 06-18 can place `<!--results:begin ...-->` blocks and `<!--fig ...-->` anchors in `docs/RESULTS.md` and the README, with `<!--figures:begin-->` around the README's Phase 6 figures, run `carimbo-evals results --write`, and `just py-check` will enforce them. AGENTS.md was not edited (the plan's file list does not include it); the new command can be added to its table there.

## Self-Check: PASSED

- Files found: results.py, test_results.py, test_results_drift.py, cli.py
- Commits found on the branch: 2349558, 50aa6c0, d96373a, ad7270b, 6ee96c8, 683b0ed
- `DIGIT_EXCLUSIONS` holds 11 classes, `DERIVED` the six names, and `carimbo-evals results --check README.md` exits 0
- `just py-check` passed: ruff, ruff format, pyright (0 errors) and 3386 tests
