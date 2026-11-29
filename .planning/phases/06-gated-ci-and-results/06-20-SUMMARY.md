---
phase: 06-gated-ci-and-results
plan: 20
subsystem: evals
tags: [test-split, publish, keyless-replay, paired-verdict, phase-spend]
status: complete
plan_head_before: 9c845d496540546786e8237b9251963bdb9ea119
plan_head_after: 55a388c817db1fbe1413bb6b4297c8add31df12e
commits: 1
actuals:
  tokens: 40000
  tasks: 2
  commits: 1
key-files:
  created:
    - evals/reports/claude-haiku-5-5-test-20261129t163716z/
    - evals/reports/claude-sonnet-5-5-test-20261129t181259z/
    - evals/fixtures/claude-haiku-5-5-test-20261129t163716z/
    - evals/fixtures/claude-sonnet-5-5-test-20261129t181259z/
key-decisions:
  - "Both test runs are published as recorded; the failed Sonnet attempt 1 is not published and not selected away, it is listed here (T-06-41)"
  - "Paired verdict on the test text row is inconclusive (b 0, c 4, exact p 1/8); plan 06-18 states it as such"
requirements-completed: [RES-01, EVAL-09, CI-04]
---

# Phase 6 Plan 20: both test runs published and replayed keyless

Haiku 5.5 and Sonnet 5.5 test runs (100 test-split cases each, both complete and not capped) are published with fixtures that replay keyless to their scores. The paired McNemar verdict on the test text row is inconclusive (b 0, c 4, p 1/8), and the Phase 6 spend closes at US$7.96697310 recorded, US$8.10559960 corrected, both within US$12.

## Upstream state

- 06-16-SUMMARY.md and 06-17-SUMMARY.md have `status: complete` and record no `stop` and no `## Not applicable`, so the not-applicable exit does not apply. Both test runs exist on disk, state **complete, not capped** (`stopped_reason` null).
- EFFORT_HAIKU = EFFORT_SONNET = `medium`, prompt `extract-003`, repair budget 2, `max_tokens` 32000 (D-59).

## Task 1: verify, publish, replay keyless

Per-run verification (first verify command, run once per run, 2026-11-29T18:30Z):

| run | cap used | output line |
|---|---|---|
| `claude-haiku-5-5-20261129T163716Z` | 0.70 (CAP_HAIKU_TEST) | `test run ok claude-haiku-5-5-20261129T163716Z 100 0.50004651 None` |
| `claude-sonnet-5-5-20261129T181259Z` | 6.53 (the re-run cap recorded in run.json) | `test run ok claude-sonnet-5-5-20261129T181259Z 100 5.12896090 None` |

All 100 records of each run are test-split cases, one record per case (no case asked twice), and every completed case records the planned model, `medium` effort, `extract-003`, repair budget 2 and `max_tokens` 32000.

Publication (only `carimbo-evals publish` wrote files; nothing was hand-edited). Names use the lowercased stamp, per the 06-13 precedent (`publish` accepts only `[a-z0-9][a-z0-9.-]*`):

- HAIKU_TEST_REPORT = `claude-haiku-5-5-test-20261129t163716z`: 100 cases, 132 fixtures, 0 cases without a stored answer. Reports directory 876 KB, fixtures 4.0 MB.
- SONNET_TEST_REPORT = `claude-sonnet-5-5-test-20261129t181259z`: 100 cases, 150 fixtures (the 27 entries the re-run served from the cache are included, since `publish --cache .cache/llm` copies every referenced entry), 0 cases without a stored answer. Reports directory 836 KB, fixtures 3.2 MB.
- Each report holds exactly four files: `run.json`, `scores.csv`, `summary.json`, `summary.md`. `cases.jsonl` is not published; `git ls-files` shows no `.jsonl` under evals/reports or evals/fixtures.
- The failed attempt-1 directory `evals/runs/claude-sonnet-5-5-20261129T175727Z` is not published (its 27 stored attempts are inside the Sonnet fixtures only because the re-run reused them).

Keyless replay, both key variables unset (`env -u CARIMBO_ANTHROPIC_API_KEY -u ANTHROPIC_API_KEY just replay <report>`), exit 0 each:

- `replay matches claude-haiku-5-5-test-20261129t163716z: 100 cases` (completed=100, harness_errors=0, spent=0.00000000, stopped_reason None)
- `replay matches claude-sonnet-5-5-test-20261129t181259z: 100 cases` (completed=100, harness_errors=0, spent=0.00000000, stopped_reason None)

Neither run holds a refused or truncated case (06-16 and 06-17 counts: zero refused, zero truncated, zero schema_invalid), so the replay carries no such case to exercise; the 14 validation_failed cases (Haiku 11, Sonnet 3) replay to the same status. Status counts as published: Haiku 5.5 success 89, validation_failed 11; Sonnet 5.5 success 97, validation_failed 3.

Other checks: `just secrets-check` printed `secrets ok`; `pytest python/tests/test_publish.py` 39 passed; `devenv shell -- just check` exited 0 after publishing (dotnet-check, py-check, schema, datagen, dataset and decision-case checks, e2e 35 passed, `docs ok`, `secrets ok`).

Commit: `55a388c` (`feat(06-20): publish both test runs with their fixtures`).

## Task 2: paired verdict and final spend

`carimbo-evals compare --first evals/reports/claude-haiku-5-5-test-20261129t163716z --second evals/reports/claude-sonnet-5-5-test-20261129t181259z` exited 0 (same dataset-001 manifest sha256 8017c657..., grader-003, tolerance 0.00; 100 shared cases, none excluded).

Verdict line, verbatim: `Exact McNemar test on the correct-invoice flag, row test text (60 cases): **inconclusive**`

- b (correct in the first run, Haiku, only): 0
- c (correct in the second run, Sonnet, only): 4
- n (discordant): 4
- exact p: 1/8 (about 0.125), alpha 0.05; reason: p is not below alpha
- Scope sentence, verbatim: "This covers case sampling only, not run-to-run model variation."

Case-level movement from Haiku to Sonnet: 1 regressed (nfe-0134), 1 worsened (nfe-0104), 29 improved, 0 status changed, 0 not comparable. Field accuracy rose on most fields (item.ncm 1528/1560 to 1556/1561, recipient.name 81 to 85 of 100); totals.products_total (-2) and totals.invoice_total (-1) fell. The verdict on the pooled correct-invoice flag outside the text row is not in compare's McNemar block; plan 06-18 reads the summaries for it. The only statistical claim this plan records is that the text-row difference is not distinguishable from case sampling at alpha 0.05.

## Phase 6 spend

Every run of the phase, from each run.json `spent_usd` or the probe line. Both totals are shown, labelled; D-61 in plan 06-18 settles which is cited.

| run | spent_usd (US$) |
|---|---|
| Haiku 5.5 probe (06-12, probe line) | 0.0378 |
| Haiku 5.5 dev run `claude-haiku-5-5-20261129T032614Z` (published `claude-haiku-5-5-dev-20261129t032614z`) | 0.29505769 |
| Sonnet 5.5 check run `claude-sonnet-5-5-20261129T160406Z` | 0.63785890 |
| Haiku 5.5 test run `claude-haiku-5-5-20261129T163716Z` (HAIKU_TEST_REPORT) | 0.50004651 |
| Sonnet 5.5 test attempt 1 `claude-sonnet-5-5-20261129T175727Z` (failed, infrastructure; not published) | 1.36724910 |
| Sonnet 5.5 test re-run `claude-sonnet-5-5-20261129T181259Z` (SONNET_TEST_REPORT) | 5.12896090 |

- By the recorded `spent_usd` convention: **US$7.96697310** (second verify command: `phase 6 spend 7.96697310`). Headroom to US$12 (D-50): US$4.03302690.
- Corrected for nfe-0036's first attempt, billed in attempt 1 but not counted in its `spent_usd` (06-17): **US$8.10559960** (`phase 6 spend corrected 8.10559960`). Headroom US$3.89440040.
- Both at most US$12.00 (D-05). No Haiku resume existed (06-17), so no resume amount applies. Keyless replays cost US$0 (replay runs under evals/runs spent 0.00000000).
- The Anthropic Console figure for the `carimbo` workspace would settle the two totals; this plan did not read it.

## Runs of the phase (T-06-41)

Every run of Phase 6 is listed above. Both test runs are published; the only unpublished run that touched the test split is the failed Sonnet attempt 1, kept in evals/runs with the reason recorded in 06-17-SUMMARY.md. Nothing was chosen between runs after seeing results.

## Decisions pending

D-60 and D-61 remain pending for plan 06-18; this plan edited no file outside `evals/reports`, `evals/fixtures` and `.planning`.

## Deviations from Plan

None - plan executed exactly as written. (The report names use the lowercased stamp the plan's pattern implies and the 06-13 precedent requires; the Sonnet cap argument of the first verify command is the re-run's US$6.53, the cap recorded in that run's run.json, rather than CAP_SONNET_TEST US$7.90.)

## Known Stubs

None.

## Threat Flags

None. T-06-42 mitigated: `just secrets-check` printed `secrets ok` after publishing and again inside `just check`.

## Self-Check: PASSED

- Commit 55a388c is an ancestor of HEAD.
- Both report directories hold run.json, scores.csv, summary.json, summary.md; both fixtures directories exist (132 and 150 entries plus MANIFEST.json).
- Both keyless replays printed their `replay matches` line; compare exited 0; the spend total is at most US$12.00.
