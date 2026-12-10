---
phase: 08-grader-and-test-findings
verified: 2026-12-10T00:20:00Z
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
covered_digest: "v4:sha256:baa65c4f5a0f49b48905e68e0983064d62d6753ff5895bf7052ee49a7130f057"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 8: Grader and test findings Verification Report

**Phase Goal:** As a reviewer, I want the offline grader to reject what the .NET extractor rejects, and every guard test to fail when what it guards breaks or to claim no more than it checks, so that a green `just check` means what it says.
**Verified:** 2026-12-10
**Status:** passed (with two warnings and four info findings carried from the code review, none blocking; see Warnings)
**Re-verification:** No, initial verification

## Goal Achievement

### Observable Truths (ROADMAP success criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | The grader marks a trailing-newline access key / CNPJ and `2026-02-30` schema-invalid as .NET does; a grader test pins each; the e2e comment claims agreement only where it holds; `replay-gate` and `replay-all` still match, no published score moves | VERIFIED | `grader.py` builds `_StrictValidator` (`validators.extend`, `re.fullmatch` pattern keyword) with `FormatChecker()`, and `_schema_grades` uses an `object_pairs_hook` that rejects duplicate keys. I ran the grader on a real skeleton invoice: base (True, True); access key + `\n` (False, False); issuer CNPJ + `\n` (False, False); `2026-02-30` (False, False); leap day `2028-02-29` (True, True); duplicate key (False, False). Tests in `python/tests/test_grader.py` pin each (375 passed across the four guard test files). The e2e comment (`test_e2e_fake.py` ~701-707) names the grader tests and the known oversized-amount difference. `just replay-gate` re-run by me: `gate: declared exclusions: 0`, `gate: OK: 20 cases equal gate-baseline-1`. I re-ran the D-02 driver: `regrade: runs=14 cases=682 published_diff=3`. The 3 differing rows are `skeleton-20261008T001300Z` (Phase 1, grader-001); the pre-phase grader gives the same (False, False) (`old_diff=0` from 08-07 with a merge-base worktree), and the user recorded `accept-preexisting` (D-03). `git diff --quiet v1.0 -- evals data schema` exits 0 and `PromptCatalog.cs` is unchanged vs v1.0. See Warnings WR-01 for what the verdict still accepts. |
| 2 | Dropping or renaming VALOR DO ICMS, BASE DE CÁLCULO DO ICMS or DESCONTO at its printed position fails the totals-label test, shown by a negative test | VERIFIED | `test_danfe_labels.py` `totals_block_problems` walks the CÁLCULO DO IMPOSTO block in printed order with a cursor `match`, so `VALOR DO ICMS` cannot be satisfied by `VALOR DO ICMS ST`. `test_the_totals_walk_fails_when_a_label_is_dropped_or_renamed` is parametrized over the three fields x {drop, rename}, asserts the ST labels stay in the doctored page, and asserts the one reported problem starts with the field name. Value-change and missing-block negatives also exist. All pass. |
| 3 | The text-equals-XML test checks every graded string as the DANFE prints it, or narrows its claim; a narrowing needs a D-40 superseding note | VERIFIED | The test was extended, not narrowed (D-06). `printed_problems` covers the header fields (masks, dates), the 11 totals next to their labels, every item on its own row (item region equals the concatenated expected rows, each row at a line start) and installments. It runs over 90 of 90 text cases with no exclusion. Thirteen header paths and per-item cases have negative tests (`_NEGATIVE_CASES`, `test_the_negative_tests_cover_the_thirteen_header_paths`, repeated-unit and repeated-quantity cases). No committed DANFE departed from its XML, so D-07 did not fire, and D-40 correctly gets no note (D-69 states so). Weakness: see IN-02. |
| 4 | The compose loopback test fails on any port off loopback (short or long syntax, quoted or not, protocol suffix, interpolated host, IPv6) and on `network_mode: host`; passes on the committed `compose.yaml` | VERIFIED | `compose_exposure_problems` in `test_repo_layout.py` works on the `yaml.safe_load`ed document. A short port passes only through `_LOOPBACK_SHORT.fullmatch`, a long port needs `host_ip == "127.0.0.1"`, an integer port (YAML base 60) and `network_mode: host` (any case) are problems. Parametrized negatives cover 14 off-loopback forms, host mode and every-bad-port reporting; positives cover 7 loopback forms. `test_compose_starts_a_pinned_loopback_trace_viewer` runs the check on the real file and passes. `pyyaml==6.0.3` is a direct dev dependency in `pyproject.toml` and `uv.lock` (2-line lock change). |
| 5 | Phase 2 IN-01 to IN-08 each end fixed or won't-fix with a reason in `02-REVIEW-DISPOSITION.md`; `extract-003` and its SHA-256 pin unchanged | VERIFIED | `02-REVIEW-DISPOSITION.md` lists IN-01 to IN-08 as `fixed`, each with a commit; I confirmed every cited commit exists and is an ancestor of HEAD. Code evidence: IN-01 prompt-pair test, IN-02 version-keyed `PinnedPromptSha256` plus completeness test, IN-03 `tpAmb` 1 render test, IN-04 `CASE_ID_RE.fullmatch` in the grader and the `Extraction:Model` blank guard in `Program.cs`, IN-05 `[Flags]` and aliased-enum refusal in `Wire.EnumNames`, IN-06 `NULL_VALUE` test and D-69 note, IN-07 `AllowDuplicateProperties = false`, IN-08 exact leaf count `Assert.Equal(28, checkedLeaves)`. The `extract-003` pin is still `be77df54...ac53`, `repair-001` still `6ee06c84...a0a4`, and `PromptCatalog.cs` is byte-identical to v1.0. |

**Score:** 5/5 truths verified, 0 present-but-behavior-unverified.

### Required Artifacts

| Artifact | Status | Details |
|----------|--------|---------|
| `python/src/carimbo_evals/grader.py` | VERIFIED | strict validator, duplicate-key hook, case-id alphabet; label `grader-003` kept |
| `python/tests/test_grader.py` | VERIFIED | newline, date, leap day, duplicate key, non-JSON, committed case ids |
| `python/tests/test_danfe_labels.py` | VERIFIED | positional totals walk plus negatives and prompt pairs |
| `python/tests/test_dataset_text_equals_xml.py` | VERIFIED | per-row, per-label proof over 90 cases plus negatives |
| `python/tests/test_repo_layout.py` | VERIFIED | YAML-parsed exposure check plus form matrix |
| `dotnet/src/Carimbo.Domain/Wire.cs` | VERIFIED | duplicate properties refused, `[Flags]` and aliased enums refused |
| `dotnet/src/Carimbo.Api/Program.cs` | VERIFIED | blank `Extraction:Model` stops startup |
| `docs/DECISIONS.md` D-69 | VERIFIED | records grader tightening, regrade evidence, D-03 outcome; `just docs-check` prints `docs ok`, range D-18..D-69 matches justfile, AGENTS.md and README.md |
| `.planning/phases/08-.../regrade-schema-flags.py` | VERIFIED | I re-ran it keylessly; it reproduced `published_diff=3` |
| Ledgers 01 WR-06, 02 WR-01 + IN-01..08, 03 WR-03, 04 WR-02 | VERIFIED | each `fixed` with an existing commit; five folded todos are in `todos/completed` |

### Key Link Verification

| From | To | Status | Details |
|------|----|--------|---------|
| `_schema_grades` | `_reject_duplicate_keys` | WIRED | passed as `object_pairs_hook`; duplicate test (False, False) confirmed by my run |
| `load_schema_validator` | `_StrictValidator` + `FormatChecker` | WIRED | used by `grade` and the CLI path through the cached loader |
| `test_compose_starts_a_pinned_loopback_trace_viewer` | `compose_exposure_problems` | WIRED | runs on the committed file |
| `Wire.CreateConverter` | `Wire.EnumNames` | WIRED | validation runs before `Activator.CreateInstance`, so the exception is not wrapped |
| `justfile` docs-check, `AGENTS.md`, `README.md` ranges | D-69 | WIRED | `test_readme_drift.py` 30 passed |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Grader strict verdicts | own script over `data/skeleton/case-001.xml` ground truth (see SC 1) | as expected | PASS |
| Guard tests | `pytest test_danfe_labels test_dataset_text_equals_xml test_repo_layout test_grader` | 375 passed | PASS |
| Replay gate | `just replay-gate` | `gate: OK: 20 cases equal gate-baseline-1`, 0 exclusions | PASS |
| Regrade of published runs | `regrade-schema-flags.py` | `runs=14 cases=682 published_diff=3` (pre-existing, accepted) | PASS |
| Docs and drift | `just docs-check`, `test_readme_drift.py` | `docs ok`, 30 passed | PASS |
| Frozen evidence | `git diff --quiet v1.0 -- evals data schema` and `PromptCatalog.cs` | exit 0 | PASS |

The orchestrator separately reported `just check` exit 0 at HEAD (all .NET tests, 3809 pytest, 40 e2e). I did not re-run the .NET suites or `replay-all`.

### Probe Execution

No `probe-*.sh` is declared by the phase. Step 7c: not applicable.

### Requirements Coverage

| Requirement | Source Plans | Description | Status | Evidence |
|-------------|--------------|-------------|--------|----------|
| DEBT-01 | 08-01, 08-07, 08-08, 08-09 | grader rejects trailing newline and impossible date, test for each | SATISFIED | SC 1 |
| DEBT-02 | 08-02 | totals-label test fails when a label is dropped | SATISFIED | SC 2 |
| DEBT-03 | 08-03 | text-equals-XML proves every graded string (or narrows) | SATISFIED | SC 3, extended and not narrowed |
| DEBT-04 | 08-04 | compose test covers every port form and `network_mode: host` | SATISFIED | SC 4 |
| DEBT-13 | 08-01, 08-02, 08-05, 08-06, 08-08 | Phase 2 IN-01 to IN-08 fixed or closed with reason | SATISFIED | SC 5 |

All five IDs appear in REQUIREMENTS.md, are marked `[x]` and `Complete` in the traceability table, and are claimed by plan frontmatter. No orphaned requirement maps to Phase 8.

### Anti-Patterns Found

I scanned the changed non-planning files for `TBD`, `FIXME` and `XXX` markers. None were found in the diff. No stub or hollow-data patterns apply (test and guard code only).

### Human Verification Required

None. The README Status row and the `- Phase 8:` verification bullet are not yet written (README line 7 says "in progress until its verification"). AGENTS.md assigns them to the completion step after this verification, so their absence is expected and is not a gap.

## Warnings (not blocking; weighed against the goal and the success criteria)

**WR-01 (code review): the grader's `jsonschema` verdict still accepts integer-field values that .NET rejects, and D-69 does not list them.** I reproduced it: `"number": 1.0` gives (True, False) because jsonschema accepts an integral float while pydantic and .NET reject it, and `"number": 99999999999` gives (True, True) although it overflows .NET `int`. Success criterion 1 names only trailing newlines and impossible dates, and these are met, so I do not count it as a failed must-have. It does make the goal sentence and two prose claims broader than what is checked: the README (line 107, "now rejects what the .NET extractor rejects") and D-69's "a known remaining difference" list only the oversized amount. The same is true of README line 380. Recommended before `/gsd-ship`: either redefine the `integer` type check (the review's snippet) with tests, or add the two cases to D-69 and the README "not measured yet" bullet. The latter touches no code and no frozen evidence. This is the decision I am leaving to you.

**WR-02 (code review): the `invalid-last` parametrization of `test_a_duplicate_json_key_is_schema_invalid_under_both_checks` passes without any duplicate rule.** Confirmed by reading the test: the surviving last value is `"x" * 44`, which a plain validator already rejects. The `invalid-first` row does fail without the hook, so the duplicate-key rule is guarded and the test does fail when the thing it guards breaks. The second row claims more than it checks, which is a small instance of the honesty the phase is about. Fix: make the two values pattern-valid but different, as the review shows. It is a test-only change.

**Info (open in `08-REVIEW-DISPOSITION.md`, all four unchanged):** IN-01 no-echo theory depends on byte positions in the message; IN-02 installment check is an ordered substring match with no boundary (docstring says "every installment, in order"), nothing fails today since all 90 cases use 3-digit numbers; IN-03 missing-block test asserts only `len == 1`; IN-04 README Phase 4 bullet has a broken sentence (line 371). None affects a success criterion.

**Pre-existing, accepted:** the published summary of `skeleton-20261008T001300Z` claims 3/3 schema-valid, which no grader in this repository reproduces, the pre-phase one included. The user recorded `accept-preexisting` (D-03). The file stays frozen.

## Gaps Summary

No gap blocks the phase goal. All five roadmap success criteria and all five requirement IDs are met in the code, not just in the summaries, and I re-ran the keyless evidence myself (guard tests, gate, regrade, docs and drift checks, frozen-path diff). The two review warnings are quality items on the phase's own honesty claim and should be settled before the PR, either by fixing them or by recording them as accepted, since the review disposition ledger still shows all six findings as `open`.

---

_Verified: 2026-12-10_
_Verifier: Claude (gsd-verifier)_
