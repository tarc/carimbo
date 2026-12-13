# Phase 9: Generator findings - Context

**Gathered:** 2026-12-13
**Status:** Ready for planning

<domain>
## Phase Boundary

Settle the data generator's open review findings so that its names, tags and comments say what the code does: Phase 2 WR-02 (DEBT-05, recipient names with ` - `), Phase 4 WR-04 (DEBT-06, twin `barcode_unreadable` tag), Phase 4 WR-03 (DEBT-07, scan-stack import) and Phase 4 IN-01 to IN-08 (DEBT-16). Every change keeps `just datagen-check` and `just dataset-check` byte-identical to the `v1.0` tag: `data/skeleton`, `data/dataset`, prompt `extract-003` and all published evidence stay frozen (DEBT-17). No live recipe runs and no paid call is made.

Ships from `gsd/phase-09-generator-findings` (already created from `origin/main` at `cd58a48`) as one pull request; the last plan carries the README task (Status row `Complete (YYYY-MM-DD)`, a `- Phase 9:` Verification bullet linking `09-VERIFICATION.md`).

</domain>

<decisions>
## Implementation Decisions

### Scan-stack import (DEBT-07, Phase 4 WR-03)
- **D-01:** Fix it for real, not only the docstring. `DATASET_SEED` moves out of `quota.py` to a light module (one that imports nothing from the scan stack, e.g. `ids.py` or the new shared module of D-10), and `cli.py` imports the dataset modules (`dataset`, `quota`, `scan`) only inside `dataset_build` / `dataset_check`. The `cli.py` docstring then names exactly what the skeleton commands do not load: pypdfium2, zxing-cpp and reportlab, which only the dataset twins need.
- **D-02:** fpdf2, which BrazilFiscalReport needs for the skeleton DANFE itself, imports numpy and Pillow (verified 2026-12-13: `import fpdf` loads both; `import barcode` loads Pillow). So the skeleton commands can never avoid numpy and Pillow, and ROADMAP success criterion 3 as first written cannot hold. It is amended in the context commit to: "`carimbo-datagen build` and `check` run without importing pypdfium2, zxing-cpp or reportlab, which only the dataset twins need, as a test shows (fpdf2 loads numpy and Pillow for the DANFE itself), or the `cli.py` docstring no longer claims they do." DEBT-07's wording ("the scan stack") is kept.
- **D-03:** The test runs `carimbo-datagen check` on `data/skeleton` in a fresh subprocess interpreter (in-process within that subprocess, e.g. through typer's runner or the command function) and then asserts that none of `pypdfium2`, `zxingcpp`, `reportlab` is in `sys.modules`. Running the command, not only importing `cli`, catches a scan-stack import inside the command body too.

### Recipient-name guard (DEBT-05, Phase 2 WR-02)
- **D-04:** The generator refuses, and does not redraw. Where the recipient party is built (in `spec.py` for the skeleton and in `dataset_spec.py` for the dataset), a name containing ` - ` raises `ValueError` naming the case id. The check draws no random numbers, so it cannot move bytes. `dataset-build` already turns `ValueError` into `error:` and exit 2. Verified 2026-12-13: none of the 157 committed recipient names (3 skeleton, 154 dataset) contains a hyphen, and the Faker `pt_BR` first-name and last-name lists contain none either. Prompt `extract-003` is unchanged.
- **D-05:** Three tests: (1) one reads `dest/xNome` from every committed XML under `data/skeleton` and `data/dataset` and asserts that none contains ` - `; (2) a negative test passes a name such as `ACME - COMERCIO LTDA` through the guard and expects `ValueError`; (3) the stub assertion in `python/tests/test_danfe_labels.py` (~line 293, `f"DESTINATARIO: {recipient} - "`) also asserts `" - " not in recipient`, as the review suggested.
- **D-06:** `docs/DANFE-MAPPING.md`, under the assumption "The recipient name comes from the receipt stub", gains one bullet. It says that the stub rule (the name runs up to the first ` - `) would truncate a legal name that itself contains ` - ` (for example `ACME - COMERCIO LTDA`). The synthetic generator refuses such names, so the dataset never exercises that case. Real DANFEs can carry such names, and a robust rule would anchor on the address end instead (`, CNPJ:` / `, CPF:`), which needs a new prompt version and is out of scope while `extract-003` is frozen.

### Twin tags (DEBT-06, Phase 4 WR-04), at Claude's discretion
- **D-07:** A small function computes a twin's tags. It starts from the base's tags without `text_layer` and without `barcode_unreadable`, adds `image_only`, the rendering and the severity, and then sets or clears `barcode_unreadable` from the twin's own `barcode_readable` flag. `_entry` (or the function) owns that rule for bases and twins alike. A unit test feeds an unreadable base and a readable twin and asserts that the twin is not tagged, and checks the reverse case too. The committed manifest is unchanged, because all 90 text bases decode today.

### Info findings IN-01..IN-08 (DEBT-16)
- **D-08:** Triage rule (same as Phase 8 D-10): fix every finding whose fix keeps `data/skeleton` and `data/dataset` byte-identical. Only IN-04's code fix, the discount cap, is closed won't-fix, with the reason that it would change nfe-0087 (dataset-001 bytes, DEBT-17). Its documentation half is done (D-14). IN-06 and IN-07 count as fixed by their notes. At the end, `04-REVIEW-DISPOSITION.md` reads `open: 0`. Each row carries its plan and commit, or for IN-04 the won't-fix reason. Use a disposition value that the ledger tool preserves and that `open:` does not count, put the reason in the Source cell, and also close WR-03 and WR-04 there. Close WR-02 in `02-REVIEW-DISPOSITION.md`.
- **D-09:** **IN-01:** `dataset_check` wraps its generation call in the same `try/except ValueError` → `error: ...` plus exit 2 as `dataset_build`, with a test.
- **D-10:** **IN-02, all four bullets:** move the six shared helpers (`_PYTHON_MAJOR_MINOR`, `_compare_directories`, `_expected`, `_render_pdf_atomic`, `_sha256`, `_write_atomic`) and the generator package list into one small module with no CLI code (e.g. `common.py`) that never imports the scan stack; `dataset.py` then imports nothing from `cli.py`. `_ST_CODES` is defined in one place, keeping one type for both uses (today it is a frozenset in `dataset.py:62` and a tuple in `dataset_spec.py:81`). `_length_tag` is derived from the quota item-band constants (or the cell) instead of hard-coded 8 and 25. The manifest's `generator` block (package names, their order and the dataset's extras) must come out byte-identical, and `just datagen-check` plus `just dataset-check` prove it.
- **D-11:** **IN-03:** rewrite the garbled comment above `QUOTA` (`quota.py` ~79-84) as two comments: one says that plans 04-05 to 04-07 fix the slots and `test_dataset_spec.py` asserts them literally, the other lists the curve-slot constraints.
- **D-12:** **IN-05 and IN-08, scope both to the write:** `write_image_only_pdf` saves and restores `rl_config.useA85` in the same block that already pins `SOURCE_DATE_EPOCH`, so the function leaves no reportlab global changed. The restore becomes `os.environ.pop("SOURCE_DATE_EPOCH", None)` in the `previous is None` branch. The docstring states that the generator runs in a single thread. No `threading.Lock`. Tests assert that both globals are restored after a normal write and after one that raises.
- **D-13:** **IN-07, close with the pointer and the measured slices, no human cross-check:** the `scan.py` blur-severe comment points to D-41 and D-70. D-70 records that the risk the review raised (mild and severe nearly indistinguishable) can now be checked against the published runs, which grade blur mild and blur severe as separate slices. Quote the figures from the committed `summary.json` files of the cited runs, for example through the `<!--fig ...-->` paths `docs/RESULTS.md` already uses, never from this discussion. With n=5 per slice, those figures do not establish severe as "hard but readable". There is no transcription of nfe-0143 and no paid call.

### Where the notes live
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

### Folded Todos
The four pending todos tagged `resolves_phase: 9`, assigned by the v1.1 roadmap. Each moves to `.planning/todos/completed/` when its ledger rows close:
- `2026-12-03-phase-2-wr-02-recipient-name-rule-truncates-names-that-conta.md`: DEBT-05, ledger `02-REVIEW-DISPOSITION.md` WR-02.
- `2026-12-03-phase-4-wr-04-twin-tags-inherit-barcode-unreadable-from-the.md`: DEBT-06, ledger `04-REVIEW-DISPOSITION.md` WR-04.
- `2026-12-03-phase-4-wr-03-cli-py-docstring-claims-a-lazy-import-that-doe.md`: DEBT-07, ledger `04-REVIEW-DISPOSITION.md` WR-03.
- `2026-12-03-phase-4-open-review-info-findings-in-01-to-in-08.md`: DEBT-16, ledger `04-REVIEW-DISPOSITION.md` IN-01..IN-08.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Scope and rules
- `.planning/ROADMAP.md` § Phase 9: goal, five success criteria (criterion 3 amended per D-02), phase-end README task
- `.planning/REQUIREMENTS.md`: DEBT-05, DEBT-06, DEBT-07, DEBT-16, the done rule (line 10), DEBT-17 frozen evidence
- `AGENTS.md`: recipes (`just datagen-check`, `just dataset-check`, `just check`), generated-file rules, branching and README-before-ship rules, the `just docs-check` range

### Review texts and todos
- `.planning/phases/04-synthetic-dataset/04-REVIEW.md`: WR-03, WR-04, IN-01..IN-08 (full text and suggested fixes)
- `.planning/phases/02-validated-extraction/02-REVIEW.md` § WR-02: the recipient-name ambiguity and its two fix options
- The four todos under `.planning/todos/pending/` listed in Folded Todos

### Ledgers to close
- `.planning/phases/04-synthetic-dataset/04-REVIEW-DISPOSITION.md` (WR-03, WR-04, IN-01..IN-08; currently `open: 10`, of which WR-03, WR-04 and IN-01..IN-08 belong to this phase)
- `.planning/phases/02-validated-extraction/02-REVIEW-DISPOSITION.md` (WR-02)

### Decision records and docs touched
- `docs/DECISIONS.md` § D-40 (dataset-001) and § D-41 (blur severe 1.8, SOURCE_DATE_EPOCH pin): refined by the new D-70
- `docs/DECISIONS.md` § D-69: the shape to follow for a phase's record
- `docs/DANFE-MAPPING.md` § the assumption "The recipient name comes from the receipt stub" (~line 82) and the `recipient.name` row (~line 29)
- `docs/RESULTS.md`: the blur mild and blur severe slice rows and their `<!--fig ...-->` source paths (IN-07 evidence, D-13)

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `python/src/carimbo_datagen/cli.py`: `dataset_build` (~247) already turns `ValueError` into exit 2 (~258); `dataset_check` (~270) already imports `dataset` lazily (~277) but lets `ValueError` escape. The module-level `from carimbo_datagen.quota import DATASET_SEED` (line 30) is the only eager path to the scan stack.
- `python/src/carimbo_datagen/quota.py:21` imports `RENDERINGS` from `scan` at module level; `DATASET_SEED = 20261022` (line 23).
- `python/src/carimbo_datagen/dataset.py`: twin tag assembly in `build_dataset_files` (~240-256), `_entry` (~285), `_spec_tags` (~73), `_length_tag` (~65), duplicated `_GENERATOR_PACKAGES` (~49) and `_ST_CODES` (~62), the import from `cli` (~23-31).
- `python/src/carimbo_datagen/scan.py`: `_pinned_source_date_epoch` (~105-115), `rl_config.useA85 = 0` (~124), the blur-severe comment in the `DEGRADATION` table (~44-52).
- `python/src/carimbo_datagen/spec.py` `_company_name` / `_person_name` / `_party` (~365-400) and `dataset_spec.py` `_long_name` (~325) and the recipient construction (~222-240): the sites for the D-04 guard.
- Tests to extend: `python/tests/test_danfe_labels.py` (~293), `test_dataset_manifest.py` `test_barcode_unreadable_is_tagged_exactly_when_the_flag_is_false` (~163), `test_dataset_scans.py` (~122), `test_scan.py` (the SOURCE_DATE_EPOCH restore tests), `test_datagen.py`, `test_datagen_out_dir.py`.

### Established Patterns
- Byte identity is proven by `just datagen-check` and `just dataset-check`, which regenerate into a temporary directory and compare bytes, the manifest included. Any refactor of the constants that feed the manifest (`generator` package list, tags) must pass both unchanged.
- Generated files (`data/skeleton/*`, `data/dataset/*`) are never hand-edited and must not change in this phase.
- Decision records refine older ones; they never rewrite them. A new D-id extends the docs-check range in three files (`test_readme_drift.py`).
- Ledger rows cite `plan NN-MM (sha)` as in Phase 8 (`02-REVIEW-DISPOSITION.md`).

### Integration Points
- `python/src/carimbo_datagen/` only, plus `python/tests/`; no .NET change is expected.
- `docs/DECISIONS.md` (D-70), `docs/DANFE-MAPPING.md`, justfile / AGENTS.md / README.md (docs-check range), README.md Status row and `- Phase 9:` Verification bullet (last plan).

</code_context>

<specifics>
## Specific Ideas

- Verified during discussion (2026-12-13): `import carimbo_datagen.danfe` loads numpy and Pillow (through fpdf2) but not pypdfium2, zxingcpp or reportlab; `import carimbo_datagen.cli` loads all five today.
- The review's example name for the guard test: `ACME - COMERCIO LTDA`.

</specifics>

<deferred>
## Deferred Ideas

- A robust recipient-name rule anchored on the address end (`, CNPJ:` / `, CPF:`), which needs a new prompt version and pinned hash. Out of scope while `extract-003` is frozen; recorded in DANFE-MAPPING.md (D-06) as the production gap.
- A human transcription cross-check of a second blur-severe twin (nfe-0143): not done in v1.1 (D-13).
- Capping the per-item discount below the gross total: it would change dataset-001, so it belongs to a future dataset version.

### Reviewed Todos (not folded)
- `todo.match-phase 9` also matched by keyword the Phase 1 IN-01..IN-09, Phase 2 WR-04 and Phase 2 WR-05 todos. All three carry `resolves_phase: 10`.

</deferred>

---

*Phase: 09-generator-findings*
*Context gathered: 2026-12-13*
