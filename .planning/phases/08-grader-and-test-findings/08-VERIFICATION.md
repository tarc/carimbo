---
phase: 08-grader-and-test-findings
verified: 2026-12-11T13:30:00Z
status: human_needed
score: 5/5 must-haves verified
covered_files:
  - .planning/phases/08-grader-and-test-findings/08-01-PLAN.md
  - .planning/phases/08-grader-and-test-findings/08-01-SUMMARY.md
  - .planning/phases/08-grader-and-test-findings/08-02-PLAN.md
  - .planning/phases/08-grader-and-test-findings/08-02-SUMMARY.md
  - .planning/phases/08-grader-and-test-findings/08-03-PLAN.md
  - .planning/phases/08-grader-and-test-findings/08-03-SUMMARY.md
  - .planning/phases/08-grader-and-test-findings/08-04-PLAN.md
  - .planning/phases/08-grader-and-test-findings/08-04-SUMMARY.md
  - .planning/phases/08-grader-and-test-findings/08-05-PLAN.md
  - .planning/phases/08-grader-and-test-findings/08-05-SUMMARY.md
  - .planning/phases/08-grader-and-test-findings/08-06-PLAN.md
  - .planning/phases/08-grader-and-test-findings/08-06-SUMMARY.md
  - .planning/phases/08-grader-and-test-findings/08-07-PLAN.md
  - .planning/phases/08-grader-and-test-findings/08-07-SUMMARY.md
  - .planning/phases/08-grader-and-test-findings/08-08-PLAN.md
  - .planning/phases/08-grader-and-test-findings/08-08-SUMMARY.md
  - .planning/phases/08-grader-and-test-findings/08-09-PLAN.md
  - .planning/phases/08-grader-and-test-findings/08-09-SUMMARY.md
  - docs/DECISIONS.md
  - dotnet/src/Carimbo.Api/Program.cs
  - dotnet/src/Carimbo.Domain/Wire.cs
  - dotnet/tests/Carimbo.Api.Tests/EvalEndpointTests.cs
  - dotnet/tests/Carimbo.Domain.Tests/DomainTests.cs
  - dotnet/tests/Carimbo.Extraction.Tests/ExtractorTests.cs
  - dotnet/tests/Carimbo.Extraction.Tests/RepairLoopTests.cs
  - dotnet/tests/Carimbo.Validation.Tests/NeverThrowsTests.cs
  - justfile
  - python/pyproject.toml
  - python/src/carimbo_evals/grader.py
  - python/tests/test_danfe_labels.py
  - python/tests/test_dataset_text_equals_xml.py
  - python/tests/test_e2e_fake.py
  - python/tests/test_grader.py
  - python/tests/test_repo_layout.py
  - python/uv.lock
covered_digest: "v4:sha256:e9c28a6560fe5d407ae0858bc675e610130c92bffe45c9db7cdeea9253cbdb55"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 5/5
  gaps_closed: []
  gaps_remaining: []
  regressions: []
human_verification:
  - test: "Read README.md `### Grader and test findings (Phase 8)` (lines 105-114) and the Phase 8 verification bullet under `### Verification and UAT` (line 368), harvested from the 08-09 Task 2 human-check."
    expected: "The prose claims no agreement with .NET beyond what the tests pin, states the remaining oversized-amount difference, cites the regrade figures as recorded in 08-07-SUMMARY.md, states the printed-text claim as 08-03's D-07 outcome allows, and the ledger counts match the four ledgers."
    why_human: "Accuracy of narrative claims against the evidence; no test reads the prose. Verifier pre-read below found no discrepancy, so this is a confirmation, not a known defect."
---

# Phase 8: Grader and test findings Verification Report

**Phase Goal:** As a reviewer, I want the offline grader to reject what the .NET extractor rejects, and every guard test to fail when what it guards breaks or to claim no more than it checks, so that a green `just check` means what it says.
**Verified:** 2026-12-11
**Status:** human_needed (all five success criteria verified; the only open item is the harvested end-of-phase README prose check, which no prior report recorded as resolved by a human)
**Re-verification:** Yes. The previous report (2026-12-10, `passed` 5/5) went stale after the round 2 fixes 536b9fc (IN-05), 9d1e4bc (IN-06), 0c13d09 (IN-07), 4dbcf89 and fad8356 (WR-03, README), 8a0055a (.NET int32 pin test) and the round 3 fix 4556157 (IN-08). Every truth was re-checked at HEAD 6a8c658 and the covered-input fingerprint was recomputed with the CLI.

## Goal Achievement

### Observable Truths (ROADMAP success criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | The grader marks a trailing-newline access key / CNPJ and `2026-02-30` schema-invalid as .NET does; a grader test pins each; the e2e comment claims agreement only where it holds; `replay-gate` and `replay-all` still match, no published score moves | VERIFIED | `grader.py` builds `_StrictValidator` (`validators.extend` with the full-match `_full_match_pattern`, and an `integer` type redefined to `_is_wire_int`: an int, not a bool, in the int32 range via `_in_int32`) with `FormatChecker()`; `_schema_grades` parses with `_reject_duplicate_keys` as `object_pairs_hook` and, after the IN-06 fix, sets `pydantic_valid = _in_int32(invoice.number) and _in_int32(invoice.series)`. `test_grader.py` pins each rule. **Mutation checks by me at HEAD:** (a) replacing the pydantic int32 bound with `pydantic_valid = True` failed 5 tests (`..._integer_beyond_int32_..._under_both_checks[2147483648 / 99999999999 / -2147483649]`, `..._series_beyond_int32_...[2147483648 / -2147483649]`); (b) removing the pattern keyword (`{"pattern": ...}` replaced by `{}`) failed the trailing-newline access key and CNPJ tests. Each time the file was restored from a backup and `git status` was clean. So the new IN-06 code is guarded and the round 1 tests still bite. **Re-run at HEAD:** `just replay-gate` prints `gate: declared exclusions: 0` and `gate: OK: 20 cases equal gate-baseline-1`; `just replay-all` prints `replay-all: 8 run(s), 0 did not match`; the D-02 regrade driver prints `regrade: runs=14 cases=682 published_diff=3` (my run had no `--old-src`, so `old_diff=n/a`; exit 1 for the 3 accepted rows). **D-02 evidence, copied from the orchestrator's run with the post-IN-06 grader against the merge-base worktree:** `regrade: runs=14 cases=682 published_diff=3 old_diff=0`. The 3 differing rows are `skeleton-20261008T001300Z` (published 3/3 schema-valid, regrade 0/3), which the pre-phase grader reproduces (`old_diff=0`); the user recorded `accept-preexisting` (D-03, D-69). `git diff --quiet v1.0 -- evals data schema python/src/carimbo_models` exits 0, and so do `PromptCatalog.cs` and `RepairFeedback.cs`. The e2e comment (IN-08 fix 4556157) names the oversized-amount difference separately from the int32 overflow, which the grader now rejects; D-69's 2026-12-10 amendment states the same and `just docs-check` prints `docs ok`. The .NET side the grader mirrors is pinned by 8a0055a: `An_invoice_number_or_series_outside_int32_is_a_json_error` and `..._at_the_int32_bounds_parses` (run by me: `dotnet test tests/Carimbo.Domain.Tests --filter-method "*int32*"`, 9 of 9 passed). |
| 2 | Dropping or renaming VALOR DO ICMS, BASE DE CÁLCULO DO ICMS or DESCONTO at its printed position fails the totals-label test, shown by a negative test | VERIFIED | `test_danfe_labels.py` walks the CÁLCULO DO IMPOSTO block in printed order, with negative tests over three fields x {drop, rename}. Unchanged by the round 2 and 3 fixes; passes in the 426-test guard run below. |
| 3 | The text-equals-XML test checks every graded string as the DANFE prints it, or narrows its claim; a narrowing needs a D-40 superseding note | VERIFIED | Extended, not narrowed (D-06): header fields, totals next to labels, each item on its own row, installments as the exact ordered tail, over 90 of 90 text cases, with negative tests. IN-05 (536b9fc) only reworded the fallback message of `_installment_problems`; it can still never produce a false pass. No DANFE departed from its XML, so D-07 did not fire and D-40 has no note (D-69 says so). |
| 4 | The compose loopback test fails on any port off loopback (short or long syntax, quoted or not, protocol suffix, interpolated host, IPv6) and on `network_mode: host`; passes on the committed `compose.yaml` | VERIFIED | `compose_exposure_problems` in `test_repo_layout.py` works on the `yaml.safe_load`ed document with the off-loopback form matrix, host-mode and loopback-positive cases; the committed file passes; `pyyaml==6.0.3` is a direct dev dependency. Unchanged since the previous report; passes in the guard run. |
| 5 | Phase 2 IN-01 to IN-08 each end fixed or won't-fix with a reason in `02-REVIEW-DISPOSITION.md`; `extract-003` and its SHA-256 pin unchanged | VERIFIED | `02-REVIEW-DISPOSITION.md` shows `open: 3`, `total: 15` with IN-01 to IN-08 settled (README line 377 agrees); `PromptCatalog.cs` and `RepairFeedback.cs` are byte-identical to `v1.0`. `Wire.cs`, `Program.cs` and the .NET extraction tests are unchanged since the previous verification; the only .NET edit since is the additive int32 pin test in `DomainTests.cs`. |

**Score:** 5/5 truths verified, 0 present-but-behavior-unverified.

### Required Artifacts

| Artifact | Status | Details |
|----------|--------|---------|
| `python/src/carimbo_evals/grader.py` | VERIFIED | strict validator, int32 integer type, int32 bound on the pydantic flag, duplicate-key hook; module docstring now lists the duplicate-key and int32 rules (IN-07); label `grader-003` kept |
| `python/tests/test_grader.py` | VERIFIED | mutation-proven twice at HEAD (see SC 1) |
| `python/tests/test_danfe_labels.py` | VERIFIED | positional totals walk plus negatives |
| `python/tests/test_dataset_text_equals_xml.py` | VERIFIED | per-row, per-label proof over 90 cases plus negatives |
| `python/tests/test_repo_layout.py` | VERIFIED | YAML-parsed exposure check plus form matrix |
| `python/tests/test_e2e_fake.py` | VERIFIED | comment states agreement only where it holds |
| `dotnet/tests/Carimbo.Domain.Tests/DomainTests.cs` | VERIFIED | int32 pin tests pass (9 of 9 by filter) |
| `dotnet/src/Carimbo.Domain/Wire.cs`, `dotnet/src/Carimbo.Api/Program.cs` | VERIFIED | unchanged since the previous verification |
| `docs/DECISIONS.md` D-69 | VERIFIED | includes the 2026-12-10 amendment, now saying both flags refuse the int32 overflow; `just docs-check` prints `docs ok` |
| `regrade-schema-flags.py` | VERIFIED | re-run keylessly at HEAD, reproduces `published_diff=3` |
| Ledgers 01 WR-06, 02 WR-01 + IN-01..08, 03 WR-03, 04 WR-02; `08-REVIEW-DISPOSITION.md` | VERIFIED | Phase 8 ledger `open: 0`, `total: 11`, all `fixed`; open counts 9, 3, 5, 10 match README line 114 |

### Key Link Verification

| From | To | Status | Details |
|------|----|--------|---------|
| `_schema_grades` | `_reject_duplicate_keys` | WIRED | `object_pairs_hook` at grader.py line 178 |
| `_schema_grades` | `_in_int32` (pydantic flag) | WIRED | line 185; mutation (a) fails 5 tests |
| `load_schema_validator` | `_StrictValidator` (pattern, integer type) + `FormatChecker` | WIRED | mutation (b) fails 2 tests |
| `test_compose_starts_a_pinned_loopback_trace_viewer` | `compose_exposure_problems` | WIRED | runs on the committed file |
| `justfile` docs-check, `AGENTS.md`, `README.md` ranges | D-69 | WIRED | `test_readme_drift.py` passes |

### Data-Flow Trace (Level 4)

Not applicable: grader and guard-test code, no rendered dynamic data.

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Guard tests | pytest `test_grader`, `test_danfe_labels`, `test_dataset_text_equals_xml`, `test_repo_layout`, `test_readme_drift`, `test_e2e_fake` | 426 passed | PASS |
| Guard fails when int32 bound removed | grader mutation (a) | 5 failed, 162 passed; restored | PASS |
| Guard fails when pattern rule removed | grader mutation (b) | 2 failed, 165 passed; restored | PASS |
| .NET int32 pin | `dotnet test tests/Carimbo.Domain.Tests --filter-method "*int32*"` | 9 of 9 passed | PASS |
| Replay gate | `just replay-gate` | `gate: OK: 20 cases equal gate-baseline-1`, 0 exclusions | PASS |
| Replay of every published run | `just replay-all` | `8 run(s), 0 did not match` | PASS |
| Regrade of published runs | `regrade-schema-flags.py` | `runs=14 cases=682 published_diff=3`; orchestrator with old source: `old_diff=0` | PASS (3 pre-existing, accepted D-03) |
| Docs | `just docs-check` | `docs ok` | PASS |
| Frozen evidence | `git diff --quiet v1.0 -- evals data schema python/src/carimbo_models` | exit 0 | PASS |

The orchestrator reported `just check` exit 0 on 4556157 plus docs (.NET 2461 succeeded, 0 failed; pytest 3823 passed, 40 deselected; e2e 40 passed). I did not re-run the full .NET suite. Since then only `.planning/` files changed (HEAD 6a8c658). `git status` is clean.

### Probe Execution

No `probe-*.sh` is declared by the phase. Not applicable.

### Requirements Coverage

| Requirement | Source Plans | Description | Status | Evidence |
|-------------|--------------|-------------|--------|----------|
| DEBT-01 | 08-01, 08-07, 08-08, 08-09 | grader rejects trailing newline and impossible date, test for each | SATISFIED | SC 1 |
| DEBT-02 | 08-02, 08-08, 08-09 | totals-label test fails when a label is dropped | SATISFIED | SC 2 |
| DEBT-03 | 08-03, 08-08, 08-09 | text-equals-XML proves every graded string (or narrows) | SATISFIED | SC 3 |
| DEBT-04 | 08-04, 08-08, 08-09 | compose test covers every port form and `network_mode: host` | SATISFIED | SC 4 |
| DEBT-13 | 08-01, 08-02, 08-05, 08-06, 08-08, 08-09 | Phase 2 IN-01 to IN-08 fixed or closed with reason | SATISFIED | SC 5 |

All five IDs appear in REQUIREMENTS.md (lines 14-17 and 35), are marked `[x]`, and are `Complete` in the traceability table (lines 93-96 and 105). No other requirement maps to Phase 8, so none is orphaned.

### Anti-Patterns Found

No `TBD`, `FIXME` or `XXX` in `grader.py`, `test_grader.py`, `test_e2e_fake.py`, `test_dataset_text_equals_xml.py` or `DomainTests.cs`. No stub patterns apply.

### Prohibition (08-09, judgment tier): no README figure or agreement with .NET that D-69, the summaries and the tests do not show

Non-authoritative verdict: not violated. README line 109 lists the rules the grader now enforces (trailing newline, `2026-02-30`, repeated key, integral float, 32-bit range), all pinned by `test_grader.py`; line 110 copies the regrade line verbatim from 08-07-SUMMARY.md; line 112 says no published score moved, which I re-confirmed; line 114 gives ledger open counts 9, 3, 5, 10, equal to the four ledgers' `open:` fields; line 381 states the one remaining difference (an amount beyond `decimal`), consistent with D-69 and the e2e comment. The Status row (README line 21) reads `Complete (2026-12-10)`, matching the ROADMAP, and the verification bullet (line 368) links this report, states 0 critical, 3 warnings and 8 info over three rounds (11 total, all fixed, matching `08-REVIEW-DISPOSITION.md` `open: 0`, `total: 11`), 22 Nyquist tasks with no gaps and 23 closed threats. `test_readme_drift.py` passes. Spend is US$0, as no model was called. The stale WR-03 wording of the previous report is gone.

### Human Verification Required

#### 1. README Phase 8 narrative accuracy (08-09 Task 2 human-check, end-of-phase harvest)

**Test:** Read README.md `### Grader and test findings (Phase 8)` (lines 105-114) and the Phase 8 bullet under `### Verification and UAT` (line 368).
**Expected:** The prose claims no agreement with .NET beyond what the tests pin, states the remaining oversized-amount difference, cites the regrade figures as recorded in 08-07-SUMMARY.md, states the printed-text claim as 08-03's D-07 outcome allows, and the ledger counts match the four ledgers.
**Why human:** Accuracy of narrative claims against the evidence; no test reads the prose. My pre-read found every figure traceable and no discrepancy, so I expect confirmation. The previous report did not record a human resolution of this item, so it is raised here rather than silently absorbed.

## Gaps Summary

No gap blocks the phase goal. All five ROADMAP success criteria and all five requirement IDs are met in the code. I confirmed at HEAD that the guard tests fail when the grader rules they guard are removed, including the new pydantic int32 bound from the round 2 fix. The three review rounds (0 critical, 3 warnings, 8 info) are all fixed and the gate, `replay-all`, the regrade (`published_diff=3`, all three the accepted pre-existing Phase 1 rows) and the 426 guard tests hold. The only outstanding step is the human confirmation of the README narrative above before `/gsd-ship`.

---

_Verified: 2026-12-11_
_Verifier: Claude (gsd-verifier)_
