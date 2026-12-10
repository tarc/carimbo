---
phase: 08-grader-and-test-findings
verified: 2026-12-10T15:40:00Z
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
covered_digest: "v4:sha256:66887d54f3f0c1c9e91d404fcb0134b2bc41b3126aea98fc90c1bdc898e5a7bf"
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
**Verified:** 2026-12-10
**Status:** passed (one warning, WR-03, and three info findings carried from the round 2 code review; none blocks a success criterion)
**Re-verification:** Yes, after the code review fixes (WR-01, WR-02 and IN-01 to IN-04 of round 1). The previous report was `passed` 5/5 with the two round 1 warnings noted as non-blocking. This run re-checks every truth against HEAD and re-runs the keyless evidence.

## Goal Achievement

### Observable Truths (ROADMAP success criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | The grader marks a trailing-newline access key / CNPJ and `2026-02-30` schema-invalid as .NET does; a grader test pins each; the e2e comment claims agreement only where it holds; `replay-gate` and `replay-all` still match, no published score moves | VERIFIED | `grader.py` builds `_StrictValidator` (`validators.extend` with a full-match `pattern` keyword, and now an `integer` type redefined to `_is_wire_int`, an int in the int32 range, no bool) with `FormatChecker()`; `_schema_grades` parses with `_reject_duplicate_keys` as `object_pairs_hook`. `test_grader.py` pins trailing-newline access key and CNPJ, `2026-02-30`, leap day `2028-02-29` (stays valid), a duplicate key in both orders, integral floats (`1.0`, `1e0`, `2.50e1`), int32 overflow and the int32 bounds. **Mutation check by me:** I removed the duplicate-key hook and the integer redefinition from `grader.py`; `test_grader.py` then failed 9 tests (both duplicate-key orders, four integral-float cases, three overflow cases), and I restored the file (`git status` clean). So these tests fail when what they guard breaks, and the round 1 WR-02 weakness (`invalid-last` passing on the lenient grader) is closed: both orders now use two pattern-valid keys. The e2e comment names the grader tests and the oversized-amount difference. **Re-run by me at HEAD:** `just replay-gate` gives `gate: declared exclusions: 0`, `gate: OK: 20 cases equal gate-baseline-1`; `just replay-all` gives `replay-all: 8 run(s), 0 did not match`; the D-02 regrade driver gives `regrade: runs=14 cases=682 published_diff=3` (a first attempt exited 2 on one replay, a transient harness error; the rerun was clean). The 3 differing rows are `skeleton-20261008T001300Z` (published 3/3 schema-valid, regrade 0/3), which the pre-phase grader also reproduces (`old_diff=0`, recorded in 08-07 and again by the orchestrator in 08-VALIDATION.md at f8a4e5e); the user recorded `accept-preexisting` (D-03, D-69). `git diff --quiet v1.0 -- evals data schema python/src/carimbo_models PromptCatalog.cs RepairFeedback.cs` exits 0. Remaining .NET-versus-grader differences (an amount beyond `decimal`, the pydantic flag on an int32 overflow) are stated in D-69, the e2e comment and README line 381. |
| 2 | Dropping or renaming VALOR DO ICMS, BASE DE CÁLCULO DO ICMS or DESCONTO at its printed position fails the totals-label test, shown by a negative test | VERIFIED | `test_danfe_labels.py` walks the CÁLCULO DO IMPOSTO block in printed order with a cursor, so `VALOR DO ICMS` cannot be satisfied by `VALOR DO ICMS ST`. `test_the_totals_walk_fails_when_a_label_is_dropped_or_renamed` covers three fields x {drop, rename}; the IN-03 fix now pins which single problem each doctored page produces in the missing-block test. All pass (424 passed over the six Python guard files). |
| 3 | The text-equals-XML test checks every graded string as the DANFE prints it, or narrows its claim; a narrowing needs a D-40 superseding note | VERIFIED | Extended, not narrowed (D-06): header fields, 11 totals next to labels, each item on its own row, and installments, over 90 of 90 text cases. The IN-02 fix makes the installments the exact ordered tail of the region, each starting a line, which removes the round 1 weakness (a prefixed number could pass). Thirteen header paths and per-item cases have negative tests. No DANFE departed from its XML, so D-07 did not fire and D-40 correctly has no note. |
| 4 | The compose loopback test fails on any port off loopback (short or long syntax, quoted or not, protocol suffix, interpolated host, IPv6) and on `network_mode: host`; passes on the committed `compose.yaml` | VERIFIED | `compose_exposure_problems` in `test_repo_layout.py` works on the `yaml.safe_load`ed document; 14 off-loopback forms, host mode and report-every-bad-port negatives, 7 loopback positives, and the committed file passes. `pyyaml==6.0.3` is a direct dev dependency. `test_repo_layout.py` is in the 424 passed. |
| 5 | Phase 2 IN-01 to IN-08 each end fixed or won't-fix with a reason in `02-REVIEW-DISPOSITION.md`; `extract-003` and its SHA-256 pin unchanged | VERIFIED | The ledger lists all eight as fixed with commits; code evidence as in the previous report (version-keyed `PinnedPromptSha256`, `CASE_ID_RE.fullmatch`, blank `Extraction:Model` guard in `Program.cs`, `[Flags]` and aliased-enum refusal in `Wire.EnumNames`, `AllowDuplicateProperties = false`, exact leaf count). After the review fixes, `DomainTests.cs` only reworded the duplicate-key test (`otherKey`, both orders) and moved the no-echo assertion to the message text before ` | LineNumber:` (IN-01), which removes the digit-collision skip but keeps an empty-string guard. `PromptCatalog.cs` and `RepairFeedback.cs` are byte-identical to v1.0. |

**Score:** 5/5 truths verified, 0 present-but-behavior-unverified.

### Required Artifacts

| Artifact | Status | Details |
|----------|--------|---------|
| `python/src/carimbo_evals/grader.py` | VERIFIED | strict validator, int32 integer type, duplicate-key hook, case-id alphabet; label `grader-003` kept |
| `python/tests/test_grader.py` | VERIFIED | mutation-proven (see SC 1) |
| `python/tests/test_danfe_labels.py` | VERIFIED | positional totals walk plus negatives |
| `python/tests/test_dataset_text_equals_xml.py` | VERIFIED | per-row, per-label proof over 90 cases plus negatives, exact-tail installments |
| `python/tests/test_repo_layout.py` | VERIFIED | YAML-parsed exposure check plus form matrix |
| `dotnet/src/Carimbo.Domain/Wire.cs`, `dotnet/src/Carimbo.Api/Program.cs` | VERIFIED | unchanged since the previous verification |
| `docs/DECISIONS.md` D-69 | VERIFIED | grader tightening, regrade, D-03 outcome and the 2026-12-10 amendment (int32 and integral float, remaining differences); `just docs-check` prints `docs ok` |
| `.planning/phases/08-.../regrade-schema-flags.py` | VERIFIED | re-run keylessly at HEAD, reproduces `published_diff=3` |
| Ledgers 01 WR-06, 02 WR-01 + IN-01..08, 03 WR-03, 04 WR-02 | VERIFIED | each `fixed` with a commit |

### Key Link Verification

| From | To | Status | Details |
|------|----|--------|---------|
| `_schema_grades` | `_reject_duplicate_keys` | WIRED | removing it fails two tests (mutation) |
| `load_schema_validator` | `_StrictValidator` (pattern, integer type) + `FormatChecker` | WIRED | removing the integer redefinition fails seven tests (mutation) |
| `test_compose_starts_a_pinned_loopback_trace_viewer` | `compose_exposure_problems` | WIRED | runs on the committed file |
| `justfile` docs-check, `AGENTS.md`, `README.md` ranges | D-69 | WIRED | `test_readme_drift.py` passes |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Guard tests | pytest `test_grader`, `test_danfe_labels`, `test_dataset_text_equals_xml`, `test_repo_layout`, `test_readme_drift`, `test_e2e_fake` | 424 passed | PASS |
| Guard tests fail when guarded code is removed | grader mutation, `test_grader.py` | 9 failed, 156 passed; file restored | PASS |
| Replay gate | `just replay-gate` | `gate: OK: 20 cases equal gate-baseline-1`, 0 exclusions | PASS |
| Replay of every published run | `just replay-all` | `8 run(s), 0 did not match` | PASS |
| Regrade of published runs | `regrade-schema-flags.py` | `runs=14 cases=682 published_diff=3` (pre-existing, accepted) | PASS |
| Docs | `just docs-check` | `docs ok` | PASS |
| Frozen evidence | `git diff --quiet v1.0 -- evals data schema python/src/carimbo_models PromptCatalog.cs RepairFeedback.cs` | exit 0 | PASS |

The orchestrator reported `just check` exit 0 on 484f34e (.NET 2452 passed, pytest 3821 passed, e2e 40 passed, all generator checks clean); only `.planning/` files changed since. I did not re-run the .NET suites.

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

All five IDs appear in REQUIREMENTS.md (lines 14-17 and 35), are marked `[x]` and `Complete` in the traceability table, and are claimed by plan frontmatter. No orphaned requirement maps to Phase 8.

### Anti-Patterns Found

No `TBD`, `FIXME` or `XXX` in the changed Python source or tests. No stub or hollow-data patterns apply (grader and guard-test code).

### Prohibition (08-09, judgment tier): no README figure or agreement with .NET that D-69, the summaries and the tests do not show

Non-authoritative verdict: not violated. README line 109 now lists the integral-float and int32 rules the grader enforces; README line 381 states the two remaining differences (oversized amount, the pydantic flag on an int32 overflow); spend is US$0, as in the Phase 8 section. The one stale statement is WR-03 below, which is outdated wording and not an unsupported figure. Human review of that bullet is recommended before `/gsd-ship`.

### Human Verification Required

None.

## Warnings (not blocking)

**WR-03 (round 2 review, open): `README.md` line 368, the Phase 8 verification bullet, is stale.** It says the code review "found 0 critical issues, 2 warnings and 4 info findings, all open in `08-REVIEW-DISPOSITION.md` at verification". The linked ledger now shows the round 1 findings WR-01, WR-02 and IN-01 to IN-04 as `fixed` and records four round 2 findings. A reader who follows the link sees the opposite of the bullet, and `test_readme_drift.py` does not check the sentence. This does not touch a ROADMAP success criterion or a requirement, so I do not count it as a failed must-have, but AGENTS.md requires the verification bullet to cite committed, measured files, and the Phase 7 and Phase 6 bullets state the post-fix outcome. Fix: rewrite the review sentence to the final state (round 1: 2 warnings and 4 info findings, all fixed, with `08-REVIEW-FIX.md`; round 2: 1 warning and 3 info findings, with their dispositions) in a README-only edit. README is deliberately not in `covered_files`, so that edit does not stale this report.

**Info, open in `08-REVIEW-DISPOSITION.md`:**
- IN-05: the fallback message of `_installment_problems` blames "the exact start" when the departure is trailing text or a gap; it never causes a false pass.
- IN-06: the pydantic flag still accepts `99999999999`; the test pins it and the comment says the grader "cannot reproduce .NET there". It is a documented difference (D-69 amendment, README line 381), the `jsonschema` flag does reject it, and a one-line bound would close it. Either close it or reword it as accepted by choice.
- IN-07: the `grader.py` module docstring omits the duplicate-key and int32 rules; the function docstrings do state them.

**Pre-existing, accepted:** the published summary of `skeleton-20261008T001300Z` claims 3/3 schema-valid, which no grader here reproduces, the pre-phase one included. The user recorded `accept-preexisting` (D-03); the file stays frozen.

## Gaps Summary

No gap blocks the phase goal. All five ROADMAP success criteria and all five requirement IDs are met in the code, and I confirmed the guard tests fail when the grader rules they guard are removed. The round 1 review fixes did not regress anything: the gate, replay-all, the regrade and the 424 guard tests all hold at HEAD. Settle WR-03 (and preferably IN-06) before `/gsd-ship`.

---

_Verified: 2026-12-10_
_Verifier: Claude (gsd-verifier)_
