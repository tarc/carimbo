---
phase: 06-gated-ci-and-results
plan: 12
subsystem: tooling
tags: [haiku-5-5, probe, spend-approval, effort]
status: complete
plan_head_before: 3c09e5a5b57cb6e3712f9201228076fef250a5b6
plan_head_after: 3b510714643df45ec985fab4b1c7146052a699a7
commits: 4
actuals:
  tokens: 4000
  tasks: 3
  commits: 4
requirements-completed: []
---

# Phase 6 Plan 12: the Haiku 5.5 probe and the effort decision Summary

The offline gate passed, the human approved the spend and ran the probe (PASS, US$0.0378 of the US$0.25 cap), and the human chose `matched-medium`: both published models run at medium effort.

## Offline gate

- Command: `just check` at HEAD, exit 0 (about 4 min 14 s).
- Result: dotnet-check, py-check, schema-check, datagen-check, dataset-check, decision-cases-check, e2e (22 passed), docs-check (`docs ok`) and secrets-check (`secrets ok`) all passed.
- CHECK_SHA: 3c09e5a5b57cb6e3712f9201228076fef250a5b6
- Branch: gsd/phase-06-gated-ci-and-results
- Tree at the time of the check: clean; no file outside `.planning` differs between CHECK_SHA and HEAD.

## Spend approval

Task 1 (`checkpoint:decision`, `gate="blocking-human"`), never auto-approved.

- Reply (verbatim): `approve-probe`
- Recorded at (UTC): 2026-11-29T00:21:16Z
- Both verify commands passed against CHECK_SHA 3c09e5a5b57cb6e3712f9201228076fef250a5b6 before this was written: `git diff --quiet CHECK_SHA HEAD -- . ':(exclude).planning'` exit 0, and `git status --porcelain -- . ':(exclude).planning'` empty.

## Phase 6 spend

US$0.0378 of US$12 so far (D-50), all from the Haiku 5.5 probe (cap US$0.25; 8 of 8 calls sent, within budget).

- Task 2 reply (verbatim): `done`, with `PROBE DONE: spend US$0.0378 of US$0.2500; wrote docs/spikes/04-haiku-55-probe.md`.
- The human reported `tree-unchanged` immediately before the paid command, and the probe ran once.
- Probe document verdict: PASS (committed verbatim as the probe wrote it, `docs/spikes/04-haiku-55-probe.md`).
- Task 3 verify: `## Result` and `**Verdict:** PASS` present; `just secrets-check` printed `secrets ok`.

## Probe findings (from the committed probe document)

- Haiku 5.5 (`claude-haiku-5-5`) accepted low, medium and high without a 400; medium on nfe-0002 and nfe-0094 returned HTTP 200, `EndTurn` and a schema-valid invoice.
- Thinking at the default effort (nfe-0002, effort unset): 1 thinking block, 0 redacted, 1418 output tokens.
- Output tokens per effort on nfe-0002: unset 1418, low 1372, medium 1281, high 2030; nfe-0094 at medium: 2847.
- nfe-0038 (80 items) hit `max_tokens` 16000 at low, medium and high, and none of the three responses was schema-valid.

## Effort decision

Task 3 (`checkpoint:decision`, `gate="blocking-human"`), no auto_select.

- Reply (verbatim): `matched-medium`
- EFFORT_HAIKU: `medium`
- EFFORT_SONNET: `medium`
- Option as offered: both models at medium; isolates the model, medium is Haiku 5.5's documented default, and Sonnet is measured one step below its vendor default.
- Carried forward from the plan: the 10-case Sonnet check (plan 06-15) measures the chosen Sonnet effort before any test run, and the cost checkpoint (plan 06-16) can still send the human back to a lower Sonnet effort.

## Open issues for later plans

Facts only; the human has not decided how to handle this and nothing here decides it.

- The probe's nfe-0038 (80 items) hit `max_tokens` 16000 at low, medium and high (probe rows 6 to 8, `Stop` = `MaxTokens`, `Schema-valid` = no).
- The extraction pipeline default is `MaxTokens = 16000` (`dotnet/src/Carimbo.Extraction/InvoiceExtractor.cs:67`), the same value the probe used.
- `data/dataset/manifest.json` tags 34 cases `many_items`: 10 in the `dev` split and 24 in the `test` split.
- No `max_tokens` override is exposed by `just eval-run` or `carimbo-evals run` (a search of the justfile and `python/src/carimbo_evals/*.py` found no `max_tokens` or `MaxTokens`).

## Deviations from Plan

None - plan executed exactly as written.

## Known Stubs

None.

## Threat Flags

None.

## Commits

- 27ad15c: record offline gate CHECK_SHA before the probe spend approval
- af369ac: record the approve-probe spend approval
- c8582b2: commit the Haiku 5.5 probe result and record its spend
- 3b51071: record the effort decision matched-medium

`commits: 4` is measured from the ledger up to `plan_head_after` (3b51071); the final metadata commit (SUMMARY, STATE, ROADMAP) follows it and is not in the count.

## Requirements

RES-01 is declared by this plan and by later plans of the phase (06-13, 06-16, 06-18), so it stays unchecked in REQUIREMENTS.md.

## Self-Check: PASSED

- FOUND: docs/spikes/04-haiku-55-probe.md
- FOUND commits: 27ad15c, af369ac, c8582b2, 3b51071
