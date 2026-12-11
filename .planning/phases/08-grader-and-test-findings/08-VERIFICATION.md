---
phase: 08-grader-and-test-findings
verified: 2026-12-11T17:30:00Z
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
covered_digest: "v4:sha256:630452b5d3a278947727ac74b71bd555fef27cdb6446d6081df522b2026eecd7"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: human_needed
  previous_score: 5/5
  gaps_closed:
    - "G-08-1: README Phase 8 opening sentence claimed grader parity with .NET without naming the oversized-amount exception (plan 08-10, commit 9a89d90)"
  gaps_remaining: []
  regressions: []
human_verification:
  - test: "Re-test of UAT test 1 for G-08-1 (08-10 Task 2 human-check): read README.md `### Grader and test findings (Phase 8)` from its opening paragraph to the end of its bullets, then the first bullet of `### Not measured yet`."
    expected: "The opening sentence no longer claims parity without qualification. It claims agreement only for the inputs the first bullet lists, names the difference D-69 records (an amount beyond the .NET `decimal` range, schema-valid to the grader and `schema_invalid` in .NET) and points at the Not measured yet bullet, which still states it. The rest of the section reads as it did when UAT checked it, apart from the verification sentence that closes the opening paragraph."
    why_human: "The UAT issue was a judgement on prose accuracy against D-69; no test reads the prose."
  - test: "Read README.md `### Grader and test findings (Phase 8)` and the two updated review-state sentences under `### Verification and UAT` (08-09 Task 2 human-check, harvested; UAT test 1, which found G-08-1 and is now re-read after the fix)."
    expected: "The prose claims no agreement with .NET beyond what the tests pin, states the remaining oversized-amount difference, cites the regrade figures as recorded in 08-07-SUMMARY.md, states the printed-text claim as 08-03's D-07 outcome allows, and the ledger counts match the four ledgers."
    why_human: "Accuracy of narrative claims against the evidence; no test reads the prose."
---

# Phase 8: Grader and test findings Verification Report

**Phase Goal:** As a reviewer, I want the offline grader to reject what the .NET extractor rejects, and every guard test to fail when what it guards breaks or to claim no more than it checks, so that a green `just check` means what it says.
**Verified:** 2026-12-11
**Status:** human_needed. All five ROADMAP success criteria and all five requirement IDs are met in the code. The only open items are the two README prose checks, which no test reads: the G-08-1 re-test and the original 08-09 prose check it belongs to.
**Re-verification:** Yes, after gap-closure plan 08-10 (UAT gap G-08-1). The previous report predated plan 08-10 and its SUMMARY. This one is regenerated over the final 08-01 to 08-10 PLAN and SUMMARY files at HEAD 3f43e1d.

## Goal Achievement

### Observable Truths (ROADMAP success criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | The grader marks a trailing-newline access key / CNPJ and `2026-02-30` schema-invalid as .NET does; a grader test pins each; the e2e comment claims agreement only where it holds; `replay-gate` and `replay-all` still match, no published score moves | VERIFIED | `grader.py` has `_full_match_pattern` (line 126) wired through `validators.extend` (line 150), an `integer` type limited to int32 (line 144), `_reject_duplicate_keys` as `object_pairs_hook` (line 178) and `pydantic_valid = _in_int32(number) and _in_int32(series)` (line 185). **Mutation check by me at HEAD:** replacing line 185 with `pydantic_valid = True` failed 5 tests in `test_grader.py` (the int32 number and series cases); the file was restored from a backup and `git status` is clean. **Re-run at HEAD:** `just replay-gate` prints `gate: declared exclusions: 0` and `gate: OK: 20 cases equal gate-baseline-1`; `just replay-all` prints `replay-all: 8 run(s), 0 did not match`; `just docs-check` prints `docs ok`. D-02 regrade evidence from 08-07-SUMMARY.md and the previous verification, not re-run here: `regrade: runs=14 cases=682 published_diff=3 old_diff=0`; the 3 rows are `skeleton-20261008T001300Z`, reproduced by the pre-phase grader and recorded `accept-preexisting` by the human (D-03, D-69). `git diff --quiet v1.0 -- data/dataset evals schema python/src/carimbo_models dotnet/src/Carimbo.Extraction/PromptCatalog.cs dotnet/src/Carimbo.Extraction/RepairFeedback.cs` exits 0. The one known remaining difference (an amount beyond the .NET `decimal` range) is stated in D-69 (docs/DECISIONS.md lines 1619 and 1628) and the e2e comment, not hidden. |
| 2 | Dropping or renaming VALOR DO ICMS, BASE DE CÁLCULO DO ICMS or DESCONTO at its printed position fails the totals-label test, shown by a negative test | VERIFIED | `test_danfe_labels.py` walks the CÁLCULO DO IMPOSTO block in printed order with negative tests; passes in the 419-test guard run below. Unchanged since the previous report. |
| 3 | The text-equals-XML test checks every graded string as the DANFE prints it, or narrows its claim with a D-40 superseding note | VERIFIED | Extended, not narrowed (D-06): per-row and per-label proof over the 90 text cases with negative tests; D-07 did not fire, so no D-40 note is needed (D-69 says so). Passes in the guard run. |
| 4 | The compose loopback test fails on any port off loopback (short or long syntax, quoted or not, protocol suffix, interpolated host, IPv6) and on `network_mode: host`; passes on the committed `compose.yaml` | VERIFIED | `compose_exposure_problems` in `test_repo_layout.py` works on the YAML-parsed document with the form matrix; `pyyaml==6.0.3` is a direct dev dependency; passes in the guard run. |
| 5 | Phase 2 IN-01 to IN-08 each end fixed or won't-fix with a reason in `02-REVIEW-DISPOSITION.md`; `extract-003` and its SHA-256 pin unchanged | VERIFIED | Phase 2 ledger settled for IN-01 to IN-08; `PromptCatalog.cs` and `RepairFeedback.cs` equal `v1.0` (frozen-path diff exit 0). |

**Score:** 5/5 truths verified, 0 present-but-behavior-unverified.

### Gap closure G-08-1 (plan 08-10)

| Check | Status | Evidence |
|-------|--------|----------|
| README line 107 no longer claims unqualified parity | VERIFIED (prose; human re-test pending) | Line 107 now reads that the grader "now rejects the inputs that the first bullet below lists, as the .NET extractor does", then "D-69 also records a difference that remains: an amount beyond the .NET `decimal` range, which the grader still calls schema-valid and .NET calls `schema_invalid`, as stated under Not measured yet below." The first bullet's rules (trailing newline, `2026-02-30`, repeated key, integral float, int32 range) are each pinned by `test_grader.py` (mutation check above). The Not measured yet bullet at line 381 still exists and states the same difference as D-69 line 1619. |
| Scope held | VERIFIED | `git diff --name-only c159103 -- . ':!.planning'` lists only `README.md`; `git diff --numstat c159103 -- README.md` is `4 4`; `docs/DECISIONS.md` untouched by the plan; frozen paths equal `v1.0`. |
| Phase 8 reopened consistently until re-verification | VERIFIED | README line 7 says Phase 8 "is in progress again until its UAT re-test and re-verification"; Status row (line 21) reads `In progress`; the `- Phase 8:` bullet (line 368) links this report and says one human check and the re-test are pending; ROADMAP progress row reads `10/10 | In Progress`, checklist bullet is unticked (line 36). `test_readme_drift.py` passes. |
| No complete/verified claim ahead of evidence (prohibition, judgment tier) | NOT VIOLATED (non-authoritative judge verdict; human review recommended through the re-test below) | No README prose calls Phase 8 complete; the opening paragraph's claim "its verification found all five ROADMAP success criteria met" is true of this report and stays true after the human confirmation. |

### Required Artifacts

| Artifact | Status | Details |
|----------|--------|---------|
| `python/src/carimbo_evals/grader.py` | VERIFIED | strict validator, int32 integer type, int32 flag, duplicate-key hook; mutation-proven at HEAD |
| `python/tests/test_grader.py`, `test_danfe_labels.py`, `test_dataset_text_equals_xml.py`, `test_repo_layout.py`, `test_e2e_fake.py` | VERIFIED | 419 passed with `test_readme_drift.py` in one run |
| `dotnet/src/Carimbo.Domain/Wire.cs`, `dotnet/src/Carimbo.Api/Program.cs` and the .NET tests | VERIFIED | unchanged by plan 08-10; the orchestrator's `just check` at 3f43e1d passed every .NET test assembly |
| `docs/DECISIONS.md` D-69 | VERIFIED | states the remaining difference; `docs ok` |
| `python/pyproject.toml`, `python/uv.lock` | VERIFIED | `pyyaml` pinned |
| `README.md` | VERIFIED (not fingerprinted, see below) | lines 7, 21, 107 and 368 as described above |

### Key Link Verification

| From | To | Status | Details |
|------|----|--------|---------|
| `_schema_grades` | `_reject_duplicate_keys`, `_in_int32` | WIRED | grader.py lines 178 and 185; mutation fails 5 tests |
| `load_schema_validator` | `_StrictValidator` pattern and integer rules | WIRED | grader.py lines 144 and 150 |
| README line 107 | D-69 amendment and README line 381 | WIRED | same difference named in all three places |
| README Status row | ROADMAP progress row | WIRED | both `In progress` / `In Progress`; `status_drift` in `test_readme_drift.py` passes |
| `test_compose_starts_a_pinned_loopback_trace_viewer` | `compose_exposure_problems` | WIRED | runs on the committed file |

### Data-Flow Trace (Level 4)

Not applicable: grader, guard-test and documentation changes, no rendered dynamic data.

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Guard tests | pytest `test_grader`, `test_danfe_labels`, `test_dataset_text_equals_xml`, `test_repo_layout`, `test_readme_drift`, `test_e2e_fake` | 419 passed, 7 deselected | PASS |
| Guard fails when the int32 flag is removed | grader line 185 set to `True` | 5 failed, 162 passed; restored, tree clean | PASS |
| Replay gate | `just replay-gate` | `gate: OK: 20 cases equal gate-baseline-1`, 0 exclusions | PASS |
| Replay of every published run | `just replay-all` | `8 run(s), 0 did not match` | PASS |
| Docs | `just docs-check` | `docs ok` | PASS |
| Frozen evidence | `git diff --quiet v1.0 -- data/dataset evals schema python/src/carimbo_models PromptCatalog.cs RepairFeedback.cs` | exit 0 | PASS |
| Whole gate | orchestrator: `devenv shell -- just check` at 3f43e1d | exit 0 (3823 pytest, 40 e2e, all .NET assemblies, `docs ok`, `secrets ok`); not re-run by me | PASS (cited) |

### Probe Execution

No `probe-*.sh` is declared by the phase. Not applicable.

### Requirements Coverage

| Requirement | Source Plans | Description | Status | Evidence |
|-------------|--------------|-------------|--------|----------|
| DEBT-01 | 08-01, 08-07, 08-08, 08-09, 08-10 | grader rejects trailing newline and impossible date, test for each | SATISFIED | SC 1; 08-10 corrects the README claim |
| DEBT-02 | 08-02, 08-08, 08-09 | totals-label test fails when a label is dropped | SATISFIED | SC 2 |
| DEBT-03 | 08-03, 08-08, 08-09 | text-equals-XML proves every graded string (or narrows) | SATISFIED | SC 3 |
| DEBT-04 | 08-04, 08-08, 08-09 | compose test covers every port form and `network_mode: host` | SATISFIED | SC 4 |
| DEBT-13 | 08-01, 08-02, 08-05, 08-06, 08-08, 08-09 | Phase 2 IN-01 to IN-08 fixed or closed with reason | SATISFIED | SC 5 |

All five IDs appear in REQUIREMENTS.md (lines 14-17 and 35), marked `[x]` and `Complete` in the traceability table (lines 93-96, 105). No other requirement maps to Phase 8, so none is orphaned.

### Anti-Patterns Found

None blocking. 08-10 changed prose and planning files only. No TBD, FIXME or XXX debt markers are introduced.

### Human Verification Required

#### 1. G-08-1 re-test (08-10 Task 2 human-check)

**Test:** Read README.md `### Grader and test findings (Phase 8)` from its opening paragraph to the end of its bullets, then the first bullet of `### Not measured yet`.
**Expected:** The opening sentence no longer claims parity without qualification. It claims agreement only for the inputs the first bullet lists, names the difference D-69 records (an amount beyond the .NET `decimal` range, schema-valid to the grader and `schema_invalid` in .NET) and points at the Not measured yet bullet, which still states it. The rest of the section reads as it did when UAT checked it, apart from the verification sentence that closes the opening paragraph.
**Why human:** The UAT issue was a judgement on prose accuracy against D-69; no test reads the prose. My pre-read found the sentence qualified and traceable to D-69 and line 381, so I expect confirmation.

#### 2. README Phase 8 narrative accuracy (08-09 Task 2 human-check)

**Test:** Read README.md `### Grader and test findings (Phase 8)` and the two updated review-state sentences under `### Verification and UAT`.
**Expected:** The prose claims no agreement with .NET beyond what the tests pin, states the remaining oversized-amount difference, cites the regrade figures as recorded in 08-07-SUMMARY.md, states the printed-text claim as 08-03's D-07 outcome allows, and the ledger counts match the four ledgers.
**Why human:** Accuracy of narrative claims against the evidence; no test reads the prose. This is UAT test 1, which found G-08-1; the fix is re-read here.

### Note on the fingerprint

`README.md` is deliberately not in `covered_files`. Plan 08-10's restoration path edits README (Status row, line 7, the `- Phase 8:` bullet) after the UAT re-test passes; listing it would make this report stale at that moment. The README claims are covered by the human items above and by `test_readme_drift.py`, which runs in `just check`. `.planning/ROADMAP.md`, `STATE.md` and `08-UAT.md` are planning-root documents and inert for the digest.

## Gaps Summary

No gap blocks the phase goal. All five ROADMAP success criteria hold at HEAD, the guard tests still fail when what they guard is removed, nothing published moved, and G-08-1's code-side fix (a qualified README sentence naming the decimal-range exception) is in place and consistent with D-69. The phase stays reopened in README and ROADMAP until a human confirms the two prose items above; plan 08-10's "Restoration at re-verification" section gives the path (`/gsd-verify-work 8`, then the completion edits, then a `verification.status` check before `/gsd-ship`).

---

_Verified: 2026-12-11_
_Verifier: Claude (gsd-verifier)_
