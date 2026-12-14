# Phase 9: Generator findings - Pattern Map

**Mapped:** 2026-12-13
**Files analyzed:** 22 new or modified
**Analogs found:** 22 / 22 (all tracked in git; no mirror paths)

All paths are relative to `/home/tarci/projects/carimbo`. Line numbers were read this session.

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|---|---|---|---|---|
| `python/src/carimbo_datagen/common.py` (new) | utility | file-I/O, transform | helpers now in `cli.py` / `dataset.py` (moved verbatim) | exact (move) |
| `python/src/carimbo_datagen/cli.py` | controller (typer CLI) | request-response | itself: `dataset_build` try/except `ValueError` | exact |
| `python/src/carimbo_datagen/dataset.py` | service | batch, file-I/O | itself (tag assembly ~240-260, `_entry` ~285-314) | exact |
| `python/src/carimbo_datagen/quota.py` | config | transform | itself (comment ~79-84, item bands) | exact |
| `python/src/carimbo_datagen/scan.py` | service | file-I/O | itself: `_pinned_source_date_epoch` (105-115) | exact |
| `python/src/carimbo_datagen/spec.py`, `dataset_spec.py` | service | transform | `ValueError` raises already in `scan.py` / `dataset_spec.py` | role-match |
| `python/tests/test_datagen_imports.py` (new) | test | subprocess | `test_dataset_manifest.py` `_SUBPROCESS_BUILD` (223-252) | exact |
| `python/tests/test_recipient_name_guard.py` (new) | test | file-read | `test_danfe_labels.py` `_xml_text` (73-76) | role-match |
| `python/tests/test_dataset_tags.py` (new) | test | transform | `test_dataset_manifest.py` ~163 | role-match |
| `python/tests/test_dataset_check.py` | test | request-response | itself, lines 74-99 (CliRunner + monkeypatch) | exact |
| `python/tests/test_scan.py` | test | file-I/O | itself, `test_writing_a_pdf_restores_source_date_epoch` (157-174) | exact |
| `python/tests/test_danfe_labels.py` | test | read | itself, line ~293 | exact |
| `python/tests/{test_dataset_ground_truth,test_synthetic_only,test_dataset_manifest,test_dataset_spec,test_ground_truth}.py` | test | edit importers | n/a | mechanical |
| `docs/DECISIONS.md` (D-70) | docs | n/a | `## D-69` (line 1590) | exact |
| `docs/DANFE-MAPPING.md` | docs | n/a | existing assumption bullets (~82) | exact |
| `justfile`, `AGENTS.md`, `README.md` | config/docs | n/a | docs-check range `D-18 to D-69` | exact |
| `.planning/phases/04-synthetic-dataset/04-REVIEW-DISPOSITION.md`, `02-.../02-REVIEW-DISPOSITION.md` | ledger | n/a | `02-REVIEW-DISPOSITION.md` rows 75-88 | exact |
| four todos, `.planning/STATE.md` | planning | n/a | commit `411aa7b` | exact |

## Pattern Assignments

### `cli.py` IN-01 (`dataset_check` try/except) and lazy imports

**Analog:** `dataset_build` in `python/src/carimbo_datagen/cli.py` (~247-258), which already maps `ValueError` to `error: ...` and exit 2. Copy that block around `dataset.check_dataset(seed, directory)`. Keep the call through the module attribute, because `test_dataset_check.py` monkeypatches `dataset.check_dataset`:

```python
    from carimbo_datagen import dataset

    try:
        differing = dataset.check_dataset(seed, directory)
    except ValueError as error:
        typer.echo(f"error: {error}", err=True)
        raise typer.Exit(2) from error
```

`DATASET_SEED` (option default, evaluated at decoration time) must be imported at the top of `cli.py` from `common`. `dataset`, `quota` and `scan` are imported only inside the two dataset commands. Optional parity (RESEARCH open question 3): `check` for skeleton also wraps `ValueError`.

### `common.py` (new, utility)

**Analog:** move verbatim from `cli.py` and `dataset.py`: `MANIFEST_NAME` (the seventh name, not in D-10's list), `DATASET_SEED = 20261022`, `_PYTHON_MAJOR_MINOR`, `_sha256`, `_write_atomic`, `_render_pdf_atomic`, `_expected`, `_compare_directories`, plus the six-name generator package tuple and the five scan extras. Imports only `danfe`, `spec` and stdlib, never `scan`/`quota`/`dataset*`. Manifest bytes use `json.dumps(..., indent=2, sort_keys=True, ensure_ascii=False)`, so key order cannot change bytes; only the name set and versions matter. Keep `_ST_CODES` as the ordered tuple `("10","30","51","70")` (`rng.sample` at `dataset_spec.py:192` needs it); in `dataset.py` replace `codes & _ST_CODES` (line ~86) with `codes.intersection(_ST_CODES)`.

Importers to edit in the same plan: `DATASET_SEED` in `test_dataset_ground_truth.py:23`, `test_synthetic_only.py:29`, `test_dataset_manifest.py:24`, `test_dataset_spec.py:25`; `_expected` in `test_dataset_ground_truth.py:21`, `test_ground_truth.py:18`; `_compare_directories` in `test_dataset_check.py:15`. Update prose citing `cli._expected` in the `dataset.py` docstring (line 8) and `test_ground_truth.py` docstring (line 4).

### `quota.py` `_length_tag` and comment (IN-02, IN-03)

Replace the literals `(1, 8)`, `(9, 25)`, `(26, 40)` with two constants (`SHORT_MAX_ITEMS = 8`, `MEDIUM_MAX_ITEMS = 25`, then `(SHORT_MAX_ITEMS + 1, MEDIUM_MAX_ITEMS)` and so on). Values stay equal, so `quota_sha256` stays equal; guarded by `test_quota_sha256_equals_the_code` and `test_length_tags_follow_the_stratum_of_every_base`. IN-03: replace the spliced comment at `quota.py` ~79-84 with the two comments drafted in RESEARCH "IN-03 comment content".

### `dataset.py` twin tags (D-07, DEBT-06)

**Analog:** current code `dataset.py` ~246-260 and `_entry` ~285-314:

```python
tags = {t for t in base_entry["tags"] if t != "text_layer"} | {"image_only", twin.rendering}
if twin.severity is not None:
    tags.add(twin.severity)
...
readable = barcode_readable(pdf_path.read_bytes(), spec.access_key)
if not readable:
    tags = tags | {"barcode_unreadable"}      # only ever adds
```

Target (pure functions, no PDF needed in tests): `_twin_tags(base_tags, rendering, severity)` drops `text_layer` and `barcode_unreadable`; `_with_barcode_tag(tags, readable)` clears then conditionally adds. `_entry` calls `_with_barcode_tag` for bases and twins. Full code in RESEARCH "Twin tag assembly today" section.

### `scan.py` (IN-05, IN-07, IN-08)

**Analog:** `_pinned_source_date_epoch` (`scan.py:104-115`) and `write_image_only_pdf` (118-136), which sets `rl_config.useA85 = 0` before the `with` and never restores. Replace with one context manager that saves and restores both globals and uses `os.environ.pop("SOURCE_DATE_EPOCH", None)` instead of `del`:

```python
@contextmanager
def _pinned_pdf_state() -> Iterator[None]:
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

Docstring states the generator is single-threaded (no lock). Update the blur-severe comment in the `DEGRADATION` table (~44-52) to point to D-41 and D-70. No test names `_pinned_source_date_epoch`, so a rename is free.

### `spec.py` / `dataset_spec.py` guard (D-04, DEBT-05)

Add a helper in `spec.py` (`dataset_spec` already imports from `spec`), `raise ValueError(f"{case_id}: recipient name contains ' - ': {name!r}")`, not `assert`, not `__post_init__`. Call sites: after the redraw loop at `spec.py:479-480`; in `dataset_spec.py` once after the last rewrite (`_draw_recipient` 209/211, `_similar_recipient` 220, `long_text` block 221-243) and before `recipient = _plain_cep(recipient)` at line 244. It draws no random numbers.

### `python/tests/test_datagen_imports.py` (new; D-03 subprocess isolation)

**Analog:** `python/tests/test_dataset_manifest.py` lines 223-252:

```python
_SUBPROCESS_BUILD = """
import hashlib, sys, tempfile
from pathlib import Path
from carimbo_datagen.dataset import build_case_files
seed, ids = int(sys.argv[1]), sys.argv[2:]
...
"""
proc = subprocess.run(
    [sys.executable, "-c", _SUBPROCESS_BUILD, str(DATASET_SEED), *ids],
    capture_output=True, text=True, check=True, cwd=ROOT,
)
```

Subprocess code, in the style of RESEARCH's probe: `from typer.testing import CliRunner; from carimbo_datagen import cli; r = CliRunner().invoke(cli.app, ["check", "--dir", sys.argv[1]])`, then print the exit code and a JSON list of loaded top-level module names. Assert exit 0 and that `pypdfium2`, `zxingcpp`, `reportlab` are absent (also reject keys starting `pypdfium2.` or `reportlab.`). Add a positive control that after `import carimbo_datagen.dataset` all three are present. Do not assert numpy or PIL absent (D-02).

### `python/tests/test_recipient_name_guard.py` (new)

**Analog:** `test_danfe_labels.py` `_xml_text` (73-76) with `_NS`; use lxml `.//n:dest/n:xNome` over every XML under `data/skeleton` and `data/dataset`, asserting `" - " not in name`. Negative test: pass `ACME - COMERCIO LTDA` through the guard in both builders (monkeypatch a name drawer) and expect `pytest.raises(ValueError, match=case_id)`.

### `python/tests/test_danfe_labels.py` (~293)

Existing excerpt to extend:

```python
recipient = _collapse(_xml_text(case_id, ".//n:dest/n:xNome"))
assert f"DESTINATARIO: {recipient} - " in page
```

Add `assert " - " not in recipient` right after.

### `python/tests/test_dataset_check.py` (IN-01 test)

**Analog:** lines 74-99:

```python
def test_dataset_check_exits_1_and_writes_the_differences_to_stderr(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(dataset, "check_dataset", lambda seed, directory: [line])
    result = CliRunner().invoke(app, ["dataset-check", "--dir", str(tmp_path)])
    assert result.exit_code == 1
    assert line in result.stderr
```

New test: monkeypatch `dataset.check_dataset` with a function that raises `ValueError("boom")`, assert `exit_code == 2` and `"error: boom" in result.stderr`. Also change line 15 import of `_compare_directories` to `common`.

### `python/tests/test_scan.py` (IN-05/IN-08 restore tests)

**Analog:** lines 157-174 (`test_writing_a_pdf_restores_source_date_epoch`):

```python
page = Image.new("L", (1654, 2339), 255)
with pytest.raises(ValueError):  # two pages, one size: zip(strict=True) raises in the scope
    scan.write_image_only_pdf([page, page], [(595.2756, 841.8898)])
assert os.environ["SOURCE_DATE_EPOCH"] == "1700000000"
```

Copy this shape for `rl_config.useA85`: `monkeypatch.setattr(rl_config, "useA85", 1)` and also `0` (proves restore of the caller's value, not a forced 1), `_white_pdf()`, assert unchanged; repeat with the raising two-page call.

### `python/tests/test_dataset_tags.py` (new, D-07)

Analog `test_dataset_manifest.py::test_barcode_unreadable_is_tagged_exactly_when_the_flag_is_false` (~163) for the invariant; the new test calls `_twin_tags` and `_with_barcode_tag` directly with base tags `{"short","text_layer","barcode_unreadable"}` and both flag values. For an `_entry` test, monkeypatch `dataset.barcode_readable` and use `build_case_spec(MASTER_SEED, "case-001")` with tiny files in `tmp_path`.

### `docs/DECISIONS.md` D-70

**Analog:** `## D-69` at line 1590. Layout: `## D-nn Title (refines D-xx and D-yy)`, `**Phase:** 9`, `**Context:**`, `**Decision:**` bullets beginning with the reading guide ("CONTEXT D-nn is decision nn of `09-CONTEXT.md`; recorded <date> on the Phase 9 branch in plan 09-NN"), commits cited as `(`sha`, `sha`)`, `**Rationale:**`, `**Rejected:**`. Insert after D-69 and before the `---` preceding `## Open questions`. Add `D-70 (date)` to D-40's `**Refined by:**` line and a new `**Refined by:** D-70` line to D-41. Heading regex in the drift test: `^## D-(?P<number>\d+) `. Do not write a literal `<!--fig ` in D-70. IN-04: re-read `dataset_spec.py` ~496-540 and `nfe_xml.py` before stating the base convention. IN-06: state seven of eight renderings constant (rotation severe 4/8 varies), re-derived from the manifest. IN-07: cite the `summary.json` paths and pointers from RESEARCH's figure table.

### Docs-check range

Change `D-18 to D-69` to `D-18 to D-70` in `justfile` (comment ~76 and the `for id in` loop ~80, add `D-70`), `AGENTS.md:64`, `README.md:443`. `python/tests/test_readme_drift.py:311-370` enforces it.

### Ledgers

**Analog:** `.planning/phases/02-validated-extraction/02-REVIEW-DISPOSITION.md`, frontmatter entry and table rows 75-88:

```
| WR-01 | warning | fixed | plan 08-02 (84b366f, c9e10f9) |
| IN-04 | info | fixed | Phase 5 IN-05 (f3a5007) grader half; plan 08-06 (37137fe) Api half; ... |
| WR-02 | warning | open | - |
```

Edit three places together per row: frontmatter `disposition:`, the table row, and `open:` (02: 3 to 2; 04: 10 to 0, `total: 12`). Use `plan 09-NN (sha)` as Source. IN-04 uses `skipped` with the reason in Source, free of a bare `|`: `won't fix: capping the discount would change nfe-0087 and so dataset-001 bytes (DEBT-17); documented in D-70`. Precedent: `05-REVIEW-DISPOSITION.md` row `| IN-07 | info | skipped | 05-REVIEW-FIX.md |`. The ledger-closing plan comes after the code plans so it can read their shas.

### Todos and STATE.md (commit `411aa7b` shape)

`git mv .planning/todos/pending/<name>.md .planning/todos/completed/<name>.md` for the four folded todos. In each, insert before the closing `---` of frontmatter (after `audit_acknowledged:` block):

```
completed: 2026-12-DD
status: completed
```

Delete the four lines from STATE.md Pending Todos (currently ~394, 401, 402, 403); the Deferred Items table stays. Commit message shape:

```
docs(09-NN): complete the four folded todos and unlink them from Pending Todos

- Move the ... todos to completed
- Drop their four lines from STATE.md Pending Todos; the other N and the Deferred Items table stay
```

## Shared Patterns

### Byte-identity gate
**Apply to:** every plan touching `cli.py`, `common.py`, `dataset.py`, `dataset_spec.py`, `quota.py`, `scan.py`, `spec.py`.
Run `just datagen-check` (about 5 s) and `just dataset-check` (about 63 s) through `devenv shell -- ...`, plus `git diff --exit-code v1.0 -- data/skeleton data/dataset`. Per-task quick command: `devenv shell -- uv run --project python pytest python/tests/<file> -q`. Run `pytest python/tests --collect-only -q` after moving names.

### ValueError to CLI exit 2
**Source:** `cli.py` `dataset_build` (~247-258). Apply to `dataset_check` and, optionally, skeleton `check`.

### Context-manager restore of globals
**Source:** `scan.py:104-115`. Apply to the `useA85` and `SOURCE_DATE_EPOCH` pin.

### Commit message format
`docs(09-NN): ...` with a bullet body, ending with the attribution lines from the session system reminder.

## No Analog Found

None. The nearest thing to new ground is the import-isolation test, but `_SUBPROCESS_BUILD` supplies its pattern.

## Metadata

**Analog search scope:** `python/src/carimbo_datagen`, `python/tests`, `docs/`, `.planning/phases/{02,04,05,08}-*`, commit `411aa7b`
**Pattern extraction date:** 2026-12-13
