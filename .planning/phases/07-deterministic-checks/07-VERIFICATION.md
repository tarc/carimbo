---
phase: 07-deterministic-checks
verified: 2026-12-03T22:00:00Z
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
covered_digest: "v4:sha256:37e091c76b8c598fe57c7ccb382457b8452ac22fb908c66838d9d654060a7f98"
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
**Re-verification:** Yes. The previous report went stale because the eight code review fixes (WR-01 to WR-03, IN-01 to IN-05 of `07-REVIEW-FIX.md`) changed covered source files after it was written. All five truths were re-checked over the current code, with a full regression check of the changed files and a re-run of the targeted tests. There were no previous gaps.

## Goal Achievement

### Observable Truths (ROADMAP success criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | At intake the DANFE barcode is decoded into the access key, the issuer CNPJ is cross-checked against it, a misread key is fixed or flagged deterministically, and each case records its key source | VERIFIED | `PdfiumZxingKeyReader` renders page 1 (ladder 220, 300 DPI, pixel budget) and accepts only texts that pass `Identifiers.IsValidAccessKey` (`ChooseKey`: one distinct valid key is Decoded, several are Ambiguous, none moves the ladder on). `InvoiceExtractor.SubstituteKey` writes the barcode key into the model JSON before the strict parse with `barcode_agreed` or `barcode_corrected`, and the validator then runs on the substituted invoice (`KEY_ISSUER_CNPJ_MISMATCH` flags a wrong issuer, which is never overwritten). `outcome.key` carries the source; summaries have a `key_source` block. After the review fixes the reader still holds: `DecodeCode128` now returns an empty list on a null gray copy instead of throwing (IN-05), and `BarcodeKeyReaderTests` re-ran green (16 of 16, including the real decode over dev cases and the new null-conversion test). |
| 2 | An unreadable barcode falls back to the model's reading, and those cases are reported separately | VERIFIED | `SubstituteKey` leaves the model text in place with `model_fallback` and the reason when the status is not Decoded. Every published summary reports `model_fallback` as its own row, and RESULTS renders it separately. The WR-01 fix (`grader._key_evidence`) now sets `model_access_key_correct` only when `key_source` is a string, so refused, truncated and non-JSON outcomes count as `unassigned` and no longer bias `key_source.model_key_correct`; the code at `grader.py:239` and the new test in `test_key_source.py` (green) confirm it. No committed summary changed. |
| 3 | The agent guard compares the extracted recipient with the buyer, so a differing recipient is never approved, dc-004 included, whatever the model decides; the exact-buyer-id misread is stated as a limit | VERIFIED | `AgentRunner.RecipientGuardAsync` runs only when the status guard succeeded and the model said approve. It reads `get_invoice` and `get_policy` itself and compares with `string.Equals(..., Ordinal)`. On a mismatch the result is `CodeReject` with `AgentDecidedBy.RecipientGuard`; reject and escalate are never touched, and every failure path returns `ToolFailed` (a code-made escalate), so the guard cannot produce an approve. After WR-02 the four failure paths pass `statusGuard`, so the status-guard record survives a recipient-guard tool failure (decision unchanged: escalate). `RecipientGuardTests` re-ran green (46 of 46; covers dc-004 approve to reject, CPF recipient, one-character buyer difference, no case folding or trimming, fail-closed on failed or unreadable calls, and the surviving status guard record). The limit is stated in D-65, RESULTS and README. |
| 4 | Designed from dev evidence only; the one pre-declared test run per baseline model is compared with Phase 6 using `compare` and McNemar and published | VERIFIED | D-64 and D-67 were committed before the first reader commit and the freeze SHA is recorded (`1fa2eaf`). Haiku 5.5 and Sonnet 5.5 test runs are published with fixtures under `evals/reports` and `evals/fixtures`. RESULTS and README render the paired McNemar tables from the committed summaries: Haiku text 57/60 against 56/60 (`b = 0`, `c = 1`, `p = 1`, inconclusive) and Sonnet 60/60 against 60/60 (no change), stated as null results. The orchestrator's run of `just replay-gate` and the `just check` docs and figure checks confirm the published numbers are anchored to committed files. |
| 5 | If budget allows, a repair budget 0 vs 2 ablation on the dev split is published | VERIFIED | `repair_effect.py` adds the first-pass against final block and a repair-damage count; a literal repair-0 dev run (`claude-haiku-5-5-dev-repair0-20261203t174116z`) is published with fixtures and compared with the repair-2 dev report, with D-66 and D-68 explaining why it is an independent sample. Spend for the phase is US$0.69386321 of the US$5 cap. |

**Score:** 5/5 truths verified, 0 present but behavior-unverified.

### Deferred Items

None. No gap was moved to a later phase.

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `dotnet/src/Carimbo.Extraction/Barcode/PdfiumZxingKeyReader.cs` | Barcode reader | VERIFIED | Substantive (ladder, pixel budget, fixed reasons). `DecodeCode128(SKBitmap, Func<SKBitmap, SKBitmap?>)` handles a null gray copy and passes `gray.RowBytes` as the stride. Wired through `IAccessKeyBarcodeReader` into `InvoiceExtractor` and composed in the Api. |
| `dotnet/src/Carimbo.Extraction/InvoiceExtractor.cs`, `Barcode/KeyEvidence.cs` | Key substitution before strict parse | VERIFIED | Unchanged by the review fixes; `KeyEvidence` flows into `outcome.key`. |
| `dotnet/src/Carimbo.Agent/AgentRunner.cs` | Recipient guard | VERIFIED | `RecipientGuardAsync`, `AgentRecipientGuard`, `AgentDecidedBy.RecipientGuard`; `ToolFailed(..., AgentGuard? statusGuard = null)` carries the status record on the four recipient failure paths. |
| `dotnet/src/Carimbo.Api/DecisionEndpoint.cs`, `EvalEndpoint.cs` | Contract carries `recipient_guard`, `key`, `access_key_barcode` override | VERIFIED | Unchanged by the fixes; the review confirmed the endpoint and the contract accept a guard together with `tool_failure`. |
| `python/src/carimbo_evals/{grader,summary,repair_effect,replay,gate}.py` | key_source grading, repair_effect, count-misses without ids, gate identity | VERIFIED | Present and wired in the CLI. `gate.IDENTITY_CONFIG_KEYS` now includes `access_key_barcodes` (WR-03); `replay.count_misses` raises a `CaseFilesRefusal` without ids (IN-02) and no longer refuses a mixed-switch report (IN-03). 123 targeted pytest tests passed (`test_key_source`, `test_count_misses`, `test_gate`, `test_readme_drift`). |
| `evals/gate/ci-subset.json` | Gate baseline with barcode switch in its identity | VERIFIED | Rebuilt with the gate verbs; the only diff is `identity.config.access_key_barcodes: ["true"]`, metrics unchanged. `just replay-gate`: 20 cases equal `gate-baseline-1`. |
| `evals/reports/*20261203*`, `evals/fixtures/*20261203*` | Five published Phase 7 runs | VERIFIED | Unchanged by the fixes; `just replay-all` reported 8 runs, 0 did not match (orchestrator, at 3047776). |
| `docs/DECISIONS.md` D-64 to D-68, `docs/RESULTS.md` Phase 7 | Decisions and results | VERIFIED | Present and checked by `just docs-check` and `just py-check`. |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `PdfiumZxingKeyReader` | `InvoiceExtractor` | `IAccessKeyBarcodeReader` | WIRED | Read once per request before the first model call. |
| `InvoiceExtractor` | validator (`KEY_ISSUER_CNPJ_MISMATCH`) | substituted JSON, strict parse, validate | WIRED | Cross-check runs on the substituted key. |
| `EvalEndpoint` | `overrides.access_key_barcode` and `outcome.key` | contract | WIRED | Goldens and endpoint tests. |
| `AgentRunner` approve branch | `RecipientGuardAsync` | `success && Approve` | WIRED | Line 261; the only return for that branch. |
| runner, grader, summary | `key_source` and `repair_effect` blocks | summary additive | WIRED | In all five published summaries. |
| `gate check` | barcode switch | `IDENTITY_CONFIG_KEYS` | WIRED | A mismatched switch is reported naming the key (parametrized test). |

### Data-Flow Trace (Level 4)

| Artifact | Data | Source | Real data | Status |
|----------|------|--------|-----------|--------|
| `key_source` table in RESULTS | per-case source | `outcome.key.key_source` graded in `grader.py` | Yes (published runs) | FLOWING |
| `recipient_guard` in the decision summary | guard record | `AgentRecipientGuard` from the runner | Yes (live decision run: 2 checked, 0 overridden; dc-004 golden shows the override) | FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Every offline gate | `devenv shell -- bash -c 'just check && just replay-gate'` (orchestrator, at 3047776, no code change since) | exit 0: 9 .NET test projects, pytest 3728 plus 40 e2e passed, staleness, docs and secrets gates passed, `gate: OK: 20 cases equal gate-baseline-1` | PASS (relied on) |
| Recipient guard behavior | `dotnet test --project tests/Carimbo.Agent.Tests -- --filter-class "*RecipientGuardTests"` | 46 of 46 passed | PASS |
| Barcode reader behavior | `dotnet test --project tests/Carimbo.Extraction.Tests -- --filter-class "*BarcodeKeyReaderTests"` | 16 of 16 passed | PASS |
| Python fixes | `pytest python/tests/test_key_source.py test_count_misses.py test_gate.py test_readme_drift.py` | 123 passed | PASS |

### Probe Execution

SKIPPED: the phase declares no `probe-*.sh` scripts (conventional or in a PLAN or SUMMARY).

### Requirements Coverage

| Requirement | Source Plans | Description | Status | Evidence |
|-------------|--------------|-------------|--------|----------|
| DGEN-01 | 07-02, 07-03, 07-04, 07-05, 07-08, 07-10, 07-12, 07-13, 07-15 | Barcode-first access key decoded in .NET at extraction with cross-check (`key_source`) (D-64) | SATISFIED | Truths 1, 2, 4 |
| AGT-07 | 07-06, 07-07, 07-11, 07-15 | Agent guard never approves an invoice whose extracted recipient differs from the buyer (D-65) | SATISFIED | Truth 3 |
| MEAS-01 | 07-09, 07-14, 07-15 | Repair ablation with first-pass vs final grades and a repair-damage metric on dev (D-66) | SATISFIED | Truth 5 |

All three IDs appear in the plans' `requirements` fields, are ticked in REQUIREMENTS.md and mapped to Phase 7 as Complete (lines 225 to 227). No ORPHANED requirements.

### Anti-Patterns Found

No `TBD`, `FIXME` or `XXX` debt markers and no stubs in the changed files. The fresh incremental review (`07-REVIEW.md`: 0 critical, 1 warning, 3 info, all advisory) was weighed against the must-haves:

| Finding | Severity | Impact |
|---------|----------|--------|
| WR-01 README lines 5 and 86 still say Phase 7 "is in progress" while the Status row reads Complete (2026-12-03) | Warning | Not a success-criterion failure and not a code defect. It does conflict with the AGENTS.md rule that the README reflects the completed phase before `/gsd-ship`: the mechanical parts hold (Status row `Complete (2026-12-03)` at line 18, the `- Phase 7:` verification bullet at line 349 linking `07-VERIFICATION.md`, decision-record range to D-68, `test_readme_drift.py` green), but the narrative sentences contradict them. Confirmed present at HEAD (`grep` finds both lines). Recommended fix before shipping: two sentence edits, no code. The README also cites the previous review as "0 critical, 3 warnings and 5 info" at line 349, which the replaced `07-REVIEW.md` no longer describes. |
| IN-01 `max_cost` and `cache_mode` still interpolated in the `decisions` recipe scripts | Info | The user's own local CLI, not a trust boundary; the fix report says it was left deliberate. Wording of the recipe comment only. |
| IN-02 `_key_evidence` docstring does not mention the new `None` case | Info | Documentation only; the inline comment at `grader.py:237` states it. |
| IN-03 portable-array test omits `_skeleton-run` and `_dev-split-run` | Info | Test coverage gap on bash older than 4.4 portability; no effect on the goal. |

### Notes and Limits (not gaps)

- The live Haiku decision run did not exercise the override (the model rejected dc-004 itself). The override of a model approve is demonstrated by `RecipientGuardTests`, the scripted dc-004 e2e and the committed golden, and recorded as such in D-68. These are behavioral tests that pass, so the truth is VERIFIED rather than present-only.
- Both test looks are null results (Haiku inconclusive, Sonnet no change), as D-64 predicted. The goal requires that the gain be measured and published, not that there is one.
- The exact-buyer-id misread limit is stated in DECISIONS, RESULTS and README.
- Not re-run by this verifier: the full `just check`, `just replay-all` and `just replay-gate`; they were run by the orchestrator at 3047776, and `git diff-tree` between that point and HEAD shows only `.planning` files changed after it. The `07-VALIDATION.md` (nyquist compliant, 0 gaps) and `07-SECURITY.md` (0 open threats) were re-audited in the same session and were not re-derived here.
- Judgment-tier prohibitions: none declared in the phase plans.

### Human Verification Required

None.

### Gaps Summary

No gaps. All five success criteria hold over the current code after the eight review fixes, backed by passing behavioral tests, the published and keyless-replayable evidence, and the green offline gates. One non-blocking warning is open: the stale "in progress" sentences in README lines 5 and 86 should be corrected before `/gsd-ship` to satisfy the README rule in AGENTS.md. It changes no status of this verification.

---

_Verified: 2026-12-03_
_Verifier: Claude (gsd-verifier)_
