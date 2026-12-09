# Phase 8: Grader and test findings - Research

**Researched:** 2026-12-08
**Domain:** test-guard hardening (Python grader and pytest guards, a .NET Domain/Api/test change set, YAML parsing of `compose.yaml`) over frozen v1.0 evidence
**Confidence:** HIGH. Almost every claim below was executed or read in this session; the few `[ASSUMED]` items are listed in the Assumptions Log.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**Grader strictness vs frozen evidence (DEBT-01)**
- **D-01:** The grader keeps the label `grader-003`. The gate baseline's identity block pins `grader_version: grader-003` (`python/src/carimbo_evals/gate.py` `summary_identity`, `evals/gate/ci-subset.json:53`), and the baseline is frozen, so a version bump is not available. The fix is the review's own: `load_schema_validator` returns a `Draft202012Validator` extended with a full-match `pattern` keyword (`re.fullmatch`) and built with `format_checker=FormatChecker()`. Both schema files use `"format": "date"` only, twice each.
- **D-02:** Proof that no published verdict moves is a regrade-and-compare at verification, not a committed test. Every published run (`evals/reports/*`, `evals/results/*`) is regraded offline with `carimbo-evals grade --run ... --out <scratch>`, and its `schema_validity` block and per-case `schema_valid_jsonschema` / `schema_valid_pydantic` flags are diffed against the committed summaries. The result goes into `08-VERIFICATION.md`. Reason: `replay.score_projection` leaves out `schema_validity` entirely, so a green `just replay-all` / `just replay-gate` cannot show a moved schema-validity count. A pre-discussion scratch scan applied the strict validator to 1,920 model outputs from all fixtures, `evals/results` and `data/contract`, repair attempts included, and found 0 verdict flips. The planner must re-establish that number properly, not cite it.
- **D-03:** If the regrade finds any published case whose schema-valid flag flips, execution stops and asks the user. Nothing is reverted, closed or recorded on its own.
- **D-04:** The tightening is recorded in a new decision record **D-69** in `docs/DECISIONS.md`, refining D-42 (grader-003): what got stricter (full-match patterns, date format), why the label stays `grader-003` (frozen gate identity), and the regrade evidence. The `just docs-check` range in the justfile, AGENTS.md and README.md then reaches D-69 (`test_readme_drift.py` enforces that the ranges match).
- **D-05:** Tests: Python grader tests only. One for a trailing-newline access key, one for a trailing-newline CNPJ, one for `issue_date` `2026-02-30`. Each asserts `schema_valid_jsonschema is False` and that it agrees with `schema_valid_pydantic`. There is no cross-stack parity fixture; the .NET side already pins its own rejection (`Patterns.IsFullMatch`, `DateOnly`). The comment at `python/tests/test_e2e_fake.py:701-705` is reworded to claim agreement with .NET only where a test now shows it, and its stale "deferred to Phase 2, DOM-04" remark is corrected if it no longer holds.

**Text-equals-XML (DEBT-03)**
- **D-06:** Extend fully, and do not narrow. `_graded_strings` covers every graded field of the Invoice schema as the DANFE prints it: number (`000.845.298` mask), series, issue date (`dd/mm/yyyy`), issuer CNPJ/IE/UF, recipient CNPJ or CPF mask, IE and UF, item `cst_csosn` (as printed: origin digit plus CST, e.g. `041`), `cfop`, `icms_*` and `ipi_*` columns, the totals (`icms_base`, `icms_amount`, `icms_st_*`, `products_total`, `freight`, `insurance`, `discount`, `other_expenses`, `ipi_amount`, `invoice_total`), and installments when the XML has them. Amounts stay Decimal-formatted (`pt_br`). Per-item fields are asserted on the item's own printed row, not as page-wide substrings. Totals are asserted next to their label. D-40 keeps its claim, so no superseding note is needed, unless D-07 triggers.
- **D-07:** If the extended test shows that a committed DANFE really does not print a graded value as its XML says (missing, truncated, reformatted), execution stops and asks the user. No automatic exclusion list and no automatic D-40 note. The dataset bytes cannot change in v1.1.

**Guard tests fail when what they guard breaks (DEBT-02, DEBT-03, DEBT-04)**
- **D-08:** All three guards get negative tests, not only DEBT-02. Each guard's check is factored into a function that takes the parsed input, and a negative test feeds it doctored input and asserts that it fails:
  - totals labels: a printed CÁLCULO DO IMPOSTO block with VALOR DO ICMS, BASE DE CÁLCULO DO ICMS or DESCONTO dropped or renamed while the ST labels remain;
  - text-equals-XML: a printed text with one value dropped or truncated, including a short per-item value such as a unit or quantity that also appears on another row;
  - compose: a compose document with each bad form listed in D-12.
- **D-09:** DEBT-02 matches positionally: it walks the CÁLCULO DO IMPOSTO block in printed order (between `CÁLCULO DO IMPOSTO` and `TRANSPORTADOR`) and requires each label to be followed by its value, so `VALOR DO ICMS` cannot be satisfied by `VALOR DO ICMS ST`.

**Phase 2 info findings (DEBT-13)**
- **D-10:** Fix all eight. A finding is closed won't-fix only if its fix turns out to touch frozen evidence, the prompt pin or the repair prompt text, with that reason in `02-REVIEW-DISPOSITION.md`. Two pre-discussion scans make the code changes replay-safe: 0 of 3,094 cached model outputs (fixtures, `evals/results`, local `.cache/llm`) contain a duplicate JSON key. Per finding:
  - **IN-01:** the Python label test (`python/tests/test_danfe_labels.py`) parses the `field (LABEL)` pairs out of the extract-003 prompt text in `dotnet/src/Carimbo.Extraction/PromptCatalog.cs` and asserts that they equal `_TOTALS_LABELS`. Prompt, PDFs and mapping doc are then tied through one test. Prompt bytes are untouched.
  - **IN-02:** the prompt pin in `ExtractorTests.cs` becomes (version, hash) pairs, for example a dictionary keyed by version, so a hash cannot be edited under an existing version. The current `extract-003` and `repair-001` hashes are unchanged.
  - **IN-03:** one datagen test renders a single case with `tpAmb` 1 into a temporary directory (never `data/skeleton` or `data/dataset`) and asserts that `NOME / RAZÃO SOCIAL <name>` is printed in the DESTINATÁRIO box.
  - **IN-04:** `_read_records` in the grader validates `case_id` against `^[A-Za-z0-9._-]+$`, and the Api refuses to start with a blank `Extraction:Model`. Every committed case id (skeleton, dataset, decision) must pass the regex.
  - **IN-05:** `Wire.EnumNames` and the converter constructor fail fast (`InvalidOperationException`) on an enum with a duplicated value or a `[Flags]` enum, with a test using a test-local enum. The exported schema is unchanged.
  - **IN-06:** add a `RepairFeedback` test asserting the fixed `NULL_VALUE` sentence and that no value is echoed, and keep the dictionary entry, so the repair-feedback text and the repair attempts' cache keys are unchanged. The asymmetry (a null in the first answer is final under D-12, a null in a repair answer uses budget) is recorded as intended in this phase's decision record, refining D-25, either inside D-69 or as a sibling D-70.
  - **IN-07:** `Wire.Create()` sets `AllowDuplicateProperties = false`, with a `Strict_parsing_rejects_a_duplicate_property` test. That makes D-25's "accepts only what the committed schema allows" and the `Wire.Options` doc comment true as written, with no softening.
  - **IN-08:** the null-leaf walk in `NeverThrowsTests.cs` asserts the exact leaf count (28 per the plan summary, or computed from the `Invoice` type graph), and the not-echoed assertions loop over the whole spelling matrix instead of only `"CNPJ"`.

**Compose loopback test (DEBT-04)**
- **D-11:** `pyyaml==6.0.3` becomes a pinned direct dev dependency in `python/pyproject.toml`. It is already locked transitively via `datamodel-code-generator==0.83.0`, so no new code enters the environment, but `uv.lock` is updated. The test `yaml.safe_load`s `compose.yaml` and checks every `services.*.ports` entry in short and long syntax.
- **D-12:** A port passes only when its host IP is the literal `127.0.0.1`. It fails on an unquoted entry off loopback, `0.0.0.0`, a bare `"4317:4317"` or container-only `"4317"`, a `/tcp` or `/udp` suffix on a non-loopback mapping, an interpolated host such as `${BIND:-0.0.0.0}`, IPv6 `[::]` (and `[::1]`, which is not the literal), long syntax with `published:` and no `host_ip` or a non-loopback `host_ip`, and any service with `network_mode: host`. The existing image-pin and UI/OTLP-port assertions stay. The committed `compose.yaml` passes unchanged.

### Claude's Discretion
- Plan split and ordering (Python-only guards vs .NET findings, and where the regrade/verification and README task sit), within one PR and with the README task in the last plan.
- Whether the D-25 refinement (IN-06 asymmetry, IN-07 now enforced) shares D-69 or becomes D-70.
- Exact shape of the per-row item matching for wrapped descriptions and multi-page cases, and of installment formatting, as long as D-06's "on its own row / next to its label" holds.
- How the IN-01 test extracts the prompt text from `PromptCatalog.cs` (raw string literal parsing), provided it fails loudly if it extracts nothing.

### Deferred Ideas (OUT OF SCOPE)
None. The discussion stayed within phase scope.

Reviewed todos not folded (other phases): Phase 9: Phase 2 WR-02, Phase 4 IN-01..IN-08, Phase 4 WR-03, Phase 4 WR-04. Phase 10: Phase 1 IN-01..IN-09, Phase 2 WR-04, Phase 2 WR-05, Phase 3 IN-01..IN-03, Phase 3 WR-02, Phase 3 WR-04. Phase 11: Phase 3.1 IN-01..IN-18.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| DEBT-01 | Offline grader's schema verdict rejects what .NET rejects (trailing newline, impossible date), a test for each | Validator recipe verified (old: jsonschema `True`, pydantic `False`; new: both `False`); 14-run regrade shows 0 flips; pyright/ruff clean; D-01 label stays. See "DEBT-01" and "Regrade procedure". |
| DEBT-02 | Totals-label test fails when VALOR DO ICMS / BASE DE CÁLCULO DO ICMS / DESCONTO missing at its printed position | Printed block layout dumped; positional walk prototype passes on the 3 skeleton cases and fails on drop/rename. See "DEBT-02". |
| DEBT-03 | Text-equals-XML proves every graded string printed as the DANFE prints it | Prototype over all 90 text cases: every graded field verifies; item region equals the concatenated expected rows in all 90 cases. No D-07 trigger found. See "DEBT-03". |
| DEBT-04 | Compose loopback test sees every published port form and `network_mode: host` | Reference checker verified against every D-12 form and the committed file; sexagesimal-int pitfall found; lock diff verified offline. See "DEBT-04". |
| DEBT-13 | IN-01..IN-08 each fixed or closed with reason | Every target located (file:line), approach verified by scratch compile/run; IN-04 grader half already shipped in `f3a5007`. See "DEBT-13". |
</phase_requirements>

## Summary

All five requirements are test-and-guard hardening with one small production change set (grader validator, `Wire.cs`, `Program.cs`). None needs a new capability, a model call or a change to frozen evidence. The key research results, all executed this session: (1) the strict validator (full-match `pattern` + `FormatChecker()`) flips **0** verdicts over 1,920 stored model outputs and over 14 regraded published runs (682 case rows), so D-03 does not trigger; (2) an extended text-equals-XML check that builds the expected value of **every** graded Invoice field from `invoice_from_xml` and the DANFE's own print forms passes on all 90 text-layer cases, so D-07 does not trigger either; (3) `AllowDuplicateProperties = false` exists on .NET 10, rejects duplicates with `JsonException`, leaves the exported Invoice and Decision schemas byte-identical, and no committed JSON or cached model output contains a duplicate key.

Four things the CONTEXT did not know, and the planner must act on: IN-04's grader half (`CASE_ID_RE` in `_read_records`) already shipped in commit `f3a5007` and is tested, so only the Api blank-model check and a committed-ids test remain; the `StrictEnumJsonConverter` constructor failure surfaces as `TargetInvocationException`, not `InvalidOperationException`, unless the check runs in `CreateConverter` before `Activator.CreateInstance`; PyYAML turns an unquoted `53:53` port into the integer 3233 (YAML 1.1 sexagesimal), so the compose checker must treat any non-string, non-mapping port as a failure; and after IN-07 the .NET parser rejects a duplicate key that the Python grader (both `json.loads` and pydantic) still accepts, a new asymmetry with zero committed instances (Open Question 1).

`carimbo-evals grade` cannot regrade `evals/reports/*` (no `cases.jsonl` there), but a keyless `carimbo-evals replay --report ... --out <scratch>` through `just _with-replay-api` rebuilds a gradable run directory from the committed fixtures in about 14 s per report, and `grade` regrades `evals/results/*` directly. Both were run; the exact procedure is below.

**Primary recommendation:** Implement exactly as D-01..D-12 decide, using the verified recipes in this document; treat D-03 and D-07 as conditional human checkpoints that this research found untriggered but the executor must re-confirm with the committed scripts; run the regrade evidence after the grader change and before D-69 is written.

## Project Constraints (from CLAUDE.md / AGENTS.md)

- Commands run from the repo root; `just check` is the one offline gate (`dotnet-check py-check schema-check datagen-check dataset-check decision-cases-check e2e docs-check secrets-check`). [VERIFIED: justfile `check:` recipe]
- No paid model call and no live recipe; never read or print a provider key. The replay recipes and `read_only` modes need no key (D-12/D-53). [CITED: AGENTS.md "Secrets and live calls"]
- Pin exact versions, no floating ranges; English for code, docs and commit messages; LF endings. [CITED: AGENTS.md Conventions]
- Generated files are never hand-edited (`schema/*.json`, `python/src/carimbo_models/generated.py`, `data/skeleton/*`, `data/dataset/*`, `data/decision/*`, `data/contract/*-responses/*`). Nothing in this phase touches them. [CITED: AGENTS.md]
- Frozen evidence: no byte of `data/dataset`, prompt `extract-003` (SHA-256 `be77df54dc23bdec817b572c18c40645bd15370e4b7796b96658f45bc056ac53`) or `repair-001` (`6ee06c849022369fca6b28c347180a4dc6ea55170d74701c4ef837c35bcaa0a4`), `evals/reports`, `evals/results`, `evals/fixtures`, `evals/gate/ci-subset.json` changes. [VERIFIED: dotnet/tests/Carimbo.Extraction.Tests/ExtractorTests.cs:173 `PinnedExtractPromptSha256 = "be77df54dc23bdec817b572c18c40645bd15370e4b7796b96658f45bc056ac53"`, :178 `PinnedRepairPromptSha256 = "6ee06c849022369fca6b28c347180a4dc6ea55170d74701c4ef837c35bcaa0a4"`]
- xUnit v3 on Microsoft.Testing.Platform; use xUnit `Assert`, never FluentAssertions. [CITED: AGENTS.md]
- Branching: phase branch `gsd/phase-08-grader-and-test-findings`, one PR into `main`, merge commit. README must reflect the phase before `/gsd-ship`; `test_readme_drift.py` enforces the mechanical parts. [CITED: AGENTS.md "Branching and pull requests"]
- User global rules relevant here: run commands through `devenv shell -- <cmd>` when a tool is missing (here `dotnet`, `uv`, `just`, `node`, `docker` are all already on PATH, see Environment Availability); never edit Nix-managed system config; `git push` is never piped.
- A project skill directory (`.claude/skills`, `.agents/skills`) does not exist. [VERIFIED: ls returned "No such file"]

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Offline schema verdict (jsonschema + pydantic flags) | Python eval harness (`carimbo_evals.grader`) | .NET extractor is the reference behavior | The flags are computed offline from `raw_output`; .NET `Patterns.IsFullMatch` + `DateOnly` is the behavior to match |
| Printed-label / printed-text guards | Python pytest over committed PDFs and XML | `docs/DANFE-MAPPING.md`, prompt text (IN-01) | Tests read data files only; no runtime tier |
| Compose exposure guard | Python pytest over `compose.yaml` | CI (`just py-check`) | A static-file contract test |
| Parse boundary (`Wire.Options`) strictness | .NET Domain (`Carimbo.Domain.Wire`) | Extraction (`InvoiceExtractor.Parse`) catches `JsonException` | The one options object drives parser, schema export and all agents |
| Startup configuration validation | .NET Api composition root (`Program.CreateApp`) | — | Same place as `MaxRepairs`/`MaxTokens` checks |
| Repair feedback text and prompt pins | .NET Extraction + its test project | Python label test (IN-01 reads `PromptCatalog.cs`) | Prompt bytes must stay frozen; only tests change |
| Decision records / ledgers / README | Docs (`docs/DECISIONS.md`, `.planning/**/REVIEW-DISPOSITION.md`, README) | `test_readme_drift.py` enforces ranges | Process artifacts with mechanical drift checks |

## Standard Stack

No new library enters the project. One existing transitive package becomes a direct dev dependency.

### Core (already in the repo, versions as pinned)
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| jsonschema | 4.26.0 | Draft 2020-12 validation; `validators.extend`, `FormatChecker` | Already the grader's engine. [VERIFIED: python/pyproject.toml `"jsonschema==4.26.0"`; `uv run python` printed `4.26.0`] |
| pydantic | 2.13.5 | Strict model validation (second verdict) | [VERIFIED: python/pyproject.toml] |
| pypdfium2 | 5.13.0 | Printed-text extraction for the DANFE tests | Already used by `test_dataset_text_equals_xml.py` [VERIFIED: python/pyproject.toml] |
| pytest | 9.1.1 | Python tests | [VERIFIED: python/pyproject.toml] |
| xUnit v3 (`xunit.v3`) | 4.0.1 | .NET tests | [CITED: .claude/CLAUDE.md stack table] |
| System.Text.Json | in-box .NET 10 (`AllowDuplicateProperties` present) | Parse boundary | [VERIFIED: scratch run, SDK 10.0.400, `AllowDuplicateProperties=True` default, settable] |

### Supporting (new direct dev dependency)
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| pyyaml | 6.0.3 | `yaml.safe_load` of `compose.yaml` (DEBT-04) | D-11. Already locked transitively; `uv.lock` gains two lines. Use `safe_load` only. |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| pyyaml direct dev dep | `docker compose config` normalization | Needs Docker and interpolation env; fails the "offline, no daemon" test style. Docker 29.9.3 is installed here, but a reviewer's CI job for py-check may not have it. Rejected by D-11. |
| `validators.extend` with `pattern` keyword | pre-anchoring every pattern, or wrapping `iter_errors` | Extending is the review's own recipe, one place, and verified. |

**Installation (D-11):**
```bash
# python/pyproject.toml [dependency-groups] dev: add the line   "pyyaml==6.0.3",
uv lock --project python          # offline works; verified diff = 2 added lines (see below)
uv sync --project python --locked
```

**Version verification:** `pyyaml` 6.0.3 was uploaded 2025-09-25 (PyPI JSON); PyPI's latest is 6.0.4 (2026-11-20). D-11 pins 6.0.3 because that is what `uv.lock` already holds with hashes; do not bump. [VERIFIED: curl https://pypi.org/pypi/pyyaml/json this session; uv.lock lines 1240-1242 `name = "pyyaml"` / `version = "6.0.3"`]

Lock diff, measured in a scratch copy with `uv lock --offline` after adding the dev dependency: exactly two added lines in `uv.lock`, `{ name = "pyyaml" },` in the project's `dev` dependency list and `{ name = "pyyaml", specifier = "==6.0.3" },` in `requires-dev`. [VERIFIED: diff run in scratchpad `locktest/`]

## Package Legitimacy Audit

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| pyyaml 6.0.3 | PyPI | 6.0.3 uploaded 2025-09-25; project since 2006 | n/a (PyPI API gives none) | github.com/yaml/pyyaml (homepage pyyaml.org) | **SUS** (seam reasons: `too-new`, `unknown-downloads`) | Flagged. The seam read the newest upload (6.0.4, 2026-11-20) as the package age; the pinned 6.0.3 is 14 months old and already in `uv.lock` with registry hashes as a dependency of the pinned `datamodel-code-generator==0.83.0`. Planner: add one `checkpoint:human-verify` before the `uv lock`, per protocol; it is a confirm-only step, no new code enters the environment. |

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** pyyaml (see above)

`gsd_run query package-legitimacy check --ecosystem pypi pyyaml` returned the SUS verdict quoted above. No `postinstall` concept applies to PyPI wheels. No other package is added.

## Architecture Patterns

### System Architecture Diagram

```
                         frozen evidence (read only)
 evals/fixtures/* ----+     evals/reports/*  evals/results/*   data/dataset  data/skeleton
                      |            |               |               |              |
   DEBT-01            v            v               v               v              v
 raw model text --> [load_schema_validator]   [regrade driver]   [text-equals-XML]  [label test]
                     Draft202012 + fullmatch   grade / replay       invoice_from_xml    positional walk
                     pattern + FormatChecker   --out <scratch>      + pypdfium2 text    CÁLCULO block
                          |                         |                    |                  |
                          v                         v                    v                  v
              schema_valid_jsonschema      diff vs committed       pure check fn(parsed) -> problems
              == pydantic verdict          summaries (0 flips)     + negative test feeds doctored input
                                                   |
   DEBT-04                                         v                       DEBT-13
 compose.yaml --yaml.safe_load--> check fn(dict) -> problems     Wire.cs (EnumNames, CreateConverter,
   ports short/long, network_mode   + negative parametrized         AllowDuplicateProperties=false)
                                                                  Program.cs (Extraction:Model non-blank)
   IN-01: PromptCatalog.cs Extract003 literal --regex--> field (LABEL) pairs == _TOTALS_LABELS
   IN-02: ExtractorTests pins dict[version] -> sha256
   Records: docs/DECISIONS.md D-69 (+D-70?), justfile/AGENTS/README range, 4 ledgers, 5 todos, README row
```

### Recommended file touch list (no new directories)
```
python/src/carimbo_evals/grader.py          # DEBT-01: validator
python/pyproject.toml, python/uv.lock       # DEBT-04: pyyaml
python/tests/test_grader.py                 # DEBT-01 tests (near line 448)
python/tests/test_e2e_fake.py               # DEBT-01: comment at 701-705
python/tests/test_danfe_labels.py           # DEBT-02 walk + IN-01 + IN-03 (or test_datagen.py)
python/tests/test_dataset_text_equals_xml.py# DEBT-03
python/tests/test_repo_layout.py            # DEBT-04 (test at line 520)
dotnet/src/Carimbo.Domain/Wire.cs           # IN-05, IN-07
dotnet/src/Carimbo.Api/Program.cs           # IN-04 (blank model)
dotnet/tests/Carimbo.Domain.Tests/DomainTests.cs         # IN-05, IN-07, IN-08 (echo loop)
dotnet/tests/Carimbo.Extraction.Tests/ExtractorTests.cs  # IN-02
dotnet/tests/Carimbo.Extraction.Tests/RepairLoopTests.cs # IN-06
dotnet/tests/Carimbo.Validation.Tests/NeverThrowsTests.cs# IN-08
dotnet/tests/Carimbo.Api.Tests/EvalEndpointTests.cs      # IN-04 Api (extend the Theory at line 773)
docs/DECISIONS.md, justfile, AGENTS.md, README.md        # D-69 + range
.planning/phases/{01,02,03,04}-*/..-REVIEW-DISPOSITION.md, .planning/todos/, README Status row
```

### Pattern 1: guard = pure function over parsed input + negative test (D-08)
**What:** each guard exposes `problems(parsed) -> list[str]`; the real test feeds committed data and asserts `== []`; a parametrized negative test feeds doctored data and asserts a specific problem. The repo already uses this shape in `test_readme_drift.py` (`status_drift`, `docs_range_drift`). [VERIFIED: python/tests/test_readme_drift.py lines 297-400]
**When to use:** DEBT-02, DEBT-03, DEBT-04.

### Pattern 2: positional label walk (DEBT-02), verified on the 3 skeleton cases
```python
# Source: prototype run in this session (scratchpad walk.py); labels from _TOTALS_LABELS (test_danfe_labels.py:29)
ORDER = ["icms_base", "icms_amount", "icms_st_base", "icms_st_amount", None,   # None = VALOR APROX. TRIBUTOS
         "products_total", "freight", "insurance", "discount", "other_expenses", "ipi_amount", "invoice_total"]
AMT = r"-?\d{1,3}(?:\.\d{3})*,\d{2}"

def totals_block_problems(page: str) -> list[str]:        # page = _collapse()d text of page 1
    start = page.index("CÁLCULO DO IMPOSTO") + len("CÁLCULO DO IMPOSTO")
    block = page[start:page.index("TRANSPORTADOR", start)].strip()
    pos, problems = 0, []
    for field in ORDER:
        label = _TOTALS_LABELS[field] if field else "VALOR APROX. TRIBUTOS"
        m = re.compile(re.escape(label) + r" (" + AMT + r")(?: |$)").match(block, pos)
        if m is None:
            return [f"{field or 'aprox'}: expected {label!r} then an amount at {block[pos:pos+40]!r}"]
        pos = m.end()
    return [f"unexpected text after the last total: {block[pos:][:40]!r}"] if block[pos:].strip() else problems
```
Measured: returns `[]` on `case-001`, `case-002`, `case-003`; dropping `VALOR DO ICMS 0,00` fails with `icms_amount: expected 'VALOR DO ICMS' then an amount at 'BASE DE CÁLCULO DO ICMS ST 0,00 VALOR DO'`; renaming `DESCONTO`→`DESCONT` fails at `discount`. `.match` (not `.search`) at the cursor is what makes `VALOR DO ICMS` unable to match `VALOR DO ICMS ST`. [VERIFIED: scratchpad run]

### Pattern 3: item region equality (DEBT-03), verified on all 90 text cases
Item rows print on one line, except (a) a long description wraps over extra lines with the NCM/CST/CFOP tail on a later line, and (b) a 3-letter unit such as `PAR` wraps mid-token (`PA` / `R`). Per-column matching on a line therefore fails for 434 of 1,925 items. The robust form that still proves "on its own row, in order": take the lines of each page strictly between the column-header line and `DADOS ADICIONAIS` (or the end of the page when that line is absent, the last page of a multi-page case), concatenate with all whitespace stripped, and require it to **equal** the concatenation of the expected rows `code description ncm cst_csosn cfop unit quantity unit_price total icms_base icms_amount ipi_amount icms_rate ipi_rate` (each stripped). Measured: equal in 90 of 90 cases, and every expected row starts at a line start. [VERIFIED: scratchpad `proto2.py`, `proto3.py`]

Both header variants occur and must both be accepted (`CST` for CRT 3, `CSOSN` for CRT 1/4):
`CÓDIGO DESCRIÇÃO DOS PRODUTOS / SERVIÇOS NCM/SH CST CFOP UN. QTD. V.UNIT. V.TOTAL BC.ICMS V.ICMS V.IPI %ICMS %IPI` and the same with `CSOSN`. [VERIFIED: pdf text of nfe-0001 and nfe-0046]

### Anti-Patterns to Avoid
- **Page-wide `in` substring for a short per-item value** (`UN`, `31,6096`): satisfied by any other row. The region-equality form above removes the weakness.
- **`Activator.CreateInstance` for a converter whose constructor throws**: STJ-visible exception becomes `TargetInvocationException` (see Pitfall 3).
- **Citing the pre-discussion scan numbers**: re-run the scripts in the Appendix; the counts below are this session's.
- **Rewriting an existing decision record**: add D-69 and stamp `**Refined by:** D-69 (date)` on the refined records, as D-60 and D-42 already do. [VERIFIED: docs/DECISIONS.md lines 944 `**Refined by:** D-49 (2026-11-06)`, 1341 `**Refined by:** D-68 (2026-12-03)`]

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Date validity (`2026-02-30`) | Own date regex or `datetime` parse in the grader | `jsonschema.FormatChecker()` `date` check | In 4.26.0 `is_date` is `bool(_RE_DATE.fullmatch(instance) and date.fromisoformat(instance))`; it rejects `2026-02-30`, `20260228`, `2026-W07-1`, `2026-02-28\n`, Arabic-Indic digits, `2026-2-28` (all executed). No extra package needed. |
| Full-string pattern semantics | Rewriting the schema patterns | `validators.extend(Draft202012Validator, {"pattern": ...})` using `re.fullmatch` | Review's own fix; schema files stay generated and unchanged. |
| YAML port parsing | Regex over `compose.yaml` text | `yaml.safe_load` + a checker over the dict | The current regex only sees quoted short syntax. |
| Raw-string-literal prompt parsing | Compiling C# or reflection from Python | One regex over the `Extract003` literal in `PromptCatalog.cs` | Verified to yield exactly the 11 pairs equal to `_TOTALS_LABELS`. |
| DANFE text assembly | A second XML-to-wire mapper in the test | `carimbo_evals.ground_truth.invoice_from_xml` | It is the graded truth; the test then proves the printed text equals what the grader grades. |

**Key insight:** every defect here is a check that is satisfied by something other than what it names. The fix pattern is the same each time: tie the check to position or identity (label then value, row then row, host IP literal) and prove it can fail.

## Common Pitfalls

### Pitfall 1: Python `$` and `fullmatch` vs the old `search`
**What goes wrong:** the stock `pattern` keyword uses `re.search`; `^...$` also accepts a trailing `\n` in Python. **Why:** Python `$` matches before a final newline. **How to avoid:** `re.fullmatch` (verified: `"…\n"` fails with it for access key and CNPJ). All ten distinct schema patterns are ASCII classes with `{n}` repeats and one alternation, so ECMA-262 and Python semantics coincide on them. **Warning signs:** a future pattern using `\d`, lookarounds or `(?i)` would diverge; none exists. [VERIFIED: `grep '"pattern"' schema/invoice.schema.json` output reviewed, 10 distinct patterns]

### Pitfall 2: the 2 validator type annotations
`validators.extend` returns a class that is not a `Draft202012Validator`. `load_schema_validator`, `_schema_grades` and `grade_case`'s `validator:` parameter (grader.py lines 121, 127, 374) must be re-annotated to `jsonschema.protocols.Validator`. With that change `pyright -p python` reports 0 errors and `ruff check` passes. Two other tests call `load_schema_validator(...).iter_errors(...)` (`test_dataset_ground_truth.py:48`, `test_tax_groups.py:133`) and keep passing (1,166 tests passed in the scratch copy). [VERIFIED: scratch run]

### Pitfall 3: converter constructor failure is wrapped
**What goes wrong:** a test expecting `InvalidOperationException` from `JsonSerializer.Serialize(new Holder(Aliased.A), Wire.Options)` gets `TargetInvocationException`. **Why:** `StrictEnumJsonConverter.CreateConverter` builds the converter with `Activator.CreateInstance` (Wire.cs:244), and the check lives in the constructor, which calls `Wire.EnumNames`. **How to avoid:** call `Wire.EnumNames(typeToConvert)` once in `CreateConverter`, before `Activator.CreateInstance`. Verified: with that line, serialize and deserialize of an aliased or `[Flags]` enum throw `InvalidOperationException` directly (not wrapped by STJ). [VERIFIED: scratch project `in05/`, output "serialize alias: InvalidOperationException / inner :"]

### Pitfall 4: unquoted `NN:NN` ports become integers
PyYAML (YAML 1.1) parses `- 53:53` as base-60 integer 3233, silently dropping the host/container meaning. `- 4317:4317` stays a string (second group is not a valid sexagesimal digit pair). A checker that only inspects strings and mappings would skip it. Treat every port that is neither `str` nor `dict` as a failure. [VERIFIED: `yaml.safe_load` run, `int 3233`]

### Pitfall 5: `[::]:4317:4317` unquoted is a YAML parse error
`yaml.safe_load` raises `ParserError` for an unquoted IPv6 short port (it reads `[` as a flow sequence). Real compose would also reject it, so only the quoted form needs a negative test; do not put the unquoted form in a doctored dict literal. [VERIFIED: ParserError at "expected the node content, but found ':'"]

### Pitfall 6: SUS verdict on pyyaml is an artifact
See the audit; the planner still inserts a confirm step but must not bump to 6.0.4.

### Pitfall 7: README Status row vs ROADMAP order
`status_drift` fails if README says `Complete` before `.planning/ROADMAP.md` marks Phase 8 Complete, and fails if ROADMAP says Complete and README does not match `Complete (YYYY-MM-DD)`; `verification_drift` then needs the `- Phase 8:` bullet linking an existing `08-VERIFICATION.md`. Both files change in the same step at the end, after verification. [VERIFIED: python/tests/test_readme_drift.py `status_drift` lines 87-121; README.md:19 currently `Not started`; ROADMAP progress row `| 8. Grader and test findings | 0/? | Not started | - |`]

### Pitfall 8: after IN-07, Python accepts what .NET now rejects
`json.loads('{"k":"a","k":"b"}')` and pydantic `model_validate_json(..., strict=True)` both keep the last value. Zero committed or cached output has a duplicate key (scans below), so nothing moves, but the new asymmetry should be decided (Open Question 1) and at minimum stated in D-69.

### Pitfall 9: ledger edits are manual and must keep counts consistent
The ledger builder only reconciles `## Fixed Issues` in a `REVIEW-FIX.md`; precedent (`c40810a`) edited the frontmatter `disposition:`, the table row and the `open:` count by hand, with `Source` such as `plan 03-06 (f99158c)`. After editing, read the table instead of trusting an exit status. [CITED: project memory review-fix-report-format; VERIFIED: `git show c40810a`]

## Code Examples

### DEBT-01 validator (verified: pyright 0 errors, ruff clean, regrade 0 flips)
```python
# Source: scratch copy of python/src/carimbo_evals/grader.py (real file unchanged); jsonschema 4.26.0 validators.extend
from jsonschema import Draft202012Validator, FormatChecker, validators
from jsonschema.exceptions import ValidationError as SchemaValidationError
from jsonschema.protocols import Validator

def _full_match_pattern(validator: Any, pattern: str, instance: object, schema: Any) -> Any:
    if isinstance(instance, str) and re.fullmatch(pattern, instance) is None:
        yield SchemaValidationError(f"{instance!r} does not match {pattern!r}")

_StrictValidator = validators.extend(Draft202012Validator, {"pattern": _full_match_pattern})

@cache
def load_schema_validator(schema_path: Path) -> Validator:
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return _StrictValidator(schema, format_checker=FormatChecker())
```
Before/after through the real `_grade(_record(...))` helpers of `tests/test_grader.py` on `case-001`:

| mutation | old jsonschema / pydantic | new jsonschema / pydantic |
|---|---|---|
| none | True / True | True / True |
| `access_key + "\n"` | **True** / False | False / False |
| `issuer.cnpj + "\n"` | **True** / False | False / False |
| `issue_date = "2026-02-30"` | **True** / False | False / False |
| `issue_date = "20260228"` | **True** / False | False / False |

[VERIFIED: scratchpad `probe_grade.py`, both modes]. New tests (D-05) sit next to `test_printed_cnpj_form_is_graded_equal_to_the_plain_form` (test_grader.py:448) and use `_invoice`, `_set`, `_record`, `_grade`; `case-001` has no installments, so an installment `due_date` test needs a case that has them (optional).

### DEBT-02/03 helper contract
```python
# One printed page = list[str] lines (NFC, whitespace collapsed per line, trailing space trimmed).
def printed_problems(invoice: dict[str, Any], pages: list[list[str]]) -> list[str]: ...
# Real test: for each of the 90 text cases, printed_problems(invoice_from_xml(xml), pages) == []
# Negative tests: copy pages, drop/truncate one value, assert a problem naming the field.
```
Expected print forms, all verified on the 90 cases (lines as pypdfium2 returns them, `\r\n` split, each line collapsed):

| Invoice field | Printed as | Where |
|---|---|---|
| `access_key` | 11 groups of 4 digits (`4326 0325 ...`) | line after `CHAVE DE ACESSO`; compare with whitespace stripped |
| `number` | `Nº 000.845.298` (also `Nº000.845.298`, `NºNNN` header) | `f"{number:09d}"` as `NNN.NNN.NNN` |
| `series` | `SÉRIE 6` | whole line |
| `issue_date` | `16/03/2026` | line after `DATA DA EMISSÃO` |
| `operation_nature` | verbatim | line after `NATUREZA DA OPERAÇÃO` |
| `issuer.cnpj` | `25.425.810/0001-10`; alphanumeric `7V.W4V.4SF/0001-24` | line after the label `INSCRIÇÃO ESTADUAL DO SUBST. TRIB CNPJ / CPF` (the renderer puts the issuer CNPJ under that label) |
| `issuer.ie` | verbatim (`ISENTO` or digits) | line after the first `INSCRIÇÃO ESTADUAL` line; absent IE prints no value |
| `issuer.uf` | `<municipio> - RS` | a line ending ` - RS` in the issuer block |
| `recipient.tax_id` | CNPJ mask, or CPF `296.409.924-37` | line after the first `CNPJ / CPF` line of DESTINATÁRIO |
| `recipient.ie` | verbatim | line after the second plain `INSCRIÇÃO ESTADUAL` line; no value prints when null |
| `recipient.uf` | `RJ` | line after `FONE / FAX UF` |
| `recipient.name` | stub only: `DESTINATARIO: <name> - <address>` (homologation) | existing test `..._the_stub_prints_the_name` covers the skeleton; stripped-substring is fine here |
| item row | `code description ncm cst_csosn cfop unit qtd(4,pt) v.unit(4,pt) total(2,pt) bc.icms icms ipi %icms %ipi` | region equality (Pattern 3); `cst_csosn` prints as origin digit + CST (`041`) or origin + CSOSN (`0103`) |
| totals (11) | label line, then amount line | positional walk shares DEBT-02's block |
| installments | `001 21/07/2026 137.974,48` triples, several per line, after `FATURA / DUPLICATAS` | substring `f"{number} {dd/mm/yyyy} {pt_br(amount)}"` per installment in the joined text; 76 installments in 36 cases verified |

The totals block label `VALOR DO ICMS ST ` carries a trailing space in the PDF text, so collapse/trim each line. Totals amounts use the same `pt_br(Decimal(...), 2)` the file already defines. [VERIFIED: pdf dumps of nfe-0001, nfe-0002, nfe-0004, nfe-0006, nfe-0007, nfe-0037, nfe-0046]

### DEBT-04 reference checker (verified against every D-12 form and the committed file)
```python
# Source: scratchpad composecheck.py; committed compose.yaml returns []
_LOOPBACK_SHORT = re.compile(r"127\.0\.0\.1:(?:\d+(?:-\d+)?)?:?\d+(?:-\d+)?(?:/(?:tcp|udp|sctp))?")

def compose_exposure_problems(compose: Any) -> list[str]:
    problems: list[str] = []
    services = compose.get("services") if isinstance(compose, dict) else None
    if not isinstance(services, dict) or not services:
        return ["compose.yaml has no services mapping"]
    for name, service in services.items():
        if str(service.get("network_mode", "")).strip().lower() == "host":
            problems.append(f"service {name}: network_mode host")
        for port in service.get("ports", []):
            if isinstance(port, dict):
                if port.get("host_ip") != "127.0.0.1":
                    problems.append(f"service {name}: long-syntax port {port!r} has host_ip {port.get('host_ip')!r}")
            elif isinstance(port, str):
                if _LOOPBACK_SHORT.fullmatch(port) is None:
                    problems.append(f"service {name}: port {port!r} is not 127.0.0.1:HOST:CONTAINER")
            else:
                problems.append(f"service {name}: port {port!r} is a {type(port).__name__}, not a string or mapping")
    return problems
```
Measured: each of `0.0.0.0:4317:4317`, `4317:4317`, `4317`, `4317:4317/tcp`, `0.0.0.0:4317:4317/udp`, `${BIND:-0.0.0.0}:4317:4317`, `[::]:4317:4317`, `[::1]:4317:4317`, `localhost:4317:4317`, `127.0.0.2:...`, a long-syntax port with no `host_ip` or `host_ip: 0.0.0.0`, `network_mode: host` / `HOST`, and the int `3233` yields exactly one problem; `127.0.0.1:4317:4317`, `.../tcp`, `.../udp`, a range and `127.0.0.1::4317` and a long port with `host_ip: 127.0.0.1` yield none. Committed `compose.yaml` ports are `"127.0.0.1:16686:16686"`, `"127.0.0.1:4317:4317"`, `"127.0.0.1:4318:4318"` on service `jaeger`, the only service. [VERIFIED: scratchpad run; compose.yaml read]

Keep from the current test (`test_repo_layout.py:520`): the `image:` pin regex `cr\.jaegertracing\.io/jaegertracing/jaeger:2\.\d+\.\d+`, `":latest" not in compose`, the README assertions; replace the `re.findall` port scan and the `any(m.startswith("127.0.0.1:16686:"...))` checks with parsed-port equivalents. The `import yaml` passes pyright (bundled typeshed stubs; 0 errors on a scratch file). No `compose.override.yaml` exists (`ls compose*` shows only `compose.yaml`).

### DEBT-13 per-finding map (all targets re-located this session)

| IN | Target (file:line, current) | Change | Verified detail |
|---|---|---|---|
| IN-01 | `python/tests/test_danfe_labels.py:29` `_TOTALS_LABELS`; `dotnet/src/Carimbo.Extraction/PromptCatalog.cs:70` `private const string Extract003 = """` (line 98 is the `- totals:` bullet); the file also holds `Extract002` at :37 with *different* labels (`SUBST.`, `VALOR TOTAL DO IPI`) | New Python test: `re.search(r'const string Extract003 = """\n(.*?)\n\s*""";', src, re.S)`, take the `- totals:` line, `re.findall(r'\b([a-z_]+) \(([^()]+)\)', line)`, assert `dict == _TOTALS_LABELS`, assert the literal and the pair count (11) were found | Ran: 1 line, 11 pairs, `== _TOTALS_LABELS` True. Must target `Extract003`, never the whole file. |
| IN-02 | `ExtractorTests.cs:173,176,178` three `private const string Pinned...Sha256`; used at :166-170, :188-189, :212, :225 | One `IReadOnlyDictionary<string,string>` keyed by version: `extract-002` `e1b74d1060ff8d5a8967babe4c0ae45ad66521f89e4aa2a625cd073377146d01`, `extract-003` `be77df54...ac53`, `repair-001` `6ee06c84...a4`; look up by `contract.PromptVersion` / `RepairPromptVersion`; add a completeness assertion (keys == `PromptCatalog.Versions` + `repair-001`) | Limit to state honestly: no test can see git history, so an edit of a hash value in the dictionary is still possible; the dictionary plus completeness check makes a version bump visible as an added key and an unbumped edit a reviewable one-line diff. The Python/CI cannot do more without history. Hashes unchanged. |
| IN-03 | `docs/DANFE-MAPPING.md:82`, `InvoiceExtractor.cs:55` | Python test: read `data/skeleton/case-001.xml` bytes, replace both `<tpAmb>2</tpAmb>` (count is 2: `ide` and `infProt`) with `1`, `render_danfe(xml, tmp_path / "x.pdf")` (`carimbo_datagen.danfe.render_danfe(xml: bytes, out_path: Path) -> int`), extract text, assert `NOME / RAZÃO SOCIAL Cassiano CONSTRUÇÕES SINTETICA LTDA` (the recipient's `xNome`) is in the collapsed text and the homologation notice is not | Ran: True; `HOMOLOGACAO` absent, `SEM VALOR FISCAL` still present (from the `infAdic` note), so assert on the notice string only. Never write under `data/`. |
| IN-04 | grader half: `python/src/carimbo_evals/grader.py:480 CASE_ID_RE = re.compile(r"[A-Za-z0-9._-]+")`, `:515 if CASE_ID_RE.fullmatch(case_id) is None:`; tests `test_grader.py:1861,1883` | **Already fixed** in `f3a5007` (Phase 5 IN-05). Add only a test that every committed case id matches `CASE_ID_RE` (verified: 3 skeleton + 154 dataset + 8 decision = 165, all match). Api half: `Program.cs:64-73` has `MaxRepairs`/`MaxTokens` checks and no `Model` check | Add `if (string.IsNullOrWhiteSpace(extractionSettings.Model)) throw new InvalidOperationException("Extraction:Model must not be blank.");` next to them, and add `InlineData("Extraction:Model", "")` and `("Extraction:Model", "   ")` to the Theory at `EvalEndpointTests.cs:773-775` (message must contain the key). Binder verified: `""`->`''`, `"  "`->`'  '`, null->`''` (so the check fires for all three). The ledger row cites `f3a5007` plus the new commit. |
| IN-05 | `Wire.cs:240-244` `CreateConverter`, `:311` `EnumNames`, `CanonicalSchema.cs:104-117` | In `EnumNames`: throw `InvalidOperationException` when `enumType.IsDefined(typeof(FlagsAttribute), false)` or the values are not distinct (`values.Distinct().Count() != values.Length`); in `CreateConverter` add `_ = Wire.EnumNames(typeToConvert);` before `Activator.CreateInstance` (Pitfall 3) | Scratch-verified. No enum in `src/` is `[Flags]` or has an explicit value (grep + awk over all 13 enums), so production behavior and the exported schema are unchanged. Test with a test-local `internal enum` (aliased) and a `[Flags]` one in `Carimbo.Domain.Tests`; assert `Wire.EnumNames` and a `JsonSerializer.Serialize` of a holder both throw `InvalidOperationException`. |
| IN-06 | `RepairFeedback.cs:61` `[RuleIds.NULL_VALUE] = "A required value is missing from the previous answer. Re-read this part of the document and return every field."` | New test in `RepairLoopTests.cs` (RepairFeedback tests live there, lines 400-470): build a `ValidationFinding("items[0]", RuleIds.NULL_VALUE, "a value", "null", FindingSeverity.Error)`, assert the entry `detail` equals that exact sentence and that `Expected`/`Actual` markers (`EXPECTED-9`/`ACTUAL-8`) do not appear. No code change. | The existing `Exactly_the_arithmetic_and_date_rules_reveal_values_and_every_other_rule_has_its_own_sentence` already loops all rule ids and would catch removal of the entry or an echo, but does not pin the sentence; the new test pins it. Unreachability through the extractor is already asserted at `ExtractorTests.cs:844`. |
| IN-07 | `Wire.cs:325-338` `Create()` (an object initializer ending `TypeInfoResolver = new DefaultJsonTypeInfoResolver(),` then `options.MakeReadOnly()`); doc comment `:291-304` | Add `AllowDuplicateProperties = false,` to the initializer; add test `Strict_parsing_rejects_a_duplicate_property` in `DomainTests.cs` (`{"recipient":{"tax_id_kind":"cpf","tax_id_kind":"cnpj"}}` style, assert `JsonException`) | Scratch-verified: default `AllowDuplicateProperties=True`; strict throws `JsonException: Duplicate property 'kind' encountered during deserialization of type 'R'` (nested too); Invoice and Decision `JsonSchemaExporter` output byte-identical under both options. The message names a schema property, not a model value; an unknown duplicate name hits the existing `could not be mapped` message first, so no new echo. `InvoiceExtractor.SubstituteKey` (:430-480) already catches `ArgumentException` from a lazily-raised duplicate in `JsonNode`, so the barcode path then falls through to the strict parse and reports `SchemaInvalid`. 0 of 3,212 cached/fixture JSON-object strings and 0 of 69 tracked JSON files have a duplicate key. |
| IN-08 | `NeverThrowsTests.cs:321` `Assert.True(checkedLeaves >= 25, ...)` (test starts :284); spelling matrix `DomainTests.cs:480-497` (17 `InlineData`); echo assertions `DomainTests.cs:566` (`The_enum_parse_error_names...` at :561) and `ExtractorTests.cs:81` | Replace with `Assert.Equal(28, checkedLeaves)` | 28 derived: string leaves except `Ie` = 2 (`access_key`, `operation_nature`) + 3 issuer + 3 recipient + 6 per item x 2 items + 1 per installment x 2 installments = 22, plus 2 list leaves x 3 positions = 6, total 28; `data/vectors/valid-invoice.json` has 2 items and 2 installments (read). The executor confirms by running the test with `Assert.Equal`. Echo loop: iterate the spellings from the matrix whose text cannot occur in the message (`"Cnpj"`, `"cPF"`, `" cnpj"`, `"cnpj "`, `"cnpj,cpf"`, `"passport"`) and assert `DoesNotContain(spelling.Trim())`; check each spelling does not legitimately occur in the type name or path first. |

### Decision record shape
New heading `## D-69 <title> (refines D-42 and D-25)` placed before the `---` that precedes `## Open questions` (after D-68, whose block ends at the `**Rejected:**` list). Fields as D-68: `**Phase:** 8`, `**Context:**`, `**Decision:**` bullets, `**Rationale:**`, `**Rejected:**`. Stamp `**Refined by:** D-69 (YYYY-MM-DD)` under the D-42 heading (existing line `**Refined by:** D-49 (2026-11-06)` becomes `D-49 (2026-11-06), D-69 (...)` per the multi-value style at line 299) and, if IN-06/IN-07 are recorded there, under D-25 (:503, which has no stamp line yet). [VERIFIED: docs/DECISIONS.md lines 503, 943-944, 1549, 299]

### `just docs-check` range: the four places to change
1. `justfile:76` comment `# Fail unless the decision records D-18 to D-68 and the spike recommendation, ...`
2. `justfile:80` the `for id in D-18 ... D-68; do` loop (append `D-69`, and `D-70` if split); `docs_range_drift` requires the loop to list exactly D-18..newest, one loop only.
3. `AGENTS.md:64` row `| `just docs-check` | decision records D-18 to D-68, the spike recommendation ... |`
4. `README.md:426` row `| `just docs-check` | Fail unless decision records D-18 to D-68, the gateway spike recommendation ... |`

Each must contain exactly one `D-18 to D-NN` equal to the newest `## D-NN ` heading in `docs/DECISIONS.md`; the test is `test_docs_check_range_reaches_the_newest_decision` (and has fixtures for the negative case). `D-69` is the next free id (newest heading is `## D-68 Phase 7 published results and the gate baseline`, line 1549). [VERIFIED: grep of the four places; python/tests/test_readme_drift.py lines 307-364]

## Scan results (re-run this session, scripts in the Appendix)

**Scan A, strict vs current validator over every model output** (every JSON string that starts with `{` and contains `"access_key"`, found by walking all JSON/JSONL values recursively, repair attempts included):

| Source | Files | Outputs parsed | Current invalid | Strict invalid | Verdict flips | Duplicate-key outputs |
|---|---|---|---|---|---|---|
| `evals/fixtures` | 781 | 1,514 | 0 | 0 | **0** | 0 |
| `evals/results` | 27 | 389 | 3 | 3 | **0** | 0 |
| `data/contract` | 24 | 17 (+2 unparsable raw outputs, the schema_invalid goldens) | 0 | 0 | **0** | 0 |
| local `.cache/llm` | 599 | 1,127 | 0 | 0 | **0** | 0 |
| **fixtures + results + contract** | | **1,920** | | | **0** | 0 |

The 1,920 equals CONTEXT's pre-discussion figure exactly; the three "invalid" outputs in `evals/results` are earlier repair attempts, invalid under both validators. [VERIFIED: scratchpad `scan_strict.py` output]

**Scan B, duplicate JSON key over every string that parses as a JSON object** (any shape, so decision outputs and tool payloads included): fixtures 1,562, results 405, contract 22, `.cache/llm` 1,223 = **3,212 objects, 0 duplicates**. CONTEXT's 3,094 used a different selection; both are 0. Additionally 0 of 69 tracked non-evidence `*.json`/`*.jsonl` files (decision cases, vectors, golden responses, manifests) contain a duplicate key, which matters because `DecisionCase.cs:117` and tests read some of them through `Wire.Options`. [VERIFIED: scratchpad `scan_dups.py` and an inline `git ls-files` scan]

## Regrade procedure for D-02 (executed here; the executor repeats it after the grader change)

Constraint found: `evals/reports/*` carry no `cases.jsonl` (AGENTS.md says so, `ls` confirms: `run.json scores.csv summary.json summary.md`), so `carimbo-evals grade --run` cannot regrade them. `evals/results/*` do carry it.

1. **`evals/results/*` extraction runs (7 dirs):** `carimbo-evals grade --run evals/results/R --cases data/skeleton|data/dataset --out <scratch>/R.new`. (`skeleton-*` use `data/skeleton`, `dev-split-*` use `data/dataset`; the two `decisions-*` dirs are decision runs, graded by a pydantic-only grader and not affected: `jsonschema` is imported only in `grader.py`.) `grade` refuses to write inside a published directory, hence `--out`.
2. **`evals/reports/*` extraction runs (7 dirs):** rebuild a gradable run keylessly, then it is already graded by the current code:
   ```bash
   just _with-replay-api evals/fixtures/R uv run --project python carimbo-evals replay \
        --report evals/reports/R --cases data/dataset --out <scratch>/replays/R
   ```
   (about 14 s per report, builds the Api, no key, prints `replay matches R: N cases`; `replay-gate` uses the same `--out` form). The decision report (`decisions-claude-haiku-5-5-20261203t144003z`) has no jsonschema verdict and is excluded.
3. **Diff:** for every directory compare `schema_validity` and each case's `schema_valid_jsonschema` / `schema_valid_pydantic` of the new `summary.json` against the committed one. Cases with status `infrastructure_failure` carry no flags (3 in `dev-split-20261106T021526Z`): compare with `.get`.
4. **Control and isolation:** also regrade with the pre-change code (stash, or `PYTHONPATH` to a pristine copy) and diff old vs new, so the strict change is isolated from drift in older grader versions.

Result today, strict validator applied through `PYTHONPATH` to a scratch copy (real repo untouched): 14 extraction runs, 682 case rows (15 skeleton, 105 dev-split, 562 report cases), **0 flips** new vs published and new vs old; the control (old code vs published) also matches in 13 of 14. The exception, `skeleton-20261008T001300Z` (summary version 1, grader-001, Phase 1 v1 schema): the current schema already grades its three raw outputs 0/3 valid with the *unchanged* code, so its published 3/3 cannot be reproduced; old and new agree with each other (0 flips). Record this exception in `08-VERIFICATION.md`. The replay of `claude-haiku-5-5-test-20261129t163716z` (100 cases) and the gate-baseline replay (20 cases, `gate check` printed `gate: OK: 20 cases equal gate-baseline-1`) were also run with the strict grader and still match. [VERIFIED: scratchpad `regrade.sh` and replay logs]

Scratch driver details are in the Appendix. After the real change lands, repeat steps 1-3 against the repo code (no `PYTHONPATH` trick needed), then run `just replay-gate` and `just replay-all`.

## Runtime State Inventory

Not a rename, refactor or migration phase; omitted by design. (One related note: replaying published runs and building the Api write only to `mktemp` directories and the git-ignored `dotnet/**/bin|obj`; nothing is left in tracked paths. `git status --short` was empty after every scratch run.)

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| dotnet SDK | all .NET changes and tests, `just replay*`, `just e2e` | yes | 10.0.400 (`global.json` pins 10.0.100, `rollForward: latestFeature`) | none needed |
| uv | all Python commands | yes | 0.12.11 | none needed |
| python3.12 | Python tests | yes | 3.12.14 | none needed |
| just | recipes | yes | 1.58.0 | none needed |
| node | pyright wrapper | yes | runs (`node -e` ok) | none needed |
| docker | not required by any new test | yes | 29.9.3 | not used |
| `gsd_run` / gsd-tools | package-legitimacy check | yes | `~/.claude/gsd-core/bin/gsd-tools.cjs` | none needed |

All tools were on PATH without `devenv shell`; the project instructions say to run through `devenv shell -- <cmd>` when a tool is missing, which was not needed. **Missing dependencies:** none.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Python framework | pytest 9.1.1 (+ pytest-asyncio 1.4.0); markers `e2e` and `live` deselected by default |
| Python config | `python/pyproject.toml` (ruff line-length 100, `pyright` standard, `include = ["src","tests"]`) |
| .NET framework | xUnit v3 4.0.1 on Microsoft.Testing.Platform (`global.json` `"runner": "Microsoft.Testing.Platform"`) |
| Quick run (Python) | `uv run --project python pytest python/tests/<file>.py -q` |
| Quick run (.NET, one test) | `cd dotnet && dotnet test --project tests/<Project> --filter-method "*<Name>*"` (verified: ran 1 test, passed; Validation.Tests full project 1,117 tests in ~5 s) |
| Full suite | `just check` (needs the dotnet build, about minutes) |

### Phase Requirements to Test Map
| Req / Criterion | Behavior | Test Type | Automated Command | File Exists? |
|-----------------|----------|-----------|-------------------|-------------|
| DEBT-01 / SC1 | trailing-newline access key and CNPJ and `2026-02-30` graded `schema_valid_jsonschema is False` and equal to pydantic | unit | `uv run --project python pytest python/tests/test_grader.py -q -k "newline or impossible_date"` | no, Wave 0: add 3 tests near test_grader.py:448 |
| DEBT-01 / SC1 | e2e comment accurate | review + e2e | `just e2e` | edit `python/tests/test_e2e_fake.py:701` |
| DEBT-01 / SC1 | no published score or schema flag moves | scripted verification | Appendix `regrade.sh` then `just replay-gate` and `just replay-all` | script not committed (D-02); result goes in `08-VERIFICATION.md` |
| DEBT-02 / SC2 | totals walk passes committed cases, fails on drop/rename of VALOR DO ICMS, BASE DE CÁLCULO DO ICMS, DESCONTO | unit + negative | `uv run --project python pytest python/tests/test_danfe_labels.py -q` | extend; negative tests are Wave 0 |
| DEBT-13 IN-01 | prompt `field (LABEL)` pairs == `_TOTALS_LABELS`, fails loudly if none found | unit | same file, `-k prompt` | Wave 0 |
| DEBT-03 / SC3 | every graded field printed as the DANFE prints it, per-row and per-label; negative: dropped/truncated value incl. a unit or quantity that occurs on another row | unit over 90 cases + negative | `uv run --project python pytest python/tests/test_dataset_text_equals_xml.py -q` | extend; `test_the_manifest_has_ninety_text_layer_cases` stays |
| DEBT-04 / SC4 | every D-12 form fails, committed compose passes | unit + parametrized negative | `uv run --project python pytest python/tests/test_repo_layout.py -q -k compose` | extend test at :520; Wave 0 add pyyaml + `uv lock` |
| DEBT-13 IN-02 | pins keyed by version, completeness | unit | `cd dotnet && dotnet test --project tests/Carimbo.Extraction.Tests --filter-method "*pinned*"` | edit ExtractorTests.cs |
| DEBT-13 IN-03 | tpAmb 1 prints name in the box | unit | `uv run --project python pytest python/tests/test_danfe_labels.py -q -k tpamb` (or test_datagen.py) | Wave 0 |
| DEBT-13 IN-04 | blank `Extraction:Model` stops startup naming the key; committed case ids match `CASE_ID_RE` | unit (Api) + unit (py) | `cd dotnet && dotnet test --project tests/Carimbo.Api.Tests --filter-method "*extraction_setting*"`; `pytest python/tests/test_grader.py -q -k case_id` | extend Theory at EvalEndpointTests.cs:773 |
| DEBT-13 IN-05 | aliased and `[Flags]` enums throw `InvalidOperationException`, schema unchanged | unit | `cd dotnet && dotnet test --project tests/Carimbo.Domain.Tests` and `just schema-check` | Wave 0 |
| DEBT-13 IN-06 | NULL_VALUE sentence pinned, no echo | unit | `dotnet test --project tests/Carimbo.Extraction.Tests --filter-method "*NULL_VALUE*"` | Wave 0 |
| DEBT-13 IN-07 | duplicate property rejected | unit | `dotnet test --project tests/Carimbo.Domain.Tests --filter-method "*duplicate_property*"` | Wave 0 |
| DEBT-13 IN-08 | exact leaf count 28, echo loop | unit | `dotnet test --project tests/Carimbo.Validation.Tests --filter-method "*Nulls_at_every*"` | edit |
| SC5 | prompt bytes and pins unchanged | unit | `dotnet test --project tests/Carimbo.Extraction.Tests --filter-method "*pinned*"` and `git diff --stat origin/main -- dotnet/src/Carimbo.Extraction/PromptCatalog.cs` empty | existing |
| D-04 / docs | docs-check range reaches D-69 | unit + recipe | `uv run --project python pytest python/tests/test_readme_drift.py -q` and `just docs-check` | edit 4 places |
| Phase gate | everything offline | full | `just check` | — |

### Sampling Rate
- **Per task commit:** the single quick command of the task (Python file or one .NET project filter).
- **Per wave merge:** `just py-check` and `cd dotnet && dotnet test` (full), plus `just schema-check` after any `Wire.cs` task.
- **Phase gate:** `just check`, `just replay-gate`, `just replay-all`, the regrade script, and `git diff --stat origin/main` showing no change under `data/dataset`, `evals/reports`, `evals/results`, `evals/fixtures`, `evals/gate/ci-subset.json`, `schema/`, `python/src/carimbo_models/` and `PromptCatalog.cs`.

### Wave 0 Gaps
- [ ] `python/pyproject.toml` + `python/uv.lock`: `pyyaml==6.0.3` (after the human-verify checkpoint).
- [ ] New tests listed above: test_grader (3), test_danfe_labels (walk, negatives, IN-01, IN-03), test_dataset_text_equals_xml (extended + negatives), test_repo_layout (compose + negatives), Domain/Extraction/Api/Validation .NET tests.
- No new framework or fixture file is needed; all fixtures are committed data.

## Security Domain

`security_enforcement` is enabled (absent or true in `.planning/config.json`, level 1).

### Applicable ASVS Categories
| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | no auth code touched |
| V3 Session Management | no | — |
| V4 Access Control | indirectly | DEBT-04 guards that the unauthenticated Jaeger UI/OTLP ports stay on loopback (REPO-05) |
| V5 Input Validation | yes | strict full-match patterns and date format on untrusted model output (DEBT-01); blank `Extraction:Model` refused at startup (IN-04); duplicate JSON properties refused (IN-07); case id alphabet (IN-04, already done) |
| V6 Cryptography | no | SHA-256 prompt pins are integrity checks, existing |
| V14 Configuration | yes | compose published-port and `network_mode` policy (DEBT-04) |

### Known Threat Patterns
| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Trailing-newline / non-anchored pattern bypass | Tampering | `re.fullmatch` in the grader; `Patterns.IsFullMatch` already in .NET (Invoice.cs:56) |
| Duplicate-key smuggling (first value invalid, last valid) | Tampering | `AllowDuplicateProperties = false` |
| Unsafe YAML load (arbitrary object construction) | Elevation | `yaml.safe_load` only; never `yaml.load` |
| Service exposed off loopback (unauthenticated trace UI/OTLP) | Information disclosure | parsed-port check, `127.0.0.1` literal, `network_mode: host` forbidden |
| Path traversal through `case_id` | Tampering | `CASE_ID_RE.fullmatch` (grader.py:480,515), tested at test_grader.py:1861,1883 |
| Regex DoS in `pattern` | Denial of service | the ten schema patterns are linear (no nested quantifiers); `Patterns` doc says so (Invoice.cs:10-14) |
| Echoing a model value in an error message | Information disclosure | IN-07 duplicate message names a schema property only; IN-08 widens the no-echo assertion |

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `pattern` as unanchored `re.search` (JSON Schema/ECMA, Python `$` quirk) | `re.fullmatch` for these anchored patterns | this phase | closes the trailing-newline gap |
| `JsonSerializerOptions` silently keeping the last duplicate | `AllowDuplicateProperties` (new in .NET 10) | .NET 10 | usable on the pinned SDK |

**Deprecated/outdated in the repo:** the comment `test_e2e_fake.py:701-705` says the oversized-amount disagreement is "deferred to Phase 2, DOM-04". Phase 2 is complete and the money pattern `^-?[0-9]+\.[0-9]{2}$` is still unbounded, so the disagreement (an amount beyond `decimal` range is `schema_invalid` in .NET, valid under the Python pattern) still holds; reword to state it as a known, unfixed difference without the phase promise, and claim agreement only for what the new tests pin. [VERIFIED: schema/invoice.schema.json pattern list; test_e2e_fake.py:701-705 text read; DOM-04 has no match in REQUIREMENTS.md or DECISIONS.md grep]

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | The ten schema `pattern`s have identical meaning under ECMA-262 and Python `re` (all ASCII classes, `{n}` repeats, one alternation) | Pitfall 1 | A future pattern with `\d`/lookaround would diverge; none exists today. Based on reading the pattern list, not a differential fuzz. |
| A2 | Hand editing the four ledgers (frontmatter, table row, open count, Source) is accepted by the ledger tooling as in `c40810a` | Pitfall 9 | If a builder re-run reverts them, rows go back to `open`; precedent suggests it preserves non-`open` rows ("Re-running the gate keeps every row it can"). |
| A3 | The IN-08 echo loop spellings (`Cnpj`, `cPF`, ` cnpj`, `cnpj `, `cnpj,cpf`, `passport`) do not legitimately occur in the JsonException message (type or path names) | IN-08 row | A spelling that appears in a type or path name would make `DoesNotContain` fail for the wrong reason; the executor checks by running. |
| A4 | `Extraction:Model` needs only a non-blank check (no pricing-table check like `Agent:Model`) | IN-04 row | CONTEXT D-10 says non-blank only; adding a pricing check would also reject unpriced test models in existing Api tests. |

## Open Questions (RESOLVED)

1. **Duplicate keys: .NET now rejects, Python still accepts**
   - What we know: after IN-07 `Wire.Options` throws on a duplicate property; Python `json.loads` and pydantic strict keep the last value. No committed or cached output has a duplicate.
   - What's unclear: whether the grader should also refuse duplicates so "grader rejects what .NET rejects" holds for them.
   - Recommendation: lock a small, replay-safe addition if the user agrees, in `_schema_grades`: parse with an `object_pairs_hook` that raises on a repeated key and return `(False, False)`, with a test; otherwise state the gap in D-69. Not in the locked decisions, so the planner should put it to the user at the plan checkpoint rather than add it silently.
   - RESOLVED: the user locked the grader-side rejection as D-13 of `08-CONTEXT.md` (2026-12-09); plan 08-01 Task 2 implements it in `_schema_grades` with a grader test (duplicate keys in both orders), and D-69 (plan 08-08 Task 1) records it.

2. **D-69 vs D-70**
   - What we know: CONTEXT leaves the D-25 refinement (IN-06 asymmetry, IN-07 enforced) to discretion; `D-18 to D-NN` must match the newest heading.
   - Recommendation: one record, D-69, "Grader strictness and guard tests (refines D-42 and D-25)": DEBT-01 evidence is a bullet, the D-25 points are a second bullet. A second record adds a range bump and nothing else.
   - RESOLVED: one record, D-69, written by plan 08-08 Task 1 as `## D-69 Grader strictness and the parse boundary (refines D-42 and D-25)` (CONTEXT D-04 locks D-69; folding the D-25 refinement into it instead of a D-70 is Claude's discretion); no D-70, and the docs-check range becomes D-18 to D-69.

3. **Item-row start-of-line strengthening**
   - What we know: all 1,925 rows start at a line start, so a check that each expected row begins at a line boundary also holds today.
   - Recommendation: include it in `printed_problems` (cheap, makes "on its own row" literal); drop it only if a future renderer wraps the code token.
   - RESOLVED: included. Plan 08-03 Task 1 requires, besides region equality, that every expected item row starts at a recorded line-start offset of the region (the cursor walk in `printed_problems`), and Task 2's negative tests cover the repeated `UN` and quantity edge.

## Sources

### Primary (HIGH confidence)
- Repository files read this session: `08-CONTEXT.md`, `REQUIREMENTS.md` (done rule line 10, DEBT list), `ROADMAP.md`, `python/src/carimbo_evals/grader.py`, `ground_truth.py`, `replay.py`, `cli.py`, `python/tests/{test_dataset_text_equals_xml,test_danfe_labels,test_repo_layout,test_readme_drift,test_grader,test_e2e_fake}.py`, `dotnet/src/Carimbo.Domain/{Wire,Invoice,CanonicalSchema}.cs`, `dotnet/src/Carimbo.Api/Program.cs`, `dotnet/src/Carimbo.Extraction/{InvoiceExtractor,RepairFeedback,PromptCatalog}.cs`, the .NET tests named above, `compose.yaml`, `justfile`, `AGENTS.md`, `docs/DECISIONS.md`, `02-REVIEW.md` and `git show 28162c7:...02-REVIEW.md` (IN-04..IN-08), `02-REVIEW-DISPOSITION.md`.
- Executed this session: jsonschema 4.26.0 `FormatChecker` and `is_date` source; PyYAML 6.0.3 `safe_load` behaviors; .NET 10 SDK 10.0.400 scratch projects for `AllowDuplicateProperties`, enum alias/flags, `Activator` wrapping and the config binder; scans A and B; the 14-run regrade; replays of 8 published reports plus the gate baseline; `uv lock --offline` in a scratch copy; pyright/ruff/pytest on a scratch copy of the grader change.
- PyPI JSON for pyyaml (upload dates, latest 6.0.4).

### Secondary (MEDIUM confidence)
- `gsd_run query package-legitimacy check --ecosystem pypi pyyaml` (SUS: `too-new`, `unknown-downloads`), interpreted against PyPI's actual upload dates.

### Tertiary (LOW confidence)
- None.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH, no new library beyond an already-locked package.
- Architecture / recipes: HIGH, each recipe executed against the committed data.
- Pitfalls: HIGH, each reproduced.
- DEBT-03 "no D-07 trigger": HIGH for the 90 committed text cases as of this commit; the executor must re-run before relying on it.

**Research date:** 2026-12-08
**Valid until:** the committed data and the pinned toolchain are frozen for v1.1, so valid for the phase; re-check line numbers (they were taken at HEAD `acbedfe`) if other phases merge first.

## Appendix: scan and regrade scripts (kept out of the repo, copied here so they survive a scratchpad cleanup)

Original files: `/tmp/claude-1000/-home-tarci-projects-carimbo/1f3f660b-8064-41df-8420-3224b1645375/scratchpad/{scan_strict.py,scan_dups.py,regrade.sh,proto.py,proto2.py,walk.py,composecheck.py,probe_grade.py}`, scratch copy of the changed grader in `.../scratchpad/wt/`.

**Scan A core (run with `uv run python` from `python/`):**
```python
import json, re
from pathlib import Path
from jsonschema import Draft202012Validator, FormatChecker, validators
from carimbo_evals.grader import load_schema_validator

ROOT = Path("/home/tarci/projects/carimbo")
schema_path = ROOT / "schema/invoice.schema.json"
current = load_schema_validator(schema_path)              # run BEFORE the change; after it, compare against a pristine copy
schema = json.loads(schema_path.read_text())

def full_pattern(validator, patrn, instance, schema_):
    if validator.is_type(instance, "string") and re.fullmatch(patrn, instance) is None:
        yield validators.ValidationError(f"{instance!r} does not fully match {patrn!r}")
strict = validators.extend(Draft202012Validator, {"pattern": full_pattern})(schema, format_checker=FormatChecker())

def walk(o):                                              # every string that is a JSON object holding "access_key"
    if isinstance(o, str):
        s = o.lstrip()
        if s.startswith("{") and '"access_key"' in s: yield o
        elif s[:1] in "{[":
            try: yield from walk(json.loads(o))
            except ValueError: pass
    elif isinstance(o, dict):
        for v in o.values(): yield from walk(v)
    elif isinstance(o, list):
        for v in o: yield from walk(v)
# roots: evals/fixtures, evals/results, data/contract, .cache/llm; files *.json and *.jsonl (one JSON value per line)
# per output: instance = json.loads(raw); flip = current.is_valid(instance) != strict.is_valid(instance)
```

**Scan B core:** for every JSON/JSONL value in `evals/fixtures`, `evals/results`, `data/contract`, `.cache/llm`, visit every string; when `s.lstrip().startswith("{")`, `json.loads(s, object_pairs_hook=hook)` where the hook flags `len(keys) != len(set(keys))`.

**Regrade driver (`regrade.sh`, from the repo root):**
```bash
PY=python/.venv/bin/python
run() {  # name rundir casesdir published_summary
  for mode in old new; do                                  # old = repo code, new = changed code (PYTHONPATH to a copy before the real change)
    PYTHONPATH=<old|new src> $PY -c "from carimbo_evals.cli import app; app()" grade --run "$2" --cases "$3" --out "$out/$1.$mode"
  done
  # then diff schema_validity and {case_id: (schema_valid_jsonschema, schema_valid_pydantic)} (use .get) vs the published summary and old vs new
}
for d in evals/results/skeleton-*;  do run $(basename $d) $d data/skeleton $d/summary.json; done
for d in evals/results/dev-split-*; do run $(basename $d) $d data/dataset  $d/summary.json; done
for R in $(ls evals/reports | grep -v '^decisions-'); do
  just _with-replay-api evals/fixtures/$R uv run --project python carimbo-evals replay \
      --report evals/reports/$R --cases data/dataset --out $S/replays/$R
  run $R $S/replays/$R data/dataset evals/reports/$R/summary.json
done
```
Once the change is committed, `old` is `git stash`/`git worktree` of the parent commit or a pristine copy; `new` is the repo itself.
