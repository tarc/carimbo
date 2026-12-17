---
phase: 11-agent-findings-and-closeout
plan: 11
subsystem: docs
tags: [decision-records, docs-check, review-disposition, closeout]
requires:
  - phase: 11-agent-findings-and-closeout
    provides: plans 11-01 to 11-10, whose commits D-72 and the ledger cite
provides:
  - D-72 Agent findings (refines D-35 and D-36), with the two Refined by stamps
  - docs-check range D-18 to D-72 in the justfile, AGENTS.md and README.md
  - the Phase 3.1 ledger with a 29-row body table, at open 0 of 29
affects: [11-12 (README narrative, folded todo, phase gate)]
tech-stack:
  added: []
  patterns: ["a ledger row cites its fixing plan and the commits copied from the plan summaries"]
key-files:
  created: []
  modified:
    - docs/DECISIONS.md
    - justfile
    - AGENTS.md
    - README.md
    - .planning/phases/03.1-thin-agent-slice/03.1-REVIEW-DISPOSITION.md
key-decisions:
  - "D-72 states byte identity to v1.0 with the SHA at which the two frozen-path diffs ran (7120fa8)"
requirements-completed: [DEBT-15, DEBT-18]
actuals:
  tokens: 14000
  tasks: 2
  commits: 2
plan_head_before: 7120fa82f8dabffe772c921cd60de84b5b095279
plan_head_after: 1dd9403f36f7935a76b0f7fcd25450a56cdd1894
duration: 25 min
completed: 2026-12-16
status: complete
---

# Phase 11 Plan 11: D-72 on record and the Phase 3.1 ledger at open 0 Summary

D-72 records the phase's five named items and their other findings with commits taken from the plan summaries, D-35 and D-36 point to it, the docs gate reaches D-72 in every text that names the range, and all 18 open Phase 3.1 info findings are closed in their ledger.

## Accomplishments

- **D-72 heading line:** `## D-72 Agent findings (refines D-35 and D-36)`, Phase 11, placed after D-71's closing `---` and before `## Open questions`. Bullets: reading guide; byte identity; the exact tool-set gate (plan 11-02); the 9000 s decision timeout ceiling and its limit above the default retries and timeout (plan 11-06); `counts.labelled_not_run` (plan 11-07); the probe sidecars of all four probes (plan 11-04); the narrowed generator deletion and `CaseStore.Exists` (plan 11-10); the other findings with their plans (11-01, 11-02, 11-03, 11-05, 11-06, 11-08, 11-09). Rationale and four Rejected items follow.
- **Byte identity:** at `7120fa8` (HEAD before this record) both `git diff --quiet v1.0 -- data/dataset evals/reports evals/results evals/fixtures evals/gate/ci-subset.json` and `git diff --quiet v1.0 -- data evals schema python/src/carimbo_models dotnet/src/Carimbo.Extraction/PromptCatalog.cs` exited 0. `AgentPromptCatalog.cs`, `CaseToolCatalog.cs`, `dotnet/src/Carimbo.Tools` and `docs/spikes` are identical to `25e28ef`; `docs/spikes` is also identical to `v1.0`.
- **Stamps:** `**Refined by:** D-72 (2026-12-16)` directly under the D-35 and D-36 headings; no other earlier text changed.
- **Range:** `D-71 D-72; do` in the justfile loop and `D-18 to D-72` in the justfile comment, AGENTS.md and README.md (no `D-18 to D-71` left).
- **AGENTS.md:** a Secrets and live calls sentence says an interrupted (exit 130) or crashed (exit 70) probe writes `evals/runs/probes/<probe>-<utc>.md` (git-ignored) and never rewrites its spike doc (D-72); the Layout block lists `tests/Shared` as linked test-support files, not a project.
- **3.1 ledger:** frontmatter `disposition: fixed` for IN-01 to IN-18, `open: 0`, `total: 29`; body table of 29 rows in frontmatter order (WR-01 to WR-11, IN-01 to IN-18) with the standing `Dispositions:` footer. IN-03 says `four probes`; IN-04 names `LlmCacheStore` and `TracingLlmGateway`; IN-10 cites plans 11-01 and 11-09 and the repo-root finders and `ToolsTestHost.cs` left; IN-11 names the tracing branch taken (assertion kept); IN-16 says fixed for the step that sets it with the limit in D-72. No row was `skipped`.

## Task Commits

1. Task 1 (tracer): `5c11825` docs(11-11): record D-72 and extend the docs-check range to it
2. Task 2: `1dd9403` docs(11-11): close the Phase 3.1 ledger at open 0 with a commit per row

## Verification

- D-72 check: `d-72 ok`. `devenv shell -- just docs-check`: `docs ok`. `pytest python/tests/test_readme_drift.py python/tests/test_repo_layout.py -q`: 113 passed.
- 3.1 ledger check: `ledger 03.1 ok`. Five-ledger check: `five ledgers ok`.
- `devenv shell -- just py-check`: `4024 passed, 1 skipped, 42 deselected, 1 warning`, exit 0 (the warning is the pre-existing dataset size-budget warning).
- Acceptance greps: `^## D-72 ` 1; `D-71 D-72; do` 1; `D-18 to D-72` in README.md and AGENTS.md 1 each; `D-18 to D-71` 0 in README.md, AGENTS.md and justfile; `evals/runs/probes` in AGENTS.md 1; `^open: 0$` 1; `disposition: open` 0. `<!--fig ` does not appear in D-72 (the one earlier occurrence in the file predates this plan).
- `git diff --name-only 7120fa8..HEAD` lists only docs/DECISIONS.md, justfile, AGENTS.md, README.md and the 3.1 ledger, plus this SUMMARY.

## Deviations from Plan

None - plan executed exactly as written.

## Known Stubs

None.

## Threat Flags

None. T-11-21 to T-11-23 are mitigated by the checks above; no package was added (T-11-SC).

## Next Phase Readiness

Plan 11-12 writes the README narrative and Status row, folds the todo and runs the phase gate.

## Self-Check: PASSED

- FOUND: docs/DECISIONS.md, justfile, AGENTS.md, README.md and the 3.1 ledger, all modified as listed.
- FOUND commits: 5c11825, 1dd9403 (ancestors of HEAD); `git rev-list --count` from `plan_head_before` is 2.
