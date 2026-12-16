---
phase: 10-pipeline-findings
reviewed: 2026-12-16T00:00:00Z
depth: standard
files_reviewed: 7
files_reviewed_list:
  - .github/workflows/ci.yml
  - README.md
  - dotnet/tests/Carimbo.Llm.Tests/AnthropicGatewayTests.cs
  - python/src/carimbo_evals/cli.py
  - python/src/carimbo_evals/paths.py
  - python/src/carimbo_evals/runner.py
  - python/tests/test_runner.py
findings:
  critical: 0
  warning: 0
  info: 3
  total: 3
status: issues_found
---

# Phase 10: Code Review Report (round 2, incremental)

**Reviewed:** 2026-12-16T00:00:00Z
**Depth:** standard
**Files Reviewed:** 7
**Status:** issues_found

## Summary

Incremental re-review of the four fix commits since `fa33a83` (6432162 WR-01, d92317a WR-02, 0ea7822 IN-01, e4ac06d IN-02) and the README update 5c6977d. All four fixes do what they claim and I found no defect in them.

- WR-01: `recorded_dir` is only consumed at `runner.py:787` to fill the informational `cases_dir` field of `run.json`. Nothing reads that field back (no grader, resume or replay path), so moving from an absolute to a repo-relative form cannot break a consumer. It matches the form already in the published runs (`data/dataset`, `data/decision`). The outside-the-repo fallback and its test are correct.
- WR-02: all three jobs in `ci.yml` now carry `timeout-minutes: 30`. Recent CI runs on this repo finish in 5 to 6 minutes, so the bound is generous and cannot cut a healthy run.
- IN-01: the claim in the `--max-cost-usd` help and the README Reserve bullet matches `run_cases` (`runner.py:857`: dispatch checks `spent + assumed + bound()` on the running total, and `assumed_usd` is recomputed at close by `tally_records`).
- IN-02: the new theory cases match the handler's four-value filter at `AnthropicLlmGateway.cs:650-655`, and the refused-then-timeout test holds whatever the retry count, because the handler repeats its last step and the assertions do not fix the attempt number.

Three info items remain. None changes behaviour.

## Info

### IN-03: README cites `10-REVIEW.md` counts that this review round replaces

**File:** `README.md:396`
**Issue:** The Phase 10 verification bullet says the code review (`10-REVIEW.md`) "found 0 critical issues, 2 warnings and 2 info findings". `10-REVIEW.md` is overwritten each round, and this round reports 0 critical, 0 warnings and 3 info findings, so the linked file no longer says what the bullet says. `python/tests/test_readme_drift.py` will not catch it, because it checks links, not counts. Phases 8 and 9 avoided this by writing "over N rounds" with a per-round breakdown.
**Fix:** Reword the bullet to name rounds: round 1 found 2 warnings and 2 info findings, all 4 fixed; round 2 found 3 info findings (IN-03 to IN-05), with their disposition. Update the disposition count and `open` to match once the ledger has the new rows.

### IN-04: The decision spec's repo-relative `cases_dir` has no test

**File:** `python/tests/test_runner.py:2314-2325` (covers `runner.py:340`)
**Issue:** WR-01 changed two lambdas, `EXTRACTION_SPEC.cases_dir` and `DECISION_SPEC.cases_dir`. The new tests exercise only the extraction one, plus `recorded_dir` itself. `DECISION_SPEC` computes `case_path.parent.parent`, a different path shape, and nothing pins that it records `data/decision`. The only existing decision assertion (`test_decision_runner.py:327`) uses a `tmp_path` outside the repo.
**Fix:** Add a test in the same style, for example:

```python
def test_default_decision_directory_is_recorded_relative_to_the_repository_root() -> None:
    cases = discover_decision_cases(DECISION_DIR)

    assert runner.DECISION_SPEC.cases_dir(cases) == "data/decision"
```

### IN-05: The new gateway theory overstates what it pins, and one case duplicates an existing test

**File:** `dotnet/tests/Carimbo.Llm.Tests/AnthropicGatewayTests.cs:648-686`
**Issue:** The comment says "exactly these four HttpRequestError values" are never-sent and that "both directions are pinned". The negative theory lists 4 of the other 8 enum members (`Unknown`, `ResponseEnded`, `InvalidResponse`, `HttpProtocolError`). `UserAuthenticationError`, `ExtendedConnectNotSupported`, `VersionNegotiationError` and `ConfigurationLimitExceeded` are not covered, so a regression that added one of them to the handler's list would pass. `ResponseEnded` is also already asserted by `A_response_that_ends_early_is_not_provably_unbilled` (line 616), and `ConnectionError` by the `Refused()` tests. Separately, the cap note added in 0ea7822 does not mention the in-flight overshoot that `run_cases` documents (`concurrency * largest case cost`), which also lets `spent_usd` alone pass the cap with a null `stopped_reason`; the help text and README name only `assumed_usd`.
**Fix:** Make the negative theory exhaustive, for example `Enum.GetValues<HttpRequestError>().Except([NameResolutionError, ConnectionError, SecureConnectionError, ProxyTunnelError])` through a `MemberData` source, and drop the now-redundant `ResponseEnded` fact. Optionally add "in-flight requests can also overshoot it" to the `--max-cost-usd` help and the README sentence.

---

_Reviewed: 2026-12-16T00:00:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
