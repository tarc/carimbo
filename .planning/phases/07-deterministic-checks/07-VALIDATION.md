---
phase: "07"
slug: "deterministic-checks"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-11-30"
---

# Phase 07 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | xUnit v3 4.0.1 on Microsoft.Testing.Platform (.NET); pytest 9.1.1 (Python), markers `e2e` and `live` deselected by default |
| **Config file** | `global.json` (SDK pin, MTP runner opt-in), `dotnet/Directory.Build.props`, `python/pyproject.toml` |
| **Quick run command** | .NET, one project: `devenv shell -- bash -c 'cd dotnet && dotnet test --project tests/Carimbo.Extraction.Tests'`; Python, named files: `devenv shell -- uv run --project python pytest python/tests/test_compare.py python/tests/test_summary_v4.py -q` (each task's own `<automated>` commands in the map below are its quick run) |
| **Full suite command** | `devenv shell -- just check` (every offline gate: dotnet-check, py-check, schema, data, golden staleness, e2e, replay-gate, docs-check, secrets-check) |
| **Estimated runtime** | quick runs: about 4 s for one .NET test project and about 10 s for two pytest files (measured in RESEARCH); `just check` was not timed in research and takes minutes (both stacks build, and the e2e tests start real hosts) |

---

## Sampling Rate

- **After every task commit:** run that task's `<automated>` commands from the map below (one `dotnet test --project ...` with a class filter, or the named pytest files); tasks that end a plan also run `just dotnet-check` and/or `just py-check`, as their `<verify>` says.
- **After every plan wave:** `devenv shell -- just dotnet-check` and `devenv shell -- just py-check`. `just e2e` runs only on trees that hold plan 07-04 Task 3 (07-04 itself, 07-08, and `just check` in 07-10, 07-12 and 07-15), so no gate run before FREEZE_SHA sends a test-split PDF to the decoder with the barcode on (DECISIONS D-64); plan 07-07 runs its decision e2e only.
- **Before `/gsd-verify-work`:** `devenv shell -- just check` green, `devenv shell -- just replay-gate` green against the committed baseline (rebuilt from the Phase 7 dev report in 07-10, in the same PR), and the GitHub check runs dotnet, python and contract concluded success on the branch HEAD (07-15 Task 4).
- **Max feedback latency:** about 10 s for the per-task quick commands; the e2e, replay and `just check` steps run at task and wave ends and take minutes.

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 07-01-01 | 01 | 1 | DGEN-01, AGT-07, MEAS-01 | T-07-01, T-07-02 | D-64 to D-67 are on record before any paid step or test contact; the docs gate covers them | static | `devenv shell -- just docs-check`<br>`devenv shell -- uv run --project python pytest python/tests/test_readme_drift.py python/tests/test_repo_layout.py -q` | ✅ | ✅ green |
| 07-01-02 | 01 | 1 | DGEN-01, AGT-07, MEAS-01 | T-07-01 | the Phase 7 per-step cap rule is stated before any spend | static | `devenv shell -- uv run --project python pytest python/tests/test_readme_drift.py python/tests/test_repo_layout.py -q`<br>`grep -c 'Phase 7 paid steps' AGENTS.md # [HEAD=0 EXPECT>=1 @d09bdf8]` | ✅ | ✅ green |
| 07-02-01 | 02 | 1 | DGEN-01 | T-07-05, T-07-06 | a decoded key replaces a misread model key; request bytes stay as sent | unit (.NET) | `devenv shell -- bash -c 'cd dotnet && dotnet test --project tests/Carimbo.Extraction.Tests -- --filter-class Carimbo.Extraction.Tests.BarcodeOverrideTests'` | ❌ created in this task: dotnet/tests/Carimbo.Extraction.Tests/BarcodeOverrideTests.cs | ✅ green |
| 07-02-02 | 02 | 1 | DGEN-01 | T-07-03, T-07-04, T-07-07 | oversized pages refused before rendering; only the five fixed reason strings leave the reader; dev and skeleton PDFs only | unit (.NET) | `devenv shell -- bash -c 'cd dotnet && dotnet test --project tests/Carimbo.Extraction.Tests -- --filter-class Carimbo.Extraction.Tests.BarcodeKeyReaderTests'` | ❌ created in this task: dotnet/tests/Carimbo.Extraction.Tests/BarcodeKeyReaderTests.cs | ✅ green |
| 07-02-03 | 02 | 1 | DGEN-01 | T-07-05, T-07-06 | KEY_* cross-checks flag a printed CNPJ that disagrees with the barcode; first-attempt cache identity kept | unit (.NET) + suite | `devenv shell -- bash -c 'cd dotnet && dotnet test --project tests/Carimbo.Extraction.Tests'`<br>`devenv shell -- just dotnet-check` | ✅ after Task 1, which creates BarcodeOverrideTests.cs | ✅ green |
| 07-03-01 | 03 | 2 | DGEN-01 | T-07-09 | golden responses carry no secret or path | contract (.NET golden + py) | `devenv shell -- bash -c 'cd dotnet && dotnet test --project tests/Carimbo.Api.Tests -- --filter-class Carimbo.Api.Tests.GoldenResponseTests'`<br>`devenv shell -- uv run --project python pytest python/tests/test_contract_golden.py -q` | ✅ | ✅ green |
| 07-03-02 | 03 | 2 | DGEN-01 | T-07-45 | test-split cases are sent barcode-off only with the explicit flag, which never lifts the D-48 refusal | unit (py) + e2e (skeleton) | `devenv shell -- uv run --project python pytest python/tests/test_contract_golden.py python/tests/test_runner.py python/tests/test_grader.py python/tests/test_tags.py -q`<br>`devenv shell -- uv run --project python pytest python/tests/test_e2e_fake.py -q -m e2e` | ✅ | ✅ green |
| 07-03-03 | 03 | 2 | DGEN-01 | T-07-08, T-07-10 | the override accepts only JSON true or false; the 400 never echoes the value | unit (.NET) + suite | `devenv shell -- bash -c 'cd dotnet && dotnet test --project tests/Carimbo.Api.Tests -- --filter-class Carimbo.Api.Tests.EvalEndpointTests'`<br>`devenv shell -- just dotnet-check`<br>`devenv shell -- just py-check` | ✅ | ✅ green |
| 07-04-01 | 04 | 3 | DGEN-01 | T-07-11, T-07-12 | the key_source block is additive and its rows reconcile | unit (py) | `devenv shell -- uv run --project python pytest python/tests/test_key_source.py -q` | ❌ created in this task: python/tests/test_key_source.py | ✅ green |
| 07-04-02 | 04 | 3 | DGEN-01 | T-07-11 | a regrade changes only the declared keys | unit (py) + static (pyright) | `devenv shell -- uv run --project python pytest python/tests/test_results.py python/tests/test_summary_v4.py python/tests/test_compare.py -q`<br>`devenv shell -- uv run --project python pyright -p python` | ✅ | ✅ green |
| 07-04-03 | 04 | 3 | DGEN-01 | T-07-43, T-07-12 | every test-split request carries access_key_barcode false, so no gate outcome before FREEZE_SHA depends on a test-split decode | e2e + suite | `devenv shell -- uv run --project python pytest python/tests/test_e2e_full_dataset.py -q -m e2e`<br>`devenv shell -- just e2e`<br>`devenv shell -- just py-check` | ✅ | ✅ green |
| 07-05-01 | 05 | 4 | DGEN-01 | T-07-15 | a Phase 6 report replays keyless with the barcode off over verified fixtures | unit (py) + replay | `devenv shell -- uv run --project python pytest python/tests/test_replay.py -q`<br>`devenv shell -- just replay claude-haiku-5-5-dev-20261129t032614z` | ✅ | ✅ green |
| 07-05-02 | 05 | 4 | DGEN-01 | T-07-13, T-07-14 | counts only, no grade or case id; refuses a non-replay host; cap and reserve 0 | unit (py) + replay | `devenv shell -- uv run --project python pytest python/tests/test_count_misses.py python/tests/test_repo_layout.py -q`<br>`devenv shell -- just count-misses claude-haiku-5-5-dev-20261129t032614z` | ❌ created in this task: python/tests/test_count_misses.py | ✅ green |
| 07-05-03 | 05 | 4 | DGEN-01 | T-07-15 | every published run and the gate replay unchanged, keyless | replay + unit (py) | `devenv shell -- just replay-all`<br>`devenv shell -- just replay-gate`<br>`devenv shell -- uv run --project python pytest python/tests/test_replay.py -q` | ✅ | ✅ green |
| 07-06-01 | 06 | 1 | AGT-07 | T-07-16 | an approve for another recipient becomes reject | unit (.NET) | `devenv shell -- bash -c 'cd dotnet && dotnet test --project tests/Carimbo.Agent.Tests -- --filter-class Carimbo.Agent.Tests.RecipientGuardTests'` | ❌ created in this task: dotnet/tests/Carimbo.Agent.Tests/RecipientGuardTests.cs | ✅ green |
| 07-06-02 | 06 | 1 | AGT-07 | T-07-16, T-07-17, T-07-18 | the guard fails closed (tool_failed escalate) and never reaches the model | unit (.NET) + suite | `devenv shell -- bash -c 'cd dotnet && dotnet test --project tests/Carimbo.Agent.Tests'`<br>`devenv shell -- just dotnet-check` | ✅ after Task 1, which creates RecipientGuardTests.cs | ✅ green |
| 07-07-01 | 07 | 3 | AGT-07 | T-07-19, T-07-20 | a guard-made decision is labelled recipient_guard; golden secret and path checks | contract (.NET golden + py) | `devenv shell -- bash -c 'cd dotnet && dotnet test --project tests/Carimbo.Api.Tests -- --filter-class Carimbo.Api.Tests.DecisionGoldenResponseTests --filter-class Carimbo.Api.Tests.DecisionEndpointTests'`<br>`devenv shell -- uv run --project python pytest python/tests/test_decision_contract.py -q` | ✅ | ✅ green |
| 07-07-02 | 07 | 3 | AGT-07 | T-07-19 | recipient overrides counted apart from model decisions | unit (py) | `devenv shell -- uv run --project python pytest python/tests/test_decision_grader.py python/tests/test_decision_runner.py python/tests/test_decision_models.py -q` | ✅ | ✅ green |
| 07-07-03 | 07 | 3 | AGT-07 | T-07-19 | dc-004 approve rejected over HTTP; no dataset PDF reaches the decoder (no `just e2e` here) | e2e (decision) + suite | `devenv shell -- uv run --project python pytest python/tests/test_e2e_decisions.py -q -m e2e`<br>`devenv shell -- just dotnet-check`<br>`devenv shell -- just py-check` | ✅ | ✅ green |
| 07-08-01 | 08 | 5 | AGT-07 | T-07-22, T-07-23 | decision replay keyless on a replay-mode host over verified fixtures | e2e | `devenv shell -- uv run --project python pytest python/tests/test_e2e_decision_replay.py -q -m e2e` | ❌ created in this task: python/tests/test_e2e_decision_replay.py | ✅ green |
| 07-08-02 | 08 | 5 | AGT-07 | T-07-22, T-07-23 | refusals come before any case is sent | unit (py) | `devenv shell -- uv run --project python pytest python/tests/test_publish.py python/tests/test_replay.py -q` | ✅ | ✅ green |
| 07-08-03 | 08 | 5 | AGT-07 | T-07-21 | the suite-wide e2e runs after 07-04, with test-split cases barcode-off | static + replay + e2e + suite | `devenv shell -- uv run --project python pytest python/tests/test_repo_layout.py python/tests/test_readme_drift.py -q`<br>`devenv shell -- just replay-all`<br>`devenv shell -- just e2e`<br>`devenv shell -- just py-check` | ✅ | ✅ green |
| 07-09-01 | 09 | 4 | MEAS-01 | T-07-24 | first pass is labelled as the same answers, not an independent repair-0 run | unit (py) | `devenv shell -- uv run --project python pytest python/tests/test_repair_effect.py python/tests/test_summary_v4.py -q` | ❌ created in this task: python/tests/test_repair_effect.py | ✅ green |
| 07-09-02 | 09 | 4 | MEAS-01 | T-07-24 | N/A | unit (py) + suite | `devenv shell -- uv run --project python pytest python/tests/test_results.py python/tests/test_runner.py -q`<br>`devenv shell -- just py-check` | ✅ | ✅ green |
| 07-10-01 | 10 | 6 | DGEN-01, MEAS-01 | T-07-25 | no paid call before a recorded cap on an unchanged tree | tree check + human approval | `git diff --quiet CHECK_SHA HEAD -- . ':(exclude).planning'`<br>`test -z "$(git status --porcelain -- . ':(exclude).planning')"` | ✅ | ✅ green |
| 07-10-02 | 10 | 6 | DGEN-01, MEAS-01 | T-07-25 | the human runs the capped paid step; Claude may not | manual (paid run) | none: manual-only (see Manual-Only Verifications); Task 3 of the plan verifies the run | ✅ | ✅ green |
| 07-10-03 | 10 | 6 | DGEN-01, MEAS-01 | T-07-26, T-07-27, T-07-44 | configuration and barcode switch asserted before publishing; no key-shaped string; gate rebuilt only from a complete run | run check + replay + static | multi-line `python -c` run check (verbatim in 07-10-PLAN.md Task 3 `<verify>`)<br>`devenv shell -- bash -c 'name=$(ls evals/reports \| grep "^claude-haiku-5-5-dev-" \| grep -v "^claude-haiku-5-5-dev-20261129t032614z$" \| head -1) && test -n "$name" && test "$(ls evals/reports/$name \| sort \| tr "\n" " ")" = "run.json scores.csv summary.json summary.md " && uv run --project python python -c "import sys; from pathlib import Path; from carimbo_evals.publish import verify_fixtures; p = verify_fixtures(Path(\"evals/fixtures\") / sys.argv[1]); print(p); sys.exit(1 if p else 0)" "$name"'`<br>`devenv shell -- uv run --project python python -c "import json, pathlib; g = json.loads(pathlib.Path('evals/gate/ci-subset.json').read_text()); s = json.loads((pathlib.Path(g['source']) / 'summary.json').read_text()); assert s['incomplete'] is False, ('gate source is incomplete', g['source']); print('gate source complete', g['source'])" # [HEAD=pass: source is the Phase 6 dev report, incomplete false]`<br>`devenv shell -- just replay-gate`<br>`devenv shell -- just secrets-check`<br>`devenv shell -- uv run --project python pytest python/tests/test_publish.py python/tests/test_gate.py python/tests/test_readme_drift.py -q` | ✅ | ✅ green |
| 07-11-01 | 11 | 7 | AGT-07 | T-07-28 | no paid call before a recorded cap | tree check + human approval | `git diff --quiet CHECK_SHA HEAD -- . ':(exclude).planning'`<br>`test -z "$(git status --porcelain -- . ':(exclude).planning')"` | ✅ | ✅ green |
| 07-11-02 | 11 | 7 | AGT-07 | T-07-28 | the human runs the capped paid step; Claude may not | manual (paid run) | none: manual-only (see Manual-Only Verifications); Task 3 of the plan verifies the run | ✅ | ✅ green |
| 07-11-03 | 11 | 7 | AGT-07 | T-07-29 | no key-shaped string in the published entries | run check + replay + static | multi-line `python -c` run check (verbatim in 07-11-PLAN.md Task 3 `<verify>`)<br>`devenv shell -- bash -c 'name=$(ls evals/reports \| grep "^decisions-claude-haiku-5-5-" \| head -1) && test -n "$name" && just replay "$name"'`<br>`devenv shell -- just secrets-check`<br>`devenv shell -- uv run --project python pytest python/tests/test_publish.py python/tests/test_readme_drift.py -q` | ✅ | ✅ green |
| 07-12-01 | 12 | 8 | DGEN-01 | T-07-30, T-07-31 | FREEZE_SHA and a keyless miss count recorded before the look is approved | freeze check + human approval | `git diff --quiet FREEZE_SHA HEAD -- . ':(exclude).planning'`<br>`test -z "$(git status --porcelain -- . ':(exclude).planning')"` | ✅ | ✅ green |
| 07-12-02 | 12 | 8 | DGEN-01 | T-07-30 | the human types the D-49 flag and runs the look; no agent or recipe passes it | manual (paid test look) | none: manual-only (see Manual-Only Verifications); Task 3 of the plan verifies the run | ✅ | ✅ green |
| 07-12-03 | 12 | 8 | DGEN-01 | T-07-31, T-07-32, T-07-33 | configuration asserted; keyless replay; compare verdict recorded verbatim | run check + replay + compare + static | multi-line `python -c` run check (verbatim in 07-12-PLAN.md Task 3 `<verify>`)<br>`devenv shell -- bash -c 'test -f evals/runs/compare-haiku-test-p6-p7/compare.json && uv run --project python python -c "import json; v = json.load(open(\"evals/runs/compare-haiku-test-p6-p7/compare.json\"))[\"verdict\"]; assert v[\"test\"] == \"exact_mcnemar\" and v[\"row\"] == \"test text\", v; print(\"verdict\", v[\"verdict\"], v[\"b\"], v[\"c\"], v[\"p\"])"'`<br>`devenv shell -- just secrets-check`<br>`devenv shell -- uv run --project python pytest python/tests/test_publish.py python/tests/test_readme_drift.py -q` | ✅ | ✅ green |
| 07-13-01 | 13 | 9 | DGEN-01 | T-07-34, T-07-35 | no code change since FREEZE_SHA; workspace limit stated before approval | freeze check + human approval | `git diff --quiet CHECK_SHA HEAD -- . ':(exclude).planning'`<br>`git diff --quiet FREEZE_SHA HEAD -- dotnet python justfile` | ✅ | ✅ green |
| 07-13-02 | 13 | 9 | DGEN-01 | T-07-34 | the human types the D-49 flag and runs the look; no agent or recipe passes it | manual (paid test look) | none: manual-only (see Manual-Only Verifications); Task 3 of the plan verifies the run | ✅ | ✅ green |
| 07-13-03 | 13 | 9 | DGEN-01 | T-07-35, T-07-36, T-07-37 | configuration asserted; keyless replay; compare verdict recorded verbatim | run check + replay + compare + static | multi-line `python -c` run check (verbatim in 07-13-PLAN.md Task 3 `<verify>`)<br>`devenv shell -- bash -c 'test -f evals/runs/compare-sonnet-test-p6-p7/compare.json && uv run --project python python -c "import json; v = json.load(open(\"evals/runs/compare-sonnet-test-p6-p7/compare.json\"))[\"verdict\"]; assert v[\"test\"] == \"exact_mcnemar\" and v[\"row\"] == \"test text\", v; print(\"verdict\", v[\"verdict\"], v[\"b\"], v[\"c\"], v[\"p\"])"'`<br>`devenv shell -- just replay-all`<br>`devenv shell -- just secrets-check`<br>`devenv shell -- uv run --project python pytest python/tests/test_publish.py python/tests/test_readme_drift.py -q` | ✅ | ✅ green |
| 07-14-01 | 14 | 10 | MEAS-01 | T-07-38 | run or skip decided on record; skip only when the US$5 cap would pass | tree check + human decision | `git diff --quiet CHECK_SHA HEAD -- . ':(exclude).planning'`<br>`test -z "$(git status --porcelain -- . ':(exclude).planning')"` | ✅ | ✅ green |
| 07-14-02 | 14 | 10 | MEAS-01 | T-07-38 | the human runs the capped paid step only if approved | manual (paid run, optional) | none: manual-only (see Manual-Only Verifications); Task 3 of the plan verifies the run | ✅ | ✅ green |
| 07-14-03 | 14 | 10 | MEAS-01 | T-07-39, T-07-40 | the literal run is labelled a fresh sample; no key-shaped string | run check + replay + static | multi-line `python -c` run check (verbatim in 07-14-PLAN.md Task 3 `<verify>`)<br>`devenv shell -- just secrets-check`<br>`devenv shell -- uv run --project python pytest python/tests/test_publish.py python/tests/test_readme_drift.py -q` | ✅ | ✅ green |
| 07-15-01 | 15 | 11 | DGEN-01, AGT-07, MEAS-01 | T-07-42 | D-68 records spend and verdicts as measured | static | `devenv shell -- just docs-check`<br>`devenv shell -- uv run --project python pytest python/tests/test_readme_drift.py python/tests/test_repo_layout.py -q` | ✅ | ✅ green |
| 07-15-02 | 15 | 11 | DGEN-01, AGT-07, MEAS-01 | T-07-41 | every figure re-rendered or anchored to a committed summary | static (results check) + unit (py) | `devenv shell -- uv run --project python carimbo-evals results --check README.md docs/RESULTS.md`<br>`devenv shell -- uv run --project python pytest python/tests/test_results.py python/tests/test_results_drift.py -q` | ✅ | ✅ green |
| 07-15-03 | 15 | 11 | DGEN-01, AGT-07, MEAS-01 | T-07-41, T-07-42 | no overclaim; limits stated; Status row left for verification | static + suite + human-check | `devenv shell -- uv run --project python pytest python/tests/test_readme_drift.py python/tests/test_results_drift.py -q`<br>`devenv shell -- just check` | ✅ | ✅ green |
| 07-15-04 | 15 | 11 | DGEN-01, AGT-07, MEAS-01 | T-07-46, T-07-47 | CI conclusions read from GitHub before verification; token never printed; Claude never pushes | CI read (checkpoint) | `test "$(GH_TOKEN=$GITHUB_TOKEN gh api --jq '[.check_runs[] \| select(.name == "dotnet" or .name == "python" or .name == "contract") \| select(.conclusion != "cancelled")] \| group_by(.name) \| map(max_by(.started_at)) \| map("\(.name)=\(.status)/\(.conclusion)") \| join(" ")' "repos/tarc/carimbo/commits/$(git rev-parse HEAD)/check-runs?per_page=100")" = "contract=completed/success dotnet=completed/success python=completed/success"` | ✅ | ✅ green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

No separate Wave 0 plan: the frameworks and fixtures exist, and each new test file below is written test-first inside the task that needs it (the RESEARCH Wave 0 gaps, mapped to their tasks).

- [x] `dotnet/Directory.Packages.props` pins PDFtoImage 5.4.0 and ZXingCpp 0.5.3, with the CA1416 handling, before any other .NET change compiles: plan 07-02 Task 1 (DGEN-01)
- [x] `dotnet/tests/Carimbo.Extraction.Tests/BarcodeOverrideTests.cs`: plan 07-02 Task 1, extended in Task 3 (DGEN-01)
- [x] `dotnet/tests/Carimbo.Extraction.Tests/BarcodeKeyReaderTests.cs` (dev and skeleton PDFs only): plan 07-02 Task 2 (DGEN-01)
- [x] Contract literals `"3"` to `"4"` in the tests that pin the current eval contract, and the `--test-split-barcode-off` runner tests in `python/tests/test_runner.py`: plan 07-03 Tasks 2 and 3 (DGEN-01)
- [x] `python/tests/test_key_source.py`: plan 07-04 Task 1 (DGEN-01)
- [x] `python/tests/test_count_misses.py`: plan 07-05 Task 2 (DGEN-01)
- [x] `dotnet/tests/Carimbo.Agent.Tests/RecipientGuardTests.cs`: plan 07-06 Task 1, extended in Task 2 (AGT-07)
- [x] Decision contract literals `"decision-1"` to `"decision-2"`: plan 07-07 (AGT-07)
- [x] `python/tests/test_e2e_decision_replay.py`: plan 07-08 Task 1 (AGT-07)
- [x] `python/tests/test_repair_effect.py` (RESEARCH called it test_repair_ablation.py): plan 07-09 Task 1 (MEAS-01)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Spend approval with a typed cap and reserve for each paid step (dev re-run, decision run, two test looks, optional repair-0 run) | DGEN-01, AGT-07, MEAS-01 | CONTEXT D-10 and D-50: each paid step's cap is a human decision recorded before any spend; the tree checks beside it are automated | 07-10, 07-11, 07-12, 07-13 and 07-14 Task 1: read the keyless miss count and the Phase 7 spend so far, then reply with the approval and cap the resume signal names |
| The paid runs themselves | DGEN-01, AGT-07, MEAS-01 | AGENTS.md "Secrets and live calls": paid steps run only by the human through the capped recipes; Claude may not run them | 07-10, 07-11 and 07-14 Task 2: run the tree check, then the shown `just eval-run` or `just decisions` command; Task 3 of each plan verifies the run directory automatically |
| The two test looks (Haiku 5.5, Sonnet 5.5) | DGEN-01 | D-48, D-49 and D-52: a test-split run is a human decision, and the human types the D-49 flag; no agent or recipe passes it | 07-12 and 07-13 Task 2: tree check against FREEZE_SHA, then `secretspec run -- just eval-run MODEL medium CAP RESERVE --split test` with the D-49 flag typed by the human; Task 3 verifies, publishes, replays and compares |
| Reading the Phase 7 prose in README.md and docs/RESULTS.md | DGEN-01, AGT-07, MEAS-01 | Whether prose overclaims a gain or hides a limit is judgment; the figures themselves are checked by `results --check` and test_results_drift | 07-15 Task 3 `<human-check>`: read the named sections against the verdicts, the null-result rule, the image-row and raw-text caveats, the approvals-only rule and the guard limit |
| Pushing the phase branch and starting CI on GitHub | DGEN-01, AGT-07, MEAS-01 | Claude never pushes or opens a pull request; CI runs on `pull_request` only | 07-15 Task 4: the human pushes and opens a pull request (draft allowed) or dispatches CI; the conclusion read (`gh api .../check-runs`) is automated |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or a declared manual reason: 38 of 43 tasks have automated commands; the five without (07-10, 07-11, 07-12, 07-13 and 07-14 Task 2, the human-run paid steps) are listed under Manual-Only Verifications, and Task 3 of each of those plans verifies the run automatically
- [x] Sampling continuity: no 3 consecutive tasks without automated verify (the five manual tasks are never adjacent)
- [x] Wave 0 covers all MISSING references (no plan uses a `MISSING` sentinel; every new test file is created in the task listed above)
- [x] No watch-mode flags
- [ ] Feedback latency under 10 s for the per-task quick commands (measured for two of them in RESEARCH; the e2e, replay and `just check` steps take longer)
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** validated 2026-12-03 (validate-phase audit: 43 tasks, 0 gaps; `just check` green at 33e05ff, GitHub CI dotnet, python and contract success on f9317d5); re-audited 2026-12-03 after the eight code review fixes (WR-01 to WR-03, IN-01 to IN-05): each fix carries tests in files already in the map, 0 gaps, `just check` and `just replay-gate` green at 3047776

## Execution Notes

- 07-15-02: the map's `results --check README.md docs/RESULTS.md` form is invalid (`--check` takes one path per flag); the executed and passing form is `carimbo-evals results --check README.md --check docs/RESULTS.md`.
- 07-11: `just decisions` gained a fourth argument (reserve) after attempt 1 stopped at the default US$0.25 reserve with US$0 spent; `python/tests/test_repo_layout.py` pins the new signature and the `--reserve-usd` forwarding (commit 38dc9aa).
- 07-15-04: the human authorized the orchestrator to push the branch and open draft PR #14 (`push-and-pr`); the conclusion read is automated as planned.
- Five tasks remain manual by design (the human-run paid steps); Task 3 of each of those plans verified its run automatically.

## Validation Audit 2026-12-03

| Metric | Count |
|---|---|
| Gaps found | 0 |
| Resolved | 0 |
| Escalated | 0 |
