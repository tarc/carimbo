---
phase: 07-deterministic-checks
verified: 2026-12-03T19:30:00Z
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
  - "python/src/carimbo_evals/grader.py"
  - "python/src/carimbo_evals/repair_effect.py"
  - "python/src/carimbo_evals/replay.py"
  - "python/src/carimbo_evals/summary.py"
covered_digest: "v4:sha256:ea45c2ef7e11deb4c85bdb4a0778750d5283e44c8c584c01d0be82e6050f995f"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 7: Deterministic checks Verification Report

**Phase Goal:** As a reviewer, I want a misread access key fixed or flagged by a deterministic barcode check and an invoice addressed to another company never approved, so that both known weaknesses are closed by code rather than model judgment, and the gain is measured against the published baseline.
**Verified:** 2026-12-03
**Status:** passed
**Re-verification:** No, initial verification

## Goal Achievement

### Observable Truths (ROADMAP success criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | At intake the DANFE barcode is decoded into the access key, the issuer CNPJ is cross-checked against it, a misread key is fixed or flagged deterministically, and each case records its key source | VERIFIED | `PdfiumZxingKeyReader` renders page 1 (ladder 220, 300 DPI, 25 MP pixel budget checked before render) and accepts only `Identifiers.IsValidAccessKey` texts. `InvoiceExtractor.SubstituteKey` writes the barcode key into the model's JSON before the strict parse, with `KeySources.BarcodeAgreed` or `BarcodeCorrected`, and the validator then runs on the substituted invoice. `KeyAndDateRules` raises `KEY_ISSUER_CNPJ_MISMATCH` when `key[6..20]` differs from the issuer CNPJ. `BarcodeOverrideTests.A_correct_barcode_key_with_a_wrong_issuer_cnpj_is_validation_failed_and_the_cnpj_is_never_overwritten` pins the flag path, and the `A_transposed...`, `One_digit_changed...` and `43_character...` tests pin the fix path. `outcome.key` carries the source. Published summaries show a `Key source` block per run (Haiku dev: `barcode_agreed` 29 of 38). |
| 2 | An unreadable barcode falls back to the model's reading, and those cases are reported separately | VERIFIED | `SubstituteKey` returns the text untouched with `KeySources.ModelFallback` and the reason when the status is not Decoded. `An_unreadable_barcode_leaves_the_model_key_in_place_with_the_reason_recorded` and `...does_not_rescue_a_43_character_key` pin it. Every published summary reports `model_fallback` as its own row (Haiku dev 3 of 16 correct, Sonnet test 13 of 25), and `docs/RESULTS.md` renders it as its own results table row. |
| 3 | The agent guard compares the extracted recipient with the buyer, so a differing recipient is never approved, dc-004 included, whatever the model decides; the exact-buyer-id misread is stated as a limit | VERIFIED | `AgentRunner.RecipientGuardAsync` runs after the status guard on an approve only, reads `get_invoice` and `get_policy` itself, compares ordinally (rule 2 of the labelling), and returns `CodeReject` with `AgentDecidedBy.RecipientGuard` on a mismatch. Every guard failure path goes through `ToolFailed` (escalate), so the guard cannot produce an approve. `RecipientGuardTests` covers dc-004 approve to reject, CPF recipient, reject and escalate untouched, one-character buyer difference, no case folding or trimming, guard calls never reaching the model, and fail-closed on a failed or unreadable call. Golden `data/contract/decision-responses/recipient_guard_override.json` shows dc-004 model approve overridden to reject. The limit is stated in `docs/DECISIONS.md` D-65, `docs/RESULTS.md` and README. |
| 4 | Designed from dev evidence only; the one pre-declared test run per baseline model is compared with Phase 6 using `compare` and McNemar and published | VERIFIED | D-64 and D-67 were committed (3ec9365) before the first reader commit (fbc85f0). FREEZE_SHA `1fa2eaf` is recorded; `git diff 1fa2eaf HEAD -- dotnet python data schema` shows no change, only the justfile differs. Test runs `claude-haiku-5-5-test-20261203t151033z` and `claude-sonnet-5-5-test-20261203t153815z` are published with fixtures. `docs/RESULTS.md` Phase 7 section renders paired McNemar tables from the two committed summaries (Haiku text 57/60 vs 56/60, b=0, c=1, p=1, inconclusive; Sonnet 60/60 vs 60/60, no change), states the null results plainly, and records the image rows as descriptive only. The test-split hygiene rule (`--test-split-barcode-off` on scripted e2e) is recorded in D-64. |
| 5 | If budget allows, a repair budget 0 vs 2 ablation on the dev split is published | VERIFIED | `repair_effect.py` adds the first-pass vs final block (Haiku dev: first pass 30 of 54, final 32 of 54, 2 fixed, 1 damaged of 12 repaired). A literal repair-0 run `claude-haiku-5-5-dev-repair0-20261203t174116z` is published with fixtures and compared against the repair-2 dev report (30 of 54, b 2, c 1, inconclusive), and D-66 and D-68 explain why it is an independent sample and not a paired view. Spend US$0.69386321 of US$5. |

**Score:** 5/5 truths verified, 0 present but behavior-unverified.

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `dotnet/src/Carimbo.Extraction/Barcode/PdfiumZxingKeyReader.cs` | Barcode reader | VERIFIED | Substantive (ladder, pixel budget, five fixed reasons); wired through `IAccessKeyBarcodeReader` into `InvoiceExtractor` and composed in the Api. |
| `dotnet/src/Carimbo.Extraction/InvoiceExtractor.cs` | Key substitution before strict parse | VERIFIED | `SubstituteKey`, `KeyEvidence` threaded into `ExtractionResult` and `outcome.key`; repairs never re-read the barcode (`With_repairs_the_barcode_is_read_once_for_all_three_attempts`). |
| `dotnet/src/Carimbo.Agent/AgentRunner.cs` | Recipient guard | VERIFIED | `RecipientGuardAsync`, `AgentRecipientGuard` record, `RecipientGuard` decided-by value. |
| `python/src/carimbo_evals/{grader,summary,repair_effect,replay,results}.py` | key_source grading, repair_effect, count-misses, replay switch | VERIFIED | Present, wired in the CLI, covered by `test_key_source.py`, `test_repair_effect.py`, `test_count_misses.py`, `test_replay.py`. |
| `evals/reports/*20261203*` and `evals/fixtures/*20261203*` | Five published Phase 7 runs | VERIFIED | `just replay-all` reports 8 runs, 0 did not match. |
| `evals/gate/ci-subset.json` | Gate rebuilt from the Phase 7 dev run | VERIFIED | `just replay-gate`: 20 of 20 cases equal `gate-baseline-1`, 0 declared exclusions. |
| `docs/DECISIONS.md` D-64 to D-68, `docs/RESULTS.md` Phase 7 | Decisions and results | VERIFIED | Present; `just docs-check` ok; results tables are rendered and checked by `just py-check`. |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `PdfiumZxingKeyReader` | `InvoiceExtractor` | `IAccessKeyBarcodeReader keyReader` | WIRED | Read once per request before the first model call; request bytes unchanged (`Every_request_is_equal_with_no_reader...`). |
| `InvoiceExtractor` | validator (`KEY_ISSUER_CNPJ_MISMATCH`) | substituted JSON then strict parse then validate | WIRED | Cross-check runs on the substituted key. |
| `EvalEndpoint` | request `overrides.access_key_barcode` and response `outcome.key` | contract 4 | WIRED | Golden `barcode_corrected` response and `EvalEndpointTests`. |
| `AgentRunner` approve branch | recipient guard | `success && Approve` | WIRED | `RecipientGuardAsync` is the only return for that branch. |
| runner/grader/summary | `key_source` and `repair_effect` blocks | summary v4 additive | WIRED | Present in all five published summaries. |

### Data-Flow Trace (Level 4)

| Artifact | Data | Source | Real data | Status |
|----------|------|--------|-----------|--------|
| `key_source` table in RESULTS | per-case source | `outcome.key.key_source` from the endpoint, graded in `grader.py` | Yes (published runs) | FLOWING |
| `recipient_guard` in decision summary | guard record | `AgentRecipientGuard` from the runner | Yes (dc-004 golden, live decision run: 2 checked, 0 overridden) | FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Every offline gate | `devenv shell -- just check` (run once, at HEAD) | exit 0: build `-warnaserror` 0 warnings, format clean, all .NET test assemblies passed, pytest, schema, datagen, dataset, decision-cases checks, e2e 40 passed, docs ok, secrets ok | PASS |
| Replay of every published run, keyless | `just replay-all` | 8 runs, 0 did not match | PASS |
| CI gate | `just replay-gate` | 20 of 20 cases equal baseline | PASS |
| Pipeline unchanged since test freeze | `git diff 1fa2eaf HEAD -- dotnet python data schema` | empty | PASS |

### Probe Execution

SKIPPED: the phase declares no `probe-*.sh` scripts (conventional or in PLAN/SUMMARY).

### Requirements Coverage

| Requirement | Source Plans | Description | Status | Evidence |
|-------------|--------------|-------------|--------|----------|
| DGEN-01 | 07-02, 07-03, 07-04, 07-05, 07-08, 07-10, 07-12, 07-13, 07-15 | Barcode-first access key decoded in .NET at extraction with cross-check (`key_source`) (D-64) | SATISFIED | Truths 1, 2, 4 |
| AGT-07 | 07-06, 07-07, 07-11, 07-15 | Agent guard never approves an invoice whose extracted recipient differs from the buyer (D-65) | SATISFIED | Truth 3 |
| MEAS-01 | 07-09, 07-14, 07-15 | Repair ablation with first-pass vs final grades and a repair-damage metric on dev (D-66) | SATISFIED | Truth 5 |

All three IDs in the plans' `requirements` fields are present in REQUIREMENTS.md and mapped to Phase 7; no ORPHANED requirements. The unticked boxes and the README Status row "In progress" are expected before this verification and are not gaps.

### Anti-Patterns Found

No TBD/FIXME/XXX debt markers or stubs found in the phase's implementation files. The code review (0 critical, 3 warnings, 5 info, all `open` in the ledger) was judged against the must-haves:

| Finding | Severity | Impact on must-haves |
|---------|----------|---------------------|
| WR-01 `model_access_key_correct` false for no-key outcomes | Warning | Affects only the auxiliary `key_source.model_key_correct` statistic, and only for refused, truncated or non-JSON outcomes. It changes no grade, headline row or key source, and the review states it is latent in the published runs. Does not undermine any truth. |
| WR-02 guard record dropped when the recipient guard's own tool call fails | Warning | The decision is still a fail-closed escalate (`tool_failed`), never an approve, so truth 3 holds. It only undercounts the guard-record telemetry on that path. |
| WR-03 gate identity omits `access_key_barcodes` | Warning | The gate baseline was rebuilt from a barcode-on run and the replay takes the switch from the published summary, so `just replay-gate` is currently correct. It is a hardening gap in drift detection, not a failure of the goal. |
| IN-01 to IN-05 | Info | Documentation drift (README says `decision-1`), count-misses id printing on refusal, justfile portability, a null-bitmap path in the reader. None affects a success criterion. |

### Notes and Limits (not gaps)

- The live Haiku decision run did not exercise the override: the model rejected dc-004 itself. The override of a model approve is demonstrated by `RecipientGuardTests`, the scripted dc-004 e2e and the committed golden, and is recorded as such in D-68. This is behavior-dependent, but it has passing behavioral tests, so it is VERIFIED rather than present-only.
- Both test looks are null results (Haiku inconclusive, Sonnet no change), as D-64 predicted. The goal asks that the gain be measured and published, which it was; it does not require a gain.
- The exact-buyer-id misread limit is stated in DECISIONS, RESULTS and README.
- Judgment-tier prohibitions: none declared in the phase plans.

### Human Verification Required

None.

### Gaps Summary

No gaps. All five success criteria are backed by code, tests and published, replayable evidence, and the full offline suite passes at HEAD. The three review warnings are advisory hardening items and are recommended for triage in a follow-up, but none blocks the phase.

---

_Verified: 2026-12-03_
_Verifier: Claude (gsd-verifier)_
