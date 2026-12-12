# Phase 8: Grader and test findings - Context

**Gathered:** 2026-12-04
**Status:** Ready for planning

<domain>
## Phase Boundary

Settle five carried-over v1.0 review items so that a green `just check` means what it says:

- DEBT-01 (Phase 1 WR-06): the offline grader's jsonschema verdict rejects what the .NET extractor rejects (trailing newline in a pattern-checked field, impossible calendar date).
- DEBT-02 (Phase 2 WR-01): the DANFE totals-label test fails when VALOR DO ICMS, BASE DE CÁLCULO DO ICMS or DESCONTO is dropped or renamed at its printed position.
- DEBT-03 (Phase 4 WR-02): the text-equals-XML test proves every graded string is printed as the DANFE prints it.
- DEBT-04 (Phase 3 WR-03): the compose loopback test sees every published port form and forbids `network_mode: host`.
- DEBT-13: Phase 2 info findings IN-01 to IN-08 each end fixed (or won't-fix with a reason) in `02-REVIEW-DISPOSITION.md`.

Hard limits, from the milestone and not negotiable here: no byte of `data/dataset`, prompt `extract-003` (and its SHA-256 pin), the repair prompt `repair-001`, `evals/reports`, `evals/results`, `evals/fixtures` or `evals/gate/ci-subset.json` changes. No paid model call and no live recipe. `just replay-gate` and `just replay-all` keep matching. New capabilities are out of scope.

</domain>

<decisions>
## Implementation Decisions

### Grader strictness vs frozen evidence (DEBT-01)
- **D-01:** The grader keeps the label `grader-003`. The gate baseline's identity block pins `grader_version: grader-003` (`python/src/carimbo_evals/gate.py` `summary_identity`, `evals/gate/ci-subset.json:53`), and the baseline is frozen, so a version bump is not available. The fix is the review's own: `load_schema_validator` returns a `Draft202012Validator` extended with a full-match `pattern` keyword (`re.fullmatch`) and built with `format_checker=FormatChecker()`. Both schema files use `"format": "date"` only, twice each.
- **D-02:** Proof that no published verdict moves is a regrade-and-compare at verification, not a committed test. Every published run (`evals/reports/*`, `evals/results/*`) is regraded offline with `carimbo-evals grade --run ... --out <scratch>`, and its `schema_validity` block and per-case `schema_valid_jsonschema` / `schema_valid_pydantic` flags are diffed against the committed summaries. The result goes into `08-VERIFICATION.md`. Reason: `replay.score_projection` leaves out `schema_validity` entirely, so a green `just replay-all` / `just replay-gate` cannot show a moved schema-validity count. A pre-discussion scratch scan applied the strict validator to 1,920 model outputs from all fixtures, `evals/results` and `data/contract`, repair attempts included, and found 0 verdict flips. The planner must re-establish that number properly, not cite it.
- **D-03:** If the regrade finds any published case whose schema-valid flag flips, execution stops and asks the user. Nothing is reverted, closed or recorded on its own.
- **D-04:** The tightening is recorded in a new decision record **D-69** in `docs/DECISIONS.md`, refining D-42 (grader-003): what got stricter (full-match patterns, date format), why the label stays `grader-003` (frozen gate identity), and the regrade evidence. The `just docs-check` range in the justfile, AGENTS.md and README.md then reaches D-69 (`test_readme_drift.py` enforces that the ranges match).
- **D-05:** Tests: Python grader tests only. One for a trailing-newline access key, one for a trailing-newline CNPJ, one for `issue_date` `2026-02-30`. Each asserts `schema_valid_jsonschema is False` and that it agrees with `schema_valid_pydantic`. There is no cross-stack parity fixture; the .NET side already pins its own rejection (`Patterns.IsFullMatch`, `DateOnly`). The comment at `python/tests/test_e2e_fake.py:701-705` is reworded to claim agreement with .NET only where a test now shows it, and its stale "deferred to Phase 2, DOM-04" remark is corrected if it no longer holds.
- **D-13:** (decided 2026-12-09 during plan-phase, after research) The grader also rejects a model answer with a duplicate JSON key, matching .NET after IN-07. `_schema_grades` parses with an `object_pairs_hook` that raises on a repeated key and grades the answer `(False, False)` (jsonschema and pydantic both invalid). A Python grader test pins it. Replay-safe: 0 of 3,212 stored JSON-object strings contain a duplicate key. D-69 records it alongside the other grader tightenings.

### Text-equals-XML (DEBT-03)
- **D-06:** Extend fully, and do not narrow. `_graded_strings` covers every graded field of the Invoice schema as the DANFE prints it: number (`000.845.298` mask), series, issue date (`dd/mm/yyyy`), issuer CNPJ/IE/UF, recipient CNPJ or CPF mask, IE and UF, item `cst_csosn` (as printed: origin digit plus CST, e.g. `041`), `cfop`, `icms_*` and `ipi_*` columns, the totals (`icms_base`, `icms_amount`, `icms_st_*`, `products_total`, `freight`, `insurance`, `discount`, `other_expenses`, `ipi_amount`, `invoice_total`), and installments when the XML has them. Amounts stay Decimal-formatted (`pt_br`). Per-item fields are asserted on the item's own printed row, not as page-wide substrings. Totals are asserted next to their label. D-40 keeps its claim, so no superseding note is needed, unless D-07 triggers.
- **D-07:** If the extended test shows that a committed DANFE really does not print a graded value as its XML says (missing, truncated, reformatted), execution stops and asks the user. No automatic exclusion list and no automatic D-40 note. The dataset bytes cannot change in v1.1.

### Guard tests fail when what they guard breaks (DEBT-02, DEBT-03, DEBT-04)
- **D-08:** All three guards get negative tests, not only DEBT-02. Each guard's check is factored into a function that takes the parsed input, and a negative test feeds it doctored input and asserts that it fails:
  - totals labels: a printed CÁLCULO DO IMPOSTO block with VALOR DO ICMS, BASE DE CÁLCULO DO ICMS or DESCONTO dropped or renamed while the ST labels remain;
  - text-equals-XML: a printed text with one value dropped or truncated, including a short per-item value such as a unit or quantity that also appears on another row;
  - compose: a compose document with each bad form listed in D-12.
- **D-09:** DEBT-02 matches positionally: it walks the CÁLCULO DO IMPOSTO block in printed order (between `CÁLCULO DO IMPOSTO` and `TRANSPORTADOR`) and requires each label to be followed by its value, so `VALOR DO ICMS` cannot be satisfied by `VALOR DO ICMS ST`.

### Phase 2 info findings (DEBT-13)
- **D-10:** Fix all eight. A finding is closed won't-fix only if its fix turns out to touch frozen evidence, the prompt pin or the repair prompt text, with that reason in `02-REVIEW-DISPOSITION.md`. Two pre-discussion scans make the code changes replay-safe: 0 of 3,094 cached model outputs (fixtures, `evals/results`, local `.cache/llm`) contain a duplicate JSON key. Per finding:
  - **IN-01:** the Python label test (`python/tests/test_danfe_labels.py`) parses the `field (LABEL)` pairs out of the extract-003 prompt text in `dotnet/src/Carimbo.Extraction/PromptCatalog.cs` and asserts that they equal `_TOTALS_LABELS`. Prompt, PDFs and mapping doc are then tied through one test. Prompt bytes are untouched.
  - **IN-02:** the prompt pin in `ExtractorTests.cs` becomes (version, hash) pairs, for example a dictionary keyed by version, so a hash cannot be edited under an existing version. The current `extract-003` and `repair-001` hashes are unchanged.
  - **IN-03:** one datagen test renders a single case with `tpAmb` 1 into a temporary directory (never `data/skeleton` or `data/dataset`) and asserts that `NOME / RAZÃO SOCIAL <name>` is printed in the DESTINATÁRIO box.
  - **IN-04:** `_read_records` in the grader validates `case_id` against `^[A-Za-z0-9._-]+$`, and the Api refuses to start with a blank `Extraction:Model`. Every committed case id (skeleton, dataset, decision) must pass the regex.
  - **IN-05:** `Wire.EnumNames` and the converter constructor fail fast (`InvalidOperationException`) on an enum with a duplicated value or a `[Flags]` enum, with a test using a test-local enum. The exported schema is unchanged.
  - **IN-06:** add a `RepairFeedback` test asserting the fixed `NULL_VALUE` sentence and that no value is echoed, and keep the dictionary entry, so the repair-feedback text and the repair attempts' cache keys are unchanged. The asymmetry (a null in the first answer is final under D-12, a null in a repair answer uses budget) is recorded as intended in this phase's decision record, refining D-25, either inside D-69 or as a sibling D-70.
  - **IN-07:** `Wire.Create()` sets `AllowDuplicateProperties = false`, with a `Strict_parsing_rejects_a_duplicate_property` test. That makes D-25's "accepts only what the committed schema allows" and the `Wire.Options` doc comment true as written, with no softening.
  - **IN-08:** the null-leaf walk in `NeverThrowsTests.cs` asserts the exact leaf count (28 per the plan summary, or computed from the `Invoice` type graph), and the not-echoed assertions loop over the whole spelling matrix instead of only `"CNPJ"`.

### Compose loopback test (DEBT-04)
- **D-11:** `pyyaml==6.0.3` becomes a pinned direct dev dependency in `python/pyproject.toml`. It is already locked transitively via `datamodel-code-generator==0.83.0`, so no new code enters the environment, but `uv.lock` is updated. The test `yaml.safe_load`s `compose.yaml` and checks every `services.*.ports` entry in short and long syntax.
- **D-12:** A port passes only when its host IP is the literal `127.0.0.1`. It fails on an unquoted entry off loopback, `0.0.0.0`, a bare `"4317:4317"` or container-only `"4317"`, a `/tcp` or `/udp` suffix on a non-loopback mapping, an interpolated host such as `${BIND:-0.0.0.0}`, IPv6 `[::]` (and `[::1]`, which is not the literal), long syntax with `published:` and no `host_ip` or a non-loopback `host_ip`, and any service with `network_mode: host`. The existing image-pin and UI/OTLP-port assertions stay. The committed `compose.yaml` passes unchanged.

### Claude's Discretion
- Plan split and ordering (Python-only guards vs .NET findings, and where the regrade/verification and README task sit), within one PR and with the README task in the last plan.
- Whether the D-25 refinement (IN-06 asymmetry, IN-07 now enforced) shares D-69 or becomes D-70.
- Exact shape of the per-row item matching for wrapped descriptions and multi-page cases, and of installment formatting, as long as D-06's "on its own row / next to its label" holds.
- How the IN-01 test extracts the prompt text from `PromptCatalog.cs` (raw string literal parsing), provided it fails loudly if it extracts nothing.

### Folded Todos
The five pending todos tagged `resolves_phase: 8`, assigned by the v1.1 roadmap. Each moves to `.planning/todos/completed/` when its ledger entries are closed:
- `2026-12-03-phase-1-wr-06-grader-schema-verdict-is-more-lenient-than-net.md`: DEBT-01, ledger `01-REVIEW-DISPOSITION.md` WR-06.
- `2026-12-03-phase-2-wr-01-two-totals-label-assertions-cannot-fail.md`: DEBT-02, ledger `02-REVIEW-DISPOSITION.md` WR-01.
- `2026-12-03-phase-4-wr-02-text-equals-xml-test-does-not-prove-every-grad.md`: DEBT-03, ledger `04-REVIEW-DISPOSITION.md` WR-02.
- `2026-12-03-phase-3-wr-03-compose-loopback-test-checks-only-quoted-short.md`: DEBT-04, ledger `03-REVIEW-DISPOSITION.md` WR-03.
- `2026-12-03-phase-2-open-review-info-findings-in-01-to-in-08.md`: DEBT-13, ledger `02-REVIEW-DISPOSITION.md` IN-01..IN-08.

Each closed ledger row carries its fixing commit (or its won't-fix reason), per the done rule in `.planning/REQUIREMENTS.md`.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Scope and rules
- `.planning/ROADMAP.md` § Phase 8: goal, five success criteria, phase-end README task
- `.planning/REQUIREMENTS.md`: DEBT-01..04, DEBT-13, the done rule, DEBT-17 frozen evidence, Out of Scope
- `AGENTS.md`: recipes, generated-file rules, branching and README-before-ship rules, the `just docs-check` range

### The five todos and their review texts
- `.planning/todos/pending/2026-12-03-phase-1-wr-06-grader-schema-verdict-is-more-lenient-than-net.md`: WR-06 with the suggested validator code
- `.planning/todos/pending/2026-12-03-phase-2-wr-01-two-totals-label-assertions-cannot-fail.md`: WR-01 with the positional-match sketch
- `.planning/todos/pending/2026-12-03-phase-4-wr-02-text-equals-xml-test-does-not-prove-every-grad.md`: WR-02 coverage and weak-oracle analysis
- `.planning/todos/pending/2026-12-03-phase-3-wr-03-compose-loopback-test-checks-only-quoted-short.md`: WR-03 list of invisible port forms
- `.planning/todos/pending/2026-12-03-phase-2-open-review-info-findings-in-01-to-in-08.md`: where each IN text lives
- `.planning/phases/02-validated-extraction/02-REVIEW.md` § Info: IN-01..IN-03 (current text)
- `git show 28162c7:.planning/phases/02-validated-extraction/02-REVIEW.md` lines 105-135: IN-04..IN-08 (not in the current review file)
- `.planning/phases/01-walking-skeleton/01-REVIEW.md` § WR-06; `git show 16b0195:.planning/phases/03-replayable-runs/03-REVIEW.md` line 108 (WR-03); `.planning/phases/04-synthetic-dataset/04-REVIEW.md` § WR-02

### Ledgers to close
- `.planning/phases/01-walking-skeleton/01-REVIEW-DISPOSITION.md` (WR-06)
- `.planning/phases/02-validated-extraction/02-REVIEW-DISPOSITION.md` (WR-01, IN-01..IN-08)
- `.planning/phases/03-replayable-runs/03-REVIEW-DISPOSITION.md` (WR-03)
- `.planning/phases/04-synthetic-dataset/04-REVIEW-DISPOSITION.md` (WR-02)

### Decision records touched
- `docs/DECISIONS.md` § D-42: grader-003 rules (refined by the new D-69)
- `docs/DECISIONS.md` § D-25: parse boundary accepts only what the schema allows (IN-06 asymmetry, IN-07)
- `docs/DECISIONS.md` § D-12: an initial schema_invalid is final (basis of the IN-06 asymmetry)
- `docs/DECISIONS.md` § D-40: "Printed text and renderer fidelity" bullet (kept as is unless D-07 triggers)
- `docs/DECISIONS.md` § D-05: the ground-truth-equals-printed guarantee the text test proves
- `docs/DANFE-MAPPING.md`: recipient-name rule and the `tpAmb` 1 branch (IN-03), label table

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `python/src/carimbo_evals/grader.py` `load_schema_validator` (`@cache`, ~line 121) and `_schema_grades` (~line 127): the one place the validator is built. `grade` (~line 471) and the CLI path (~line 624) both go through it.
- `python/tests/test_dataset_text_equals_xml.py`: `pt_br` (Decimal formatter), `strip`, `_printed` (cached pypdfium2 text), `_graded_strings`. Extend these rather than starting over. `test_tax_groups` already asserts the per-row form `f"{ncm} 0{cst} {cfop}"`.
- `python/tests/test_danfe_labels.py` `_TOTALS_LABELS` and `test_every_totals_label_is_printed` (~line 78).
- `python/tests/test_repo_layout.py` `test_compose_starts_a_pinned_loopback_trace_viewer` (~line 520): keep the image-pin, `:latest` and README assertions, and replace the regex port scan.
- `carimbo-evals grade --run RUN --cases CASES --out DIR`: regrades a stored run into a new directory and never rewrites `evals/results`. This is the tool for D-02.
- `dotnet/tests/Carimbo.Extraction.Tests/ExtractorTests.cs` `TotalsLabels` (~line 118) and `The_prompt_texts_are_pinned_to_their_versions` (~line 152).

### Established Patterns
- `replay.score_projection` compares counts, headline, field_accuracy, items, silent_errors, failure tags and per-case status/correct/wrong, and leaves out `schema_validity`. This is why D-02 exists.
- A text DANFE prints each item on one row in column order `CÓDIGO DESCRIÇÃO NCM/SH CST CFOP UN. QTD. V.UNIT. V.TOTAL BC.ICMS V.ICMS V.IPI %ICMS %IPI`, and each totals label on its own line followed by its value (observed on `nfe-0001`).
- Decision records are superseding/refining entries, never rewrites. Each new D-id extends the `just docs-check` list in the justfile, and the ranges quoted in AGENTS.md and README.md (`test_readme_drift.py`).
- Generated files are never hand-edited; nothing in this phase should touch them.

### Integration Points
- `python/pyproject.toml` + `python/uv.lock`: pyyaml direct dev dependency (D-11).
- `dotnet/src/Carimbo.Domain/Wire.cs` (`Create`, `EnumNames`, converter constructor): IN-05, IN-07.
- `dotnet/src/Carimbo.Api` `Program.cs` / `CreateApp`: IN-04 non-blank `Extraction:Model`.
- `dotnet/src/Carimbo.Extraction/RepairFeedback.cs`: IN-06 test target (no code change).
- `dotnet/tests/Carimbo.Validation.Tests/NeverThrowsTests.cs` (~line 648): IN-08.
- README.md Status row and `- Phase 8:` Verification bullet linking `08-VERIFICATION.md` (last plan).

</code_context>

<specifics>
## Specific Ideas

- Pre-discussion measurements (scratch, not committed; the researcher should re-run them, not cite them): strict validator vs current validator over 1,920 model outputs gives 0 flips; duplicate-key scan over 3,094 outputs gives 0. The scan script is in the session scratchpad and is easy to recreate: extend `Draft202012Validator` with a `re.fullmatch` pattern, add `FormatChecker`, and walk every JSON string in fixtures and results that starts with `{` and contains `"access_key"`.
- Every "stop and ask" (D-03, D-07) is a human checkpoint in the plan, not a branch the executor resolves.

</specifics>

<deferred>
## Deferred Ideas

None. The discussion stayed within phase scope.

### Reviewed Todos (not folded)
The other 11 pending todos also matched by keyword. The v1.1 roadmap assigns them elsewhere:
- Phase 9: Phase 2 WR-02 (recipient names with ` - `), Phase 4 IN-01..IN-08, Phase 4 WR-03 (cli.py docstring), Phase 4 WR-04 (twin barcode tags).
- Phase 10: Phase 1 IN-01..IN-09, Phase 2 WR-04 (outage reserve), Phase 2 WR-05 (gateway disposal), Phase 3 IN-01..IN-03, Phase 3 WR-02 (OTLP endpoint), Phase 3 WR-04 (pricing version on replay).
- Phase 11: Phase 3.1 IN-01..IN-18.

</deferred>

---

*Phase: 08-grader-and-test-findings*
*Context gathered: 2026-12-04*
