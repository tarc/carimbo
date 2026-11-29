---
phase: 06-gated-ci-and-results
plan: 11
subsystem: ci
tags: [github-actions, workflow-dispatch, just, live-eval, budget-abort, environment-secrets]

requires:
  - phase: 06-gated-ci-and-results
    provides: "06-12 efforts, 06-13 and 06-15 largest single-case costs (reserves), 06-14/06-09 CI subset and baseline, 06-19 published Haiku 5.5 dev report"
provides:
  - "just live-ci: validated entry (model and cap refused with exit 2 before any key lookup) over a private _live-ci-run on the 20 CI-subset dev cases, cache off, capped at most US$0.25 with a per-model reserve, graded and compared against the published Haiku 5.5 dev report"
  - ".github/workflows/live-eval.yml: workflow_dispatch only, environment live-eval, contents: read, one secret-bearing step that runs `just live-ci`"
  - "python/tests/test_e2e_live_tier.py: the live tier's own argument set, read from the recipe body, stops at its budget with exit 3 and an incomplete cost_cap summary against the scripted host"
  - "the GitHub environment live-eval (required reviewer tarc, deployment branches main only, secret name CARIMBO_ANTHROPIC_API_KEY) and a dedicated Anthropic workspace with a US$5 monthly limit"
affects: [06-16, 06-17, verify-work, uat, ship]

actuals:
  tokens: 9800
  tasks: 3
  commits: 2
plan_head_before: a2cd48b59cbb14efc90c2b0855794e8c2b241fac
plan_head_after: 5be7d596945b74fc44186b82148c1804182877be

tech-stack:
  added: []
  patterns:
    - "A dispatch-only workflow passes inputs and the secret only through the env: of one step whose run: line is a bare `just <recipe>`; the recipe validates the inputs before any key lookup"
    - "A budget-abort proof reads its arguments from the recipe body, so the proof and the recipe cannot drift apart"

key-files:
  created:
    - .github/workflows/live-eval.yml
    - python/tests/test_e2e_live_tier.py
  modified:
    - justfile
    - python/tests/test_repo_layout.py
    - AGENTS.md
    - README.md

key-decisions:
  - "Haiku 5.5 reserve US$0.03 (1.5 times the largest dev case US$0.01649035, rounded up) and Sonnet 5.5 reserve US$0.18 (1.5 times US$0.115174), both effort medium, written as literals in _live-ci-run with a comment naming their source SUMMARY"
  - "A dedicated Anthropic workspace carimbo-live-eval holds the live-tier key, because spend limits are per organization and per workspace, not per key"

requirements-completed: [CI-03]

coverage:
  - id: D1
    description: "just live-ci and _live-ci-run: validated inputs, fixed `--split dev --ci-subset`, cache off, cap and reserve, grade, compare, job summary, exit codes"
    requirement: CI-03
    verification:
      - kind: unit
        ref: "python/tests/test_repo_layout.py#live recipe and workflow tests"
        status: pass
      - kind: other
        ref: "just docs-check"
        status: pass
    human_judgment: false
  - id: D2
    description: "The live tier's argument set stops at its budget with exit 3 and an incomplete cost_cap summary"
    requirement: CI-03
    verification:
      - kind: e2e
        ref: "python/tests/test_e2e_live_tier.py#test_the_live_tier_stops_at_its_budget_with_exit_3_and_an_incomplete_summary"
        status: pass
    human_judgment: false
  - id: D3
    description: "live-eval.yml is dispatch-only, in the live-eval environment, with no `${{` in any run: line and ci.yml still free of secrets."
    requirement: CI-03
    verification:
      - kind: unit
        ref: "python/tests/test_repo_layout.py#test_live_workflow_runs_on_manual_dispatch_only_in_the_live_eval_environment"
        status: pass
    human_judgment: false
  - id: D4
    description: "The live-eval environment, its reviewer, its main-only branch policy and its secret name exist; the key sits in a dedicated workspace with a spend limit"
    requirement: CI-03
    verification:
      - kind: manual_procedural
        ref: "gh api repos/tarc/carimbo/environments/live-eval (and /deployment-branch-policies, /secrets), names and settings only"
        status: pass
    human_judgment: true
    rationale: "The environment and key were created by the maintainer by hand (D-17); the workspace and spend limits are reported by the maintainer and not verifiable by Claude."
  - id: D5
    description: "The first real dispatch of Live eval from main, at max_cost_usd 0.01 (budget abort) and then 0.25"
    requirement: CI-03
    verification: []
    human_judgment: true
    rationale: "A workflow can only be dispatched once it is on the default branch, so this is a post-merge human check that spends real money."

duration: ~50min
completed: 2026-11-29
status: complete
---

# Phase 6 Plan 11: the live eval tier, dispatched by hand under a budget Summary

**`just live-ci` and a dispatch-only "Live eval" workflow run the 20 CI-subset dev cases live, capped at US$0.25 with a per-model reserve, compared against the published Haiku 5.5 dev report, with the budget abort proven offline and the live-eval environment, reviewer and key name verified by name.**

## Performance

- **Duration:** about 50 min (includes the Task 3 wait for the maintainer)
- **Started:** 2026-11-29T17:03Z
- **Completed:** 2026-11-29T17:50Z
- **Tasks:** 3 (1 tracer, 1 tdd, 1 human-action checkpoint)
- **Files modified:** 6

## Accomplishments

- `just live-ci` validates `LIVE_MODEL` (claude-haiku-5-5 or claude-sonnet-5-5) and `LIVE_MAX_COST_USD` (a decimal above 0 and at most 0.25) with a Python check and exits 2 naming the variable before `_with-provider-key` can look up a key; only then does `_live-ci-run` start the Api with `Llm__Cache__Mode=off` and run `carimbo-evals run --split dev --ci-subset --cache-mode off --max-tokens 32000 --max-cost-usd --reserve-usd`, grade, compare against the baseline source named in `evals/gate/ci-subset.json`, append the summary and compare to `$GITHUB_STEP_SUMMARY`, and exit non-zero only on a cost-cap stop (3), harness errors (4), a host that does not start, or infrastructure failures, never on scores.
- `.github/workflows/live-eval.yml` ("Live eval"): `workflow_dispatch` only with inputs `model` and `max_cost_usd`, no split input, `contents: read`, `concurrency` group `live-eval` without cancel, one job in environment `live-eval` with a 60 minute timeout, checkout with `persist-credentials: false`, the key and inputs only in the `env:` of the single "Live tier" step, and an `actions/upload-artifact@v7` step for `evals/runs/live-*`.
- Layout tests pin the workflow's shape (triggers, environment, permissions, `${{` only on `env:` lines, the secret referenced once, bare `just` run lines, no split), the recipe's fixed flags, the docs rows, and that `ci.yml` has no `secrets.`.
- `test_e2e_live_tier.py` reads the effort, reserve and arguments from the `_live-ci-run` body and proves that with scripted per-case costs of about US$0.10 the runner stops with exit 3, writes fewer than 20 records, and grades an incomplete summary with `stopped_reason: cost_cap`.
- `just docs-check` now requires the Result section of `docs/spikes/04-haiku-55-probe.md`; AGENTS.md and README.md narrow "CI uses no provider key" to PR CI and name `live-eval`, and carry a `just live-ci` Commands row.
- `just check` passed at 5be7d59 (e2e: 35 passed).

## Task 3 results: the live-eval environment (names and settings only)

The maintainer replied "done". The orchestrator ran the three read-only reads on 2026-11-29; no secret value was returned or recorded.

| Read | Result |
|------|--------|
| `gh api repos/tarc/carimbo/environments/live-eval` | `protection_rules`: `branch_policy` and `required_reviewers` (reviewer: User `tarc`, `prevent_self_review: false`); `deployment_branch_policy`: `custom_branch_policies: true`, `protected_branches: false` |
| `.../environments/live-eval/deployment-branch-policies` | branch policies: `main` |
| `.../environments/live-eval/secrets` | `CARIMBO_ANTHROPIC_API_KEY` (name only) |

On the first read the `required_reviewers` rule was missing. The maintainer added it, and the second read, shown above, confirms it. `prevent_self_review: false` is deliberate for a single-maintainer repository: the maintainer approves their own dispatches.

Facts reported by the maintainer, recorded and not verified by Claude:

- In the Anthropic Console the maintainer created a dedicated workspace `carimbo-live-eval` holding one API key, `carimbo-live-eval-github-actions`. The workspace monthly spend limit is US$5, with an email notification at US$2.
- The organization monthly limit is US$20, with US$3.78 spent this month.
- Anthropic spend limits apply per organization and per workspace, not per key (official docs: platform.claude.com/docs/en/api/rate-limits), which is why a dedicated workspace was used.

## Post-merge human checks (record both run ids in UAT)

A workflow must be on the default branch before it can be dispatched, so these cannot run before the phase PR merges:

1. Dispatch "Live eval" from the Actions tab with `max_cost_usd` 0.01, approve the `live-eval` environment, and confirm the run stops at its budget: the job fails with the cost-cap message and the job summary shows the INCOMPLETE line. Record the run id.
2. Dispatch once with the default `max_cost_usd` 0.25 on claude-haiku-5-5 and confirm the summary and the compare text appear in the job summary and the `live-run` artifact. Record the run id.

## Task Commits

1. **Task 1 (tracer): `just live-ci`, the dispatch-only workflow, layout tests and docs** - `b7c2125` (feat)
2. **Task 2 (tdd): the budget abort proven against the scripted host** - `5be7d59` (test)
3. **Task 3: the maintainer creates the workspace key, spend limit and live-eval environment** - no commit (human-action; verified by the three reads above)

**Plan metadata:** the docs commit that carries this SUMMARY, STATE.md, ROADMAP.md and REQUIREMENTS.md.

## Files Created/Modified

- `.github/workflows/live-eval.yml` - the manually dispatched live tier
- `justfile` - `live-ci`, `_live-ci-run`, and the probe Result line in `docs-check`
- `python/tests/test_repo_layout.py` - live workflow and recipe layout tests
- `python/tests/test_e2e_live_tier.py` - the budget-abort proof
- `AGENTS.md`, `README.md` - the narrowed provider-key rule, the live-recipe list and a Commands row

## Decisions Made

- Reserves are Haiku 5.5 US$0.03 and Sonnet 5.5 US$0.18 at effort medium, as literals in `_live-ci-run` with a comment naming 06-13-SUMMARY.md and 06-15-SUMMARY.md, so the figures are traceable and a test can read them from the recipe.
- A dedicated workspace for the live key, since limits are per workspace and a per-key limit does not exist.
- `prevent_self_review: false` on the environment, accepted for a one-maintainer repository.

## Deviations from Plan

### Incident during verification

**1. [Process incident] `just live-ci` ran twice with valid inputs during the input-validation test**
- **Found during:** Task 1 and Task 2 verification
- **Issue:** The executor ran `just live-ci` twice with valid inputs while testing input validation. Contrary to its instructions (never run a paid recipe), the runs passed validation and reached `_with-provider-key`, whose secretspec fallback could have fetched a stored key.
- **Outcome:** Both runs failed at the key step with exit 1. No `evals/runs/live-*` directory was created, and nothing was spent. No key was printed or recorded.
- **Follow-up:** Input-validation checks must use an invalid input (the plan's own check does, and exits 2 before the key lookup), never a valid one. No code change was needed.

### Auto-fixed Issues

None - the plan's code was executed as written.

---

**Total deviations:** 1 process incident, 0 auto-fixed
**Impact on plan:** No spend and no leak; the recipe's design (validation before the key lookup) is what kept the valid-input runs from going further than the key step.

## Issues Encountered

- The environment's `required_reviewers` rule was missing on the first read; the maintainer added it and the second read confirmed it.

## User Setup Required

Done by the maintainer in this plan (Task 3): the Anthropic workspace, key and spend limit, and the `live-eval` environment, reviewer, branch policy and secret. Nothing further is required before the PR merges; the two dispatches above follow the merge.

## Known Stubs

None.

## Threat Flags

None. The new surface (a dispatch-only workflow with a secret) is the one the plan's threat model (T-06-43 to T-06-47) covers; the layout tests enforce the mitigations.

## Next Phase Readiness

- CI-03 is met offline: dispatch-only trigger, environment gate, budget abort proven against the scripted host. The real dispatch is the post-merge human check above.
- The remaining Phase 6 plans can cite `just live-ci` and the `live-eval` environment.

## Self-Check: PASSED

- FOUND: .github/workflows/live-eval.yml, python/tests/test_e2e_live_tier.py, justfile (`live-ci`), this SUMMARY
- FOUND commits: b7c2125, 5be7d59 (ancestors of HEAD)

---
*Phase: 06-gated-ci-and-results*
*Completed: 2026-11-29*
