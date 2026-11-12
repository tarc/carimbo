---
phase: "06"
slug: "gated-ci-and-results"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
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
| **Estimated runtime** | not measured yet; record it after the first full run in this phase |

---

## Sampling Rate

- **After every task commit:** Run the touched stack's test project or test file (quick run command)
- **After every plan wave:** Run `devenv shell -- just check`
- **Before `/gsd-verify-work`:** `just check` green, and `just replay-gate` green on a clean checkout with the provider key variables unset
- **Max feedback latency:** one quick run per task commit

---

## Per-Task Verification Map

Task IDs are assigned by the planner. The rows below are the requirement-level map from the research.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| TBD | TBD | TBD | CI-02 | TBD | replay-only Api never builds `AnthropicLlmGateway`, even with a key configured; a miss gives `cache_miss`; a non-`read_only` override gives 400 | .NET integration | `cd dotnet && dotnet test --project tests/Carimbo.Api.Tests` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | CI-02 | — | gate passes on a matching summary; fails on cache miss, metric diff, flipped case flag, incomplete run, identity mismatch; shows exclusions | pytest unit | `uv run --project python pytest python/tests/test_gate.py -q` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | CI-02 | TBD | `replay-gate` runs end to end against committed fixtures with the key variables unset | recipe / e2e | `just replay-gate` | ❌ W0 (needs fixtures; a scripted-host test before then) | ⬜ pending |
| TBD | TBD | TBD | CI-04 | TBD | fixture manifest hashes verify; publish refuses to overwrite; replay of a published run reproduces the score projection | pytest | `uv run --project python pytest python/tests/test_publish.py -q` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | D-13 | — | refused and truncated answers stored (entry v3); served in `read_only`; not served in `read_write`; refresh keeps an eligible entry | xUnit | `cd dotnet && dotnet test --project tests/Carimbo.Llm.Tests` | ✅ (update) | ⬜ pending |
| TBD | TBD | TBD | D-07 | — | effort in the request, the key (legacy keys unchanged when null), entry key fields, eval override and echo, golden files | xUnit + pytest contract | `cd dotnet && dotnet test --project tests/Carimbo.Llm.Tests`; `uv run --project python pytest python/tests/test_contract_golden.py -q` | ✅ (update) | ⬜ pending |
| TBD | TBD | TBD | EVAL-09 | — | `evals/reports/<run>` holds exactly `summary.json`, `summary.md`, `run.json`, `scores.csv`; no `cases.jsonl` under reports | pytest layout | `uv run --project python pytest python/tests/test_repo_layout.py -q` | ✅ (extend) | ⬜ pending |
| TBD | TBD | TBD | CI-03 | TBD | live workflow: dispatch only, environment, `contents: read`, inputs via env, no split input, secrets only in that job; recipe passes `--reserve-usd` and cap ≤ 0.25 | pytest layout | `uv run --project python pytest python/tests/test_repo_layout.py -q` | ✅ (extend) | ⬜ pending |
| TBD | TBD | TBD | RES-01, RES-02 | — | tables equal a re-render from committed summaries; every anchored figure matches; drifted copies fail | pytest | `uv run --project python pytest python/tests/test_results_drift.py -q` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | D-01 | — | additive image row computed from `wrong[].path`; existing rows byte-identical | pytest | `uv run --project python pytest python/tests/test_summary_v4.py -q` | ✅ (extend) | ⬜ pending |
| TBD | TBD | TBD | pricing | — | `claude-haiku-5-5` priced; pricing version bump consistent | xUnit | `cd dotnet && dotnet test --project tests/Carimbo.Llm.Tests` | ✅ (extend) | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `dotnet/tests/Carimbo.Api.Tests/` — replay-mode tests (key present, no Anthropic gateway; handler records zero requests)
- [ ] `python/tests/test_gate.py` — stubs for CI-02
- [ ] `python/tests/test_publish.py`, `python/tests/test_replay.py` — stubs for CI-04, EVAL-09
- [ ] `python/tests/test_results_drift.py` — stubs for RES-01, RES-02
- [ ] scripted-host variant so the `replay-gate` logic runs in `just e2e` before real fixtures exist
- [ ] No new framework install needed

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| GitHub environment `live-eval` exists with a required reviewer and is restricted to `main`; the workspace key and the Console spend limit are set | CI-03 | Created by a human in GitHub and the provider Console | Follow the human checkpoint in the plan; confirm with `gh api repos/<owner>/<repo>/environments` |
| The live tier dispatches and aborts at its budget | CI-03 | The workflow must be on the default branch before it can be dispatched | After merge, dispatch the workflow once with a small cap and read the run log |
| Paid recording runs (probe, Haiku 5.5 dev run, Sonnet check, two `test` runs) | RES-01, CI-04 | Needs the provider key and a human decision on spend and on the `test` split (D-48, D-49) | Run the recipes named in the plan at their checkpoints; stop at the cost checkpoint |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency: one quick run per task commit
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
