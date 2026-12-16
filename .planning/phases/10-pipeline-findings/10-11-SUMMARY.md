---
phase: 10-pipeline-findings
plan: 11
subsystem: ci
tags: [github-actions, supply-chain, sha-pinning, setup-just, gitignore, pytest, guard]
status: complete

requires:
  - phase: 01-foundation
    provides: the IN-06 finding (actions pinned to mutable major tags)
  - phase: 10-pipeline-findings
    provides: plan 10-06 [arg(pattern)] recipes, which need just 1.45.0 or later
provides:
  - "every uses: line in ci.yml (10) and live-eval.yml (5) names a 40-hex commit followed by a # vX.Y.Z comment"
  - "every extractions/setup-just step (3 in ci.yml, 1 in live-eval.yml) installs just-version '1.58.0', the devenv version"
  - "python/tests/test_workflow_pins.py with unpinned_uses and setup_just_without_version, run by just py-check"
  - "!.env.example in .gitignore directly after .env.*"
affects: [10-09 documentation (cites the commit SHAs for Phase 1 IN-06), phase verification]

plan_head_before: f65aeaefd6b93f779879d40039ce332c3b260968
plan_head_after: 21f93b76a05db801ce6084a39981301b1a9f10d5

actuals:
  tokens: 2850
  tasks: 2
  commits: 2

tech-stack:
  added: []
  patterns:
    - "Workflow pins are guarded by pure functions over the workflow text that return problem lists, with negative tests on synthetic workflow text, run in py-check so a future floating tag fails the check"

key-files:
  created:
    - python/tests/test_workflow_pins.py
  modified:
    - .github/workflows/ci.yml
    - .github/workflows/live-eval.yml
    - .gitignore

key-decisions:
  - "Only the uses: lines changed and four with: blocks were added (just-version); job ids dotnet, python and contract, every run: line, every env: mapping, triggers and permissions are untouched, so the main ruleset's required checks still match and test_repo_layout.py passes unedited"
  - "The comment must be the full # vX.Y.Z (a bare # v7 is flagged), so the pin always says which release the commit is"
  - "The setup-just check scans each step's own block, so a just-version on a neighbouring step does not count"

requirements-completed: [DEBT-12]

coverage:
  - id: D1
    description: "Every action in both workflows is pinned to a 40-hex commit with a # vX.Y.Z comment; the guard flags @v7, a 39-hex ref, a 41-hex ref, a commit with no comment and a loose # v7 comment"
    requirement: DEBT-12
    verification:
      - kind: unit
        ref: "python/tests/test_workflow_pins.py (test_every_action_is_pinned_to_a_commit x2, test_floating_major_tag_is_flagged, test_39_hex_ref_is_flagged, test_41_hex_ref_is_flagged, test_commit_without_version_comment_is_flagged, test_commit_with_loose_version_comment_is_flagged, test_commit_with_version_comment_passes)"
        status: pass
    human_judgment: false
  - id: D2
    description: "Every setup-just step pins just-version '1.58.0'; the guard flags a step with no with: block, one with another input only, a neighbour's just-version and a floating version"
    requirement: DEBT-12
    verification:
      - kind: unit
        ref: "python/tests/test_workflow_pins.py (test_every_setup_just_step_pins_just x2 and the five synthetic setup-just tests)"
        status: pass
    human_judgment: false
  - id: D3
    description: "The jobs, run lines, env mappings, triggers and permissions are unchanged; the workflow-shape tests pass without being edited"
    requirement: DEBT-12
    verification:
      - kind: unit
        ref: "python/tests/test_repo_layout.py (workflow-shape tests, unedited): 83 passed together with the new guard"
        status: pass
    human_judgment: false
  - id: D4
    description: ".env.example is no longer ignored while .env and .env.local stay ignored; just secrets-check still covers a future .env.example"
    requirement: DEBT-12
    verification:
      - kind: command
        ref: "git check-ignore plan check (a=1 b=0 c=0); just secrets-check"
        status: pass
    human_judgment: false

duration: 15 min
completed: 2026-12-15
---

# Phase 10 Plan 11: CI actions pinned to commits, just pinned in CI, and .env.example committable Summary

**Every GitHub Actions `uses:` in both workflows is pinned to a full commit SHA with a version comment, CI installs just 1.58.0 (the devenv version, which understands plan 10-06's `[arg(pattern)]`), a guard in `just py-check` keeps it so, and `.env.example` can now be committed.**

## Performance

- **Duration:** 15 min
- **Started:** 2026-12-15T15:06Z (approx.)
- **Completed:** 2026-12-15T15:21Z
- **Tasks:** 2
- **Files modified:** 4 (1 created)

## Accomplishments

- Re-resolved each tag with `git ls-remote --tags` (public repositories, no credentials). All five tags are lightweight, so the tag's own commit is the pin, and all five equal the Research values.
- Added `python/tests/test_workflow_pins.py` first and saw it fail on the unedited workflows (4 failures), then pinned the workflows and saw it pass.
- `.gitignore` carries `!.env.example` on the line after `.env.*`; no `.env.example` file was created.

## Commits

| Task | Commit | Message |
|------|--------|---------|
| 1 (tracer) | b17f997 | ci(10-11): pin every action to a commit and just to 1.58.0 |
| 2 | 21f93b7 | chore(10-11): let .env.example be committed |

Plan 10-09 cites b17f997 for Phase 1 IN-06.

## Action SHAs used (re-resolved 2026-12-15)

| Action | Tag | Commit |
|--------|-----|--------|
| actions/checkout | v7.0.1 | 3d3c42e5aac5ba805825da76410c181273ba90b1 |
| actions/setup-dotnet | v6.1.0 | 0f4a354dd5547a28c70b7853dbd95d5b67886e73 |
| astral-sh/setup-uv | v7.6.0 | 37802adc94f370d6bfd71619e3f0bf239e1f3b78 |
| extractions/setup-just | v4.0.0 | 53165ef7e734c5c07cb06b3c8e7b647c5aa16db3 |
| actions/upload-artifact (live-eval.yml only) | v7.0.2 | cf430e030ddbb5b0abf93d22962f4752f3646cd9 |

## git check-ignore output

```
git check-ignore -q .env.example  -> 1  (not ignored)
git check-ignore -q .env.local    -> 0  (ignored)
git check-ignore -q .env          -> 0  (ignored)
awk '/^\.env\.\*$/{getline n; print n}' .gitignore -> !.env.example
```

Note: `git check-ignore -v .env.example` exits 0 because `-v` also reports a matching negated pattern (`.gitignore:15:!.env.example`); the plan's check uses `-q` and exits 1 for the example file as required.

## Verification

- `devenv shell -- uv run --project python pytest python/tests/test_workflow_pins.py python/tests/test_repo_layout.py -q`: 83 passed.
- Acceptance criteria: floating `@vN` count 0 in both files; pinned-with-comment 10 and 5; `just-version: '1.58.0'` 3 and 1; required job ids 3; `def unpinned_uses` 1; `awk` prints `!.env.example`; `git check-ignore` plan check exits 0.
- `devenv shell -- just py-check`: ruff, format, pyright (0 errors) and 3927 passed, 1 skipped.
- `devenv shell -- just secrets-check`: `secrets ok`.
- `git diff --quiet v1.0 -- data evals schema python/src/carimbo_models dotnet/src/Carimbo.Extraction/PromptCatalog.cs`: exit 0.

## Deviations from Plan

None - plan executed exactly as written. (ruff format reflowed the new test file once before its commit; no behavior change.)

## Authentication Gates

None.

## Known Stubs

None.

## Threat Flags

None. T-10-20, T-10-21 and T-10-35 are mitigated as planned; no new network endpoint, auth path or secret was added.

## Issues Encountered

None. The pins take effect on the next CI run on GitHub; the new workflow was not dispatched or pushed here.

## Next Phase Readiness

Ready for the next plan of phase 10.

## Self-Check: PASSED

- python/tests/test_workflow_pins.py, .github/workflows/ci.yml, .github/workflows/live-eval.yml, .gitignore: present.
- Commits b17f997 and 21f93b7 are ancestors of HEAD.
