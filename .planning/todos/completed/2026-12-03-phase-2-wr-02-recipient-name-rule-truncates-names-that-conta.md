---
created: 2026-12-03T23:31:09.000Z
title: Phase 2 WR-02: recipient-name rule truncates names that contain a spaced hyphen
area: general
resolves_phase: 9
severity: minor
source: .planning/phases/02-validated-extraction/02-REVIEW-DISPOSITION.md
findings:
  - WR-02
files:
  - dotnet/src/Carimbo.Extraction/PromptCatalog.cs:94
  - docs/DANFE-MAPPING.md:29
  - python/tests/test_danfe_labels.py:86-94
audit_acknowledged:
  milestone: v1.0
  at: 2026-12-03
completed: 2026-12-14
status: completed
---

Phase 2 review WR-02 (warning, open): recipient-name rule is ambiguous for names with ' - '

## Problem

Ledger: `.planning/phases/02-validated-extraction/02-REVIEW-DISPOSITION.md`, id WR-02, severity warning, disposition open.
Ledger title: The recipient-name rule ("up to the ` - ` that starts the address") is ambiguous for names containing ` - `, and no test covers it
Source: `.planning/phases/02-validated-extraction/02-REVIEW.md`, heading `### WR-02: ...` at line 68.
Current location: The rule text now lives in `dotnet/src/Carimbo.Extraction/PromptCatalog.cs:94` (the review cites `InvoiceExtractor.cs:55`, which no longer carries it), restated in `docs/DANFE-MAPPING.md:29`; the test expectation is `python/tests/test_danfe_labels.py:94` (test body `:86-94`).
Status note: the rule moved from `InvoiceExtractor.cs:55` to `PromptCatalog.cs:94`, which still says "up to the ` - ` that starts the address". `docs/DANFE-MAPPING.md:29` repeats it. The `Recipient.Name` schema description (`dotnet/src/Carimbo.Domain/Invoice.cs:203`) now says only "the text after DESTINATARIO:", with no ` - ` bound. `test_danfe_labels.py:94` still asserts `f"DESTINATARIO: {recipient} - " in page` and nothing asserts `" - " not in recipient`, so the finding still holds.

**File:** `dotnet/src/Carimbo.Extraction/InvoiceExtractor.cs:55`, `python/tests/test_danfe_labels.py:94`
**Issue:** The prompt, the `Recipient.Name` schema description and the mapping doc all define the name as the stub text between `DESTINATARIO:` and the first ` - `. A legal name that itself contains ` - ` (common in real razão social, for example `ACME - COMERCIO LTDA`) is truncated by that rule, and the model is told to do exactly that. The current synthetic names (Faker `pt_BR` plus `SINTETICA`) never contain ` - `, so the skeleton cannot expose it.

The Python test builds the expected string as `f"DESTINATARIO: {recipient} - "`. It would pass for such a name, so it does not detect the ambiguity either. The grader would then mark a faithful extraction wrong, or reward the truncated one.

## Solution

**Fix:** Either of these:
- Constrain the datagen name pool so names never contain ` - `, and assert that in `test_danfe_labels.py`: `assert " - " not in recipient`. Record the limitation in `docs/DANFE-MAPPING.md` under the recipient-name assumption.
- Reword the prompt to anchor on the address end instead, for example "the name is everything between `DESTINATARIO:` and the street address that precedes `, CNPJ:` or `, CPF:`". This is robust but needs a new prompt version and pinned hash.

When fixed, set the ledger entry to `fixed` with the commit, and move this file to `.planning/todos/completed/`.
