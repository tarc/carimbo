---
phase: quick-261203-upp
plan: 01
subsystem: datagen, llm-cache, evals, build-gates
tags: [review-fixes, datagen, cache, summary, justfile]
status: complete
requires: []
provides:
  - dataset-build and build --case that touch only files they own
  - cache reader that treats a JSON null in a required string as a miss
  - summary.md cost line with the unknown incurred count
  - schema-check against HEAD plus an untracked-file check
  - usd formats that print zero in fixed notation
affects: [python/src/carimbo_datagen, dotnet/src/Carimbo.Llm, python/src/carimbo_evals, justfile]
key-files:
  created:
    - python/tests/test_datagen_out_dir.py
  modified:
    - python/src/carimbo_datagen/dataset.py
    - python/src/carimbo_datagen/cli.py
    - justfile
    - python/tests/test_repo_layout.py
    - dotnet/src/Carimbo.Llm/Cache/LlmCacheStore.cs
    - dotnet/tests/Carimbo.Llm.Tests/CachingGatewayTests.cs
    - python/src/carimbo_evals/summary.py
    - python/src/carimbo_evals/results.py
    - python/tests/test_grader.py
    - python/tests/test_results.py
decisions:
  - "The unknown-incurred count is rendered only when above 0, so every committed and regraded summary.md stays byte-identical"
  - "A subset build merges into the existing manifest; the full set still replaces it, so just datagen is unchanged"
metrics:
  completed: 2026-12-03
  tasks: 3
  files: 11
actuals:
  tokens: 30000
  tasks: 3
  commits: 3
plan_head_before: 4e854ee1773b0a5489c8242c057d499d611f7951
plan_head_after: 01b2511bec0a4ee8519e1b326064e8419c0e3ea4
---

# Phase quick-261203-upp Plan 01: Five open review warnings and the usd8 zero format Summary

Datagen builders that never delete or unlist a file they did not write, a cache reader that rejects a null required string, an honest summary.md cost line, a schema-check that sees untracked artifacts, and fixed-notation usd formats.

## Per-item results

| Item | Review id | Fix | Tests | RED observed |
|------|-----------|-----|-------|--------------|
| 1 | 04 WR-01 | `_owned_files` (refuses a directory with XML/PDF but no dataset manifest, a manifest of another dataset, or an unsafe listed name) and `_remove_stale_files` (deletes only previous minus new) in `dataset.py` | `test_dataset_build_refuses_a_directory_of_unowned_files`, `test_dataset_build_refuses_a_copy_of_the_skeleton`, `test_remove_stale_files_deletes_only_what_the_previous_manifest_listed`, `test_owned_files_refuses_a_listed_name_that_escapes_the_directory`, `test_owned_files_is_empty_for_a_missing_or_empty_directory` | 9 of 10 tests in the new file failed at HEAD (only the empty-directory control passed) |
| 2 | 01 WR-04 | `build_dataset` validates ids first, merges a subset into the existing manifest, refuses a foreign header or malformed case list before any write | `test_build_case_keeps_every_other_manifest_entry`, `test_build_case_refuses_a_manifest_with_another_header`, `test_build_case_refuses_a_copied_dataset_manifest`, `test_build_case_into_an_empty_directory_lists_exactly_that_case`, `test_build_validates_every_case_id_before_writing` | same run as item 1; `build --case` left a one-entry manifest and `check` failed |
| 3 | 03 WR-01 | `RequiredString` (throws `FormatException`, already in the `TryRead` catch filter) replaces the seven null-forgiving reads | `A_required_string_that_is_json_null_is_a_miss` (six fields), `A_cost_whose_pricing_version_is_json_null_is_a_miss`, control `A_cost_with_a_pricing_version_is_still_a_hit` | 6 failed: model, schema_sha256, replicate_salt, text, model_requested and pricing_version. The `recorded_at` case already passed (DateTimeOffset.Parse of null throws ArgumentNullException) |
| 4 | 03 WR-05 | `_unknown_incurred_text` appends `, M with unknown incurred cost` when M > 0 | extended `test_an_unknown_incurred_cost_is_counted_and_never_summed_as_zero`, new `test_the_cost_line_is_unchanged_when_every_incurred_cost_is_known` | the extended test failed at HEAD |
| 5 | 02 WR-06 | `schema-check` diffs against HEAD and fails naming untracked files under schema/ and python/src/carimbo_models | `test_schema_check_regenerates_before_it_diffs` updated | untracked probe: HEAD diff exited 0 while planning; after the fix `just schema-check` exits 1 and names `schema/zz-untracked-probe.json`, and exits 0 on the clean tree |
| 6 | Phase 7 deferred | `_usd` uses `format(value, "f")` | `test_formats_render_the_named_shapes` extended with zero, int zero and a tiny value | failed at HEAD (`US$0E-8`) |

## Verification

- `devenv shell -- just check`: exit 0. dotnet 2421 of 2421 passed, py-check 3739 passed (40 deselected), e2e 40 passed, schema-check, datagen-check, dataset-check, decision-cases-check, docs-check, secrets-check all ok.
- `devenv shell -- just replay-gate`: exit 0, `gate: OK: 20 cases equal gate-baseline-1`.
- Tracer gates: skeleton build, `--case case-002` rebuild, `check --dir` printed `ok:`; `dataset-build` into a directory of unowned files refused with the expected error and kept the files.
- `carimbo-evals results --check docs/RESULTS.md --check README.md`: exit 0.
- `git diff --quiet b6beced -- evals data schema python/src/carimbo_models docs README.md`: no change. `git diff --name-only b6beced -- python dotnet justfile` lists exactly the eleven planned files. `git status --porcelain -- schema python/src/carimbo_models data` is empty.

## Deviations from Plan

None - plan executed exactly as written. Two test-helper details were adjusted while writing tests (the fake dataset manifest needed distinct xml and pdf names), which is not a deviation in behaviour.

## Known Stubs

None.

## Threat Flags

None.

## Commits

- 21c4a29: fix(quick-261203-upp): datagen builders touch only files they own; schema-check sees untracked files
- 884b43c: fix(quick-261203-upp): a cache entry with a JSON null in a required string is a miss
- 01b2511: fix(quick-261203-upp): summary.md shows the unknown incurred count, usd formats print zero in fixed notation

## Self-Check: PASSED

All eleven files exist and the three commits are ancestors of HEAD.
