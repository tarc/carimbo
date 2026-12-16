---
phase: 10-pipeline-findings
fixed_at: 2026-12-16T00:00:00Z
review_path: .planning/phases/10-pipeline-findings/10-REVIEW.md
iteration: 1
findings_in_scope: 3
fixed: 3
skipped: 0
status: all_fixed
---

# Phase 10: Code Review Fix Report

**Fixed at:** 2026-12-16
**Source review:** .planning/phases/10-pipeline-findings/10-REVIEW.md
**Iteration:** 1

**Summary:**
- Findings in scope: 3
- Fixed: 3
- Skipped: 0

This report covers review round 2 only. The round-1 report (WR-01, WR-02, IN-01, IN-02) is in commit `00cb82f`.

Verification ran in the isolated review-fix worktree, after all three fixes: `just py-check` passed (ruff check and format, pyright 0 errors, pytest 3993 passed, 1 skipped, 42 deselected, with the existing dataset size-budget warning) and `just dotnet-check` passed (build with warnings as errors, format check, 2565 tests, 0 failed). The worktree was fast-forwarded into the phase branch and removed.

## Fixed Issues

### IN-03: README cites `10-REVIEW.md` counts that this review round replaces

**Files modified:** `README.md`
**Commit:** 36e317f
**Applied fix:** The Phase 10 Verification and UAT bullet now says the code review found 0 critical issues, 2 warnings and 5 info findings over two rounds, all 7 fixed. It keeps the round-1 descriptions of WR-01, WR-02, IN-01 and IN-02 and cites the round-1 fix report by commit `00cb82f`. It adds a round-2 breakdown of IN-03, IN-04 and IN-05, and states that `10-REVIEW-FIX.md` reports round 2 only. The `open 0` claim stays, since all three findings are fixed. `test_readme_drift.py` passes inside `just py-check`.

### IN-04: The decision spec's repo-relative `cases_dir` has no test

**Files modified:** `python/tests/test_runner.py`
**Commit:** 4b1a743
**Applied fix:** Added `test_default_decision_directory_is_recorded_relative_to_the_repository_root` next to the extraction equivalent. It calls `discover_decision_cases(DECISION_DIR)` and asserts `runner.DECISION_SPEC.cases_dir(cases) == "data/decision"`. `DECISION_DIR` comes from `carimbo_evals.paths` (added to the existing import) and `discover_decision_cases` from `carimbo_evals.runner`, the names `test_decision_runner.py` already uses.

### IN-05: The new gateway theory overstates what it pins, and one case duplicates an existing test

**Files modified:** `dotnet/tests/Carimbo.Llm.Tests/AnthropicGatewayTests.cs`, `python/src/carimbo_evals/cli.py`, `README.md`
**Commit:** edc20e7
**Applied fix:** Both theories now take their values through `MemberData`. The never-sent theory reads a single `NeverSentErrors` array of the four values. The negative theory reads `Enum.GetValues<HttpRequestError>().Except(NeverSentErrors)`, so it covers all 8 other enum members (the theory ran 8 cases). The `A_response_that_ends_early_is_not_provably_unbilled` fact was removed, because the theory runs `ResponseEnded` with the same assertions (1 HTTP attempt, `MaybeSent`, not provably unbilled). The comment now states only what is pinned. The `--max-cost-usd` help of `run` and `decisions` in `cli.py` and the README Reserve bullet now say that in-flight requests can overshoot the cap by at most `concurrency` times the largest case cost, as `run_cases` documents. Not made: the `ConnectionError` coverage by the `Refused()` tests was left alone, because the review asked only for the `ResponseEnded` removal.

---

_Fixed: 2026-12-16_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 1_
