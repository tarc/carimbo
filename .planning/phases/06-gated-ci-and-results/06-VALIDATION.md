---
phase: "06"
slug: "gated-ci-and-results"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: true) (#2117)
status: validated
nyquist_compliant: false
wave_0_complete: true
created: "2026-11-12"
---

# Phase 06 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.
> Seeded from the Validation Architecture section of `06-RESEARCH.md`. The planner fills the per-task map.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | xUnit v3 on Microsoft.Testing.Platform (.NET); pytest 9.1.1 (Python) |
| **Config file** | `global.json` (MTP runner), `python/pyproject.toml` |
| **Quick run command** | `devenv shell -- uv run --project python pytest python/tests/<file> -q` or `devenv shell -- bash -c 'cd dotnet && dotnet test --project tests/<Project>'` |
| **Full suite command** | `devenv shell -- just check` |
| **Estimated runtime** | `just check` about 4 to 6 min on the author's machine (measured during this phase) |

---

## Sampling Rate

- **After every task commit:** Run the touched stack's test project or test file (quick run command)
- **After every plan wave:** Run `devenv shell -- just check`
- **Before `/gsd-verify-work`:** `just check` green, and `just replay-gate` green on a clean checkout with the provider key variables unset
- **Max feedback latency:** one quick run per task commit

---

## Per-Task Verification Map

Task IDs are `<plan>-T<n>`. Paid and human steps are manual by design (D-06, D-17); each is verified by the automated checks of the task that follows it.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 06-01-T1 | 06-01 | 1 | RES-01 (D-07) | — | LlmRequest.Effort sent as output_config.effort only when set; wire names allow-listed | xUnit | `devenv shell -- bash -c 'cd dotnet && dotnet test --project tests/Carimbo.Llm.Tests -- --filter-class Carimbo.Llm.Tests.AnthropicGatewayTests'` | ✅ (update) | ✅ green |
| 06-01-T2 | 06-01 | 1 | CI-04 (D-07) | T-06-02 | effort keyed (llm-cache-key-3/-4); legacy vectors unchanged; entry llm-cache-entry-3; no golden moves | xUnit | `devenv shell -- bash -c 'cd dotnet && dotnet test --project tests/Carimbo.Llm.Tests'`; `devenv shell -- just dotnet-check` | ✅ (update) | ✅ green |
| 06-03-T1 | 06-03 | 1 | CI-02, CI-03, CI-04, EVAL-09, RES-01 | T-06-04, T-06-05 | D-50 to D-58 recorded before any paid step or holdout look; range D-58 | docs gate | `devenv shell -- just docs-check` | ✅ | ✅ green |
| 06-03-T2 | 06-03 | 1 | CI-04 (D-13) | — | LLM-05 points at D-54; AGENTS names the US$12 total and per-step caps | pytest layout | `devenv shell -- uv run --project python pytest python/tests/test_repo_layout.py python/tests/test_readme_drift.py -q` | ✅ | ✅ green |
| 06-04-T1 | 06-04 | 1 | RES-01 | T-06-06 | headline block rendered from a committed summary; drift detected | pytest | `devenv shell -- uv run --project python pytest python/tests/test_results.py -q` | ❌ W0 (created in task) | ✅ green |
| 06-04-T2 | 06-04 | 1 | RES-01, RES-02 | T-06-06 | paired, slices, fields, tags; collision refused; n/a and `-` edges; fixed ordering | pytest | `devenv shell -- uv run --project python pytest python/tests/test_results.py -q` | ❌ W0 (created in T1) | ✅ green |
| 06-04-T3 | 06-04 | 1 | RES-01, RES-02 (D-22) | T-06-06, T-06-07 | anchors recomputed; every digit in the lint regions anchored, marked not measured or in a DIGIT_EXCLUSIONS class (user decision), each class tested both ways; sources limited to evals/results and evals/reports | pytest | `devenv shell -- uv run --project python pytest python/tests/test_results_drift.py python/tests/test_results.py -q` | ❌ W0 (created in task) | ✅ green |
| 06-02-T1 | 06-02 | 2 | RES-01 (D-07) | T-06-01 | overrides.effort allow-listed, applied to every attempt, echoed; bad value 400 without echo | xUnit | `devenv shell -- bash -c 'cd dotnet && dotnet test --project tests/Carimbo.Api.Tests -- --filter-class Carimbo.Api.Tests.EvalEndpointTests'` | ✅ (update) | ✅ green |
| 06-02-T2 | 06-02 | 2 | RES-01 | T-06-03 | claude-haiku-5-5 priced, Sonnet cache read corrected, goldens and strict contract agree | xUnit + pytest | `devenv shell -- just dotnet-check`; `devenv shell -- uv run --project python pytest python/tests/test_contract_golden.py -q` | ✅ (update) | ✅ green |
| 06-05-T1 | 06-05 | 2 | RES-01 (D-07) | T-06-11 | --effort sent, recorded per case, summarised as config.efforts, shown by compare | pytest | `devenv shell -- uv run --project python pytest python/tests/test_runner.py python/tests/test_grader.py python/tests/test_compare.py -q` | ✅ (extend) | ✅ green |
| 06-05-T2 | 06-05 | 2 | RES-01 (D-01) | T-06-09 | supplementary row per D-51; regrade of committed run unchanged except added keys, meta, primary_metric | pytest | `devenv shell -- uv run --project python pytest python/tests/test_summary_v4.py python/tests/test_compare.py -q` | ✅ (extend) | ✅ green |
| 06-05-T3 | 06-05 | 2 | CI-02 | T-06-10 | --ci-subset selection; D-49 refusal still fires | pytest | `devenv shell -- just py-check` | ✅ (extend) | ✅ green |
| 06-06-T1 | 06-06 | 2 | CI-04 (D-13) | T-06-51 | refusal and truncation stored in read_write, served in read_only; scripted e2e replays case-003 as refused | xUnit + e2e | `devenv shell -- bash -c 'cd dotnet && dotnet test --project tests/Carimbo.Llm.Tests -- --filter-class Carimbo.Llm.Tests.CachingGatewayTests'`; `devenv shell -- uv run --project python pytest python/tests/test_e2e_fake.py -q -m e2e` | ✅ (update) | ✅ green |
| 06-06-T2 | 06-06 | 2 | CI-04 (D-13) | T-06-51 | read_write re-asks over a stored refusal; refresh keeps a complete entry; stop_sequence never stored | xUnit | `devenv shell -- bash -c 'cd dotnet && dotnet test --project tests/Carimbo.Llm.Tests'`; `devenv shell -- just dotnet-check` | ✅ (update) | ✅ green |
| 06-07-T1 | 06-07 | 3 | CI-02, CI-04 (D-11) | T-06-12, T-06-14 | replay-only Api serves recorded answers (refusals included), no key read, /eval/mode | xUnit | `devenv shell -- bash -c 'cd dotnet && dotnet test --project tests/Carimbo.Api.Tests -- --filter-class Carimbo.Api.Tests.ReplayModeTests'` | ❌ W0 (created in task) | ✅ green |
| 06-07-T2 | 06-07 | 3 | CI-02 (D-12) | T-06-12, T-06-13 | key present yet zero connections on a miss; non-read_only overrides 400 on both routes; startup refusals | xUnit | `devenv shell -- just dotnet-check` | ❌ W0 (created in T1) | ✅ green |
| 06-10-T1 | 06-10 | 3 | RES-01 (D-06) | T-06-16 | probe dry run sends nothing, eight planned calls; recipe capped US$0.25 via _with-provider-key | dry run + pytest layout | `devenv shell -- dotnet run --project dotnet/tools/LlmSpike -- --model-probe --dry-run --cases data/dataset`; `devenv shell -- uv run --project python pytest python/tests/test_repo_layout.py -q` | ❌ W0 (created in task) | ✅ green |
| 06-10-T2 | 06-10 | 3 | RES-01 (D-06, D-07) | T-06-17, T-06-18 | eval-run pins extract-003 and repair 2; no test-split literal in the justfile; the `--effort` and `--ci-subset` it calls exist (from 06-05) | pytest layout | `devenv shell -- uv run --project python pytest python/tests/test_repo_layout.py python/tests/test_readme_drift.py -q` | ✅ (extend) | ✅ green |
| 06-08-T1 | 06-08 | 4 | CI-04, EVAL-09 | T-06-20 | scripted record, publish, real-Api replay keyless matches; live host and changed fixture refused | e2e | `devenv shell -- uv run --project python pytest python/tests/test_e2e_replay.py -q -m e2e` | ❌ W0 (created in task) | ✅ green |
| 06-08-T2 | 06-08 | 4 | EVAL-09 | T-06-19, T-06-21 | four report files, scores.csv rules, MANIFEST verify, refusals, atomic placement, grade --out guard | pytest | `devenv shell -- uv run --project python pytest python/tests/test_publish.py -q` | ❌ W0 (created in task) | ✅ green |
| 06-08-T3 | 06-08 | 4 | CI-04 | T-06-20 | overrides rebuilt, host check, projection without floats, cap and reserve 0; D-11: test-split cases replay without a flag only on a replay-mode host, refused otherwise, `run` still refuses | pytest | `devenv shell -- uv run --project python pytest python/tests/test_replay.py -q -k test_split`; `devenv shell -- just py-check` | ❌ W0 (created in task) | ✅ green |
| 06-12-T1 | 06-12 | 4 | RES-01 | T-06-26 | approval recorded after just check; tree unchanged | checkpoint + git checks | `git diff --quiet CHECK_SHA HEAD -- . ':(exclude).planning'` | n/a (manual) | ✅ green |
| 06-12-T2 | 06-12 | 4 | RES-01 | T-06-26 | human runs the probe once, capped | human action | — (manual; verified by T3) | n/a (manual) | ✅ green |
| 06-12-T3 | 06-12 | 4 | RES-01 (D-04, D-07) | T-06-27, T-06-28 | probe result committed; effort chosen by the human | checkpoint + checks | `devenv shell -- just secrets-check` | n/a (manual) | ✅ green |
| 06-09-T1 | 06-09 | 5 | CI-02 (D-08 to D-10) | T-06-24 | gate init/update/check; cache miss, identity, metric, flipped case, improvement all fail; exclusions printed | pytest + e2e | `devenv shell -- uv run --project python pytest python/tests/test_gate.py -q`; `devenv shell -- uv run --project python pytest python/tests/test_e2e_replay.py -q -m e2e` | ❌ W0 (created in task) | ✅ green |
| 06-09-T2 | 06-09 | 5 | CI-02, CI-04 (D-11, D-12) | T-06-23, T-06-25 | replay recipes keyless, env -u on both processes, no _with-provider-key, no carimbo-evals run | pytest layout | `devenv shell -- uv run --project python pytest python/tests/test_repo_layout.py python/tests/test_readme_drift.py -q` | ✅ (extend) | ✅ green |
| 06-13-T1 | 06-13 | 5 | RES-01 | T-06-29 | dev spend approved on record after just check | checkpoint + git checks | `git diff --quiet CHECK_SHA HEAD -- . ':(exclude).planning'` | n/a (manual) | ✅ green |
| 06-13-T2 | 06-13 | 5 | RES-01 | T-06-29 | human runs 54 dev cases once, capped US$1.00 | human action | — (manual; verified by T3) | n/a (manual) | ✅ green |
| 06-13-T3 | 06-13 | 5 | EVAL-09, CI-04 | T-06-30, T-06-31 | configuration asserted per case; published report and verified fixtures; no secrets | script + pytest | `devenv shell -- just secrets-check`; `devenv shell -- uv run --project python pytest python/tests/test_publish.py -q` | ✅ | ✅ green |
| 06-14-T1 | 06-14 | 6 | CI-04 (D-12) | T-06-32 | published dev run replays keyless to the same scores, also with a key variable set | recipe | `devenv shell -- just replay DEV_REPORT` | ✅ | ✅ green |
| 06-14-T2 | 06-14 | 6 | CI-02 | T-06-32, T-06-33, T-06-34 | baseline from dev fixtures; just replay-gate green; contract job step | recipe + pytest layout | `devenv shell -- just replay-gate`; `devenv shell -- uv run --project python pytest python/tests/test_repo_layout.py -q` | ✅ | ✅ green |
| 06-15-T1 | 06-15 | 6 | RES-01 | T-06-35 | Sonnet check approved on record | checkpoint + git checks | `git diff --quiet CHECK_SHA HEAD -- . ':(exclude).planning'` | n/a (manual) | ✅ green |
| 06-15-T2 | 06-15 | 6 | RES-01 | T-06-35, T-06-36 | human runs ten dev cases, capped US$1.50 | human action | — (manual; verified by T3) | n/a (manual) | ✅ green |
| 06-15-T3 | 06-15 | 6 | RES-01 (D-06 step 4) | T-06-36 | per-row cost, projection, caps, reserves, FITS line; only the ten dev cases | script | projection script in the task (`uv run --project python python -c ...`) | ✅ | ✅ green |
| 06-16-T1 | 06-16 | 7 | RES-01 (D-06 step 4) | T-06-37 | caps set by the human from measured cost; no run offered when it does not fit | checkpoint | `grep -qE "FITS|DOES NOT FIT" 06-15-SUMMARY.md` | n/a (manual) | ✅ green |
| 06-16-T2 | 06-16 | 7 | RES-01 (D-01, D-03) | T-06-38 | holdout proven unseen before the first test approval (scripted-origin cache entries exempt) | checkpoint + script | unseen-holdout script in the task | n/a (manual) | ✅ green |
| 06-16-T3 | 06-16 | 7 | RES-01, EVAL-09 | T-06-39 | human types the flag and runs Haiku test once | human action | — (manual; verified by 06-17 T3) | n/a (manual) | ✅ green |
| 06-19-T1 | 06-19 | 7 | CI-04 (D-12) | T-06-53, T-06-55 | `just skeleton ... read_only` keyless: replay-only Api, key variables unset, key present yet zero listener connections; tests never touch .cache/llm | e2e | `devenv shell -- uv run --project python pytest python/tests/test_e2e_recipe_replay.py -q -m e2e` | ❌ W0 (created in task) | ✅ green |
| 06-19-T2 | 06-19 | 7 | CI-04 (D-12) | T-06-53 | dev-split and decisions keyless in read_only; recipe-level runs of both over an empty cache with keys set give cache_miss and zero listener connections; decision-route Api test | xUnit | `devenv shell -- bash -c 'cd dotnet && dotnet test --project tests/Carimbo.Api.Tests -- --filter-class Carimbo.Api.Tests.ReplayModeTests'`; `devenv shell -- uv run --project python pytest python/tests/test_e2e_recipe_replay.py -q -m e2e -k "dev_split or decisions"` | ✅ (extend) | ✅ green |
| 06-19-T3 | 06-19 | 7 | CI-04 (D-12) | T-06-54 | layout tests assert both branches (paid modes keep key check and caps); docs say read_only needs no key | pytest layout + full suite | `devenv shell -- uv run --project python pytest python/tests/test_repo_layout.py python/tests/test_readme_drift.py -q`; `devenv shell -- just check` | ✅ (extend) | ✅ green |
| 06-11-T1 | 06-11 | 8 | CI-03 (D-14 to D-17) | T-06-43, T-06-44, T-06-47 | dispatch only, environment, contents read, inputs via env, no split input; bad model or cap refused | pytest layout + recipe | `devenv shell -- uv run --project python pytest python/tests/test_repo_layout.py python/tests/test_readme_drift.py -q`; `devenv shell -- just docs-check` | ✅ (extend) | ✅ green |
| 06-11-T2 | 06-11 | 8 | CI-03 | T-06-46 | live tier's arguments stop at the budget (exit 3, incomplete, cost_cap) | e2e | `devenv shell -- uv run --project python pytest python/tests/test_e2e_live_tier.py -q -m e2e` | ❌ W0 (created in task) | ✅ green |
| 06-11-T3 | 06-11 | 8 | CI-03 (D-17) | T-06-43, T-06-45 | environment with reviewer and main-only branches; secret name present; post-merge dispatch aborts at budget | human action + gh api reads | `GH_TOKEN=$GITHUB_TOKEN gh api repos/tarc/carimbo/environments/live-eval` | n/a (manual) | ✅ green |
| 06-17-T1 | 06-17 | 8 | RES-01 (D-50 resume rule) | T-06-40, T-06-52 | resume of a capped Haiku run decided on its own checkpoint and heading, before the Sonnet approval; `not needed` recorded when the run completed | checkpoint + git checks | `git diff --quiet CHECK_SHA HEAD -- . ':(exclude).planning'` | n/a (manual) | ✅ green |
| 06-17-T2 | 06-17 | 8 | RES-01 | T-06-40, T-06-52 | Sonnet test approved on its own record, only after the resume decision is recorded | checkpoint | `grep -q "^## Resume approval (Haiku test)" 06-17-SUMMARY.md` | n/a (manual) | ✅ green |
| 06-17-T3 | 06-17 | 8 | RES-01 | T-06-40 | human runs the approved resume (new total cap) and the Sonnet test run once each | human action | — (manual; verified by 06-20 T1) | n/a (manual) | ✅ green |
| 06-20-T1 | 06-20 | 9 | EVAL-09, CI-04 | T-06-41, T-06-42 | both runs checked (one record per case after a resume), published and replayed keyless | script + recipe | run-check script; `devenv shell -- just replay HAIKU_TEST_REPORT` and `SONNET_TEST_REPORT`; `devenv shell -- just secrets-check` | ✅ | ✅ green |
| 06-20-T2 | 06-20 | 9 | RES-01 | T-06-41 | paired verdict recorded; total Phase 6 spend at most US$12 | CLI + script | `devenv shell -- uv run --project python carimbo-evals compare --first ... --second ...`; spend-total script | ✅ | ✅ green |
| 06-18-T1 | 06-18 | 10 | RES-01 (D-20, D-21) | T-06-48 | RESULTS.md blocks rendered from committed reports and checked | CLI + pytest | `devenv shell -- uv run --project python carimbo-evals results --check docs/RESULTS.md` | ❌ W0 (created in task) | ✅ green |
| 06-18-T2 | 06-18 | 10 | RES-02 (D-22) | T-06-48, T-06-49 | failure analysis and README figures anchored; Status row not Complete | CLI + pytest | `devenv shell -- uv run --project python carimbo-evals results --check docs/RESULTS.md README.md` | ✅ (extend) | ✅ green |
| 06-18-T3 | 06-18 | 10 | RES-01, RES-02 | T-06-50 | D-60, range D-60, evals/reports links checked; every gate and every replay green | full suite | `devenv shell -- just check`; `devenv shell -- just replay-all` | ✅ | ✅ green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*
| 06-21-T1 | 06-21 | 6 | RES-01, CI-04 (D-59) | — | overrides.max_tokens 1..128000 validated, echoed as effective.max_tokens, reaches every attempt; keyless replay re-sends it | xUnit + pytest e2e | `devenv shell -- bash -c 'cd dotnet && dotnet test --project tests/Carimbo.Api.Tests -- --filter-class Carimbo.Api.Tests.EvalEndpointTests'`; `devenv shell -- uv run --project python pytest python/tests/test_e2e_replay.py -q -m e2e` | ✅ | ✅ green |
| 06-21-T2 | 06-21 | 6 | RES-01 (D-59) | — | max_tokens recorded per case and in config.max_tokens; compare lists it; goldens echo it | pytest | `devenv shell -- uv run --project python pytest python/tests/test_compare.py python/tests/test_contract_golden.py python/tests/test_summary_v4.py -q` | ✅ | ✅ green |
| 06-21-T3 | 06-21 | 6 | CI-02 (D-59) | — | gate identity includes max_tokens; eval-run pins --max-tokens 32000; D-59 and range | pytest | `devenv shell -- uv run --project python pytest python/tests/test_gate.py python/tests/test_repo_layout.py python/tests/test_readme_drift.py -q` | ✅ | ✅ green |

---

## Wave 0 Requirements

- [x] `dotnet/tests/Carimbo.Api.Tests/ReplayModeTests.cs` — replay-mode tests (key present, no Anthropic gateway, loopback listener records zero connections): created by 06-07 T1, extended by T2
- [x] `python/tests/test_gate.py` — CI-02: created by 06-09 T1
- [x] `python/tests/test_publish.py`, `python/tests/test_replay.py` — CI-04, EVAL-09: created by 06-08 T2 and T3
- [x] `python/tests/test_results.py`, `python/tests/test_results_drift.py` — RES-01, RES-02: created by 06-04 T1 and T3
- [x] `python/tests/test_e2e_replay.py` — scripted-host recording replayed by the real Api so the replay and gate logic run in `just e2e` before real fixtures exist: created by 06-08 T1, extended by 06-09 T1
- [x] `python/tests/test_e2e_live_tier.py` — budget abort with the live tier's arguments: created by 06-11 T2
- [x] `python/tests/test_e2e_recipe_replay.py` — keyless read_only of `just skeleton` with a key present: created by 06-19 T1
- [x] No new framework install needed

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| GitHub environment `live-eval` exists with a required reviewer and is restricted to `main`; the workspace key and the Console spend limit are set | CI-03 | Created by a human in GitHub and the provider Console | Follow the human checkpoint in the plan; confirm with `gh api repos/<owner>/<repo>/environments` |
| The live tier dispatches and aborts at its budget | CI-03 | The workflow must be on the default branch before it can be dispatched | After merge, dispatch the workflow once with a small cap and read the run log |
| Paid recording runs (probe, Haiku 5.5 dev run, Sonnet check, two `test` runs) | RES-01, CI-04 | Needs the provider key and a human decision on spend and on the `test` split (D-48, D-49) | Run the recipes named in the plan at their checkpoints; stop at the cost checkpoint |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies (human-action steps are verified by the next task's checks)
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency: one quick run per task commit
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** validated 2026-11-29 (all tasks covered; full suite `just check` and `just replay-all` green at the end of 06-18)

## Validation Audit 2026-11-29

| Metric | Count |
|---|---|
| Gaps found | 1 |
| Resolved | 1 |
| Escalated | 0 |
