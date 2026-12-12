---
phase: 08-grader-and-test-findings
plan: 07
subsystem: evals
tags: [regrade, schema-validity, replay-gate, d-02, d-03]
status: complete

requires:
  - phase: 08-01
    provides: the stricter offline grader being regraded against
provides:
  - "regrade-schema-flags.py, the committed D-02 driver the verifier re-runs"
  - "measured regrade of 14 published extraction runs (682 case rows) with the Phase 8 and the pre-phase grader"
  - "replay-gate and replay-all both pass on the Phase 8 pipeline"
affects: [08-08 (D-69 copies the Regrade and Replay gates figures), 08-VERIFICATION.md]

actuals:
  tokens: 6000
  tasks: 3
  commits: 3

plan_head_before: 269cf111e40d0e8df6a5443fe85a4a0968fdd98d
plan_head_after: 7c3c3f00e4987beb3fd45b039dcab7849d28edfa

tech-stack:
  added: []
  patterns:
    - "planning verification driver: standard library only, argument-list subprocess calls, scratch output only"

key-files:
  created:
    - .planning/phases/08-grader-and-test-findings/regrade-schema-flags.py
  modified: []

key-decisions:
  - "D-03 pause predicate held (published_diff=3, old_diff=0); the human replied accept-preexisting, so the 3 skeleton-20261008T001300Z differences are recorded as pre-existing, not Phase 8 changes (the executor chose nothing)"

requirements-completed: []  # DEBT-01 stays Pending: plans 08-08 and 08-09 also declare it and have no SUMMARY yet (requirements.ready-ids blocks it). DEBT-13 is not declared by this plan and stays open.

metrics:
  duration: "about 15 minutes of executor time, plus the wait for the D-03 reply"
  completed: 2026-12-09
---

# Phase 8 Plan 07: no published schema verdict moves, proven by a regrade of every published run

**The D-02 driver is committed and ran over all 14 published extraction runs: 13 match their committed summaries, and the 3 cases of skeleton-20261008T001300Z differ from the published verdict exactly as RESEARCH predicted, with the pre-phase grader reproducing the new flags (old_diff=0). Both replay gates pass. The human settled D-03 with `accept-preexisting`: the difference predates Phase 8.**

## Tasks

| Task | Name | Commit |
|------|------|--------|
| 1 (tracer) | the driver regrades one results run and one rebuilt report end to end | 01958fe |
| 2 | regrade all 14 published runs with both graders, then both replay gates | (evidence only; recorded here) |
| 3 | D-03 decision (checkpoint, blocking-human) | 7c3c3f0 |

## Tracer (Task 1)

Run: `devenv shell -- python3 -I .planning/phases/08-grader-and-test-findings/regrade-schema-flags.py --scratch "$S" --only skeleton-20261015T091111Z --only claude-haiku-5-5-dev-20261203t123038z`, no `--old-src`, exit 0.

```
regrade: skeleton-20261015T091111Z: cases=3 published_diff=0 old_diff=n/a
regrade: claude-haiku-5-5-dev-20261203t123038z: cases=54 published_diff=0 old_diff=n/a
regrade: runs=2 cases=57 published_diff=0 old_diff=n/a
```

## Regrade

Pre-phase commit (merge-base of HEAD and origin/main): `a33fae2ea6369f892508ff4a4adba172713ee713`. HEAD at the run: `01958fef42d8fcc90db82dcb5c194b1f759476e4`. Run started 2026-12-09T23:10:43Z. Command: `python3 -I .planning/phases/08-grader-and-test-findings/regrade-schema-flags.py --scratch "$S" --old-src "$S/old-tree/python/src"` inside `devenv shell`, with `$S/old-tree` a detached worktree of the merge-base (removed afterwards; `git worktree list` shows only the main tree). Exit 1 (a difference exists).

```
regrade: dev-split-20261106T001800Z: cases=51 published_diff=0 old_diff=0
regrade: dev-split-20261106T021526Z: cases=54 published_diff=0 old_diff=0
regrade: skeleton-20261008T001300Z: cases=3 published_diff=3 old_diff=0
    case-001 published=(True, True) new=(False, False) old=(False, False)
    case-002 published=(True, True) new=(False, False) old=(False, False)
    case-003 published=(True, True) new=(False, False) old=(False, False)
    schema_validity published={'jsonschema': {'correct': 3, 'n': 3}, 'pydantic': {'correct': 3, 'n': 3}} new={'jsonschema': {'correct': 0, 'n': 3}, 'pydantic': {'correct': 0, 'n': 3}}
regrade: skeleton-20261008T183505Z: cases=3 published_diff=0 old_diff=0
regrade: skeleton-20261008T183611Z: cases=3 published_diff=0 old_diff=0
regrade: skeleton-20261015T090949Z: cases=3 published_diff=0 old_diff=0
regrade: skeleton-20261015T091111Z: cases=3 published_diff=0 old_diff=0
regrade: claude-haiku-5-5-dev-20261129t032614z: cases=54 published_diff=0 old_diff=0
regrade: claude-haiku-5-5-dev-20261203t123038z: cases=54 published_diff=0 old_diff=0
regrade: claude-haiku-5-5-dev-repair0-20261203t174116z: cases=54 published_diff=0 old_diff=0
regrade: claude-haiku-5-5-test-20261129t163716z: cases=100 published_diff=0 old_diff=0
regrade: claude-haiku-5-5-test-20261203t151033z: cases=100 published_diff=0 old_diff=0
regrade: claude-sonnet-5-5-test-20261129t181259z: cases=100 published_diff=0 old_diff=0
regrade: claude-sonnet-5-5-test-20261203t153815z: cases=100 published_diff=0 old_diff=0
regrade: runs=14 cases=682 published_diff=3 old_diff=0
```

The full driver output was kept in the scratch directory `/tmp/tmp.Fw4VRgtOkf/regrade.txt` (scratch, not committed). The skeleton-20261008T001300Z summary is `summary_version` 1, `grader_version` grader-001, graded against the Phase 1 schema; the pre-phase grader already grades its 3 stored outputs 0 of 3 schema-valid, so the difference predates Phase 8.

## Replay gates

Run 2026-12-09, after the regrade, at HEAD 01958fe:

```
gate: declared exclusions: 0
gate: OK: 20 cases equal gate-baseline-1
replay-all: 8 run(s), 0 did not match
```

`just replay-gate` exit 0; `just replay-all` exit 0 (seven extraction reports and the decision report all `match`). `git diff --quiet v1.0 -- evals data/dataset` exits 0, `git status --porcelain` is clean after the runs, no .NET host process was left running, and no key was read (replays go through `_with-replay-api`, D-53).

## D-03 decision

The pause predicate held (final line `published_diff=3`, `old_diff=0`), so Task 3 was returned as a `checkpoint:decision` with `gate="blocking-human"`.

- **Human reply (verbatim):** `accept-preexisting`
- **Recorded at (UTC):** 2026-12-09T23:21:55Z
- **Option chosen:** accept-preexisting. It is allowed only when `old_diff` is 0 for every differing case, and it is: all three cases (case-001, case-002, case-003 of skeleton-20261008T001300Z) have old=(False, False), the same as new.
- **What is accepted:** the published summary of `evals/results/skeleton-20261008T001300Z` (`summary_version` 1, `grader_version` grader-001, graded against the Phase 1 schema) claims 3 of 3 schema-valid on both `jsonschema` and `pydantic`. No grader in this repository, the pre-phase one (merge-base a33fae2) included, reproduces that claim: both give 0 of 3. The difference therefore predates Phase 8; Phase 8 moved no published schema-valid flag.
- **What was not done:** nothing under `evals/`, `data/` or `evals/gate/` was changed, reverted, excluded or regenerated; the published file stays frozen and its unreproducibility is stated here, not fixed.
- **For plan 08-08 (D-69) and 08-VERIFICATION.md:** cite run `skeleton-20261008T001300Z`, the three cases above, published (True, True) against new and old (False, False), and that the pre-phase grader reproduces the regrade. The other 13 runs (679 case rows) regrade with `published_diff=0 old_diff=0`. Re-run the driver with `python3 -I .planning/phases/08-grader-and-test-findings/regrade-schema-flags.py --scratch "$(mktemp -d)" --old-src <worktree of the merge-base>/python/src` inside `devenv shell`.

## Deviations from Plan

None - plan executed as written. The driver needed no harness fix after the tracer run; one cosmetic tidy (scratch guard, an unused variable) was made before its first commit.

## Known Stubs

None.

## Threat Flags

None.

## Self-Check: PASSED

Commits 01958fe, 84f3ce0 and 7c3c3f0 are on the branch; `regrade-schema-flags.py` exists; `## Regrade`, `## Replay gates` and `## D-03 decision` are present.
