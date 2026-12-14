# Phase 9: Generator findings - Research

**Researched:** 2026-12-13
**Domain:** Python data generator refactor (`python/src/carimbo_datagen`), review-ledger closure, decision-record bookkeeping. No new libraries, no live calls.
**Confidence:** HIGH (every code site was read this session; the import-isolation design and the timings were run in the dev env; the ledger tool source was read).

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**Scan-stack import (DEBT-07, Phase 4 WR-03)**
- **D-01:** Fix it for real, not only the docstring. `DATASET_SEED` moves out of `quota.py` to a light module (one that imports nothing from the scan stack, e.g. `ids.py` or the new shared module of D-10), and `cli.py` imports the dataset modules (`dataset`, `quota`, `scan`) only inside `dataset_build` / `dataset_check`. The `cli.py` docstring then names exactly what the skeleton commands do not load: pypdfium2, zxing-cpp and reportlab, which only the dataset twins need.
- **D-02:** fpdf2, which BrazilFiscalReport needs for the skeleton DANFE itself, imports numpy and Pillow (verified 2026-12-13: `import fpdf` loads both; `import barcode` loads Pillow). So the skeleton commands can never avoid numpy and Pillow, and ROADMAP success criterion 3 as first written cannot hold. It is amended in the context commit to: "`carimbo-datagen build` and `check` run without importing pypdfium2, zxing-cpp or reportlab, which only the dataset twins need, as a test shows (fpdf2 loads numpy and Pillow for the DANFE itself), or the `cli.py` docstring no longer claims they do." DEBT-07's wording ("the scan stack") is kept.
- **D-03:** The test runs `carimbo-datagen check` on `data/skeleton` in a fresh subprocess interpreter (in-process within that subprocess, e.g. through typer's runner or the command function) and then asserts that none of `pypdfium2`, `zxingcpp`, `reportlab` is in `sys.modules`. Running the command, not only importing `cli`, catches a scan-stack import inside the command body too.

**Recipient-name guard (DEBT-05, Phase 2 WR-02)**
- **D-04:** The generator refuses, and does not redraw. Where the recipient party is built (in `spec.py` for the skeleton and in `dataset_spec.py` for the dataset), a name containing ` - ` raises `ValueError` naming the case id. The check draws no random numbers, so it cannot move bytes. `dataset-build` already turns `ValueError` into `error:` and exit 2. Verified 2026-12-13: none of the 157 committed recipient names (3 skeleton, 154 dataset) contains a hyphen, and the Faker `pt_BR` first-name and last-name lists contain none either. Prompt `extract-003` is unchanged.
- **D-05:** Three tests: (1) one reads `dest/xNome` from every committed XML under `data/skeleton` and `data/dataset` and asserts that none contains ` - `; (2) a negative test passes a name such as `ACME - COMERCIO LTDA` through the guard and expects `ValueError`; (3) the stub assertion in `python/tests/test_danfe_labels.py` (~line 293, `f"DESTINATARIO: {recipient} - "`) also asserts `" - " not in recipient`, as the review suggested.
- **D-06:** `docs/DANFE-MAPPING.md`, under the assumption "The recipient name comes from the receipt stub", gains one bullet. It says that the stub rule (the name runs up to the first ` - `) would truncate a legal name that itself contains ` - ` (for example `ACME - COMERCIO LTDA`). The synthetic generator refuses such names, so the dataset never exercises that case. Real DANFEs can carry such names, and a robust rule would anchor on the address end instead (`, CNPJ:` / `, CPF:`), which needs a new prompt version and is out of scope while `extract-003` is frozen.

**Twin tags (DEBT-06, Phase 4 WR-04), at Claude's discretion**
- **D-07:** A small function computes a twin's tags. It starts from the base's tags without `text_layer` and without `barcode_unreadable`, adds `image_only`, the rendering and the severity, and then sets or clears `barcode_unreadable` from the twin's own `barcode_readable` flag. `_entry` (or the function) owns that rule for bases and twins alike. A unit test feeds an unreadable base and a readable twin and asserts that the twin is not tagged, and checks the reverse case too. The committed manifest is unchanged, because all 90 text bases decode today.

**Info findings IN-01..IN-08 (DEBT-16)**
- **D-08:** Triage rule (same as Phase 8 D-10): fix every finding whose fix keeps `data/skeleton` and `data/dataset` byte-identical. Only IN-04's code fix, the discount cap, is closed won't-fix, with the reason that it would change nfe-0087 (dataset-001 bytes, DEBT-17). Its documentation half is done (D-14). IN-06 and IN-07 count as fixed by their notes. At the end, `04-REVIEW-DISPOSITION.md` reads `open: 0`. Each row carries its plan and commit, or for IN-04 the won't-fix reason. Use a disposition value that the ledger tool preserves and that `open:` does not count, put the reason in the Source cell, and also close WR-03 and WR-04 there. Close WR-02 in `02-REVIEW-DISPOSITION.md`.
- **D-09:** **IN-01:** `dataset_check` wraps its generation call in the same `try/except ValueError` → `error: ...` plus exit 2 as `dataset_build`, with a test.
- **D-10:** **IN-02, all four bullets:** move the six shared helpers (`_PYTHON_MAJOR_MINOR`, `_compare_directories`, `_expected`, `_render_pdf_atomic`, `_sha256`, `_write_atomic`) and the generator package list into one small module with no CLI code (e.g. `common.py`) that never imports the scan stack; `dataset.py` then imports nothing from `cli.py`. `_ST_CODES` is defined in one place, keeping one type for both uses (today it is a frozenset in `dataset.py:62` and a tuple in `dataset_spec.py:81`). `_length_tag` is derived from the quota item-band constants (or the cell) instead of hard-coded 8 and 25. The manifest's `generator` block (package names, their order and the dataset's extras) must come out byte-identical, and `just datagen-check` plus `just dataset-check` prove it.
- **D-11:** **IN-03:** rewrite the garbled comment above `QUOTA` (`quota.py` ~79-84) as two comments: one says that plans 04-05 to 04-07 fix the slots and `test_dataset_spec.py` asserts them literally, the other lists the curve-slot constraints.
- **D-12:** **IN-05 and IN-08, scope both to the write:** `write_image_only_pdf` saves and restores `rl_config.useA85` in the same block that already pins `SOURCE_DATE_EPOCH`, so the function leaves no reportlab global changed. The restore becomes `os.environ.pop("SOURCE_DATE_EPOCH", None)` in the `previous is None` branch. The docstring states that the generator runs in a single thread. No `threading.Lock`. Tests assert that both globals are restored after a normal write and after one that raises.
- **D-13:** **IN-07, close with the pointer and the measured slices, no human cross-check:** the `scan.py` blur-severe comment points to D-41 and D-70. D-70 records that the risk the review raised (mild and severe nearly indistinguishable) can now be checked against the published runs, which grade blur mild and blur severe as separate slices. Quote the figures from the committed `summary.json` files of the cited runs, for example through the `<!--fig ...-->` paths `docs/RESULTS.md` already uses, never from this discussion. With n=5 per slice, those figures do not establish severe as "hard but readable". There is no transcription of nfe-0143 and no paid call.

**Where the notes live**
- **D-14:** One new decision record, **D-70 "Generator findings (refines D-40 and D-41)"**, Phase 9, in `docs/DECISIONS.md`. It holds the whole Phase 9 picture, in the style of D-69 for Phase 8:
  - IN-04: one line item is 100 % discounted (nfe-0087, `vProd == vDesc == 6.16`) because `_shares` caps each slot at the item's gross total. The ICMS and ST bases use the gross item total and ignore the per-item `vDesc`. Both are internally consistent and graded as printed, the bytes stay frozen, and this is the synthetic convention, not how SEFAZ bases usually work.
  - IN-06: `barcode_readable` is constant within the blur (both severities), low_dpi (both severities) and barcode_damaged slices (8/8 unreadable), and within image_clean and rotation mild (8/8 readable); only rotation severe varies (4/8). Do not use the flag as an independent covariate within those slices. Re-derive the counts from `data/dataset/manifest.json` when writing.
  - IN-07: the blur-severe evidence of D-13.
  - The generator changes: the recipient-name guard (D-04, with the limit itself in DANFE-MAPPING.md), twin tags derived from the twin's own flag (D-07), the scan-stack isolation including the fpdf2 caveat (D-01, D-02), and the IN-02 module move. Each cites its commit, and the record states that `just datagen-check` and `just dataset-check` stay byte-identical to `v1.0`.
- **D-15:** Adding D-70 moves the `just docs-check` range to "D-18 to D-70" in the justfile, AGENTS.md and README.md together; `python/tests/test_readme_drift.py` enforces that they match.

### Claude's Discretion
- WR-04 shape (D-07): the name and placement of the tag function and how the test builds an unreadable base and a readable twin (a stub `barcode_readable`, or entries built directly).
- Which light module receives `DATASET_SEED` (D-01), and the new shared module's name (D-10), provided neither imports the scan stack.
- The exact ledger disposition token for IN-04's won't-fix (D-08), within what the ledger tool preserves.
- Plan split and ordering, within one PR and with the README task in the last plan.

### Deferred Ideas (OUT OF SCOPE)
- A robust recipient-name rule anchored on the address end (`, CNPJ:` / `, CPF:`), which needs a new prompt version and pinned hash. Out of scope while `extract-003` is frozen; recorded in DANFE-MAPPING.md (D-06) as the production gap.
- A human transcription cross-check of a second blur-severe twin (nfe-0143): not done in v1.1 (D-13).
- Capping the per-item discount below the gross total: it would change dataset-001, so it belongs to a future dataset version.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| DEBT-05 | Synthetic recipient names never contain ` - `, asserted by a test, with the limit recorded in `docs/DANFE-MAPPING.md` (Phase 2 WR-02) | Guard sites in `spec.py:479-480` and `dataset_spec.py:244`; test designs; DANFE-MAPPING bullet location (Sections 4.1, 5.1) |
| DEBT-06 | A twin's `barcode_unreadable` tag follows its own `barcode_readable` flag and never inherits the base's (Phase 4 WR-04) | Exact current tag assembly `dataset.py:246-260`, `_entry` `dataset.py:285-314`; pure-function design and test (Section 4.3) |
| DEBT-07 | The skeleton `carimbo-datagen` commands do not load the scan stack, or the `cli.py` docstring stops claiming they do (Phase 4 WR-03) | Measured sys.modules before and after; import graph; importer list (Sections 3, 4.2) |
| DEBT-16 | Phase 4 info findings IN-01 to IN-08 each end fixed or closed with a reason | Per-finding fix map (Section 4.4); ledger mechanics (Section 6); IN-06/IN-07 figures (Section 7) |
</phase_requirements>

## Summary

All five success criteria are reachable with changes confined to `python/src/carimbo_datagen/`, `python/tests/`, `docs/`, the justfile/AGENTS.md/README.md docs-check range, the two review ledgers, four todo files and STATE.md. No new packages, no .NET change, no model call. The dev env works (`devenv shell -- uv run --project python ...`), `data/skeleton` and `data/dataset` already equal the `v1.0` tag (`git diff v1.0 -- data` is empty), and `just dataset-check` passes today in about 63 s wall (61 s user) including devenv start; `just datagen-check` takes about 5 s.

The scan-stack fix is real and small. Measured now: `import carimbo_datagen.cli` loads pypdfium2, zxingcpp, reportlab, numpy, PIL, fpdf and barcode; running `check` leaves them all loaded. Measured on the target shape (danfe + nfe_xml + spec + typer only, building and rendering all 3 skeleton cases): pypdfium2, zxingcpp and reportlab are NOT in `sys.modules`; numpy, PIL, fpdf and barcode are (the fpdf2 caveat of D-02). So the only eager path is `cli.py:30` `from carimbo_datagen.quota import DATASET_SEED` (quota imports `scan` at module level). Moving `DATASET_SEED` and the shared helpers into a `common.py` that imports only `danfe`, `spec` and stdlib makes D-03's test pass.

Three traps found that CONTEXT does not name. (1) `dataset.py` imports seven names from `cli`, not six: `MANIFEST_NAME` is the seventh and must move too, or `dataset.py` still imports from `cli.py`. (2) `_ST_CODES` in `dataset_spec.py` feeds `rng.sample(_ST_CODES, ...)` (`dataset_spec.py:192`): it must stay the ordered tuple; unifying on the frozenset breaks the RNG stream (and `rng.sample` rejects a set on Python 3.12), so `dataset.py` must adapt its `codes & _ST_CODES` test instead. (3) The ledger title of IN-06 says "four of the eight rendering slices", but the manifest shows the flag constant in seven of the eight twin renderings (only rotation severe varies); D-70 must state the measured seven, not repeat the stale title.

**Primary recommendation:** Execute in this order: (1) `common.py` extraction + lazy dataset import + docstring + IN-01 + isolation test, proven by `just datagen-check` and `just dataset-check`; (2) the recipient guard, the twin-tag function and the scan.py/quota.py items as three independent plans; (3) D-70, DANFE-MAPPING, docs-check range, ledgers, todos; (4) the README plan last. Close ledger rows with `fixed` and, for IN-04 only, `skipped` with the reason in the Source cell.

## Architectural Responsibility Map

Single-tier phase (offline Python CLI and its docs). Mapping kept for the checker.

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Recipient-name guard | Generator library (`spec.py`, `dataset_spec.py`) | CLI (`ValueError` to exit 2) | The name is drawn in spec builders; the CLI already maps `ValueError` |
| Twin tag rule | Generator library (`dataset.py`) | Manifest writer | Tags are computed where the entry is built |
| Scan-stack isolation | Module graph (`common.py`, `cli.py`) | Test subprocess | Import-time property of the package |
| Ledger/decision/README bookkeeping | Planning and docs files | `test_readme_drift.py` | Mechanical drift checks enforce it |

## Standard Stack

No new dependencies. Existing, from `python/pyproject.toml` [VERIFIED: python/pyproject.toml read this session]:

| Library | Version | Purpose |
|---------|---------|---------|
| pytest | 9.1.1 (`asyncio_mode = "auto"`, `addopts = ["--import-mode=importlib", "-m", "not e2e and not live"]`) | tests |
| ruff | 0.16.10 (`line-length = 100`, select `E F W I B UP SIM RUF`) | lint and format |
| pyright | 1.1.414 (`typeCheckingMode = "standard"`, include `src`, `tests`) | types |
| typer | 0.27.2 | CLI; `typer.testing.CliRunner` used by existing tests |
| reportlab 5.0.1, pypdfium2 5.13.0, zxing-cpp 3.1.1, numpy 2.5.3, pillow 12.3.0 | scan stack and DANFE | unchanged |

**Package Legitimacy Audit:** not applicable, this phase installs no external packages. Packages removed: none. Packages flagged SUS: none.

## Architecture Patterns

### Import graph today and after (what must hold)

Today: `cli` -> `quota` -> `scan` -> (numpy, pypdfium2, zxingcpp, PIL, reportlab). `dataset` -> `cli` (seven names), `dataset_spec`, `quota`, `scan`. `dataset_spec` -> `ids`, `quota`, `spec`. `spec` -> `ids`. `nfe_xml` -> `spec`. `danfe` -> brazilfiscalreport. [VERIFIED: import lines read in all seven modules]

After (recommended):

```
common.py   -> danfe (render_danfe), spec (CaseSpec), stdlib          # never scan/quota/dataset*
cli.py      -> common, danfe, nfe_xml, spec          (top level)
              dataset, quota, scan only inside dataset_build / dataset_check
dataset.py  -> common, dataset_spec, nfe_xml, quota, scan, spec        # nothing from cli
quota.py    -> scan (RENDERINGS); no DATASET_SEED
```

No cycles: `common` imports nothing that imports it.

### Recommended `common.py` content (name and contents are Claude's discretion; this is the safe shape)
- `MANIFEST_NAME = "manifest.json"` (**the seventh name `dataset.py` takes from `cli.py` (import at `dataset.py:25`, defined in `cli.py` beside `DEFAULT_DIR`); D-10's list of six omits it**)
- `DATASET_SEED = 20261022`
- `PYTHON_MAJOR_MINOR = "3.12"`
- `GENERATOR_PACKAGES` = the six skeleton names `("carimbo", "brazilfiscalreport", "fpdf2", "python-barcode", "faker", "lxml")` and `SCAN_PACKAGES` = the five extras `("pillow", "numpy", "reportlab", "pypdfium2", "zxing-cpp")`; dataset builds `(*GENERATOR_PACKAGES, *SCAN_PACKAGES)`.
- `sha256`, `write_atomic`, `render_pdf_atomic`, `expected`, `compare_directories` (moved verbatim; IN-02 complains about reaching into underscore names, so dropping the leading underscore on the moved names is cleaner; the tests below are edited either way).

**Byte-identity of the `generator` block:** both manifests are written with `json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False)` (`cli.py` `build_dataset` end, `dataset.py:277`), so key ORDER cannot change bytes; only the name set and versions matter. The committed blocks are, skeleton: `brazilfiscalreport, carimbo, faker, fpdf2, lxml, python-barcode`; dataset: those six plus `numpy, pillow, pypdfium2, reportlab, zxing-cpp` plus the `scan` object. [VERIFIED: python3 read of data/skeleton/manifest.json and data/dataset/manifest.json this session] Keep the dataset's `**{name: version(name) ...}` plus `"scan": scan_parameters()` structure unchanged.

### Pattern: `cli.py` after the change
`dataset_build` already imports `build_dataset_files` lazily. `dataset_check` already does `from carimbo_datagen import dataset` lazily, and `tests/test_dataset_check.py` monkeypatches `dataset.check_dataset`, so keep the call as `dataset.check_dataset(seed, directory)` through that module attribute. IN-01 shape:

```python
    from carimbo_datagen import dataset

    try:
        differing = dataset.check_dataset(seed, directory)
    except ValueError as error:
        typer.echo(f"error: {error}", err=True)
        raise typer.Exit(2) from error
```

The option default `DATASET_SEED` is evaluated at decoration time, so cli must import it at the top from `common` (light), not lazily.

### Anti-Patterns to Avoid
- **Re-exporting `DATASET_SEED` from `quota`** to avoid editing tests: it would keep quota's `scan` import as a tempting path back into `cli`. Edit the importers instead (list in Section 3).
- **Unifying `_ST_CODES` as a frozenset**: breaks `rng.sample` (see Pitfall 2).
- **Putting the guard in `CaseSpec.__post_init__`**: `replace()` re-runs it and tests build `CaseSpec` objects freely; use an explicit helper called at the two build sites.
- **`assert` for the guard**: stripped under `-O`; use `raise ValueError`.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Restoring a global around a block | ad-hoc try/finally scattered in `write_image_only_pdf` | One `@contextmanager` (extend the existing `_pinned_source_date_epoch`, or add a sibling and enter both) | Single place for save and restore, and one place to test |
| Ledger counting | manual recount in prose | Edit frontmatter `disposition:`, the table row and `open:` together, then verify with the regex the tool uses (Section 6) | The tool re-reads these on any later gate run |
| Checking "figures come from files" | typed numbers from memory | Read `summary.json` with a JSON pointer (Section 7) | D-13 forbids figures from the discussion |

## Runtime State Inventory

Not a rename/migration phase; however the move of `DATASET_SEED`/helpers has non-code references:

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | None. `data/skeleton` and `data/dataset` must stay byte-identical (`git diff --exit-code v1.0 -- data/skeleton data/dataset` plus the two check recipes) | none, verify only |
| Live service config | None | none |
| OS-registered state | None | none |
| Secrets/env vars | None; no key needed (offline) | none |
| Build artifacts | `python/.venv` editable install of the `carimbo` project: a new module `common.py` inside the package is picked up without reinstall (hatch wheel `packages = [".../carimbo_datagen"]`); `__pycache__` stale entries are harmless | none |

Docs that name moved symbols: `dataset.py` module docstring cites `cli._expected` (line 8) and `tests/test_ground_truth.py` docstring cites ``carimbo_datagen.cli._expected`` (line 4); update both prose references. `grep` of `docs/`, `README.md`, `AGENTS.md`, `justfile`, `.github` found no mention of `DATASET_SEED`, `_GENERATOR_PACKAGES` or `cli._expected`. [VERIFIED: grep this session]

## Common Pitfalls

### Pitfall 1: Test importers of moved names break
**What goes wrong:** collection errors in many files. **Importers found by grep (python/, justfile, .github, dotnet):**
- `DATASET_SEED` from `carimbo_datagen.quota`: `tests/test_dataset_ground_truth.py:23`, `tests/test_synthetic_only.py:29`, `tests/test_dataset_manifest.py:24`, `tests/test_dataset_spec.py:25` (plus `cli.py:30`). `test_dataset_manifest.py` also uses it in subprocess argv (lines 241, 271).
- `_expected` from `carimbo_datagen.cli`: `tests/test_dataset_ground_truth.py:21`, `tests/test_ground_truth.py:18`.
- `_compare_directories` from `carimbo_datagen.cli`: `tests/test_dataset_check.py:15` (also `app`, which stays in cli).
- Stay put: `cli.app`, `cli.build_dataset` (`test_datagen.py:20-21,34-35`, `test_datagen_out_dir.py:18`), `dataset._owned_files`/`_remove_stale_files` (`test_datagen_out_dir.py:67,86,94`), `dataset.build_case_files` (`test_dataset_manifest.py:226`), `dataset.check_dataset` monkeypatched in `test_dataset_check.py`.
- `_GENERATOR_PACKAGES`, `_ST_CODES`, `_PYTHON_MAJOR_MINOR`, `_length_tag`, `_spec_tags`, `_render_pdf_atomic`, `_sha256`, `_write_atomic`: no importer outside `cli.py`, `dataset.py`, `dataset_spec.py`. `carimbo_evals` does not import `carimbo_datagen` at all. [VERIFIED: grep this session]
**How to avoid:** change the importers in the same plan as the move; run `pytest` collection (`pytest python/tests --collect-only -q`) before committing.

### Pitfall 2: `_ST_CODES` type unification moves bytes
**What goes wrong:** `dataset_spec.py:192` is `st_chosen = rng.sample(_ST_CODES, rng.randint(1, 2))`; `rng.sample` needs an ordered sequence and its result depends on element order. `dataset.py:86` does `codes & _ST_CODES` (a set operation). **How to avoid:** keep the tuple `("10", "30", "51", "70")` in one place (`dataset_spec.py` is the natural home since `dataset.py` already imports from it, or `common.py`), and in `_spec_tags` write `if codes.intersection(_ST_CODES):` or `any(code in _ST_CODES for code in codes)`. `just dataset-check` catches a mistake.

### Pitfall 3: `_length_tag` constants must not change `quota_sha256`
`quota_sha256` hashes each cell's `item_band` as a list (`quota.py` ~513). Replacing the literals `(1, 8)`, `(9, 25)`, `(26, 40)` by expressions of two constants (`SHORT_MAX_ITEMS = 8`, `MEDIUM_MAX_ITEMS = 25`: `(1, SHORT_MAX_ITEMS)`, `(SHORT_MAX_ITEMS + 1, MEDIUM_MAX_ITEMS)`, `(MEDIUM_MAX_ITEMS + 1, 40)`) yields identical values and an identical hash. `test_dataset_manifest.py::test_quota_sha256_equals_the_code` and `test_dataset_spec.py::test_length_tags_follow_the_stratum_of_every_base` guard it. The multi_page cells are (50, 80) with a long_text band (26, 30): both are above 25 so they tag `many_items`, which the existing counts test pins (`many_items: 34`).

### Pitfall 4: guard placement misses a rename path
In `dataset_spec.build_dataset_spec` the recipient name is rewritten three times: `_draw_recipient` (line 209, redrawn at 211), `_similar_recipient` (confusable, line 220) and the `long_text` block (lines 221-243, two more `_long_name` calls). Guard once, after the last rewrite and before `_plain_cep` (line 244: `recipient = _plain_cep(recipient)`). In `spec.build_case_spec` guard after the redraw loop (`spec.py:479-480`). Put the helper in `spec.py` (e.g. `ensure_recipient_name(case_id, name)`) since `dataset_spec` already imports from `spec`. The check consumes no RNG, so no byte can move.

### Pitfall 5: ledger regeneration vs hand edit
The 04 ledger is only rewritten by the code-review gate when it runs for Phase 4's review, which will not happen this phase. Hand edit is fine, but keep frontmatter `disposition:`, `open:` and the table consistent, and keep the Source cell free of a bare `|` (Section 6).

### Pitfall 6: README mechanical drift
`test_readme_drift.py` fails `just py-check` until: README Status row 9 reads `Complete (YYYY-MM-DD)` matching the ROADMAP progress table, a `- Phase 9:` Verification bullet links `09-VERIFICATION.md`, and the docs-check range reads `D-18 to D-70` in `justfile` comment line 76, the justfile `for id in ...` loop (add `D-70`), `AGENTS.md:64` and `README.md:443`. [VERIFIED: test_readme_drift.py:311-370 read this session]. The README prose that becomes false and must be rewritten in the last plan: line 7 ("Phase 8 ... is complete"), the Status row 22, README line 114 (the open counts "3 (Phase 2) ... 10 (Phase 4)" become 2 and 0 in the new Phase 9 section, and line 377 "WR-02, WR-04 and WR-05 stay open"), line 372 ("the other 10 stay open ... IN-07 ... thin"), the spend section after line 364 (add "Phase 9: US$0"). The figures-linted regions of README are only lines 252-284 and 288-344 (`<!--figures:begin/end-->`), so the new Phase 9 section sits outside the every-number lint.

## Code Examples (current code, line numbers confirmed this session)

### Twin tag assembly today (`dataset.py`)
```python
        base_entry = entries[twin.base_case]
        tags = {t for t in base_entry["tags"] if t != "text_layer"} | {"image_only", twin.rendering}   # line 247
        if twin.severity is not None:
            tags.add(twin.severity)
...
    readable = barcode_readable(pdf_path.read_bytes(), spec.access_key)    # _entry, line 297
    if not readable:
        tags = tags | {"barcode_unreadable"}                                # only ever adds
```
Recommended shape (pure, no scan-stack call, so a unit test needs no PDF):
```python
def _twin_tags(base_tags: set[str] | list[str], rendering: str, severity: str | None) -> set[str]:
    tags = {t for t in base_tags if t not in ("text_layer", "barcode_unreadable")}
    tags |= {"image_only", rendering}
    if severity is not None:
        tags.add(severity)
    return tags

def _with_barcode_tag(tags: set[str], readable: bool) -> set[str]:
    cleared = tags - {"barcode_unreadable"}
    return cleared if readable else cleared | {"barcode_unreadable"}
```
`_entry` calls `_with_barcode_tag(tags, readable)` for bases and twins alike. Unit test: base tags `{"short","text_layer","barcode_unreadable"}` -> `_twin_tags(...)`, then `_with_barcode_tag(..., True)` has no `barcode_unreadable`; reverse (readable base, unreadable twin) has it. An `_entry` test can monkeypatch `dataset.barcode_readable` and use two tiny files in `tmp_path` with `build_case_spec(MASTER_SEED, "case-001")` for the spec; no full build.

### scan.py today and target (IN-05, IN-08)
Today (`scan.py:104-136`): `_pinned_source_date_epoch` deletes the variable with `del os.environ[...]` in the `previous is None` branch; `write_image_only_pdf` does `rl_config.useA85 = 0` BEFORE the `with` and never restores. reportlab reads `rl_config.useA85` at `Canvas.save()` and at image XObject creation (`pdfdoc.py:821,1158,2055,2092,2112,2152,2201`, `pdfimages.py:65-125`), all inside the `with` block, so scoping the set/restore to that block cannot change bytes. [VERIFIED: grep of the installed reportlab 5.0.1] Default is `useA85 = 1` (`rl_settings.py:85`).
Target:
```python
@contextmanager
def _pinned_pdf_state() -> Iterator[None]:
    """Pin SOURCE_DATE_EPOCH and turn ASCII85 off for the block, then restore both.
    The generator is single-threaded; this is not thread-safe (IN-08)."""
    previous_epoch = os.environ.get("SOURCE_DATE_EPOCH")
    previous_a85 = rl_config.useA85
    os.environ["SOURCE_DATE_EPOCH"] = str(PDF_EPOCH)
    rl_config.useA85 = 0
    try:
        yield
    finally:
        rl_config.useA85 = previous_a85
        if previous_epoch is None:
            os.environ.pop("SOURCE_DATE_EPOCH", None)
        else:
            os.environ["SOURCE_DATE_EPOCH"] = previous_epoch
```
Existing tests that stay valid: `test_scan.py::test_writing_a_pdf_restores_source_date_epoch` (normal and `zip(strict=True)` raising paths), `test_twin_bytes_leak_neither_key_nor_case_id_and_use_dct_without_a85`. No test references `_pinned_source_date_epoch` by name, so a rename is free. [VERIFIED: grep python/tests]. New test: `monkeypatch.setattr(rl_config, "useA85", 1)` (and also 0 to prove it restores the caller's value rather than forcing 1), write normally, assert unchanged; repeat with the raising `zip` call.

### Import-isolation probe (the D-03 design, run read-only)
```python
import sys
from typer.testing import CliRunner
from carimbo_datagen import cli
r = CliRunner().invoke(cli.app, ["check", "--dir", "data/skeleton"])
print(r.exit_code, {m: m in sys.modules for m in ("pypdfium2","zxingcpp","reportlab","numpy","PIL","fpdf","barcode")})
```
Result BEFORE the change (current code, run with `python -I` in the dev env): exit 0, every one of the seven names True, including after `import cli` alone. Result of the TARGET import shape (danfe + nfe_xml + spec + typer, all 3 skeleton cases built and rendered): `pypdfium2 False, zxingcpp False, reportlab False, numpy True, PIL True, fpdf True, barcode True`, and no `pypdfium2.*`/`zxingcpp`/`reportlab.*`/`scipy`/`pandas` submodule at all. [VERIFIED: executed this session]
Test design: pytest runs it as `subprocess.run([sys.executable, "-c", CODE, str(SKELETON)], cwd=ROOT, capture_output=True, text=True, check=True)` (same pattern as `test_dataset_manifest.py:_SUBPROCESS_BUILD`), with CODE printing the exit code and a JSON list of loaded top-level names. Assert exit code 0 AND the three names absent. Add a positive control in the same subprocess family: after `import carimbo_datagen.dataset`, the same three names ARE present (proves the probe can see them, so it cannot pass vacuously). Check top-level module names `pypdfium2`, `zxingcpp`, `reportlab`, and also reject any key starting with `pypdfium2.`/`reportlab.`. Cost: about 3-4 s. Do not assert numpy/PIL absent (D-02).

## State of the Art

Not applicable (internal refactor). The one external fact: fpdf2 2.8.9 imports numpy/Pillow; python-barcode imports Pillow. [VERIFIED: sys.modules after rendering]

## Per-finding fix map (DEBT-16 and the three warnings)

| Id | Fix | Files | Byte risk |
|----|-----|-------|-----------|
| WR-03 (DEBT-07) | `common.py`, lazy dataset import, docstring names pypdfium2/zxing-cpp/reportlab and the fpdf2 caveat; isolation test | `cli.py`, new `common.py`, `quota.py` (drop constant), 4 test importers | none |
| WR-04 (DEBT-06) | `_twin_tags` + `_with_barcode_tag`, tests | `dataset.py`, new test | none (all 90 bases decode, manifest unchanged) |
| WR-02 Phase 2 (DEBT-05) | guard + 3 tests + DANFE-MAPPING bullet | `spec.py`, `dataset_spec.py`, `test_danfe_labels.py`, new test, `docs/DANFE-MAPPING.md` | none (no RNG) |
| IN-01 | try/except ValueError in `dataset_check` + test | `cli.py`, `test_dataset_check.py` | none |
| IN-02 | `common.py`; one `_ST_CODES` tuple; `_length_tag` from constants | `common.py`, `dataset.py`, `dataset_spec.py`, `quota.py` | none if Pitfalls 2, 3 respected |
| IN-03 | rewrite comment `quota.py:79-84` as two comments | `quota.py` | none (comment) |
| IN-04 | WON'T FIX the cap; D-70 documents the 100 % discount and the gross-total tax bases | `docs/DECISIONS.md`, ledger | closed because it would change nfe-0087 |
| IN-05, IN-08 | `_pinned_pdf_state` as above, docstring, two restore tests | `scan.py`, `test_scan.py` | none (A85 read only inside the block) |
| IN-06 | note in D-70 (no code) | `docs/DECISIONS.md` | none |
| IN-07 | `scan.py` comment points to D-41 and D-70; D-70 quotes the slices | `scan.py`, `docs/DECISIONS.md` | none; `scan_parameters()` returns data, not comments, so the manifest `generator.scan` block is unchanged |

IN-03 comment content (current text at `quota.py:79-84`, garbled): the first comment should say "The slot tuples below are fixed by plans 04-05 to 04-07 and asserted literally by test_dataset_spec.py; the table fixes case ids, bytes and slice sizes (CONTEXT D-03), so a change of any slot is a reviewed change. The item bands leave 41 to 49 items out on purpose (RESEARCH Pitfall 2: 45 one-line items still fit one page, 50 spill to a second)." The second: "Plan 04-07 fixes the eight curve slots: single-page bases, none of them MEI, long_text or confusable, so their twins stay free of those traits." (Both sentences are lifted from the existing text, only un-spliced.)

## Ledger mechanics (D-08)

[VERIFIED: read `~/.claude/gsd-core/workflows/execute-phase/steps/code-review-disposition.md`, lines 392-410 and 900-1040]
- Row grammar the tool re-reads: `| ID | severity | disposition | source |`, id `^(CR|BL|WR|IN)-\d+$`, disposition read case-insensitively and valid only if one of `open`, `fixed`, `skipped`, `deferred`. Anything else is treated as a bad row, kept verbatim and NOT counted, or reset to `open`.
- `open:` in the frontmatter is `rows.filter(r => r.d === 'open').length`; `total:` is the row count. So `fixed`, `skipped` and `deferred` all count as not open.
- A prior non-`open` disposition AND its Source cell are preserved across regeneration (the Source is "where a human writes the reason"); a bare `|` in a Source is kept as prose and escaped on the next write, so avoid it. The row's frontmatter entry `disposition:` is also rewritten from the table, so hand-edit both so a diff is clean.
- Precedent for a won't-fix token: `.planning/phases/05-comparable-measurement/05-REVIEW-DISPOSITION.md` row `| IN-07 | info | skipped | 05-REVIEW-FIX.md |`; README line 371 calls it "skipped by choice". **Recommendation: `skipped` for IN-04, with the reason in the Source cell** (the tool's own help text says to put the reason in Source for `deferred` by hand; `skipped` is the won't-fix word, `deferred` would claim a later fix). Suggested Source: `won't fix: capping the discount would change nfe-0087 and so dataset-001 bytes (DEBT-17); documented in D-70`.
- Precedent for the Source of closed rows: `plan 08-02 (84b366f, c9e10f9)` (see `02-REVIEW-DISPOSITION.md`). Since a commit cannot cite its own sha, the ledger-closing plan must come AFTER the code plans and read their shas with `git log --oneline`.
- Current state: `04-REVIEW-DISPOSITION.md` is `open: 10`, `total: 12` (rows IN-07, IN-08, WR-01 fixed, WR-02 fixed, WR-03, WR-04, IN-01..IN-06). After this phase: all ten set; `open: 0`, `total: 12`. `02-REVIEW-DISPOSITION.md` is `open: 3` (WR-02, WR-04, WR-05); after: `open: 2`.
- Folded todos (move to `.planning/todos/completed/`, add a `completed: YYYY-MM-DD` frontmatter key as `2026-12-03-phase-4-wr-02-...md` did, and delete the four lines from STATE.md "Pending Todos", currently lines 394, 401, 402, 403; leave the Deferred Items table, as Phase 8 commit `411aa7b` did):
  - `2026-12-03-phase-2-wr-02-recipient-name-rule-truncates-names-that-conta.md`
  - `2026-12-03-phase-4-wr-03-cli-py-docstring-claims-a-lazy-import-that-doe.md`
  - `2026-12-03-phase-4-wr-04-twin-tags-inherit-barcode-unreadable-from-the.md`
  - `2026-12-03-phase-4-open-review-info-findings-in-01-to-in-08.md`

## Figures for D-70 (D-13, D-14); read from files, never typed from discussion

**IN-06, from `data/dataset/manifest.json` (counts of `barcode_readable` true / cases, per `(rendering, severity)`; computed this session):**

| rendering/severity | n | readable |
|---|---|---|
| text (bases) | 90 | 90 |
| image_clean | 8 | 8 |
| rotation mild | 8 | 8 |
| rotation severe | 8 | 4 |
| blur mild | 8 | 0 |
| blur severe | 8 | 0 |
| low_dpi mild | 8 | 0 |
| low_dpi severe | 8 | 0 |
| barcode_damaged | 8 | 0 |

So the flag is constant in 7 of the 8 twin renderings (image_clean, rotation mild: 8/8 readable; blur x2, low_dpi x2, barcode_damaged: 0/8 readable, i.e. 8/8 unreadable) and varies only in rotation severe (4/8). The ledger title says "four of the eight rendering slices"; that count is stale, so D-70 should state seven of eight and not copy the title. The committed totals also give 64 twins and 154 cases. Re-derive when writing with: `python3 -c` over `data/dataset/manifest.json` grouping by `(rendering, severity)`.

**IN-07, blur mild vs severe from the committed `summary.json` files** (the `<!--fig ...-->` paths in `docs/RESULTS.md` use JSON pointers where `/` inside a key is written `~1`, e.g. `/slices/test/rendering=blur~1severe/correct`; the cases count is `/cases`, and `/invoices` for invoices). Read this session with `json.load` over every `evals/reports/*/summary.json`, `slices[scope]["rendering=blur/mild"]` and `"rendering=blur/severe"` (correct, cases):

| Run (summary.json under `evals/reports/`) | scope | blur mild correct/cases | blur severe correct/cases |
|---|---|---|---|
| `claude-haiku-5-5-test-20261129t163716z` | test | 1/5 | 0/5 |
| `claude-sonnet-5-5-test-20261129t181259z` | test | 4/5 | 2/5 |
| `claude-haiku-5-5-test-20261203t151033z` | test | 1/5 | 0/5 |
| `claude-sonnet-5-5-test-20261203t153815z` | test | 4/5 | 2/5 |
| `claude-haiku-5-5-dev-20261129t032614z` | dev | 2/3 | 0/3 |
| `claude-haiku-5-5-dev-20261203t123038z` | dev | 2/3 | 0/3 |
| `claude-haiku-5-5-dev-repair0-20261203t174116z` | dev | 1/3 | 0/3 |

The `decisions-...` run has no slices. The Phase 6 test runs (`...20261129...`) are the ones RESULTS.md cites in its slices tables (lines 88-89 Haiku: 1 and 0 of 5; lines 119-120 Sonnet: 4 and 2 of 5). Honest reading for D-70: severe scores below mild on both models in every run, and on Haiku the two are close to the floor (1/5 vs 0/5; the intervals in RESULTS.md, [3.6%, 62.5%] and [0.0%, 43.5%], overlap widely), so with n = 5 on test and n = 3 on dev the figures neither establish severe as "hard but readable" nor show mild and severe indistinguishable. Cite the files and pointers, not a conclusion stronger than that. `docs/DECISIONS.md` is not under the every-number lint (only `docs/RESULTS.md` and the README `figures` regions are), so D-70 needs no `<!--fig-->` anchors; cite the committed paths and pointers in prose. Do not put a literal `<!--fig ` sequence in D-70 unless it is a valid anchor, to stay clear of the anchor verifier.

**IN-04 facts for D-70** [VERIFIED: parsed `data/dataset/nfe-0087.xml`]: the 12th line item has `vProd` 6.16 and `vDesc` 6.16 (100 % discounted); no `vBC` appears in the items parsed with the simple regex (the ICMS group is nested under a CST-specific tag; the planner should re-read `dataset_spec.py` `_with_freight_and_discount` lines ~496-540 and `nfe_xml.py` before stating the base convention, because CONTEXT D-14 states "the ICMS and ST bases use the gross item total and ignore the per-item vDesc" and that was not re-derived here).

## Decision record D-70 mechanics

- Heading format used by the drift test: `^## D-(?P<number>\d+) ` (`test_readme_drift.py:311`). Add at the end of the records, after D-69 (`docs/DECISIONS.md:1590`), before the `---` that precedes `## Open questions`. Follow D-69's layout: `**Phase:** 9`, `**Context:**`, `**Decision:**` bullets (reading guide line first: "CONTEXT D-nn" = decision nn of `09-CONTEXT.md`), `**Rationale:**`, `**Rejected:**`.
- Convention for refining records: D-40 carries `**Refined by:** D-46 (2026-11-05)` and `**Superseded in part by:** D-41`; D-42 lists `**Refined by:** D-49 (2026-11-06), D-69 (2026-12-09)`. Add `D-70 (2026-12-xx)` to D-40's Refined-by line and add a `**Refined by:** D-70 (...)` line to D-41. No test enforces it; it is house style.
- `just docs-check` (justfile line 76 comment; line 80 loop) requires every id from D-18 to the newest to exist, plus the other checks in that recipe; run it after adding D-70.
- D-70 must record: the guard, the twin-tag rule, the isolation (with the fpdf2 caveat and the measured sys.modules), the IN-02 move, IN-04, IN-06, IN-07, commits, and "`just datagen-check` and `just dataset-check` stay byte-identical to `v1.0`".

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| devenv | all commands | yes | 2.4.1 | - |
| uv | python runs | yes | 0.12.11 | - |
| just | check recipes | yes | 1.58.0 | - |
| dotnet | not needed this phase | yes | 10.0.400 | - |
| git tag `v1.0` | criterion 5 comparison | yes | present (`git tag`) | - |

Missing dependencies: none. [VERIFIED: devenv banner and commands run this session]

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.1.1 (plus pyright 1.1.414 and ruff 0.16.10 in `just py-check`) |
| Config file | `python/pyproject.toml` (`[tool.pytest.ini_options]`, `testpaths = ["tests"]`, markers `e2e`, `live` deselected by default) |
| Quick run command | `devenv shell -- uv run --project python pytest python/tests/<file> -q` |
| Full suite command | `devenv shell -- just py-check` (sync, ruff check, ruff format --check, pyright, pytest); `just check` adds every offline gate |

Measured this session: the four files `test_dataset_check.py`, `test_scan.py`, `test_danfe_labels.py`, `test_datagen_out_dir.py` = 93 tests in 12.9 s (14 s wall). `just datagen-check` about 5 s wall. `just dataset-check` 63 s wall (61 s user), matching D-40/D-41's 47-50 s plus devenv start. Full `just py-check` was not timed here (README line 372 cites 2810 tests for the Phase 4 UAT; expect minutes), so plans should run the quick files per task and `just py-check` once per wave.

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| DEBT-05 | no committed `dest/xNome` (3 skeleton + 154 dataset XML) contains ` - ` | unit over files | `... pytest python/tests/test_recipient_name_guard.py -q` (name is a suggestion) | Wave 0 |
| DEBT-05 | guard raises `ValueError` naming the case id for `ACME - COMERCIO LTDA`, in both `build_case_spec` and `build_dataset_spec` (monkeypatch a name drawer) | unit | same file | Wave 0 |
| DEBT-05 | stub assertion also asserts `" - " not in recipient` | edit | `... pytest python/tests/test_danfe_labels.py -q` | exists (line ~293) |
| DEBT-06 | unreadable base + readable twin: twin untagged; reverse: tagged; `_entry` uses own flag | unit | `... pytest python/tests/test_dataset_tags.py -q` (suggested; or extend `test_dataset_manifest.py`) | Wave 0 |
| DEBT-06 | committed manifest still tags exactly when flag false | existing | `... pytest python/tests/test_dataset_manifest.py -q -k barcode_unreadable` | exists (line 163) |
| DEBT-07 | fresh subprocess runs `check` on `data/skeleton`, exit 0, none of pypdfium2/zxingcpp/reportlab in `sys.modules`; control: dataset import loads them | subprocess | `... pytest python/tests/test_datagen_imports.py -q` | Wave 0 |
| DEBT-16 IN-01 | `dataset_check` turns `ValueError` into `error:` + exit 2 | unit (CliRunner, monkeypatch `dataset.check_dataset`) | `... pytest python/tests/test_dataset_check.py -q` | exists, add test |
| DEBT-16 IN-02 | `dataset.py` has no import from `cli`; `_ST_CODES` single tuple; generator block unchanged | existing + byte gates | `just datagen-check`, `just dataset-check`; plus a small test that `carimbo_datagen.dataset` source has no `cli` import (optional) | gates exist |
| DEBT-16 IN-05/08 | `rl_config.useA85` and `SOURCE_DATE_EPOCH` restored after normal and raising write | unit | `... pytest python/tests/test_scan.py -q` | exists, add tests |
| DEBT-16 IN-03/04/06/07 | comments/docs only | `just docs-check`, `carimbo-evals results --check` not affected | `devenv shell -- just docs-check` | exists |
| criterion 4 | ledger reads `open: 0` | grep | `grep '^open: ' .planning/phases/04-synthetic-dataset/04-REVIEW-DISPOSITION.md` | n/a |
| criterion 5 | skeleton and dataset byte-identical | gate | `devenv shell -- just datagen-check`, `devenv shell -- just dataset-check`, `git diff --exit-code v1.0 -- data/skeleton data/dataset` | exist |
| README rules | Status row, `- Phase 9:` bullet, docs-check range | drift | `... pytest python/tests/test_readme_drift.py -q` | exists |

### Sampling Rate
- **Per task commit:** the single touched test file(s) with the quick command; `just datagen-check` after any change to `cli.py`/`common.py`/`spec.py`/`danfe`.
- **Per wave merge:** `devenv shell -- just py-check`, plus `just datagen-check` and `just dataset-check` after any plan that touches `dataset.py`, `dataset_spec.py`, `quota.py`, `scan.py` or `common.py`.
- **Phase gate:** `devenv shell -- just check` green (includes `docs-check`, `secrets-check`, `schema-check`, `replay-gate` as defined by the justfile) before `/gsd-verify-work`, then the README plan.

### Wave 0 Gaps
- [ ] `python/tests/test_datagen_imports.py` — DEBT-07 subprocess isolation (+ positive control)
- [ ] `python/tests/test_recipient_name_guard.py` — DEBT-05 committed-names scan + negative guard tests (reads XML with lxml; helper pattern `_xml_text` exists in `test_danfe_labels.py`)
- [ ] `python/tests/test_dataset_tags.py` (or additions to `test_dataset_manifest.py`) — DEBT-06 unreadable-base/readable-twin
- [ ] Additions to `test_dataset_check.py` (IN-01) and `test_scan.py` (IN-05/IN-08)
- Framework install: none.

## Security Domain

`security_enforcement` is enabled (absent or true in `.planning/config.json`, ASVS level 1). This phase touches only an offline generator and docs.

### Applicable ASVS Categories
| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication / V3 Session / V4 Access Control | no | none in scope |
| V5 Input Validation | yes (small) | the guard raises `ValueError` on a disallowed recipient name; CLI maps it to exit 2; existing `_owned_files` refuses foreign `--out` directories (untouched) |
| V6 Cryptography | no | SHA-256 helper is moved, not changed |
| V8/V14 Data and config | yes | no key is read or printed; `just secrets-check` stays in `just check`; all data is synthetic (DECISIONS D-14) |

### Known Threat Patterns
| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| A refactor silently changes committed evidence bytes | Tampering | `just datagen-check`, `just dataset-check`, `git diff --exit-code v1.0 -- data` |
| Hand-edited ledger or Source cell with a bare `|` parsed as a column | Tampering (record integrity) | keep Source free of `|`; verify with the tool regex |
| Real taxpayer data added to fixtures | Information disclosure | negative test uses `ACME - COMERCIO LTDA`, synthetic; `test_synthetic_only.py` unchanged |

## Open Questions (RESOLVED)

1. **ICMS/ST base convention wording for D-70 (IN-04).** What we know: CONTEXT D-14 states the bases use the gross item total and ignore the per-item `vDesc`; the 100 % discounted item (nfe-0087 item 12, `vProd == vDesc == 6.16`) was confirmed from the XML. What's unclear: this session did not re-read `nfe_xml.py`/`dataset_spec.py:496-540` to confirm the base statement. Recommendation: the D-70 plan reads those lines first, then quotes the code, not CONTEXT, as the evidence.
   **RESOLVED (code read at e60a218, plan revision 2026-12-14): the gross-base statement holds.** In `python/src/carimbo_datagen/spec.py`, `ItemSpec.total` (line 136) is quantity times unit price; `ItemSpec.icms_base` (line 162) returns that total, reduced by pRedBC for CST 20, and `ItemSpec.st_base` (line 201) grows it by the MVA. Neither subtracts the item's `discount`; only `CaseSpec.invoice_total` (line 294, vNF) does. `nfe_xml.py` writes `vBC` (lines 128, 164) and `vBCST` (line 137) straight from those properties. In `dataset_spec.py`, `_shares` (line 470) caps each slot at its cap, and `_with_freight_and_discount` (line 496) passes each discount slot's gross total as that cap, which is why one item can be discounted in full. Plan 09-05 Task 1 does what the recommendation says: its `<read_first>` names these functions, its interfaces block states the facts above, and D-70's IN-04 bullet quotes the code rather than CONTEXT.
2. **Public vs underscore names in `common.py`.** What we know: IN-02 complains about reaching into private names. What's unclear: whether the user wants the rename churn. Recommendation: drop the underscore (they are now cross-module API) and edit the five test importers; if the planner prefers minimal churn, keep underscores and the finding still closes because the helpers leave `cli.py`.
   **RESOLVED: public names.** Plan 09-04 Task 1 moves the helpers into `common.py` without the underscore (`MANIFEST_NAME`, `PYTHON_MAJOR_MINOR`, `GENERATOR_PACKAGES`, `SCAN_PACKAGES`, `file_sha256`, `write_atomic`, `render_pdf_atomic`, `expected_block`, `compare_directories`). Five test modules import from the cli module, but only three take an underscore name: `test_ground_truth.py` and `test_dataset_ground_truth.py` (`_expected`) and `test_dataset_check.py` (`_compare_directories`). The plan edits those three. `test_datagen.py` and `test_datagen_out_dir.py` import only the public `app` and `build_dataset` and are unchanged.
3. **Optional parity:** the skeleton `check`/`build` commands: `build` catches `ValueError`, `check` does not. The new recipient guard can raise `ValueError` from `build_dataset` during `check`. Recommendation: wrap `check` the same way (cheap, with a test), since the guard makes the path reachable; this is not required by any finding.
   **RESOLVED: wrap it.** Plan 09-01 Task 2 wraps the `build_dataset` call inside `check` in the same `except ValueError` block (`error: <message>` on stderr, exit 2) that it adds to `dataset_check` for IN-01. `test_check_exits_2_with_an_error_line_when_generation_raises` in `test_dataset_check.py` covers it. D-70's IN-01 bullet records it as the `check` parity (plan 09-05 Task 1).

## Assumptions Log

| # | Claim | Section | Risk if Wrong | Settled |
|---|-------|---------|---------------|---------|
| A1 | Public (underscore-free) helper names in `common.py` are preferred | Architecture | Only test-edit churn; no behavior risk | Adopted: plan 09-04 Task 1 uses the public names (Open Question 2) |
| A2 | `skipped` is the better ledger token for IN-04 than `deferred` | Ledger mechanics | Cosmetic; both are preserved and not counted as open. `deferred` would also pass | Adopted: plan 09-05 Task 2 sets IN-04 to `skipped` with its won't-fix reason |
| A3 | The ICMS/ST gross-base statement of CONTEXT D-14 is accurate | Figures / D-70 | A wrong sentence in D-70; re-read the code in that plan | Verified from the code at e60a218 (Open Question 1); plan 09-05 Task 1 re-reads and quotes it |

All other claims in this document were verified by reading files or running commands in this session.

## Sources

### Primary (HIGH confidence, read or executed this session)
- `python/src/carimbo_datagen/{cli,dataset,quota,scan,spec,dataset_spec,danfe,ids,nfe_xml}.py` (full or targeted reads, line numbers as cited)
- `python/tests/{test_dataset_check,test_scan,test_dataset_manifest,test_dataset_scans,test_datagen_out_dir,test_readme_drift,test_danfe_labels}.py` (relevant parts)
- `python/pyproject.toml`, `justfile`, `AGENTS.md`, `README.md`, `docs/DECISIONS.md` (D-40, D-41, D-69, tail), `docs/DANFE-MAPPING.md`, `docs/RESULTS.md`
- `.planning/phases/04-synthetic-dataset/{04-REVIEW.md,04-REVIEW-DISPOSITION.md}`, `.planning/phases/02-validated-extraction/{02-REVIEW.md,02-REVIEW-DISPOSITION.md}`, `.planning/phases/08-.../08-REVIEW-DISPOSITION.md`, `.planning/phases/05-.../05-REVIEW-DISPOSITION.md`, todos, STATE.md references
- `~/.claude/gsd-core/workflows/execute-phase/steps/code-review-disposition.md` (the ledger tool source)
- Executed in `devenv shell`: import-isolation probes (before and target shapes), `just dataset-check` (63 s), pytest on four files (93 passed, 12.9 s), manifest and `summary.json` queries, `git diff v1.0 -- data` (empty), installed reportlab source grep for `useA85`.

### Secondary / Tertiary
- None; no web sources were needed.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH (no change)
- Architecture: HIGH (import graph measured before and after-shape)
- Pitfalls: HIGH (each from a read line or a run)
- Ledger mechanics: HIGH (tool source read); the choice of `skipped` is a recommendation

**Research date:** 2026-12-13
**Valid until:** until `quota.py`, `dataset.py`, `cli.py` or the ledgers change on this branch (stable repo, 30 days otherwise)
