---
phase: 10-pipeline-findings
fixed_at: 2026-12-15T00:00:00Z
review_path: .planning/phases/10-pipeline-findings/10-REVIEW.md
iteration: 1
findings_in_scope: 4
fixed: 4
skipped: 0
status: all_fixed
---

# Phase 10: Code Review Fix Report

**Fixed at:** 2026-12-15
**Source review:** .planning/phases/10-pipeline-findings/10-REVIEW.md
**Iteration:** 1

**Summary:**
- Findings in scope: 4
- Fixed: 4
- Skipped: 0

WR-01 and WR-02 were fixed by an earlier pass (commits 6432162 and d92317a); IN-01 and IN-02 were fixed in a second pass (commits 0ea7822 and e4ac06d). All four commits were fast-forwarded onto `gsd/phase-10-pipeline-findings`.

Verification ran in isolated review-fix worktrees (`.claude/worktrees/rf-10-*`, since removed), not in the main checkout. For WR-01 and WR-02, `just py-check` passed (ruff, format, pyright 0 errors, 3992 passed, 1 skipped). For IN-01, `just py-check` passed again (3992 passed, 1 skipped, 42 deselected). For IN-02, `just dotnet-check` passed (build with warnings as errors, format verify, 2562 tests, 0 failed).

## Fixed Issues

### WR-01: Default case directories make `run.json` record an absolute machine path

**Files modified:** `python/src/carimbo_evals/paths.py`, `python/src/carimbo_evals/runner.py`, `python/tests/test_runner.py`
**Commit:** 6432162
**Applied fix:** Added `recorded_dir` to `paths.py`: it returns the path relative to `REPO_ROOT` as POSIX text, or `str(path)` when the directory lies outside the repository (so the existing `tmp_path / "decision"` test still holds). Both `RunSpec.cases_dir` lambdas in `runner.py` now use it. Two tests added: the default skeleton directory records `data/skeleton`, and a directory outside the repository is recorded as given. The `paths.py` docstring now states that the anchoring must not leak into recorded output.

### WR-02: `ci.yml` jobs have no `timeout-minutes`

**Files modified:** `.github/workflows/ci.yml`
**Commit:** d92317a
**Applied fix:** Added `timeout-minutes: 30` to the `dotnet`, `python` and `contract` jobs. Job names are unchanged (the main ruleset requires them). YAML parses; `test_workflow_pins.py` and `test_repo_layout.py` pass. The 30 minute bound is the review's example value, not sized from observed run times; adjust it once real CI durations are known.

### IN-01: Reported `spent_usd + assumed_usd` can exceed `max_cost_usd` with `stopped_reason` null

**Files modified:** `python/src/carimbo_evals/cli.py`, `README.md`
**Commit:** 0ea7822
**Applied fix:** Took the review's documentation option; no `run.json` or summary key was added, so published reports, fixtures and the replay gate are untouched. The `--max-cost-usd` help of both `run` and `decisions` now says dispatch checks the cap against the running total and that the `assumed_usd` reported at close is an upper bound that can exceed it without a cap stop. The README Reserve bullet gained one sentence stating the same: the cap is enforced on the running total at dispatch time, so `spent_usd` plus `assumed_usd` can exceed `--max-cost-usd` in a finished run whose `stopped_reason` is null.

### IN-02: The handler's pre-send classification is tested for `ConnectionError` only

**Files modified:** `dotnet/tests/Carimbo.Llm.Tests/AnthropicGatewayTests.cs`
**Commit:** e4ac06d
**Applied fix:** Test-only. Added a theory over `NameResolutionError`, `ConnectionError`, `SecureConnectionError` and `ProxyTunnelError` expecting `NotSent` and `ProvablyUnbilled` true, a negative theory over `Unknown`, `ResponseEnded`, `InvalidResponse` and `HttpProtocolError` expecting `MaybeSent` and `ProvablyUnbilled` false, and a refused-then-timeout sequence test asserting `ProvablyUnbilled` is false. All pass against the unchanged `AnthropicLlmGateway.cs`; no production code was touched.

---

_Fixed: 2026-12-15_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 1_
