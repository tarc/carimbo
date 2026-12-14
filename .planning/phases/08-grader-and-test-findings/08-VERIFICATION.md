---
phase: 08-grader-and-test-findings
verified: 2026-12-14T12:00:00Z
status: passed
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
  - .planning/phases/08-grader-and-test-findings/08-10-PLAN.md
  - .planning/phases/08-grader-and-test-findings/08-10-SUMMARY.md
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
covered_digest: "v4:sha256:aa9fcb1f293eff834dd6b0c22da26da9c5f1716f5dbc856e8fcb2ea1ed6746e4"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 5/5
  gaps_closed: []
  gaps_remaining: []
  regressions: []
---

# Phase 8: Grader and test findings Verification Report

**Phase Goal:** As a reviewer, I want the offline grader to reject what the .NET extractor rejects, and every guard test to fail when what it guards breaks or to claim no more than it checks, so that a green `just check` means what it says.
**Verified:** 2026-12-14
**Status:** passed. All five ROADMAP success criteria and all five requirement IDs hold on the current tree (HEAD dbf430a, branch `gsd/phase-09-generator-findings`). `08-UAT.md` is complete (3 tests: 2 pass, 1 issue G-08-1, closed by plan 08-10 and re-tested pass), so no human item is open.
**Re-verification:** Yes. The previous report went `stale` because three of its covered files changed in Phase 9 commits. This run re-checks every truth on the current tree and regenerates the fingerprint. The code-review gate was skipped by the user's decision (Phase 9's own review covered the only commits in scope; `09-REVIEW-DISPOSITION.md` open 0).

## What changed since the previous report

`git diff 3f43e1d HEAD` (the HEAD the previous report was written at) over the covered files shows exactly three changed, all from Phase 9:

| File | Phase 9 commit | Change | Effect on Phase 8 |
|------|----------------|--------|-------------------|
| `docs/DECISIONS.md` | 0557067 (plan 09-05), 392bd76 | 32 lines added (D-70, a new `## D-70` section); 0 lines removed; D-69 (line 1591) and every earlier record untouched | None. D-69 is byte-identical. D-70 refines D-40 and D-41 (generator), not D-69, and does not contradict the D-69 statement of the remaining oversized-amount difference. |
| `justfile` | 0557067 | `docs-check` range text and loop extended from `D-69` to `D-70` (4 lines, 2 changed) | None. The gate now also requires `## D-70`; it still requires `## D-69` and every earlier id. `just docs-check` prints `docs ok`. |
| `python/tests/test_danfe_labels.py` | 0e3500e (plan 09-02) | One assertion added at line 294, `assert " - " not in recipient`, in the receipt-stub test | None, strengthens only. It adds a check on the recipient-name fixture; no Phase 8 totals-label test, negative test or helper was changed or relaxed. |

No change in `grader.py`, `test_grader.py`, `test_dataset_text_equals_xml.py`, `test_repo_layout.py`, `test_e2e_fake.py`, the .NET sources and tests, `pyproject.toml`, `uv.lock` or `compose.yaml` between 3f43e1d and HEAD (`git diff --stat` empty for them). The working tree is clean.

## Goal Achievement

### Observable Truths (ROADMAP success criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | The grader marks a trailing-newline access key / CNPJ and `2026-02-30` schema-invalid as .NET does; a grader test pins each; the e2e comment claims agreement only where it holds; `replay-gate` and `replay-all` still match, no published score moves | VERIFIED | `grader.py` unchanged since the last report and still wires `_full_match_pattern` (line 126, registered line 150), an int32-limited `integer` type (lines 133 and 144), `_reject_duplicate_keys` as the `object_pairs_hook` (lines 162 and 178) and `pydantic_valid = _in_int32(invoice.number) and _in_int32(invoice.series)` (line 185). `test_grader.py` (unchanged) passes. This run did not repeat the mutation check on `grader.py` (editing a source file is outside this run's constraints); it carries over from the previous report (replacing line 185 with `True` failed 5 tests), and the file is byte-identical to the one that was mutated. `just replay-gate`: `gate: declared exclusions: 0`, `gate: OK: 20 cases equal gate-baseline-1`. `just replay-all`: `replay-all: 8 run(s), 0 did not match`. `git diff --quiet v1.0 -- data/dataset evals schema python/src/carimbo_models dotnet/src/Carimbo.Extraction/PromptCatalog.cs dotnet/src/Carimbo.Extraction/RepairFeedback.cs` exits 0, so no published score or fixture moved and `extract-003` is untouched. The one known remaining difference (an amount beyond the .NET `decimal` range) is still stated in D-69 and the e2e comment. |
| 2 | Dropping or renaming VALOR DO ICMS, BASE DE CALCULO DO ICMS or DESCONTO at its printed position fails the totals-label test, shown by a negative test | VERIFIED | `test_danfe_labels.py` still holds `test_every_totals_label_is_printed`, `test_the_totals_walk_fails_when_a_label_is_dropped_or_renamed` (line 210), `test_the_totals_walk_checks_each_value`, `test_the_totals_walk_reports_a_missing_block` and `test_the_label_table_equals_the_extract_003_prompt_pairs`; none was edited by Phase 9 (the only diff is the added line 294 elsewhere). All pass. |
| 3 | The text-equals-XML test checks every graded string as the DANFE prints it, or narrows its claim with a D-40 superseding note | VERIFIED | `test_dataset_text_equals_xml.py` unchanged and passing; the claim was extended, not narrowed (D-06), D-07 did not fire (D-69 says so). The Phase 9 record D-70 refines D-40 on the recipient-name rule and does not weaken this claim. |
| 4 | The compose loopback test fails on any port off loopback (short or long syntax, quoted or not, protocol suffix, interpolated host, IPv6) and on `network_mode: host`; passes on the committed `compose.yaml` | VERIFIED | `compose_exposure_problems` (`test_repo_layout.py` line 528) still checks `network_mode: host` (lines 547-548) with a negative test `test_compose_exposure_fails_on_host_network_mode` (line 853) alongside the port form matrix; file and `compose.yaml` unchanged since 3f43e1d; passes. |
| 5 | Phase 2 IN-01 to IN-08 each end fixed or won't-fix with a reason in `02-REVIEW-DISPOSITION.md`; `extract-003` and its SHA-256 pin unchanged | VERIFIED | Ledger state unchanged by Phase 9 for these items (Phase 9 settles the other Phase 2/4 findings in its own ledger); `PromptCatalog.cs` and `RepairFeedback.cs` equal `v1.0` (frozen-path diff exit 0). |

**Score:** 5/5 truths verified, 0 present-but-behavior-unverified.

### Gap closure G-08-1 (plan 08-10)

Closed and re-tested in `08-UAT.md` (test 2 pass, test 3 pass). README on the current tree: line 7 reads that Phase 8 is complete (2026-12-11), the `- Phase 8:` bullet (line 381) links this report and says verification passed 5/5 with DEBT-01 to DEBT-04 and DEBT-13 accounted for; the Not measured yet bullet still states the oversized-amount difference. `test_readme_drift.py` passes in the guard run below.

### Required Artifacts

| Artifact | Status | Details |
|----------|--------|---------|
| `python/src/carimbo_evals/grader.py` | VERIFIED | strict validator, int32 integer type, int32 flag, duplicate-key hook present; unchanged since previous report |
| `python/tests/test_grader.py`, `test_danfe_labels.py`, `test_dataset_text_equals_xml.py`, `test_repo_layout.py`, `test_e2e_fake.py` | VERIFIED | 419 passed, 7 deselected, with `test_readme_drift.py`, in one run |
| `dotnet/src/Carimbo.Domain/Wire.cs`, `dotnet/src/Carimbo.Api/Program.cs` and the .NET tests | VERIFIED | unchanged since 3f43e1d; the orchestrator's `just check` at HEAD passed every .NET assembly (cited, not re-run) |
| `docs/DECISIONS.md` D-69 | VERIFIED | present at line 1591, no removed or altered lines in the Phase 9 diff |
| `justfile` `docs-check` | VERIFIED | requires D-18 to D-70; `docs ok` |
| `python/pyproject.toml`, `python/uv.lock` | VERIFIED | unchanged, `pyyaml` pinned |

### Key Link Verification

| From | To | Status | Details |
|------|----|--------|---------|
| `_schema_grades` | `_reject_duplicate_keys`, `_in_int32` | WIRED | grader.py lines 178 and 185 |
| `load_schema_validator` | strict pattern and integer rules | WIRED | grader.py lines 144 and 150 |
| `test_compose_starts_a_pinned_loopback_trace_viewer` | `compose_exposure_problems` | WIRED | unchanged, passes on committed `compose.yaml` |
| README Status row | ROADMAP progress row | WIRED | `test_readme_drift.py` passes |
| `just docs-check` | `## D-69` heading | WIRED | loop in `justfile` line 80 still lists D-69 (and now D-70) |

### Data-Flow Trace (Level 4)

Not applicable: grader, guard-test and documentation changes, no rendered dynamic data.

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Guard tests | pytest `test_grader`, `test_danfe_labels`, `test_dataset_text_equals_xml`, `test_repo_layout`, `test_readme_drift`, `test_e2e_fake` | 419 passed, 7 deselected | PASS |
| Replay gate | `just replay-gate` | `gate: OK: 20 cases equal gate-baseline-1`, 0 exclusions | PASS |
| Replay of every published run | `just replay-all` | `8 run(s), 0 did not match` | PASS |
| Docs gate | `just docs-check` | `docs ok` | PASS |
| Frozen evidence | `git diff --quiet v1.0 -- data/dataset evals schema python/src/carimbo_models PromptCatalog.cs RepairFeedback.cs` | exit 0 | PASS |
| Phase 9 edits leave Phase 8 guards intact | `git diff 3f43e1d HEAD` over the covered files | only D-70 added, docs-check range extended, one assertion added | PASS |
| Whole gate | orchestrator: `devenv shell -- just check` at HEAD dbf430a | exit 0 (dotnet build, format and tests, ruff, pyright, pytest incl. e2e, schema, datagen, dataset and decision-cases checks, `docs ok`, `secrets ok`); not re-run by me | PASS (cited) |

### Probe Execution

No `probe-*.sh` is declared by the phase. Not applicable.

### Requirements Coverage

| Requirement | Source Plans | Description | Status | Evidence |
|-------------|--------------|-------------|--------|----------|
| DEBT-01 | 08-01, 08-07, 08-08, 08-09, 08-10 | grader rejects trailing newline and impossible date, test for each | SATISFIED | SC 1 |
| DEBT-02 | 08-02, 08-08, 08-09 | totals-label test fails when a label is dropped | SATISFIED | SC 2 |
| DEBT-03 | 08-03, 08-08, 08-09 | text-equals-XML proves every graded string (or narrows) | SATISFIED | SC 3 |
| DEBT-04 | 08-04, 08-08, 08-09 | compose test covers every port form and `network_mode: host` | SATISFIED | SC 4 |
| DEBT-13 | 08-01, 08-02, 08-05, 08-06, 08-08, 08-09 | Phase 2 IN-01 to IN-08 fixed or closed with reason | SATISFIED | SC 5 |

All five IDs appear in `.planning/REQUIREMENTS.md` (lines 14-17 and 35), marked `[x]`, and `Complete` in the traceability table (lines 93-96 and 105). No other requirement maps to Phase 8, so none is orphaned.

### Anti-Patterns Found

None. The three Phase 9 edits to covered files add a decision record, a range extension and one assertion; none introduces a TBD, FIXME or XXX marker.

### Human Verification Required

None open. `08-UAT.md` is complete: test 1 (issue G-08-1, minor) was fixed by plan 08-10; tests 2 and 3 re-read the prose and pass.

## Gaps Summary

No gaps. The phase goal holds on the current tree: the grader rejects what the .NET extractor rejects (with the one oversized-amount difference stated in D-69), the guard tests still fail when what they guard breaks or claim no more than they check, and a green `just check` at HEAD dbf430a means what it says. The three Phase 9 edits to covered files do not affect any Phase 8 truth.

---

_Verified: 2026-12-14_
_Verifier: Claude (gsd-verifier)_
