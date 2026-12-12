# Phase 8: Grader and test findings - Pattern Map

**Mapped:** 2026-12-09
**Files analyzed:** 22 (all modifications; no new source files, no new directories)
**Analogs found:** 22 / 22 (every file is its own best analog or has an in-repo sibling)

All paths below were checked with `git ls-files` (tracked). Line numbers are from the current branch. Most excerpts are also in 08-RESEARCH.md ("Code Examples"); this file adds the in-repo shape each change must follow.

## File Classification

| Modified file | Role | Data flow | Closest analog | Match |
|---|---|---|---|---|
| `python/src/carimbo_evals/grader.py` | service (validator) | transform | itself, `load_schema_validator` :120-125, `_schema_grades` :127 | exact |
| `python/tests/test_grader.py` | test | request-response | `test_printed_cnpj_form_is_graded_equal_to_the_plain_form` :448 | exact |
| `python/tests/test_e2e_fake.py` (comment 701-705) | test | comment fix | itself | exact |
| `python/tests/test_danfe_labels.py` | test (guard) | transform | `test_every_totals_label_is_printed` :78 | exact |
| `python/tests/test_dataset_text_equals_xml.py` | test (guard) | transform | itself (`pt_br`, `strip`, `_printed`, `_graded_strings`) | exact |
| `python/tests/test_repo_layout.py` | test (guard) | file-I/O | `test_compose_starts_a_pinned_loopback_trace_viewer` :520 | exact |
| `python/tests/test_readme_drift.py` (no edit; pattern source) | test | transform | `docs_range_drift` :307-364 | pattern |
| `python/pyproject.toml`, `python/uv.lock` | config | n/a | existing dev group pins | exact |
| `dotnet/src/Carimbo.Domain/Wire.cs` | utility (parse boundary) | transform | itself, `CreateConverter` :238, `EnumNames` :311, `Create` :325 | exact |
| `dotnet/src/Carimbo.Api/Program.cs` | config (composition root) | request-response | MaxRepairs/MaxTokens checks :64-73 | exact |
| `dotnet/tests/Carimbo.Api.Tests/EvalEndpointTests.cs` | test | request-response | Theory at :773 | exact |
| `dotnet/tests/Carimbo.Domain.Tests/DomainTests.cs` | test | transform | spelling matrix :480-497, echo test :561 | exact |
| `dotnet/tests/Carimbo.Extraction.Tests/ExtractorTests.cs` | test | transform | pins :165-180 | exact |
| `dotnet/tests/Carimbo.Extraction.Tests/RepairLoopTests.cs` | test | transform | RepairFeedback tests :400-470 | exact |
| `dotnet/tests/Carimbo.Validation.Tests/NeverThrowsTests.cs` | test | transform | null-leaf walk :284-321 | exact |
| `docs/DECISIONS.md`, `justfile`, `AGENTS.md`, `README.md` | docs/config | n/a | D-68 block (:1549), D-60/D-42 `**Refined by:**` stamps | exact |
| four `*-REVIEW-DISPOSITION.md` ledgers + 5 todos | docs | n/a | commit `c40810a` hand-edit precedent | exact |

## Pattern Assignments

### `python/src/carimbo_evals/grader.py` (DEBT-01, D-13)

Current code to replace (:120-135):
```python
@cache
def load_schema_validator(schema_path: Path) -> Draft202012Validator:
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)

def _schema_grades(raw_output: object, validator: Draft202012Validator) -> tuple[bool, bool]:
    ...
    try:
        instance = json.loads(raw_output)
    except ValueError:
        return False, False
```
Target (verified in research, pyright 0 / ruff clean): `validators.extend(Draft202012Validator, {"pattern": _full_match_pattern})` with `re.fullmatch`, return `_StrictValidator(schema, format_checker=FormatChecker())`. Re-annotate `load_schema_validator`, `_schema_grades` and `grade_case`'s `validator:` (~:374) to `jsonschema.protocols.Validator`. Keep label `grader-003`.
D-13: pass `object_pairs_hook` to `json.loads` in `_schema_grades`; the hook raises `ValueError` on a repeated key so the existing `except ValueError: return False, False` grades it (False, False). Keep that `except` as the one error path.

### `python/tests/test_grader.py` (D-05, D-13)

**Analog:** `test_printed_cnpj_form_is_graded_equal_to_the_plain_form` (:448-460). Copy its helper chain `_truth()`, `_invoice(truth)`, `_set(invoice, path, value)`, `_record("case-001", invoice)`, `_grade(...)`:
```python
truth = _truth()
invoice = _invoice(truth)
_set(invoice, "issuer.cnpj", <mutated>)
graded = _grade(_record("case-001", invoice))
assert graded["schema_valid_jsonschema"] is False
assert graded["schema_valid_pydantic"] is False
```
New tests: `access_key + "\n"`, `issuer.cnpj + "\n"`, `issue_date = "2026-02-30"`, and a duplicate-key raw output (build the raw string by hand since `_record` serializes a dict; check how `_record` sets `raw_output`). Assert jsonschema flag equals pydantic flag. Note the existing test above already asserts printed CNPJ form invalid for both; it stays green.

### `python/tests/test_danfe_labels.py` (DEBT-02, IN-01, IN-03)

**Analog:** `_TOTALS_LABELS` (:29-41) and `test_every_totals_label_is_printed` (:78-82):
```python
@pytest.mark.parametrize("case_id", _CASE_IDS)
def test_every_totals_label_is_printed(case_id: str) -> None:
    page = _page_texts(case_id)[0]
    for field, label in _TOTALS_LABELS.items():
        assert label in page, ...
```
Replace the `label in page` with the positional walk (research Pattern 2: `totals_block_problems(page) -> list[str]`, `re.match` at a cursor between `CÁLCULO DO IMPOSTO` and `TRANSPORTADOR`; order includes `None` for `VALOR APROX. TRIBUTOS`). Real test asserts `== []` per skeleton case; add a parametrized negative test that drops `VALOR DO ICMS 0,00`, renames `DESCONTO`, drops `BASE DE CÁLCULO DO ICMS`, and asserts a problem naming the field. Reuse `_page_texts`, `_collapse`, `_xml_text` helpers in this file.
IN-01: new test regex over `dotnet/src/Carimbo.Extraction/PromptCatalog.cs` limited to the `Extract003` raw literal (the file also holds `Extract002`, which uses different labels); `findall(r'\b([a-z_]+) \(([^()]+)\)', totals_line)` must `== _TOTALS_LABELS` and assert 11 pairs found. Path from `_REPO_ROOT` (:20).
IN-03: use `carimbo_datagen.danfe.render_danfe(xml: bytes, out_path: Path)` into `tmp_path`, with the skeleton XML bytes having both `<tpAmb>2</tpAmb>` replaced by `1`; assert `NOME / RAZÃO SOCIAL <xNome>` in the collapsed text and the `_NOTICE` (:27) absent. This sits next to `test_the_name_box_prints_the_homologation_notice_and_the_stub_prints_the_name` (:85).

### `python/tests/test_dataset_text_equals_xml.py` (DEBT-03)

**Analog:** itself. Keep `pt_br(value, places)` (:35-47), `strip(text)` (:50-52), `_TEXT_CASES` (:28), `DATASET` (:24). Add:
- `printed_problems(invoice: dict, pages: list[list[str]]) -> list[str]` (pure, takes parsed input), expected values built from `carimbo_evals.ground_truth.invoice_from_xml` (do not write a second XML mapper).
- Item rows by region equality (research Pattern 3): lines between the column-header line (both `CST` and `CSOSN` variants) and `DADOS ADICIONAIS`, whitespace-stripped, must equal the concatenation of expected stripped rows `code description ncm cst_csosn cfop unit qtd(4) v.unit(4) total(2) bc.icms icms ipi %icms %ipi`.
- Print-form table: research "DEBT-02/03 helper contract" (number mask `NNN.NNN.NNN`, `dd/mm/yyyy`, access key 11 groups, installments `001 dd/mm/yyyy amount`).
- Negative tests (D-08): drop or truncate one value, including a short per-item value (unit/quantity) that also occurs on another row; assert a problem names the field.
- D-07 checkpoint: research found no trigger over all 90 text cases; if the executor finds one, stop and ask.

### `python/tests/test_repo_layout.py` (DEBT-04)

**Analog:** `test_compose_starts_a_pinned_loopback_trace_viewer` (:520-537). Keep verbatim:
```python
compose = _read("compose.yaml")
assert re.search(r"image:\s*cr\.jaegertracing\.io/jaegertracing/jaeger:2\.\d+\.\d+\s*$", compose, flags=re.MULTILINE)
assert ":latest" not in compose
...
readme = _read("README.md")
assert "docker compose up -d" in readme
assert "http://localhost:16686" in readme
```
Replace the `re.findall` port scan and `m.startswith` checks with `yaml.safe_load(compose)` and a pure `compose_exposure_problems(compose: Any) -> list[str]` (research reference checker; `_LOOPBACK_SHORT` fullmatch, long syntax needs `host_ip == "127.0.0.1"`, any non-str/non-dict port such as the int 3233 is a problem, `network_mode: host` is a problem). Keep the 16686 and 4317 presence assertions on the parsed ports. Negative test: `@pytest.mark.parametrize` over each D-12 bad form (quote `[::]` forms; unquoted IPv6 is a YAML parse error). Style analog for pure-fn + negative-fixture pairs: `docs_range_drift` / `_range_problem` in `python/tests/test_readme_drift.py:307-330`.

### `python/pyproject.toml` / `python/uv.lock` (D-11)
Add `"pyyaml==6.0.3",` to the dev dependency group in the same exact-pin style as its neighbours; run `uv lock --project python` (offline). Expected lock diff: exactly 2 added lines. Insert a human-verify checkpoint first (package audit flagged pyyaml SUS only because 6.0.4 is new; do not bump).

### `dotnet/src/Carimbo.Domain/Wire.cs` (IN-05, IN-07)

Current `CreateConverter` (:238-243):
```csharp
ArgumentNullException.ThrowIfNull(typeToConvert);
var converterType = typeof(StrictEnumConverter<>).MakeGenericType(typeToConvert);
return (JsonConverter)Activator.CreateInstance(converterType)!;
```
Add `_ = Wire.EnumNames(typeToConvert);` before `Activator.CreateInstance` (else the failure surfaces as `TargetInvocationException`). In `EnumNames` (:311) after the `IsEnum` guard, throw `InvalidOperationException` when `enumType.IsDefined(typeof(FlagsAttribute), false)` or the enum values are not distinct. Follow the existing `ArgumentException($"{enumType} is not an enum.", nameof(enumType))` message style.
IN-07: in `Create()` (:325-338) add `AllowDuplicateProperties = false,` to the options initializer after `UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow,`. Update the `Wire.Options` doc comment only if it contradicts nothing (research: it becomes true as written).

### `dotnet/src/Carimbo.Api/Program.cs` (IN-04 Api half)
**Analog:** :64-73 immediately above `builder.Services.AddSingleton(extractionSettings);`:
```csharp
if (extractionSettings.MaxTokens <= 0)
{
    throw new InvalidOperationException("Extraction:MaxTokens must be positive.");
}
```
Add the sibling `if (string.IsNullOrWhiteSpace(extractionSettings.Model)) throw new InvalidOperationException("Extraction:Model must not be blank.");` (message must contain the key `Extraction:Model`).

### `dotnet/tests/Carimbo.Api.Tests/EvalEndpointTests.cs` (IN-04)
**Analog:** Theory at :773-790 `An_out_of_range_extraction_setting_stops_startup_naming_the_key`; add `[InlineData("Extraction:Model", "")]` and `[InlineData("Extraction:Model", "   ")]`. Body unchanged (asserts `ex.Message` contains the key).

### `dotnet/tests/Carimbo.Domain.Tests/DomainTests.cs` (IN-05, IN-07, IN-08 echo)
Analogs: spelling-matrix Theory :480-497 and `The_enum_parse_error_names...` :561 (echo assert at :566). Add `Strict_parsing_rejects_a_duplicate_property` (`Assert.Throws<JsonException>` over `JsonSerializer.Deserialize<...>(json, Wire.Options)`), IN-05 tests with test-local `internal enum` (aliased) and `[Flags]` enum asserting `InvalidOperationException` from both `Wire.EnumNames` and `JsonSerializer.Serialize`, and loop the echo assertion over the spelling matrix instead of `"CNPJ"` only (check each spelling cannot legitimately appear in the type name or path).

### `dotnet/tests/Carimbo.Extraction.Tests/ExtractorTests.cs` (IN-02)
Current (:165-180): three `private const string Pinned...Sha256` plus assertions at :166-170. Replace by one `IReadOnlyDictionary<string,string>` keyed by version (`extract-002`, `extract-003`, `repair-001`, hash values unchanged: `e1b74d10...6d01`, `be77df54...ac53`, `6ee06c84...a4`), look up by `contract.PromptVersion` / the repair version, and add a completeness assertion (keys == `PromptCatalog.Versions` plus `repair-001`). Keep the failure message text style ("a prompt text change needs a new prompt version and a new pinned hash. Actual SHA-256: ...").

### `dotnet/tests/Carimbo.Extraction.Tests/RepairLoopTests.cs` (IN-06)
Analog: RepairFeedback tests at :400-470 (`Exactly_the_arithmetic_and_date_rules_reveal_values_and_every_other_rule_has_its_own_sentence`). New test: `new ValidationFinding("items[0]", RuleIds.NULL_VALUE, "EXPECTED-9", "ACTUAL-8", FindingSeverity.Error)`; assert the detail equals the sentence at `RepairFeedback.cs:61` and contains neither marker. No production change.

### `dotnet/tests/Carimbo.Validation.Tests/NeverThrowsTests.cs` (IN-08)
:321 `Assert.True(checkedLeaves >= 25, ...)` becomes `Assert.Equal(28, checkedLeaves)` (derived 28; the executor confirms by running).

### Docs and ledgers
- `docs/DECISIONS.md`: new `## D-69 <title> (refines D-42 and D-25)` after D-68 (heading at :1549), fields `**Phase:** 8`, `**Context:**`, `**Decision:**`, `**Rationale:**`, `**Rejected:**`; stamp `**Refined by:** D-69 (YYYY-MM-DD)` under D-42 (existing line `**Refined by:** D-49 (2026-11-06)` :944 becomes multi-value, style at :299) and under D-25 (:503). Record D-13 duplicate-key tightening, the label staying `grader-003`, regrade evidence, and the IN-06 asymmetry (inside D-69 or a D-70).
- Range edits, four places, must stay consistent (`test_docs_check_range_reaches_the_newest_decision`): `justfile:76` comment, `justfile:80` loop (`for id in D-18 ... D-69; do`), `AGENTS.md:64`, `README.md:426`.
- Ledgers: hand-edit frontmatter `disposition:`, table row and `open:` count with `Source` like `plan 03-06 (f99158c)` (precedent `git show c40810a`); move the five todos to `.planning/todos/completed/`.
- README last: Status row `Complete (YYYY-MM-DD)` and `- Phase 8:` bullet linking `08-VERIFICATION.md`, written together with ROADMAP (`status_drift`, `verification_drift`).

## Shared Patterns

### Guard = pure function over parsed input + negative test (D-08)
**Source:** `python/tests/test_readme_drift.py` (`status_drift`, `docs_range_drift`, `_range_problem` returning `str | None`). **Apply to:** DEBT-02, DEBT-03, DEBT-04. The real test calls the function on committed data and asserts `== []`; a parametrized test feeds doctored input and asserts a specific problem string.

### Frozen evidence
**Apply to:** every plan. No edits to `data/dataset`, `evals/{reports,results,fixtures}`, `evals/gate/ci-subset.json`, prompt texts in `PromptCatalog.cs`, generated files. Tests that render PDFs write to `tmp_path` only. Gate checks after Python/.NET change: `just replay-gate`, `just replay-all`, `just check`.

### Regrade evidence for D-02/D-03 (verification plan)
`carimbo-evals grade --run evals/results/R --cases data/skeleton|data/dataset --out <scratch>/R.new` for 7 results dirs; for 7 report dirs, `just _with-replay-api evals/fixtures/R uv run --project python carimbo-evals replay --report evals/reports/R --cases data/dataset --out <scratch>/replays/R`. Diff `schema_validity` and per-case `schema_valid_*` flags against the committed summaries (use `.get`; infrastructure_failure cases carry no flags). Known exception to record: `skeleton-20261008T001300Z` (grader-001 summary, cannot be reproduced even by unchanged code). Any flip is a human checkpoint (D-03).

## No Analog Found

None. Items needing a fresh shape (no exact in-repo precedent): the `validators.extend` pattern keyword and the `object_pairs_hook` duplicate-key rejection in grader.py (use the research recipe), and the raw-string-literal extraction of `Extract003` for IN-01.

## Metadata

**Analog search scope:** `python/src`, `python/tests`, `dotnet/src`, `dotnet/tests`, `docs`, `justfile`
**Files scanned:** about 20 read in part; 13 core paths verified with `git ls-files` (all tracked)
**Pattern extraction date:** 2026-12-09
