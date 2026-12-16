---
phase: 10-pipeline-findings
reviewed: 2026-12-16T00:00:00Z
depth: standard
files_reviewed: 4
files_reviewed_list:
  - README.md
  - dotnet/tests/Carimbo.Llm.Tests/AnthropicGatewayTests.cs
  - python/src/carimbo_evals/cli.py
  - python/tests/test_runner.py
findings:
  critical: 0
  warning: 0
  info: 0
  total: 0
  necessity: 0
status: clean
---

# Phase 10: Code Review Report

**Reviewed:** 2026-12-16
**Depth:** standard
**Files Reviewed:** 4
**Status:** clean

## Summary

Incremental re-review of the three fix commits since 047d25e: 4b1a743 (IN-04), edc20e7 (IN-05 and the overshoot wording) and 36e317f (IN-03). I read the changed hunks and the code they describe.

- **IN-04, `python/tests/test_runner.py:2323`.** The new test calls `discover_decision_cases(DECISION_DIR)` and asserts `runner.DECISION_SPEC.cases_dir(cases) == "data/decision"`. `DECISION_DIR` is `REPO_ROOT / "data" / "decision"` (`paths.py:19`), and the spec lambda (`runner.py:340`) uses `recorded_dir(cases[0].case_path.parent.parent)`. The assertion therefore exercises the real code path and mirrors the existing extraction test next to it. Imports are used and in order.
- **IN-05, `AnthropicGatewayTests.cs:634-690`.** The positive theory is fed from `NeverSentErrors`, the negative theory from `Enum.GetValues<HttpRequestError>().Except(NeverSentErrors)`. The four values match the `when` filter in `AnthropicLlmGateway.cs:652-655`. Every other enum member is asserted `MaybeSent` and not provably unbilled. The removed `ResponseEnded` `[Fact]` was an exact duplicate of a case in the negative theory, which now covers it. The comment accurately describes both directions. One thing to know, not a defect: a future runtime that adds a member of the connecting kind will fail the negative theory. That is the intent (it forces a deliberate classification), and the SDK is pinned by `global.json`.
- **Overshoot wording, `cli.py:240` and `cli.py:978`, and README Reserve bullet.** The new phrase "in-flight requests can overshoot it by at most concurrency times the largest case cost" matches the existing `run_cases` docstring (`runner.py:674`). The dispatch check at `runner.py:857` counts only recorded plus assumed spend plus one bound, not the cases already in flight, so the statement is consistent with the code. Both `run` and `decisions` help texts are changed identically.
- **IN-03, README Phase 10 bullet.** The counts (2 warnings, 5 info, 7 total) agree with round 1 (2 WR, 2 IN) plus round 2 (3 IN). It cites only committed files: `10-REVIEW.md`, `10-REVIEW-FIX.md`, `10-REVIEW-DISPOSITION.md` and commit `00cb82f`, which exists. The "4 of the other 8" figure for the old negative theory fits the old list (`Unknown`, `ResponseEnded`, `InvalidResponse`, `HttpProtocolError`) against the 12-member enum.

I found no bugs, security problems, rule violations (English, no key values, README cites committed files only) or unnecessary code in the changed hunks.

All reviewed files meet quality standards. No issues found.

---

_Reviewed: 2026-12-16_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
