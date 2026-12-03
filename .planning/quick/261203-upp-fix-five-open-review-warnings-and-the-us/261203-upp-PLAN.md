---
phase: quick-261203-upp
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  - python/src/carimbo_datagen/dataset.py
  - python/src/carimbo_datagen/cli.py
  - python/tests/test_datagen_out_dir.py
  - justfile
  - python/tests/test_repo_layout.py
  - dotnet/src/Carimbo.Llm/Cache/LlmCacheStore.cs
  - dotnet/tests/Carimbo.Llm.Tests/CachingGatewayTests.cs
  - python/src/carimbo_evals/summary.py
  - python/src/carimbo_evals/results.py
  - python/tests/test_grader.py
  - python/tests/test_results.py
autonomous: true
requirements:
  - QUICK-261203-upp
estimate:
  tokens: 90000
  raw_tokens: 90000
  tasks: 3
  confidence: low
must_haves:
  truths:
    - "`carimbo-datagen dataset-build --out DIR` never deletes a file that DIR's previous dataset manifest did not list: a DIR holding XML or PDF files without a manifest whose `dataset` is `dataset` (for example a copy of data/skeleton) is refused with exit 2 before any file is written, and a regeneration of data/dataset still drops the cases its previous manifest listed and the new one does not (04 WR-01)"
    - "`carimbo-datagen build --case X --out DIR` keeps every other entry of DIR's manifest: after a full skeleton build and a `--case case-002` rebuild, `carimbo-datagen check --dir DIR` exits 0 (it exited 1 at b6beced, measured while planning); a manifest whose fields other than `cases` differ from the new build's is refused with exit 2 before any file is written (01 WR-04)"
    - "A cache entry whose `key_fields.model`, `key_fields.schema_sha256`, `key_fields.replicate_salt`, `recorded_at`, `response.cost.pricing_version`, `response.text` or `response.model_requested` is JSON null is a miss for `LlmCacheStore.TryRead` and a `CacheMiss` with zero provider calls for a read-only gateway; the entry format and the cache key are unchanged, and `just replay-gate` stays green on the 773 committed entries (03 WR-01)"
    - "The `- cost:` line of summary.md ends with `, M with unknown incurred cost` when M = `totals.unpriced_incurred_cases` is above 0, and is byte-identical to today when M is 0, which is every committed summary (03 WR-05)"
    - "`just schema-check` compares the regenerated artifacts against HEAD and fails, naming the path, when the regeneration leaves an untracked file under schema/ or python/src/carimbo_models; datagen-check, dataset-check and decision-cases-check use no git diff and are unchanged (02 WR-06)"
    - "`usd2`, `usd4` and `usd8` render a zero in fixed notation (`US$0.00`, `US$0.0000`, `US$0.00000000`, not `US$0E-8`), and `carimbo-evals results --check docs/RESULTS.md --check README.md` still exits 0 (Phase 7 deferred item)"
    - "`devenv shell -- just check` and `devenv shell -- just replay-gate` pass on the final tree, with no provider key and no paid call"
  artifacts:
    - path: "python/src/carimbo_datagen/dataset.py"
      provides: "`_owned_files` (refusal plus the previous manifest's file names) and `_remove_stale_files` (deletes only previous minus new)"
      contains: "def _owned_files"
    - path: "python/src/carimbo_datagen/cli.py"
      provides: "`build_dataset` merging a `--case` subset into the existing manifest, refusing a foreign header"
      contains: "def build_dataset"
    - path: "python/tests/test_datagen_out_dir.py"
      provides: "Tests that neither datagen build deletes or unlists a file it did not write"
    - path: "justfile"
      provides: "schema-check against HEAD plus the untracked-file check"
      contains: "git diff --exit-code HEAD -- schema python/src/carimbo_models"
    - path: "dotnet/src/Carimbo.Llm/Cache/LlmCacheStore.cs"
      provides: "`RequiredString`, used for the seven required strings in `Parse`"
      contains: "RequiredString"
    - path: "python/src/carimbo_evals/summary.py"
      provides: "cost line with the unknown-incurred count when above 0"
      contains: "with unknown incurred cost"
    - path: "python/src/carimbo_evals/results.py"
      provides: "`_usd` formatting with `format(..., \"f\")`"
  key_links:
    - from: "python/src/carimbo_datagen/dataset.py"
      to: "python/src/carimbo_datagen/cli.py"
      via: "`dataset_build` already maps a `ValueError` from `build_dataset_files` to exit 2; `_owned_files` raises `ValueError` before the first write"
      pattern: "except ValueError"
    - from: "python/src/carimbo_datagen/cli.py"
      to: "python/src/carimbo_datagen/cli.py"
      via: "`check` compares a full `build_dataset` regeneration with DIR byte for byte, so a merged manifest must equal the full build's bytes"
      pattern: "_compare_directories"
    - from: "dotnet/src/Carimbo.Llm/Cache/LlmCacheStore.cs"
      to: "dotnet/src/Carimbo.Llm/Cache/LlmCacheStore.cs"
      via: "`RequiredString` throws `FormatException`, which the `catch` filter of `TryRead` already lists, so the entry becomes a miss"
      pattern: "or FormatException"
    - from: "python/src/carimbo_evals/summary.py"
      to: "python/src/carimbo_evals/summary.py"
      via: "`render_markdown` reads `totals['unpriced_incurred_cases']`, which `_totals` already computes"
      pattern: "unpriced_incurred_cases"
---

<objective>
Close five open code-review warnings and one Phase 7 deferred item, each found in shipped code and re-checked against b6beced today:

1. 04 WR-01: `build_dataset_files` (`python/src/carimbo_datagen/dataset.py:221-224`) unlinks every XML and PDF in `--out` that the new manifest does not list, so `carimbo-datagen dataset-build --out data/skeleton` would delete the published skeleton.
2. 01 WR-04: `build_dataset` (`python/src/carimbo_datagen/cli.py:128-163`) writes a manifest of only the cases built in that call, so `carimbo-datagen build --case case-002` leaves a one-entry manifest next to three case pairs. Reproduced while planning: after a full build into a scratch directory and a `--case case-002` rebuild, `carimbo-datagen check --dir` exited 1 with `manifest.json: bytes differ from a regeneration`, and the manifest listed only `case-002`.
3. 03 WR-01: `LlmCacheStore.Parse` reads seven required strings through a null-forgiving read that returns null for a JSON null, so `TryRead` can serve a hit whose `Text` is null, which later fails in `InvoiceExtractor.Parse`.
4. 03 WR-05: `_totals` in `python/src/carimbo_evals/summary.py` counts `unpriced_incurred_cases`, but the summary.md cost line (`summary.py:1055-1056`) prints only the notional unpriced count, so a run with an unknown incurred cost under-reports spend.
5. 02 WR-06: `just schema-check` (`justfile:39-41`) runs `git diff --exit-code -- schema python/src/carimbo_models`, which compares the worktree with the index and ignores untracked files. Measured while planning with an untracked `schema/zz-untracked-probe.json`: the index diff and the HEAD diff both exited 0, and `git ls-files --others --exclude-standard` named the file.
6. Phase 7 deferred item (`.planning/phases/07-deterministic-checks/deferred-items.md`): `_usd` in `python/src/carimbo_evals/results.py` renders `usd8` of zero as `US$0E-8` (measured: `usd2`, `usd4`, `usd8` of `"0"` give `US$0.00`, `US$0.0000`, `US$0E-8`).

Purpose: each of these lets a gate pass or a command succeed while the evidence it stands for is wrong (a deleted or unlisted case, a corrupt cache entry served as an answer, a spend total that hides unknown costs, a stale generated file the schema gate cannot see, a figure the results tool cannot anchor). Measured quality depends on all of them.

Output: the six fixes, each pinned by a test, and a final `just check` plus `just replay-gate`, both keyless.
</objective>

<execution_context>
@~/.claude/gsd-core/workflows/execute-plan.md
@~/.claude/gsd-core/templates/summary.md
</execution_context>

<context>
@.planning/STATE.md
@AGENTS.md
@python/src/carimbo_datagen/dataset.py
@python/src/carimbo_datagen/cli.py
@dotnet/src/Carimbo.Llm/Cache/LlmCacheStore.cs
@python/src/carimbo_evals/summary.py
@python/src/carimbo_evals/results.py

Branch: `gsd/quick-261203-upp-fix-five-open-review-warnings-and-the-us`, forked from origin/main at b6beced. Commit each task as `fix(quick-261203-upp): ...` (conventional commits, English).

Source coverage audit (no REQUIREMENTS IDs, RESEARCH or CONTEXT decisions exist for a quick task; the goal is the six items above):

| Item | Source | Task |
|---|---|---|
| 1 dataset-build --out cleanup | 04 WR-01 | Task 1 |
| 2 build --case manifest | 01 WR-04 | Task 1 |
| 5 schema-check against HEAD | 02 WR-06 | Task 1 |
| 3 cache null strings | 03 WR-01 | Task 2 |
| 4 summary.md unknown incurred count | 03 WR-05 | Task 3 |
| 6 usd8 zero format | Phase 7 deferred | Task 3 |
| Final `just check` and `just replay-gate` | orchestrator | Task 3 and `<verification>` |

Capability checkpoints: the security contribution applies (`<threat_model>` below, ASVS level 1, block on high; no threat rates high). The ai-integration (API coverage), assumption-delta and schema-gate checkpoints do not apply: this task integrates no external API (the Anthropic gateway is not touched; only the reader of entries already on disk changes), introduces no singular-to-plural, required-to-optional or derived-to-chosen change, and touches no ORM schema file.

Facts established while planning, so the executor does not need to re-derive them:
- Only `schema-check` uses `git diff` in the justfile. `datagen-check` and `dataset-check` regenerate into a temporary directory and compare bytes (`_compare_directories`), and `decision-cases-check` runs `dotnet/tools/DecisionCases -- --check`, which does not call git. So item 5 changes `schema-check` only.
- `python/tests/test_repo_layout.py:168-173` (`test_schema_check_regenerates_before_it_diffs`) pins the old diff line verbatim. It must be updated in the same task.
- No check re-renders a committed summary.md and compares it: `replay` compares the integer score projection of summary.json, `publish` copies bytes, and `results --check` reads summary.json. Every committed `evals/reports/*/summary.json` and `evals/results/*/summary.json` has `unpriced_incurred_cases` 0 or no such field. Rendering the new count only when it is above 0 therefore keeps every existing and regraded summary.md byte-identical (choice made for item 4).
- `decision_summary.py` already prints the incurred total as unknown when any incurred cost is unknown (`incurred_cost_usd` is None), so item 4 changes only `summary.py`.
- All 773 committed cache entries (`evals/fixtures/**` and `dotnet/tests/**` fixtures) carry strings in the seven required fields and a cost object, so the stricter reader cannot turn a committed entry into a miss.
- `carimbo-evals results --check docs/RESULTS.md --check README.md` exits 0 at b6beced, and neither file contains scientific notation, so the `_usd` fix changes no rendered block.
- No test or recipe pins the output lines of `carimbo-datagen build` or calls `build_dataset_files` except `check_dataset` (a fresh temporary directory) and `dataset_build`.

Scope rules:
- Do not change the on-disk cache entry format, the cache key, any committed file under `evals/`, `data/`, `schema/` or `python/src/carimbo_models/`, docs/RESULTS.md or README.md.
- No docs/DECISIONS.md record (the docs-check range D-18 to D-68 is pinned by tests in README.md, AGENTS.md and the justfile, and no contract moves).
- No live paid step and no provider key.
</context>

<tasks>

<task type="tracer">
  <name>Task 1 (tracer): the datagen builders touch only files they own, proven through the real CLI; schema-check compares against HEAD</name>
  <files>python/src/carimbo_datagen/dataset.py, python/src/carimbo_datagen/cli.py, python/tests/test_datagen_out_dir.py, justfile, python/tests/test_repo_layout.py</files>
  <read_first>
    - python/src/carimbo_datagen/dataset.py (lines 1 to 60: imports and constants; lines 156 to 225: `build_dataset_files`; lines 260 to 265: `check_dataset`)
    - python/src/carimbo_datagen/cli.py (lines 70 to 230: `_write_atomic`, `_compare_directories`, `build_dataset`, the `build`, `check` and `dataset_build` commands)
    - python/tests/test_datagen.py (lines 1 to 30 for imports and `CliRunner` use; lines 189 to 235 for the `build_dataset` and `check` test pattern)
    - python/tests/test_repo_layout.py (lines 160 to 175)
    - justfile (lines 38 to 41)
  </read_first>
  <behavior>
    - dataset-build into a directory holding only `x.xml` and `x.pdf`: exit 2, both files byte-identical afterwards, no manifest.json and no case file written
    - dataset-build into a copy of data/skeleton (its manifest says `"dataset": "skeleton"`): exit 2, every file byte-identical
    - `_remove_stale_files` with a previous dataset manifest listing a.xml, a.pdf, b.xml, b.pdf and a new listing of a.xml, a.pdf, in a directory that also holds an unrelated x.xml and x.pdf: removes b.xml and b.pdf only
    - `_owned_files` refuses a previous dataset manifest that lists `../escape.xml` (ValueError), and returns the listed names for a well-formed dataset manifest (positive control)
    - full skeleton build, then `build --case case-002`: the manifest lists case-001, case-002, case-003 and `check --dir` exits 0
    - `build --case case-001` into a directory whose manifest has another `master_seed` (or a copied data/dataset manifest): exit 2, the manifest unchanged and no case-001.xml written
    - `build --case case-001` into an empty directory: the manifest lists exactly case-001 (control)
    - `build --case case-001 --case nope`: exit 2 and no case-001.xml written (case ids validated before any write)
  </behavior>
  <action>
Tracer note: the six fixes are independent defects in proven code, so there is no cross-layer path to prove. The tracer is the first fix wired from the user-facing CLI to the files on disk and verified through the real command (the `carimbo-datagen` gates below), and the expansion tasks fix the remaining layers.

A. dataset.py (item 1, 04 WR-01). Add two module-level helpers and use them in `build_dataset_files`:
- `_owned_files(out_dir: Path) -> frozenset[str]`: when out_dir does not exist, return an empty set. When out_dir/manifest.json exists, parse it; raise `ValueError` when it is not valid JSON, when its `dataset` is not `DATASET` (message names the directory and the dataset it found, for example that its manifest.json is for dataset 'skeleton', not 'dataset'), or when any listed `xml` or `pdf` value is not a bare file name with suffix .xml or .pdf (reject a value whose `Path(value).name` differs from it, or that is `..`). Otherwise return the set of every listed `xml` and `pdf` name. When there is no manifest.json but out_dir holds any *.xml or *.pdf file, raise `ValueError` saying the directory holds XML or PDF files but no dataset manifest, so the build cannot tell which files it owns, and to empty it or choose another directory. A directory with neither (empty, or only unrelated non-XML/PDF files) returns an empty set.
- `_remove_stale_files(out_dir: Path, previous: frozenset[str], listed: set[str]) -> None`: unlink each name in previous minus listed, sorted, with `missing_ok=True`. Nothing else is ever deleted.
- In `build_dataset_files`, call `_owned_files(out_dir)` as the very first statement, before `mkdir` and before any write, keep the result, and replace the loop at lines 221-224 with `_remove_stale_files(out_dir, previous, listed)` after the manifest is written. Update the docstring to say the build refuses a directory it does not own and removes only files its previous manifest listed. `check_dataset` builds into a fresh empty temporary directory, so `just dataset-check` and `just dataset` stay byte-identical.

B. cli.py (item 2, 01 WR-04). Restructure `build_dataset(seed, out_dir, case_ids)`:
- Validate every case id against `_TAGS` before writing anything (same `ValueError` text as today), and iterate over `sorted(set(case_ids))`.
- Build the manifest header (every key except `cases`: dataset, dataset_version, as_of_date, master_seed, python, generator) before the loop.
- When the selection equals the full `CASE_IDS` set, behave as today: the manifest lists the built cases only and overwrites any existing manifest, so `just datagen` after a generator bump still works and its output is byte-identical.
- When the selection is a strict subset and out_dir/manifest.json exists: parse it before writing any file; raise `ValueError` when it is not valid JSON, when its `cases` is not a list of objects with a string `case_id`, or when its header (all keys except `cases`) differs from the new header, with a message that names the first differing key and says to run `build` without `--case` to rebuild every case. After building, merge: keep each existing entry whose case_id was not rebuilt, add the new entries, sort by case_id, and write with the existing `json.dumps(..., indent=2, sort_keys=True, ensure_ascii=False)` plus newline, so a merged manifest is byte-identical to a full build's when the header and the other cases are current.
- When the selection is a subset and no manifest exists, write a manifest of the built cases only (nothing listed is lost).
- In the `build` command, print the per-case line only for the cases built in this call, and keep the final line's wording with the count of cases built.
Both `ValueError` paths reach the existing `except ValueError` in `build` and exit 2.

C. New python/tests/test_datagen_out_dir.py with a module docstring (neither datagen build deletes or unlists a file it did not write; 04 WR-01 and 01 WR-04) and one test per `<behavior>` line. Use `typer.testing.CliRunner` against `carimbo_datagen.cli.app` and `tmp_path`, as test_datagen.py does; the skeleton build of three cases takes about 2 s, which is acceptable. Never run the full 154-case dataset build: test the dataset refusal through the CLI (it refuses before rendering) and the cleanup through `_owned_files` and `_remove_stale_files` directly. For the skeleton-copy refusal, copy data/skeleton into tmp_path with `shutil.copytree` and compare every file's bytes before and after. For the header-mismatch refusal, write a full skeleton build first, then rewrite its manifest with another `master_seed`. Type hints on every function (pyright runs on the tests), lines at most 100 characters, ASCII only.

D. justfile (item 5, 02 WR-06). In `schema-check`, keep the regeneration line first, replace the diff line with `git diff --exit-code HEAD -- schema python/src/carimbo_models`, and add one more recipe line after it that captures `git ls-files --others --exclude-standard -- schema python/src/carimbo_models` into a variable and, when it is non-empty, prints a header saying the regeneration left untracked files followed by the paths to stderr and exits 1. Each recipe line runs in its own bash (`set shell` is bash with -euo pipefail), so the check must fit on one line; single braces and `$var` are fine in a just recipe, only double braces are interpolation. Update the comment above the recipe to say it compares against HEAD and fails on an untracked artifact, without repeating either git command verbatim in the comment (the grep gates below filter comments, but keep it clean).

E. python/tests/test_repo_layout.py: update `test_schema_check_regenerates_before_it_diffs` so it asserts the new diff line verbatim, and that a line containing `git ls-files --others --exclude-standard -- schema python/src/carimbo_models` exists after the regeneration line. Keep the regenerate-before-diff ordering assertion.

Run the RED check first for B: the tracer gate below must fail at the current code (it did while planning) before you implement, and pass after.
  </action>
  <verify>
    <automated>devenv shell -- uv run --project python pytest python/tests/test_datagen_out_dir.py python/tests/test_repo_layout.py python/tests/test_dataset_check.py python/tests/test_datagen.py -q</automated>
    <fails_when>The command exits non-zero or reports a failed or errored test.</fails_when>
    <automated>devenv shell -- bash -c 'd="$(mktemp -d)"; uv run --project python carimbo-datagen build --out "$d" >/dev/null && uv run --project python carimbo-datagen build --out "$d" --case case-002 >/dev/null && uv run --project python carimbo-datagen check --dir "$d"; rc=$?; rm -rf "$d"; exit $rc'</automated>
    <fails_when>Exit status non-zero. Exit status [HEAD=1 EXPECT==0]: at b6beced `check` printed "manifest.json: bytes differ from a regeneration" (measured while planning); after the fix it prints its "ok:" line.</fails_when>
    <automated>devenv shell -- bash -c 'd="$(mktemp -d)"; printf "<x/>\n" > "$d/x.xml"; printf "x\n" > "$d/x.pdf"; uv run --project python carimbo-datagen dataset-build --out "$d"; rc=$?; ok=1; if [ "$rc" -eq 2 ] && [ "$(cat "$d/x.xml")" = "<x/>" ] && [ "$(cat "$d/x.pdf")" = "x" ] && [ ! -e "$d/manifest.json" ] && [ -z "$(find "$d" -name "case-*")" ]; then ok=0; fi; rm -rf "$d"; exit $ok'</automated>
    <fails_when>Exit status non-zero: the command did not refuse with exit 2, or x.xml or x.pdf changed, or a manifest or case file was written. dataset-build exit status [HEAD=0 EXPECT==2]: at b6beced it builds all 154 cases and then deletes x.xml and x.pdf (dataset.py:221-224, read from the code, not run while planning because the full build takes minutes); after the fix it refuses within seconds and keeps both files.</fails_when>
    <automated>test "$(grep -v '^\s*#' justfile | grep -c 'git diff --exit-code HEAD -- schema python/src/carimbo_models')" -eq 1 && test "$(grep -v '^\s*#' justfile | grep -c 'git ls-files --others --exclude-standard -- schema python/src/carimbo_models')" -eq 1</automated>
    <fails_when>Either count is not 1. Diff-line count [HEAD=0 EXPECT==1] and untracked-check count [HEAD=0 EXPECT==1], both measured while planning.</fails_when>
    <automated>log="$(mktemp)"; p=schema/zz-untracked-probe.json; printf '{}\n' > "$p"; devenv shell -- just schema-check > "$log" 2>&1; rc=$?; rm -f "$p"; test "$rc" -ne 0 && grep -qF zz-untracked-probe.json "$log" && test ! -e "$p" && echo untracked-caught</automated>
    <fails_when>No `untracked-caught` line: with an untracked file under schema/, `just schema-check` exited 0 or did not name the file, or the probe was left behind. schema-check exit status with the probe present [HEAD=0 EXPECT!=0]: measured while planning, the recipe's diff line exits 0 with the probe present.</fails_when>
    <automated>devenv shell -- just schema-check</automated>
    <fails_when>Exit status non-zero on the clean tree (the new recipe must pass when nothing is stale, so the probe gate above is not vacuous).</fails_when>
    <automated>devenv shell -- bash -c 'uv run --project python ruff check python && uv run --project python ruff format --check python && uv run --project python pyright -p python'</automated>
    <fails_when>Any lint, format or type error.</fails_when>
  </verify>
  <acceptance_criteria>
    - Every `<behavior>` line is a passing test in python/tests/test_datagen_out_dir.py
    - The tracer gate prints the `ok:` line from `carimbo-datagen check`, and the dataset refusal gate exits 0
    - `just schema-check` passes on the clean tree and fails naming an untracked probe file
    - test_repo_layout.py pins the new recipe lines and passes
  </acceptance_criteria>
  <done>dataset-build deletes only files its previous dataset manifest listed and refuses a directory it does not own; build --case merges into the existing manifest or refuses a foreign one; schema-check sees untracked and staged-but-uncommitted artifacts. Committed as `fix(quick-261203-upp): ...`.</done>
</task>

<task type="auto" tdd="true">
  <name>Task 2: a cache entry with a JSON null in a required string is a miss</name>
  <files>dotnet/src/Carimbo.Llm/Cache/LlmCacheStore.cs, dotnet/tests/Carimbo.Llm.Tests/CachingGatewayTests.cs</files>
  <read_first>
    - dotnet/src/Carimbo.Llm/Cache/LlmCacheStore.cs (lines 78 to 104: `TryRead` and its catch filter; lines 322 to 401: `Parse` and `OptionalString`)
    - dotnet/tests/Carimbo.Llm.Tests/CachingGatewayTests.cs (lines 11 to 60: class, `Answer`, `EntryFiles`, `WithTempDirectory`, `Gateway`; lines 399 to 452: the `JsonNode` editing pattern of `A_v2_entry_with_malformed_blocks_is_a_miss`; lines 913 to 989: the malformed-entry theories)
  </read_first>
  <behavior>
    - For each of `key_fields.model`, `key_fields.schema_sha256`, `key_fields.replicate_salt`, `recorded_at`, `response.text`, `response.model_requested`: a seeded entry with that value set to JSON null makes `new LlmCacheStore(dir).TryRead(key, out _)` return false, and a read-only gateway throws `LlmGatewayException` with `LlmFailureKind.CacheMiss` and zero inner calls
    - `response.cost` replaced by an object with `amount_usd` "0.01" and `pricing_version` null: the same miss
    - Control: `response.cost` replaced by an object with `amount_usd` "0.01" and `pricing_version` "test-pricing": still a hit through `TryRead`, with `Cost.PricingVersion` equal to "test-pricing" (proves the cost edit is otherwise well-formed, so the null case fails for the null alone)
  </behavior>
  <action>
RED first: add the tests below and run them against the current code. Expect the null cases for model, schema_sha256, replicate_salt, text, model_requested and pricing_version to fail (the entry is served as a hit). The recorded_at case may already pass, because `DateTimeOffset.Parse` of null throws `ArgumentNullException`, an `ArgumentException` the catch filter of `TryRead` lists. Record the actual RED result in the SUMMARY.

Tests in CachingGatewayTests.cs, in a new section after the malformed-entry theories:
- A `[Theory]` with `[MemberData]` over the six field paths above, named for example `A_required_string_that_is_json_null_is_a_miss`. Seed one entry with `Gateway(dir, new CountingGateway(_ => Answer()), LlmCacheMode.ReadWrite).CompleteAsync(Request(), Ct)`, load it with `System.Text.Json.Nodes.JsonNode.Parse`, set the named property to null (top-level `recorded_at`, inside `key_fields` or inside `response`), write it back with `ToJsonString()`, then assert `TryRead` is false and the read-only gateway raises `CacheMiss` with `inner.Calls` 0.
- A `[Fact]` for the cost object with `pricing_version` null (same assertions), and the control `[Fact]` with `pricing_version` "test-pricing" that asserts `TryRead` is true and the stored pricing version reads back. The seeded entry's `cost` is JSON null because `Answer()` carries no cost, which is why the test writes the whole cost object itself.
Use xUnit `Assert` only (no FluentAssertions, per AGENTS.md).

GREEN, per 03 WR-01: in LlmCacheStore.cs add `private static string RequiredString(JsonElement element, string name)` next to `OptionalString`. It calls `element.GetProperty(name)` (a missing property still throws `KeyNotFoundException`, already caught) and returns `GetString()` only when `ValueKind` is `JsonValueKind.String`; otherwise it throws `FormatException` with a message naming the field (for example that the cache entry field is not a string). Replace each of the seven required-string reads in `Parse` (key_fields model, schema_sha256 and replicate_salt; recorded_at; cost pricing_version; response text and model_requested) with `RequiredString(...)`, so no `GetString()` call followed by the null-forgiving operator remains in the file. Leave `entry_version`, `key` and `stop_reason` as they are: a null there is already a miss (version mismatch, `IsValidKey`, `StopReasonFromWire` throws). Do not change the writer, `EntryVersion`, the key computation or the `catch` filter; `FormatException` is already in it. Run `dotnet format` so the style gate passes.
  </action>
  <verify>
    <automated>devenv shell -- bash -c 'cd dotnet && dotnet test --project tests/Carimbo.Llm.Tests -- --filter-class Carimbo.Llm.Tests.CachingGatewayTests'</automated>
    <fails_when>The command exits non-zero or any test in the class fails, including the existing malformed-entry and legacy-format tests.</fails_when>
    <automated>test "$(grep -v '^\s*//' dotnet/src/Carimbo.Llm/Cache/LlmCacheStore.cs | grep -c 'GetString()!')" -eq 0 && test "$(grep -v '^\s*//' dotnet/src/Carimbo.Llm/Cache/LlmCacheStore.cs | grep -c 'RequiredString(')" -ge 8</automated>
    <fails_when>A null-forgiving string read remains, or the helper is not defined and used at the seven sites. Null-forgiving read count [HEAD=7 EXPECT==0] and helper count [HEAD=0 EXPECT>=8] (one definition plus seven uses), both measured while planning.</fails_when>
    <automated>devenv shell -- bash -c 'dotnet build dotnet/Carimbo.slnx -warnaserror && dotnet format dotnet/Carimbo.slnx --verify-no-changes'</automated>
    <fails_when>A build warning or a formatting difference.</fails_when>
    <automated>devenv shell -- just replay-gate</automated>
    <fails_when>Exit status non-zero: a committed fixture entry stopped replaying, which would mean the stricter reader rejects a real entry.</fails_when>
  </verify>
  <acceptance_criteria>
    - The seven null cases are misses for `TryRead` and for a read-only gateway, with zero provider calls; the control is a hit
    - The entry format, the key and the catch filter are unchanged; `just replay-gate` is green
    - Build with warnings as errors and `dotnet format --verify-no-changes` are clean
  </acceptance_criteria>
  <done>A malformed cache entry with a JSON null in a required string is a miss, never a hit with a null field. Committed as `fix(quick-261203-upp): ...`.</done>
</task>

<task type="auto" tdd="true">
  <name>Task 3: summary.md shows the unknown incurred count, usd formats print zero in fixed notation, then the full keyless verification</name>
  <files>python/src/carimbo_evals/summary.py, python/src/carimbo_evals/results.py, python/tests/test_grader.py, python/tests/test_results.py</files>
  <read_first>
    - python/src/carimbo_evals/summary.py (lines 142 to 175: `_totals`; lines 1041 to 1060: `render_markdown` and the cost line)
    - python/src/carimbo_evals/results.py (lines 52 to 110: `_dec`, `_round`, `_usd`, `FORMATS`)
    - python/tests/test_grader.py (lines 1199 to 1225: the unknown-incurred test and the replay markdown test)
    - python/tests/test_results.py (lines 142 to 153: `test_formats_render_the_named_shapes`)
  </read_first>
  <behavior>
    - A summary with one case whose incurred cost is unknown renders a cost line ending in `, 1 with unknown incurred cost`
    - A summary with every incurred cost known renders the cost line exactly as today, with no `unknown incurred` text (assert the whole line)
    - `usd2`, `usd4`, `usd8` of `"0"` give `US$0.00`, `US$0.0000`, `US$0.00000000`; `usd8` of `0` (int) and of `"0.00000000"` give `US$0.00000000`; `usd8` of `"0.00000001"` gives `US$0.00000001` (plain `str` gives `1E-8` there too); the existing non-zero assertions keep passing
  </behavior>
  <action>
RED first: add the assertions below and confirm the zero and unknown-incurred ones fail on the current code.

Item 4 (03 WR-05), summary.py: in `render_markdown`, build the cost line as today and, only when `totals["unpriced_incurred_cases"]` is above 0, append `, {M} with unknown incurred cost`. Rendering it only above 0 is deliberate: every committed summary has 0 (or predates the field), so every existing and regraded summary.md stays byte-identical, and nothing compares a re-rendered summary.md with a committed one (established while planning). Do not touch `_totals`, summary.json or `decision_summary.py` (which already shows an unknown incurred total as unknown).
Tests in test_grader.py: extend `test_an_unknown_incurred_cost_is_counted_and_never_summed_as_zero` (or add a sibling test using the same grades) to assert that the `- cost:` line of `render_markdown(summary)` ends with `, 1 with unknown incurred cost`; add a test on a summary whose incurred costs are all known that asserts the exact `- cost:` line and that `unknown incurred` does not appear in the markdown. The existing substring assertion in `test_replay_markdown_shows_incurred_and_notional_cost_the_hit_line_and_the_hits_column` must keep passing unchanged.

Item 6 (Phase 7 deferred), results.py: make `_usd` format the rounded Decimal with `format(value, "f")` instead of its `str`, so zero and tiny values print in fixed notation. Leave `_round`, the other formatters and `FORMATS` keys unchanged. Add the `<behavior>` assertions to `test_formats_render_the_named_shapes` in test_results.py.

Then run the plan-level `<verification>` (the full `just check` and `just replay-gate`) on the final tree and record both results in the SUMMARY.
  </action>
  <verify>
    <automated>devenv shell -- uv run --project python pytest python/tests/test_grader.py python/tests/test_results.py python/tests/test_results_drift.py python/tests/test_readme_drift.py -q</automated>
    <fails_when>The command exits non-zero or reports a failed or errored test.</fails_when>
    <automated>devenv shell -- uv run --project python python -c 'from carimbo_evals.results import FORMATS as f; v = [f[k]("0") for k in ("usd2", "usd4", "usd8")]; print(v); assert v == ["US$0.00", "US$0.0000", "US$0.00000000"]'</automated>
    <fails_when>AssertionError. Exit status [HEAD=1 EXPECT==0]: measured while planning, b6beced prints US$0.00, US$0.0000 and US$0E-8 and the assertion fails.</fails_when>
    <automated>test "$(grep -v '^\s*#' python/src/carimbo_evals/summary.py | grep -c 'with unknown incurred cost')" -eq 1</automated>
    <fails_when>Count is not 1. Count [HEAD=0 EXPECT==1], measured while planning.</fails_when>
    <automated>devenv shell -- uv run --project python carimbo-evals results --check docs/RESULTS.md --check README.md</automated>
    <fails_when>Exit status non-zero: a results block or figure anchor of the committed documents no longer matches. This is a guard: it holds before and after on purpose. Exit status [HEAD=0 EXPECT==0 @b6beced GUARD MUTATION: editing the usd8 figure US$0.29505769 before its anchor in README.md to US$0.29505770 makes it exit non-zero], measured while planning.</fails_when>
    <automated>git diff --quiet b6beced -- evals data schema python/src/carimbo_models docs README.md</automated>
    <fails_when>Exit status non-zero: a committed published output, dataset, schema, generated model or document changed. This gate passes at b6beced on purpose; it guards files that must stay untouched.</fails_when>
    <automated>devenv shell -- bash -c 'uv run --project python ruff check python && uv run --project python ruff format --check python && uv run --project python pyright -p python'</automated>
    <fails_when>Any lint, format or type error.</fails_when>
  </verify>
  <acceptance_criteria>
    - The cost line carries the unknown-incurred count exactly when it is above 0 and is unchanged otherwise
    - The three usd formats print zero in fixed notation; `results --check` on docs/RESULTS.md and README.md exits 0
    - No file under evals/, data/, schema/, python/src/carimbo_models/ or docs/, nor README.md, differs from b6beced
    - `devenv shell -- just check` and `devenv shell -- just replay-gate` pass (plan-level verification)
  </acceptance_criteria>
  <done>summary.md no longer hides an unknown incurred cost, usd8 can anchor a zero, and the full offline gate plus the replay gate pass. Committed as `fix(quick-261203-upp): ...`.</done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| CLI arguments to the filesystem | `--out` and `--case` of `carimbo-datagen` choose which directory is written and which files are deleted |
| Manifest on disk to deletion | the previous manifest's file names decide which files `dataset-build` may remove |
| Cache entry on disk to model answer | `.cache/llm` and `evals/fixtures` entries are parsed into `LlmResponse` and served as the model's answer in replay |
| Regeneration gate to CI verdict | `just schema-check` decides whether committed generated artifacts are current |

## STRIDE Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-261203-01 | Tampering | `build_dataset_files` cleanup (`dataset-build --out`) | medium | mitigate | `_owned_files` refuses a directory whose XML or PDF files have no `dataset` manifest (including data/skeleton) before any write; `_remove_stale_files` deletes only names the previous dataset manifest listed and the new one does not; tests in test_datagen_out_dir.py and the Task 1 refusal gate |
| T-261203-02 | Tampering | previous-manifest names used for deletion | medium | mitigate | `_owned_files` rejects any listed name that is not a bare .xml or .pdf file name (a separator or `..` raises `ValueError`, exit 2) before any write; a test feeds `../escape.xml` |
| T-261203-03 | Tampering | skeleton manifest under `build --case` | low | mitigate | subset builds merge into the existing manifest and refuse a manifest with another header or a malformed case list before any write; the tracer gate proves `check --dir` passes after a subset rebuild |
| T-261203-04 | Tampering | `LlmCacheStore.Parse` | medium | mitigate | `RequiredString` throws `FormatException` for a non-string required field, which `TryRead` already turns into a miss; seven null tests plus a control; format, key and catch filter unchanged; `just replay-gate` proves the 773 committed entries still replay |
| T-261203-05 | Repudiation | summary.md cost line | low | mitigate | the count of cases with unknown incurred cost is printed whenever it is above 0, so the incurred figure is never presented as complete when it is not; pinned in test_grader.py |
| T-261203-06 | Tampering | `just schema-check` gate | medium | mitigate | diff against HEAD plus an untracked-file check on schema/ and python/src/carimbo_models; pinned in test_repo_layout.py and proven by the untracked-probe gate |
| T-261203-07 | Tampering | `usd*` figure formats | low | mitigate | fixed-notation formatting with tests for zero and a tiny value; `results --check` on the committed documents stays green |
| T-261203-SC | Tampering | npm/pip/cargo installs | low | accept | No package is added or installed; `just check` runs `uv sync --locked` against the committed lock only |
</threat_model>

<verification>
Run on the final tree, from the repo root, with no provider key in the environment:

1. `devenv shell -- just check` (dotnet-check, py-check, schema-check, datagen-check, dataset-check, decision-cases-check, the golden compare tests inside dotnet-check, e2e, docs-check, secrets-check) exits 0.
2. `devenv shell -- just replay-gate` exits 0.
3. `git diff --quiet b6beced -- evals data schema python/src/carimbo_models docs README.md`: no published output, dataset, schema, generated model or document moved (passes at b6beced on purpose).
4. `git diff --name-only b6beced -- python dotnet justfile` lists only the eleven files in `files_modified`.
5. `git status --porcelain -- schema python/src/carimbo_models data` prints nothing: no probe or regenerated file was left behind.
</verification>

<success_criteria>
- dataset-build can no longer delete a file it did not write, and build --case can no longer truncate the skeleton manifest.
- A cache entry with a JSON null in a required string is a miss, and the committed fixtures still replay.
- summary.md reports the number of cases with unknown incurred cost whenever there is one, and is unchanged otherwise.
- schema-check fails on an untracked or uncommitted regenerated artifact.
- usd2, usd4 and usd8 print zero as fixed-point dollars.
- `just check` and `just replay-gate` pass, keyless.
</success_criteria>

<output>
Create `.planning/quick/261203-upp-fix-five-open-review-warnings-and-the-us/261203-upp-SUMMARY.md` when done. It records, per item, the review id, the fix, the test names, and the RED result observed before each fix (including whether the recorded_at null case already passed), plus the results of `just check` and `just replay-gate`.
</output>
