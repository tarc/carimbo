---
phase: 06-gated-ci-and-results
plan: 18
subsystem: docs
tags: [results, failure-analysis, readme, decisions, drift-check, every-number-lint]
status: complete
plan_head_before: 4196daefce5fd0e7e6ff740edc0ac9694cc2d86a
plan_head_after: 15e250e611f4da755816980f00b336526ee6d79b
commits: 3
actuals:
  tokens: 90000
  tasks: 3
  commits: 3
requires:
  - phase: 06-gated-ci-and-results
    provides: "06-04 results tool and figure lint; 06-13, 06-20 published reports; 06-14 gate baseline; 06-17 re-run and accounting finding"
provides:
  - "docs/RESULTS.md: the two-model headline, paired, slices, fields and tags tables, the dev evidence section and the failure analysis, every figure checked"
  - "README.md: Phase 6 narrative, Phase 6 published results in a checked figures region, Phase 6 spend, updated not-measured list"
  - "D-60 (published results and the gate baseline) and D-61 (the Sonnet test re-run and attempt-cost accounting); docs-check range D-18 to D-61"
  - "test_readme_drift.py: every run under evals/reports is linked from README.md, with negative tests"
affects: [phase-verification, ship, phase-7]
key-files:
  created:
    - docs/RESULTS.md
  modified:
    - README.md
    - docs/DECISIONS.md
    - justfile
    - AGENTS.md
    - python/tests/test_readme_drift.py
key-decisions:
  - "The Phase 6 spend the project cites is the billed total US$8.10559960, not the recorded-convention US$7.96697310 (D-61)"
  - "The Sonnet test re-run after an infrastructure stop is allowed when every answered attempt is served from the cache (D-61)"
requirements-completed: [RES-01, RES-02]
duration: about 20 min
completed: 2026-11-29
---

# Phase 6 Plan 18: the results document, the failure analysis and the README for the phase Summary

**`docs/RESULTS.md` now holds the two-model test-split table, the paired verdict, the slices, field accuracy and failure-tag tables and a failure analysis, all rendered or anchored to the committed summaries; the README carries the Phase 6 narrative and a checked results region; D-60 and D-61 are on record, the docs range reaches D-61, and `just check` and `just replay-all` exit 0.**

## What was built

- **Task 1 (tracer), `006691d`.** `docs/RESULTS.md` written from a template through `carimbo-evals results --write`: a `headline` block (Haiku 5.5 then Sonnet 5.5, scope test, effort in the table), a thinking caption right after it sourced to D-50 and the probe's Findings, a `paired` block (test text), the image-row and supplementary-row definition (D-51), `slices` and `fields` blocks per model, one `tags` block, and a dev section labelled dev (a dev `headline` block and a `paired` block of the Haiku 4.5 run `evals/results/dev-split-20261106T001800Z` against the Haiku 5.5 dev report). The tracer verify (`results --check`, pytest on `test_results_drift.py` and `test_results.py`, 108 passed) was green before the commit.
- **Task 2, `c7a26d5`.** The failure analysis (per model and row, with the three largest tags and anchored counts, the untagged bucket, silent errors split payment and other, the image confound and the supplementary row, the wrap hazard, what the paired verdict does and does not show, what is not measured). README: intro, `### Gated CI and results (Phase 6)`, `### Phase 6 published results` inside `<!--figures:begin-->` / `<!--figures:end-->` with the headline block, the same thinking caption, an anchored paragraph and links to every report, a Phase 6 paragraph in `### Spend`, a rewritten `### Not measured yet`, layout and command lines. The Status row (Not started) and `### Verification and UAT` are unchanged.
- **Task 3, `15e250e`.** D-60 and D-61 above `## Open questions`, a `Refined by` line on D-50, the range moved to D-61 in the justfile comment and loop (`D-59 D-60 D-61; do`), README.md and AGENTS.md, `RUN_LINK` and `results_drift` extended to `evals/reports` with four new negative and acceptance tests, AGENTS.md layout lines for `evals/reports`, `evals/fixtures`, `evals/gate` and `docs/RESULTS.md`, and the branching section naming both run roots.

## Final gates

- `just check`, exit 0 (dotnet-check, py-check: ruff, format, pyright, 3574 passed and 35 deselected; schema, datagen, dataset and decision-case checks; e2e 35 passed; `docs ok`; `secrets ok`).
- `env -u CARIMBO_ANTHROPIC_API_KEY -u ANTHROPIC_API_KEY just replay-all`, exit 0: `replay matches` for `claude-haiku-5-5-dev-20261129t032614z` (54 cases), `claude-haiku-5-5-test-20261129t163716z` (100) and `claude-sonnet-5-5-test-20261129t181259z` (100), then `replay-all: 3 run(s), 0 did not match`.
- `carimbo-evals results --check docs/RESULTS.md --check README.md` exits 0 with no output; `just docs-check` prints `docs ok`.
- The Status row of Phase 6 reads Not started; `### Verification and UAT` has no `- Phase 6:` bullet.

## Source of every figure

Every figure in `docs/RESULTS.md` and in the README figures region is either inside a generated block (rendered from the summaries named in its marker) or followed by a `<!--fig SOURCE KEY FORMAT-->` anchor that `results --check` recomputes. The sources:

| Figure group | Source file | Keys |
|---|---|---|
| Test headline rows (cases, invoices, correct, rate, interval), supplementary row | `evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json` and `evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json` | `/headline/test/{text,image,pooled}/...`, `/supplementary_rows/rows/test/image_without_recipient_name/...` |
| Cost per correct invoice, p95 latency, silent errors per row, tag counts per row, hazard and row cases | the same two files | derived `@cost_per_correct`, `@p95_latency_ms`, `@silent`, `@tag`, `@hazard_cases`, `@row_cases` |
| Run-level silent errors, status counts, untagged and wrong-value totals, wrap-hazard correctness, field accuracy of `recipient.name`, rendering slices, cache hits | the same two files | `/silent_errors/test/...`, `/counts/validation_failed`, `/failure_tags/untagged`, `/failure_tags/wrong_values`, `/render_hazards/test/...`, `/field_accuracy/recipient.name/...`, `/slices/test/rendering=.../...`, `/cache/hits` |
| Paired verdict (b, c, exact p), dev rows | `compare` over the two test summaries; the dev summaries `evals/results/dev-split-20261106T001800Z/summary.json` and `evals/reports/claude-haiku-5-5-dev-20261129t032614z/summary.json` | generated `paired` and `headline` blocks |
| Spend, anchored in the README | `run.json` of the three published reports | `/spent_usd` (Haiku dev 0.29505769, Haiku test 0.50004651, Sonnet test 5.12896090), `/notional_usd` (Sonnet test 6.63483650) |
| Spend, marked with `<!--unmeasured-->` because no committed run file holds it | `docs/spikes/04-haiku-55-probe.md` (probe 0.0378); `06-15-SUMMARY.md` (Sonnet check 0.63785890); `06-17-SUMMARY.md` and `06-20-SUMMARY.md` (attempt 1 1.36724910 and its 0.13862650 gap; totals 8.10559960 billed and 7.96697310 recorded) | none |
| Configuration numbers (repair budget 2, `max_tokens` 32000, US$12, similarity 0.9, 95% interval label) | D-50, D-59, `tags.py` | inline code or `<!--unmeasured-->` |

Plan-level claims checked by hand against the summaries while writing (not anchorable): per-case text failures of Haiku 5.5 (nfe-0022, nfe-0041, nfe-0043, nfe-0081), the untagged bucket's columns, the recipient.name predictions (no wrong value contains the homologation notice), and Haiku 5.5's zero correct renderings of `nfe-0003`; each is a description with no number beyond an anchor.

## Deviations from Plan

### Approved by the orchestrator (human-approved in plan 06-17)

**1. D-61 added, and the docs range ends at D-61 instead of D-60.** The plan writes D-60 only and a range to D-60; the human approved the Sonnet re-run and its accounting record as D-61. D-61 is `## D-61 Sonnet test run re-run after an infrastructure stop, and attempt-cost accounting (refines D-50 and D-52)`, placed after D-60 and above `## Open questions`, with Context, Decision, Rationale and Rejected. The justfile comment and loop (`... D-59 D-60 D-61; do`), README.md and AGENTS.md (`D-18 to D-61`) use D-61, and the plan's third verify command was run as `grep -q '^## D-61 ' docs/DECISIONS.md && grep -q 'D-59 D-60 D-61; do' justfile && grep -q 'D-18 to D-61' README.md && grep -q 'D-18 to D-61' AGENTS.md`. D-60 also records the Phase 6 spend; D-61 states the recorded-convention total US$7.96697310, the billed total US$8.10559960 and the cited figure.

### Auto-fixed Issues

**2. [Rule 3 - Blocking] The plan's `results --check docs/RESULTS.md README.md` form is refused by the CLI.**
- **Found during:** Task 2
- **Issue:** `--check` is a repeatable option that takes one path, so a second positional path is a usage error (exit 2).
- **Fix:** ran `carimbo-evals results --check docs/RESULTS.md --check README.md`; no code change.
- **Verification:** exit 0, no output.

### Process notes

- The plan's `devenv shell --` wrapper was not used, as in plan 06-14: dotnet, uv and just were already on PATH, and an ad-hoc devenv run would leave an unrecorded `.devenv/` GC root.
- The README docs-check row stayed at D-59 in the Task 2 commit and moved to D-61 in Task 3, so every commit passes `test_readme_drift.py` (the range test fails if the README names a record that does not exist yet).
- The README Status row was left at Not started, per the plan and AGENTS.md; the intro line says the phase awaits verification.
- Figure expansion used a scratch script (not committed) that calls the repo's own anchor resolver, so each anchored value is what `results --check` recomputes.
- A mutation check of the new `evals/reports` link test: with an extra fake report directory, or a README link to a missing report, `results_drift` reports exactly the planned problem.

## Requirements

`requirements.ready-ids` reported RES-01 and RES-02 both ready (this plan is the last declaring plan of each); both are marked complete. RES-01: the two-model table of the two published test runs exists with n, intervals, cost per correct invoice, p95 latency and silent errors. RES-02: the failure analysis uses the `failure-tags-1` taxonomy with anchored counts.

## Known Stubs

None.

## Threat Flags

None. T-06-48: blocks and anchors are checked in `just py-check` (run in `just check`). T-06-49: the dev section and every dev sentence are labelled dev, and the headline sources are the test reports only. T-06-50: `results_drift` covers `evals/reports` with a negative test. T-06-SC: no package was added.

## Self-Check: PASSED

- docs/RESULTS.md, `.planning/phases/06-gated-ci-and-results/06-18-SUMMARY.md` exist; `README.md`, `docs/DECISIONS.md`, `justfile`, `AGENTS.md` and `python/tests/test_readme_drift.py` carry the edits above.
- Commits `006691d`, `c7a26d5` and `15e250e` are ancestors of HEAD.
- `just check` and `just replay-all` exit 0; `results --check` prints nothing.
