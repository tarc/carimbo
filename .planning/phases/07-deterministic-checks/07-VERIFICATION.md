---
phase: 07-deterministic-checks
verified: 2026-12-03T23:30:00Z
status: passed
score: 5/5 must-haves verified
covered_files:
  - ".planning/phases/07-deterministic-checks/07-01-PLAN.md"
  - ".planning/phases/07-deterministic-checks/07-01-SUMMARY.md"
  - ".planning/phases/07-deterministic-checks/07-02-PLAN.md"
  - ".planning/phases/07-deterministic-checks/07-02-SUMMARY.md"
  - ".planning/phases/07-deterministic-checks/07-03-PLAN.md"
  - ".planning/phases/07-deterministic-checks/07-03-SUMMARY.md"
  - ".planning/phases/07-deterministic-checks/07-04-PLAN.md"
  - ".planning/phases/07-deterministic-checks/07-04-SUMMARY.md"
  - ".planning/phases/07-deterministic-checks/07-05-PLAN.md"
  - ".planning/phases/07-deterministic-checks/07-05-SUMMARY.md"
  - ".planning/phases/07-deterministic-checks/07-06-PLAN.md"
  - ".planning/phases/07-deterministic-checks/07-06-SUMMARY.md"
  - ".planning/phases/07-deterministic-checks/07-07-PLAN.md"
  - ".planning/phases/07-deterministic-checks/07-07-SUMMARY.md"
  - ".planning/phases/07-deterministic-checks/07-08-PLAN.md"
  - ".planning/phases/07-deterministic-checks/07-08-SUMMARY.md"
  - ".planning/phases/07-deterministic-checks/07-09-PLAN.md"
  - ".planning/phases/07-deterministic-checks/07-09-SUMMARY.md"
  - ".planning/phases/07-deterministic-checks/07-10-PLAN.md"
  - ".planning/phases/07-deterministic-checks/07-10-SUMMARY.md"
  - ".planning/phases/07-deterministic-checks/07-11-PLAN.md"
  - ".planning/phases/07-deterministic-checks/07-11-SUMMARY.md"
  - ".planning/phases/07-deterministic-checks/07-12-PLAN.md"
  - ".planning/phases/07-deterministic-checks/07-12-SUMMARY.md"
  - ".planning/phases/07-deterministic-checks/07-13-PLAN.md"
  - ".planning/phases/07-deterministic-checks/07-13-SUMMARY.md"
  - ".planning/phases/07-deterministic-checks/07-14-PLAN.md"
  - ".planning/phases/07-deterministic-checks/07-14-SUMMARY.md"
  - ".planning/phases/07-deterministic-checks/07-15-PLAN.md"
  - ".planning/phases/07-deterministic-checks/07-15-SUMMARY.md"
  - "docs/DECISIONS.md"
  - "docs/RESULTS.md"
  - "dotnet/src/Carimbo.Agent/AgentRunner.cs"
  - "dotnet/src/Carimbo.Api/DecisionEndpoint.cs"
  - "dotnet/src/Carimbo.Api/EvalEndpoint.cs"
  - "dotnet/src/Carimbo.Extraction/Barcode/KeyEvidence.cs"
  - "dotnet/src/Carimbo.Extraction/Barcode/PdfiumZxingKeyReader.cs"
  - "dotnet/src/Carimbo.Extraction/InvoiceExtractor.cs"
  - "evals/gate/ci-subset.json"
  - "python/src/carimbo_evals/gate.py"
  - "python/src/carimbo_evals/grader.py"
  - "python/src/carimbo_evals/repair_effect.py"
  - "python/src/carimbo_evals/replay.py"
  - "python/src/carimbo_evals/summary.py"
covered_digest: "v4:sha256:b06703277e76d0c4e58070ffc680ebd1354a7a5e8dbd3f7b13e019d3fe4926fe"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 5/5
  gaps_closed: []
  gaps_remaining: []
  regressions: []
---

# Phase 7: Deterministic checks Verification Report

**Phase Goal:** As a reviewer, I want a misread access key fixed or flagged by a deterministic barcode check and an invoice addressed to another company never approved, so that both known weaknesses are closed by code rather than model judgment, and the gain is measured against the published baseline.
**Verified:** 2026-12-03
**Status:** passed
**Re-verification:** Yes. The previous report went stale because the second review-fix round (commits 019e82d, f6e58d3, d734ce5, 2fab74e) changed `python/src/carimbo_evals/grader.py`, which is a covered file. There were no previous gaps.

## Re-verification scope

`git diff-tree -p 01332fb HEAD` lists eight changed files. Four are planning artifacts (`STATE.md` and the review report, fix report and disposition). The other four were read in full:

| File | Change | Behavior effect |
|------|--------|-----------------|
| `python/src/carimbo_evals/grader.py` (covered) | `_key_evidence` docstring gained one sentence: `model_access_key_correct` is `None` when the key object has no source. | None. The hunk touches only the docstring. The code it describes (WR-01, set only when `key_source` is a string) was already verified in the previous report. |
| `justfile` | A comment above the `decisions` recipe now says MODEL and RESERVE are positional, and MAX_COST and CACHE_MODE are still interpolated. | None. Comment only. |
| `python/tests/test_repo_layout.py` | Two parametrized cases added (`_skeleton-run` and `_dev-split-run`, `replay_env`). | Test coverage only. |
| `README.md` | "in progress" became "is complete (2026-12-03)" at lines 5 and 86. Line 349 now cites both review rounds. | Documentation. This closes the earlier WR-01 about stale narrative. |

No `.cs` file, no published report, no fixture and no gate baseline changed. The previous report's evidence for Truths 1 to 5 therefore carries over unchanged, and the covered-input fingerprint was recomputed through the CLI.

## Goal Achievement

### Observable Truths (ROADMAP success criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | At intake the DANFE barcode is decoded into the access key, the issuer CNPJ is cross-checked against it, a misread key is fixed or flagged deterministically, and each case records its key source | VERIFIED | `PdfiumZxingKeyReader` renders page 1 and accepts only texts that pass `Identifiers.IsValidAccessKey`. `InvoiceExtractor.SubstituteKey` writes the barcode key into the model JSON before the strict parse (`barcode_agreed` or `barcode_corrected`), and the validator then runs on the substituted invoice (`KEY_ISSUER_CNPJ_MISMATCH`). `outcome.key` carries the source and summaries have a `key_source` block. No `.cs` file changed since the last check, and `just dotnet-check` at HEAD (orchestrator): build `-warnaserror`, format and 2413 of 2413 tests passed. |
| 2 | An unreadable barcode falls back to the model's reading, and those cases are reported separately | VERIFIED | `SubstituteKey` keeps the model text with `model_fallback` and a reason. Published summaries report `model_fallback` as its own row. `_key_evidence` still returns `model_access_key_correct = None` without a key source (the docstring now says so), and `test_key_source.py` re-ran green. |
| 3 | The agent guard compares the extracted recipient with the buyer, so a differing recipient is never approved, dc-004 included, whatever the model decides; the exact-buyer-id misread is stated as a limit | VERIFIED | `AgentRunner.RecipientGuardAsync` runs on a model approve after the status guard passed, compares with ordinal equality, and returns `CodeReject` with `AgentDecidedBy.RecipientGuard` on a mismatch. Failure paths return `ToolFailed` (escalate), never approve. Unchanged by this round; the agent test project is part of the green 2413 at HEAD. The limit is stated in D-65, RESULTS and README. |
| 4 | Designed from dev evidence only; the one pre-declared test run per baseline model is compared with Phase 6 using `compare` and McNemar and published | VERIFIED | D-64 and D-67 were committed before the first reader commit (freeze SHA `1fa2eaf`). Haiku 5.5 and Sonnet 5.5 test runs are published with fixtures. RESULTS and README render the paired McNemar tables from committed summaries: Haiku text 57/60 against 56/60 (`b = 0`, `c = 1`, `p = 1`, inconclusive) and Sonnet 60/60 against 60/60 (no change), stated as null results. `just py-check` (3728 passed, 40 deselected) includes the README and figure drift checks. |
| 5 | If budget allows, a repair budget 0 vs 2 ablation on the dev split is published | VERIFIED | `repair_effect.py` adds the first-pass against final block and the repair-damage count. The repair-0 dev run `claude-haiku-5-5-dev-repair0-20261203t174116z` is published with fixtures and compared with the repair-2 dev report (D-66, D-68). Phase spend is US$0.69386321 of the US$5 cap. |

**Score:** 5/5 truths verified, 0 present but behavior-unverified.

### Deferred Items

None.

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `dotnet/src/Carimbo.Extraction/Barcode/PdfiumZxingKeyReader.cs`, `KeyEvidence.cs`, `InvoiceExtractor.cs` | Barcode reader and key substitution | VERIFIED | Unchanged since the last report; wired through `IAccessKeyBarcodeReader`. |
| `dotnet/src/Carimbo.Agent/AgentRunner.cs` | Recipient guard | VERIFIED | Unchanged. |
| `dotnet/src/Carimbo.Api/DecisionEndpoint.cs`, `EvalEndpoint.cs` | Contract carries `recipient_guard`, `key`, `access_key_barcode` | VERIFIED | Unchanged. |
| `python/src/carimbo_evals/{grader,summary,repair_effect,replay,gate}.py` | key_source grading, repair_effect, count-misses, gate identity | VERIFIED | Present and wired. The only change since the last report is the `grader.py` docstring. |
| `evals/gate/ci-subset.json` | Gate baseline with the barcode switch in its identity | VERIFIED | Unchanged. |
| `docs/DECISIONS.md` D-64 to D-68, `docs/RESULTS.md` | Decisions and results | VERIFIED | `just docs-check` ok at HEAD (orchestrator). |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `PdfiumZxingKeyReader` | `InvoiceExtractor` | `IAccessKeyBarcodeReader` | WIRED | Unchanged. |
| `InvoiceExtractor` | validator | substituted JSON, strict parse, validate | WIRED | Unchanged. |
| `AgentRunner` approve branch | `RecipientGuardAsync` | `success && Approve` | WIRED | Unchanged. |
| runner, grader, summary | `key_source` and `repair_effect` blocks | additive summary | WIRED | Unchanged. |
| `gate check` | barcode switch | `IDENTITY_CONFIG_KEYS` | WIRED | Unchanged. |

### Data-Flow Trace (Level 4)

| Artifact | Data | Source | Real data | Status |
|----------|------|--------|-----------|--------|
| `key_source` table in RESULTS | per-case source | `outcome.key.key_source` graded in `grader.py` | Yes (published runs) | FLOWING |
| `recipient_guard` in the decision summary | guard record | `AgentRecipientGuard` from the runner | Yes (live decision run: 2 checked, 0 overridden; the dc-004 golden shows the override) | FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Changed Python files and README rules | `devenv shell -- uv run --project python pytest python/tests/test_key_source.py python/tests/test_repo_layout.py python/tests/test_readme_drift.py -q` | 81 passed | PASS |
| Every offline Python gate | `just py-check` (orchestrator, at HEAD) | 3728 passed, 40 deselected | PASS (relied on) |
| Docs gate | `just docs-check` (orchestrator, at HEAD) | ok | PASS (relied on) |
| .NET gate | `just dotnet-check` (orchestrator, at HEAD) | build `-warnaserror`, format, 2413 of 2413 tests passed | PASS (relied on) |

### Probe Execution

SKIPPED: the phase declares no `probe-*.sh` scripts.

### Requirements Coverage

| Requirement | Source Plans | Description | Status | Evidence |
|-------------|--------------|-------------|--------|----------|
| DGEN-01 | 07-02, 07-03, 07-04, 07-05, 07-08, 07-10, 07-12, 07-13, 07-15 | Barcode-first access key decoded in .NET at extraction with cross-check (`key_source`) (D-64) | SATISFIED | Truths 1, 2, 4 |
| AGT-07 | 07-06, 07-07, 07-11, 07-15 | Agent guard never approves an invoice whose extracted recipient differs from the buyer (D-65) | SATISFIED | Truth 3 |
| MEAS-01 | 07-09, 07-14, 07-15 | Repair ablation with first-pass vs final grades and a repair-damage metric on dev (D-66) | SATISFIED | Truth 5 |

All three IDs appear in the plans' `requirements` fields, are ticked in REQUIREMENTS.md (lines 64, 84, 109) and mapped to Phase 7 as Complete (lines 225 to 227). No ORPHANED requirements.

### Anti-Patterns Found

No `TBD`, `FIXME` or `XXX` markers and no stubs in the changed hunks. The incremental re-review (`07-REVIEW.md`: 0 critical, 1 warning, 0 info) has one open finding:

| Finding | Severity | Impact |
|---------|----------|--------|
| WR-04 `README.md` line 349 says the review "found 0 critical issues, 4 warnings and 8 info findings over two rounds, and all 12 were fixed", but the linked `07-REVIEW-DISPOSITION.md` lists 9 table rows (round 2 reused the ids WR-01 and IN-01 to IN-03, so round 1's rows for those ids were dropped) and `07-REVIEW-FIX.md` covers round 2 only. The round-1 report exists only in git history. | Warning | A documentation-accuracy finding, not a success-criterion gap and not a code defect. It touches no must-have truth. It does conflict loosely with the AGENTS.md rule that results cite only committed files, because the "12" cannot be reproduced from the linked files. Recommended fix before shipping, no code: either restore the four dropped round-1 rows under non-colliding ids, or reword the sentence to say what the files record. |

The earlier WR-01 (README "in progress" sentences) is closed by 019e82d: lines 5 and 86 now read "is complete (2026-12-03)". The earlier IN-01, IN-02 and IN-03 are closed by d734ce5, f6e58d3 and 2fab74e; each was read in the diff above.

### Notes and Limits (not gaps)

- The live Haiku decision run did not exercise the override (the model rejected dc-004 itself). The override of a model approve is demonstrated by `RecipientGuardTests`, the scripted dc-004 e2e and the committed golden, and recorded as such in D-68.
- Both test looks are null results (Haiku inconclusive, Sonnet no change), as D-64 predicted. The goal requires that the gain be measured and published, not that there is one.
- The exact-buyer-id misread limit is stated in DECISIONS, RESULTS and README.
- The full `just check`, `just replay-all` and `just replay-gate` were not re-run by this verifier. The orchestrator ran `just py-check`, `just docs-check` and `just dotnet-check` at HEAD, and the diff since the last full verification touches no published report, fixture, gate baseline or `.cs` file.
- `07-VALIDATION.md` (validated, 0 gaps) and `07-SECURITY.md` (49 of 49 closed, 0 open) are unchanged and were not re-derived here.
- Judgment-tier prohibitions: none declared in the phase plans.

### Human Verification Required

None.

### Gaps Summary

No gaps. All five success criteria hold at HEAD. The second review-fix round changed one covered file by a docstring only, plus a justfile comment, two test cases and README prose. One non-blocking documentation warning (WR-04, the "all 12 fixed" count in README line 349) is open and does not change the status.

---

_Verified: 2026-12-03_
_Verifier: Claude (gsd-verifier)_
