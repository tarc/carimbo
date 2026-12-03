---
phase: quick-261203-wao
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  - .planning/quick/261203-wao-capture-the-57-open-review-findings-of-p/check-open-findings.py
  - .planning/todos/pending/2026-12-03-phase-1-wr-06-grader-schema-verdict-is-more-lenient-than-net.md
  - .planning/todos/pending/2026-12-03-phase-2-wr-01-two-totals-label-assertions-cannot-fail.md
  - .planning/todos/pending/2026-12-03-phase-2-wr-02-recipient-name-rule-truncates-names-that-conta.md
  - .planning/todos/pending/2026-12-03-phase-2-wr-04-infrastructure-failures-with-no-answered-attem.md
  - .planning/todos/pending/2026-12-03-phase-2-wr-05-cost-accounting-decorator-never-disposes-the-i.md
  - .planning/todos/pending/2026-12-03-phase-3-wr-02-exporter-switch-reads-only-otel-exporter-otlp.md
  - .planning/todos/pending/2026-12-03-phase-3-wr-03-compose-loopback-test-checks-only-quoted-short.md
  - .planning/todos/pending/2026-12-03-phase-3-wr-04-cache-replay-labelled-with-the-current-pricing.md
  - .planning/todos/pending/2026-12-03-phase-4-wr-02-text-equals-xml-test-does-not-prove-every-grad.md
  - .planning/todos/pending/2026-12-03-phase-4-wr-03-cli-py-docstring-claims-a-lazy-import-that-doe.md
  - .planning/todos/pending/2026-12-03-phase-4-wr-04-twin-tags-inherit-barcode-unreadable-from-the.md
  - .planning/todos/pending/2026-12-03-phase-1-open-review-info-findings-in-01-to-in-09.md
  - .planning/todos/pending/2026-12-03-phase-2-open-review-info-findings-in-01-to-in-08.md
  - .planning/todos/pending/2026-12-03-phase-3-open-review-info-findings-in-01-to-in-03.md
  - .planning/todos/pending/2026-12-03-phase-3-1-open-review-info-findings-in-01-to-in-18.md
  - .planning/todos/pending/2026-12-03-phase-4-open-review-info-findings-in-01-to-in-08.md
  - .planning/phases/07-deterministic-checks/deferred-items.md
  - .planning/STATE.md
autonomous: true
requirements:
  - QUICK-261203-wao
estimate:
  tokens: 70000
  raw_tokens: 70000
  tasks: 3
  confidence: low
must_haves:
  truths:
    - "`.planning/todos/pending/` holds exactly the 16 files listed in files_modified, each with frontmatter keys created (ISO-8601 UTC), title, area (`general` or `testing`), severity, source (the ledger path), findings (the finding ids) and files, and a file name equal to `2026-12-03-` plus `generate-slug` of its title"
    - "11 todos have severity `minor`, one per open warning (01 WR-06; 02 WR-01, WR-02, WR-04, WR-05; 03 WR-02, WR-03, WR-04; 04 WR-02, WR-03, WR-04), each titled `Phase <N> <id>: ...`, carrying the ledger title verbatim, a current location re-checked against today's code, every line of the reviewer's finding block (File, Issue, Fix) verbatim, and its source: the current `<NN>-REVIEW.md` with the heading line, or the commit c459e72 / 28162c7 / 16b0195 whose REVIEW.md holds the text"
    - "The Phase 2 WR-04 todo states the partial fix (a 4xx that was the call's only HTTP attempt is US$0 incurred through `IncurredCost` in dotnet/src/Carimbo.Api/EvalEndpoint.cs, commits 4cc5247 and 9b24e82) and what still charges the reserve; the Phase 3 WR-04 todo states that each committed run carries a single pricing_version (anthropic-2026-11-12 under evals/reports and evals/fixtures, anthropic-2026-10-04 under evals/results), so no committed number is mislabelled today"
    - "5 todos have severity `cosmetic`, one per phase (1, 2, 3, 3.1, 4), each listing every open info id of its ledger with the ledger title verbatim and either its file:line from the current REVIEW.md or the commit whose REVIEW.md holds it, and pointing to the ledger path"
    - "`check-open-findings.py --complete` exits 0: the ledgers' open counts are 10, 12, 6, 18 and 11 (57), the 16 todos cover exactly those 57 findings with none twice, and STATE.md's Pending Todos body equals `init.todos` `pending_todos_markdown`"
    - "`audit-open --json` reports counts.todos 16 and counts.deferred_items 0; the Phase 7 usd8 entry in deferred-items.md keeps its original text and gains a `- **Status:** resolved` bullet naming quick 261203-upp and commit 01b2511, so the deferred-items parser reads it as one resolved entry"
    - "STATE.md changes only in the Pending Todos body; the Deferred Items table, the Decisions section (D-27 to D-33 still named there) and the frontmatter are unchanged; no file outside `.planning/` changes and `test_readme_drift.py` passes"
  artifacts:
    - path: ".planning/quick/261203-wao-capture-the-57-open-review-findings-of-p/check-open-findings.py"
      provides: "mechanical check of todo format, per-finding fidelity, the 57-count coverage and the STATE.md Pending Todos body"
      contains: "--complete"
    - path: ".planning/todos/pending/2026-12-03-phase-2-wr-04-infrastructure-failures-with-no-answered-attem.md"
      provides: "Phase 2 WR-04 with its partial-fix status"
      contains: "IncurredCost"
    - path: ".planning/todos/pending/2026-12-03-phase-3-1-open-review-info-findings-in-01-to-in-18.md"
      provides: "the 18 open info findings of Phase 3.1"
      contains: "IN-18"
    - path: ".planning/phases/07-deterministic-checks/deferred-items.md"
      provides: "the usd8 item recorded as resolved"
      contains: "- **Status:** resolved"
    - path: ".planning/STATE.md"
      provides: "Pending Todos rendered from init.todos"
      contains: "### Pending Todos"
  key_links:
    - from: ".planning/todos/pending/2026-12-03-phase-1-wr-06-grader-schema-verdict-is-more-lenient-than-net.md"
      to: ".planning/phases/01-walking-skeleton/01-REVIEW-DISPOSITION.md"
      via: "frontmatter `source` plus `findings`; the check script matches each id to a `disposition: open` entry of that ledger"
    - from: ".planning/STATE.md"
      to: ".planning/todos/pending/2026-12-03-phase-4-open-review-info-findings-in-01-to-in-08.md"
      via: "the Pending Todos body is init.todos `pending_todos_markdown`, one bullet per pending todo"
    - from: ".planning/phases/07-deterministic-checks/deferred-items.md"
      to: "~/.claude/gsd-core/bin/lib/uat.cjs"
      via: "`parseDeferredItemsWithStatus` reads the `- **Status:** resolved` bullet; a bullet without it would surface as a new open deferred item in audit-open"
---

<objective>
Record every review finding of phases 1, 2, 3, 3.1 and 4 that is still `disposition: open` as a pending todo, so `/gsd-complete-milestone` (whose `audit-open` counts todos but does not read the review disposition ledgers) makes the user acknowledge them and records them in STATE.md's Deferred Items table. Also record that the Phase 7 `usd8` zero-format item was fixed.

Purpose: today `audit-open` reports 0 open todos, so closing the milestone would record nothing about the 57 open review findings.
Output: 16 todo files (11 warnings, severity `minor`; 5 per-phase info roll-ups, severity `cosmetic`, both severities chosen by the user), a committed check script that proves the 57-count, a resolution bullet in the Phase 7 deferred-items.md, and STATE.md's Pending Todos section rendered from `init.todos`. No code change, no provider key, no paid step.
</objective>

<execution_context>
@~/.claude/gsd-core/workflows/execute-plan.md
@~/.claude/gsd-core/templates/summary.md
</execution_context>

<context>
@.planning/STATE.md
@AGENTS.md
@~/.claude/gsd-core/workflows/add-todo.md
@.planning/todos/completed/2026-10-09-thin-agent-slice-before-measurement.md

Ledgers (the authority for which findings are open, as read at planning time on 0edd1c5):
- .planning/phases/01-walking-skeleton/01-REVIEW-DISPOSITION.md (open 10: WR-06; IN-01 to IN-09)
- .planning/phases/02-validated-extraction/02-REVIEW-DISPOSITION.md (open 12: WR-01, WR-02, WR-04, WR-05; IN-01 to IN-08)
- .planning/phases/03-replayable-runs/03-REVIEW-DISPOSITION.md (open 6: WR-02, WR-03, WR-04; IN-01 to IN-03)
- .planning/phases/03.1-thin-agent-slice/03.1-REVIEW-DISPOSITION.md (open 18: IN-01 to IN-18; this ledger has no body table, every finding is in the current 03.1-REVIEW.md)
- .planning/phases/04-synthetic-dataset/04-REVIEW-DISPOSITION.md (open 11: WR-02, WR-03, WR-04; IN-01 to IN-08)
Phases 5, 6 and 7 ledgers read `open: 0`.

Where each finding's text lives (verified at planning time by exact `### <id>: <ledger title>` heading match; ids were reused across review rounds, so always match on title):
- In the current REVIEW.md: 01 WR-06 (01-REVIEW.md line 52), 01 IN-08 (87), 01 IN-09 (95); 02 WR-01 (02-REVIEW.md 49), 02 WR-02 (68), 02 IN-01 (81), IN-02 (87), IN-03 (93); 03 IN-01 (03-REVIEW.md 59), IN-02 (65); 03.1 IN-01 to IN-18 (03.1-REVIEW.md 307 to 459); 04 all open ids (04-REVIEW.md: IN-07 62, IN-08 68, WR-02 94, WR-03 104, WR-04 110, IN-01 122, IN-02 128, IN-03 139, IN-04 145, IN-05 151, IN-06 157).
- Only in git history (ledger row marked "(not in the current review)"): 01 IN-01 to IN-07 in c459e72; 02 WR-04, WR-05 and IN-04 to IN-08 in 28162c7; 03 WR-02, WR-03, WR-04 and IN-03 in 16b0195. Read with `git show "${sha}:.planning/phases/<dir>/<NN>-REVIEW.md"` (brace the variable: the shell is zsh and `$sha:` followed by a letter is a history modifier).

Current-code anchors for re-locating the 11 warnings (line numbers in the reviews are stale; grep these):
- 01 WR-06: `def load_schema_validator` in python/src/carimbo_evals/grader.py (line 121 now); the e2e comment "agrees with .NET for the pattern violation" in python/tests/test_e2e_fake.py (line 701 now, was 418).
- 02 WR-01: `test_every_totals_label_is_printed` in python/tests/test_danfe_labels.py (line 79).
- 02 WR-02: the recipient-name rule now lives in dotnet/src/Carimbo.Extraction/PromptCatalog.cs (grep `DESTINATARIO:`), not InvoiceExtractor.cs:55; the expected string in python/tests/test_danfe_labels.py (line 94).
- 02 WR-04: reserve accounting in python/src/carimbo_evals/runner.py (grep `reserve`) and python/src/carimbo_evals/summary.py (grep `unpriced`); `internal static class IncurredCost` and its `IncurredCost.Of` call sites in dotnet/src/Carimbo.Api/EvalEndpoint.cs (class near line 737, calls near 647 to 652); commits 4cc5247 ("treat a 4xx as free only when it was the call's only HTTP attempt") and 9b24e82 ("keep 408 and 499 failures unknown").
- 02 WR-05: the cost-accounting gateway registration in dotnet/src/Carimbo.Api/Program.cs and dotnet/src/Carimbo.Llm/LlmPricing.cs (grep `Dispose`, `CostAccounting`).
- 03 WR-02: `OTEL_EXPORTER_OTLP_ENDPOINT` in dotnet/src/Carimbo.Api/Program.cs (lines 184 to 208 now).
- 03 WR-03: `test_compose_starts_a_pinned_loopback_trace_viewer` in python/tests/test_repo_layout.py (line 520 now, was 183).
- 03 WR-04: `PricingVersion` in dotnet/src/Carimbo.Api/EvalEndpoint.cs and dotnet/src/Carimbo.Llm/Cache/LlmCacheKey.cs; the current table is `anthropic-2026-11-12` in dotnet/src/Carimbo.Llm/pricing.json.
- 04 WR-02: python/tests/test_dataset_text_equals_xml.py.
- 04 WR-03: the module docstring (line 4) and `from carimbo_datagen.quota import DATASET_SEED` (line 30) in python/src/carimbo_datagen/cli.py.
- 04 WR-04: `base_entry["tags"]` (line 247) and `def _entry` (line 285) in python/src/carimbo_datagen/dataset.py.

STATE.md at planning time: "### Pending Todos" (line 363) holds a one-line placeholder followed by two misplaced `[Phase 03]` decision bullets (lines 366 and 367) that summarise D-27 to D-33. add-todo.md's rule replaces the whole section body with `pending_todos_markdown`, which drops them; their content stays in the "### Decisions" section (the `[Phase 03]` bullets naming D-27 to D-33) and in docs/DECISIONS.md.
</context>

<tasks>

<task type="tracer">
  <name>Task 1: End-to-end tracer: the open-findings check, the Phase 1 WR-06 todo, and STATE.md rendered from init.todos</name>
  <files>.planning/quick/261203-wao-capture-the-57-open-review-findings-of-p/check-open-findings.py, .planning/todos/pending/2026-12-03-phase-1-wr-06-grader-schema-verdict-is-more-lenient-than-net.md, .planning/STATE.md</files>
  <precondition>The five ledgers read open 10, 12, 6, 18 and 11, and `.planning/todos/pending/` does not exist or holds no `.md` file (checked by the script and by `find .planning/todos/pending -name '*.md' 2>/dev/null | wc -l` printing 0).</precondition>
  <action>
Proves the whole path with one finding: ledger entry, todo file, the `init.todos` rendering in STATE.md, and the `audit-open` count that the milestone close reads.

1. Write `check-open-findings.py` in the quick task directory with the Write tool. Python standard library only, run as `python3 -I <path> [--complete]` from the checkout root, subprocess calls with argument lists (never a shell string). Behaviour:
   - Ledgers: the five paths in the context section, each with its phase label (`1`, `2`, `3`, `3.1`, `4`) and its REVIEW.md beside it. Parse the frontmatter (between the first two `---` lines) line by line: entries start at `  - id:`; `severity`, `disposition` and `title` are indented four spaces; a title that starts with a double quote is JSON-decoded. Read the `open:` integer. Parse the body table rows (`| id | severity | disposition | source |`) into id to Source cell; the 03.1 ledger has none.
   - Ledger checks: per ledger, the number of `disposition: open` entries equals `open:` and equals the planning-time value (10, 12, 6, 18, 11; sum 57). A mismatch means a ledger changed after planning: fail, and the executor stops and reports instead of adapting.
   - Source of each open finding: if the current REVIEW.md has the exact line `### <id>: <title>`, the source is that file; otherwise walk `git log --format=%h -- <REVIEW.md>` newest first and take the first commit whose `git show` of that file has the exact line. Fail if neither has it, or if the Source cell's "(not in the current review)" marker disagrees with where the heading was found. Extract the finding block: from the heading line to the next line starting with `### ` or `## `, dropping lines that are only `---`.
   - Todos: every `.md` in `.planning/todos/pending/`, frontmatter parsed line by line (scalar `key: value` split on the first `: `, list items as `  - value` under a bare `key:`), since titles are unquoted and contain `: `. Frontmatter must have `created` matching `^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{3})?Z$`, non-empty `title`, `area` in {general, testing}, `severity` in {minor, cosmetic}, `source` equal to one of the five ledger paths, `findings` a non-empty list, `files` a non-empty list whose entries' path part (text before the first `:`) exists. The file name must equal `2026-12-03-` plus the output of `node ~/.claude/gsd-core/bin/gsd-tools.cjs query generate-slug <title> --raw` plus `.md`.
   - Per todo: every finding id is `disposition: open` in its source ledger. A `minor` todo has exactly one finding, that finding's ledger severity is `warning`, its title starts with `Phase <label> <id>: `, its body has `## Problem` and `## Solution`, and every non-empty line of the finding block except the heading appears verbatim (compared after rstrip) as a line of the body. A `cosmetic` todo's findings are all `info` and equal the full set of open info ids of its ledger, and its title starts with `Phase <label> open review info findings`. For every finding in any todo: the ledger title appears verbatim in the body, and the body names the source, the string `<NN>-REVIEW.md` for a finding in the current review or the short commit hash for one only in history.
   - Body summary: the first non-empty line after the frontmatter does not start with `#` and is at most 100 characters (audit-open shows that line as the todo summary).
   - Coverage: no (ledger, id) pair appears in two todos.
   - STATE.md: run `node ~/.claude/gsd-core/bin/gsd-tools.cjs query init.todos` (if the output starts with `@file:`, read that file), require valid JSON with `pending_read_ok` true and `pending_todos_markdown` a string, and require the body of `### Pending Todos` in .planning/STATE.md (the lines after that heading up to the next line starting with `### `), stripped, to equal that string stripped.
   - With `--complete`: the covered set equals all 57 open findings, there are exactly 16 todos, 11 `minor` and 5 `cosmetic`. Without it: print `covered N of 57`.
   - Print every failure, one per line, and exit 1 if any; else print `OK: <todos> todos cover <N> of 57 open findings (10+12+6+18+11)` and exit 0.

2. Create `.planning/todos/pending/` (`mkdir -p .planning/todos/pending .planning/todos/completed`). Write the todo for 01 WR-06 with the Write tool (never a heredoc or echo: the finding text holds backslashes such as a trailing-newline escape, and the Bash tool halves doubled backslashes). File name and title are fixed by this plan: title `Phase 1 WR-06: grader schema verdict is more lenient than .NET for newlines and dates`, file `2026-12-03-phase-1-wr-06-grader-schema-verdict-is-more-lenient-than-net.md` (confirm with `generate-slug`). Frontmatter, unquoted values as add-todo.md writes them: `created` from `node ~/.claude/gsd-core/bin/gsd-tools.cjs query current-timestamp --raw`; `title`; `area: general` (the area rule for all 16: `testing` when the finding's first-listed file is under a `tests/` directory, else `general`; roll-ups are `general`); `severity: minor` (the user already chose minor for warnings and cosmetic for info roll-ups; do not ask again); `source: .planning/phases/01-walking-skeleton/01-REVIEW-DISPOSITION.md`; `findings:` list with `WR-06`; `files:` list of the current locations as `path:lines`. Do not quote the title: init.todos copies a quoted title into STATE.md with its quotes (checked at planning time), and the unquoted form parses correctly in frontmatter.get, init.todos, list-todos and audit-open.
   Body, in this order: one summary line of at most 100 characters (for example `Phase 1 review WR-06 (warning, open): grader accepts trailing newlines and impossible dates that .NET rejects`); `## Problem` with a `Ledger:` line (ledger path, id, severity warning, disposition open), a `Ledger title:` line with the title verbatim, a `Source:` line (`.planning/phases/01-walking-skeleton/01-REVIEW.md`, heading at line 52), a `Current location:` line with the re-checked file:line ranges (grader.py `load_schema_validator`, the e2e comment now near test_e2e_fake.py line 701; re-read both and state whether the code still matches the description), then the finding block copied verbatim from the `**File:**` line through the `**Issue:**` text; `## Solution` with the `**Fix:**` text and its code verbatim, then one closing line: when fixed, set the ledger entry to `fixed` with the commit, and move this file to `.planning/todos/completed/`.

3. Update STATE.md per add-todo.md's update_state step: run `node ~/.claude/gsd-core/bin/gsd-tools.cjs query init.todos`; fail-safe: if the JSON does not parse, `pending_read_ok` is not true or `pending_todos_markdown` is not a string, leave the section untouched and stop to report. Otherwise replace the entire body of `### Pending Todos` (keep the heading, one blank line after it and one blank line before `### Blockers/Concerns`) with `pending_todos_markdown` verbatim. This drops the old placeholder line and the two misplaced `[Phase 03]` bullets (expected, see context). Change nothing else in STATE.md: not the frontmatter, not Blockers/Concerns, not the Deferred Items table.

4. Commit the three files: `docs(quick-261203-wao): capture Phase 1 WR-06 as a todo, with the open-findings check`.
  </action>
  <verify>
    <automated>python3 -I .planning/quick/261203-wao-capture-the-57-open-review-findings-of-p/check-open-findings.py && test "$(node ~/.claude/gsd-core/bin/gsd-tools.cjs query audit-open --json --pick counts.todos)" = 1 && test "$(node ~/.claude/gsd-core/bin/gsd-tools.cjs query list-todos --pick count)" = 1 && git diff --quiet 0edd1c5 HEAD -- ':!.planning'</automated>
    Baselines (measured at 0edd1c5): `python3 -I .planning/quick/261203-wao-capture-the-57-open-review-findings-of-p/check-open-findings.py | grep -c '^covered 1 of 57$'` [HEAD=0 EXPECT==1 @0edd1c5]; `node ~/.claude/gsd-core/bin/gsd-tools.cjs query audit-open --json --pick counts.todos` [HEAD=0 EXPECT==1 @0edd1c5]; `node ~/.claude/gsd-core/bin/gsd-tools.cjs query list-todos --pick count` [HEAD=0 EXPECT==1 @0edd1c5]; `grep -c '^- \[2026-12-03\] \[general\] Phase 1 WR-06' .planning/STATE.md` [HEAD=0 EXPECT==1 @0edd1c5]; `grep -c '^None yet\.$' .planning/STATE.md` [HEAD=1 EXPECT==0 @0edd1c5]; `grep -c 'D-27 to D-32 recorded in docs/DECISIONS.md' .planning/STATE.md` [HEAD=1 EXPECT==1 @0edd1c5 GUARD MUTATION: replacing more than the Pending Todos body, e.g. deleting that Phase 03 Decisions bullet]; `git diff --quiet 0edd1c5 HEAD -- ':!.planning'; echo $?` [HEAD=0 EXPECT==0 @0edd1c5 GUARD MUTATION: any edit outside .planning, e.g. touching README.md].
  </verify>
  <done>The check script exists and passes in partial mode with 1 of 57 covered; the Phase 1 WR-06 todo carries the full finding text and its re-checked location; STATE.md's Pending Todos shows its one bullet; audit-open counts 1 todo; one commit.</done>
</task>

<task type="auto">
  <name>Task 2: The ten other open warnings as minor todos (02 WR-01, WR-02, WR-04, WR-05; 03 WR-02, WR-03, WR-04; 04 WR-02, WR-03, WR-04)</name>
  <files>.planning/todos/pending/2026-12-03-phase-2-wr-01-two-totals-label-assertions-cannot-fail.md, .planning/todos/pending/2026-12-03-phase-2-wr-02-recipient-name-rule-truncates-names-that-conta.md, .planning/todos/pending/2026-12-03-phase-2-wr-04-infrastructure-failures-with-no-answered-attem.md, .planning/todos/pending/2026-12-03-phase-2-wr-05-cost-accounting-decorator-never-disposes-the-i.md, .planning/todos/pending/2026-12-03-phase-3-wr-02-exporter-switch-reads-only-otel-exporter-otlp.md, .planning/todos/pending/2026-12-03-phase-3-wr-03-compose-loopback-test-checks-only-quoted-short.md, .planning/todos/pending/2026-12-03-phase-3-wr-04-cache-replay-labelled-with-the-current-pricing.md, .planning/todos/pending/2026-12-03-phase-4-wr-02-text-equals-xml-test-does-not-prove-every-grad.md, .planning/todos/pending/2026-12-03-phase-4-wr-03-cli-py-docstring-claims-a-lazy-import-that-doe.md, .planning/todos/pending/2026-12-03-phase-4-wr-04-twin-tags-inherit-barcode-unreadable-from-the.md, .planning/STATE.md</files>
  <action>
Write each todo with the Write tool, in exactly the Task 1 shape (summary line, `## Problem` with Ledger, Ledger title, Source, Current location and the verbatim finding block, `## Solution` with the verbatim Fix and the closing line). Titles are fixed by this plan (the file names in files_modified are their `generate-slug` output; confirm each):
- `Phase 2 WR-01: two totals-label assertions cannot fail` (area testing; source 02-REVIEW.md line 49)
- `Phase 2 WR-02: recipient-name rule truncates names that contain a spaced hyphen` (area general; source 02-REVIEW.md line 68; current location: the rule's text in PromptCatalog.cs, which replaced the InvoiceExtractor.cs:55 the review cites, and test_danfe_labels.py line 94)
- `Phase 2 WR-04: infrastructure failures with no answered attempt consume cost-cap reserve` (area general; source commit 28162c7)
- `Phase 2 WR-05: cost-accounting decorator never disposes the inner gateway` (area general; source 28162c7)
- `Phase 3 WR-02: exporter switch reads only OTEL_EXPORTER_OTLP_ENDPOINT` (area general; source 16b0195)
- `Phase 3 WR-03: compose loopback test checks only quoted short-syntax ports` (area testing; source 16b0195)
- `Phase 3 WR-04: cache replay labelled with the current pricing version` (area general; source 16b0195)
- `Phase 4 WR-02: text-equals-XML test does not prove every graded string is printed` (area testing; source 04-REVIEW.md line 94)
- `Phase 4 WR-03: cli.py docstring claims a lazy import that does not happen` (area general; source 04-REVIEW.md line 104)
- `Phase 4 WR-04: twin tags inherit barcode_unreadable from the base` (area general; source 04-REVIEW.md line 110)

For the three sourced from history, take the text from `git show "28162c7:.planning/phases/02-validated-extraction/02-REVIEW.md"` or `git show "16b0195:.planning/phases/03-replayable-runs/03-REVIEW.md"`, the block whose heading equals `### <id>: <ledger title>` exactly, and write the Source line as `git show 28162c7:<path>` (or 16b0195), noting that the current review no longer carries it.

Current location: re-locate each finding with the anchors in the context section, read the code, and give today's file:line ranges in `Current location:` and in frontmatter `files`. If the code no longer matches the description, add a `Status note:` line saying what changed; the ledger stays the authority, so the todo is written either way. Two status notes are required:
- 02 WR-04: read `IncurredCost` in dotnet/src/Carimbo.Api/EvalEndpoint.cs and `git show 4cc5247 9b24e82 --stat` plus their diffs, then state exactly which failures now count as US$0 incurred (the expected reading: a 4xx that was the call's only HTTP attempt, with 408 and 499 kept unknown) and which still leave incurred unknown and so charge the reserve (expected: network errors, 5xx, and calls retried before failing). Write what the code says, not the expectation, if they differ.
- 03 WR-04: state that the current pricing table is anthropic-2026-11-12 (dotnet/src/Carimbo.Llm/pricing.json), that every evals/reports run and every evals/fixtures entry carries anthropic-2026-11-12, and that the older evals/results runs carry anthropic-2026-10-04 throughout; each committed run carries one version, so no committed number is mislabelled today, and the bug shows on the next pricing-version change. Measure it before writing: `for d in evals/reports/* evals/results/* evals/fixtures/*; do printf '%s: ' "$d"; grep -rhoE '"pricing_version": *"[^"]*"' "$d" | sort | uniq -c | tr '\n' ' '; echo; done` (at planning time every directory showed one version; the decisions report directory has none in its report files, its fixtures carry anthropic-2026-11-12).

Then refresh STATE.md's Pending Todos exactly as in Task 1 step 3 (fresh `init.todos`, fail-safe, verbatim replace). Commit the ten todos and STATE.md: `docs(quick-261203-wao): capture the ten other open review warnings of phases 2 to 4 as todos`.
  </action>
  <verify>
    <automated>python3 -I .planning/quick/261203-wao-capture-the-57-open-review-findings-of-p/check-open-findings.py && test "$(node ~/.claude/gsd-core/bin/gsd-tools.cjs query audit-open --json --pick counts.todos)" = 11 && test "$(find .planning/todos/pending -name '*.md' -exec grep -l '^severity: minor$' {} + | wc -l)" = 11 && grep -q 'IncurredCost' .planning/todos/pending/2026-12-03-phase-2-wr-04-infrastructure-failures-with-no-answered-attem.md && grep -q 'anthropic-2026-10-04' .planning/todos/pending/2026-12-03-phase-3-wr-04-cache-replay-labelled-with-the-current-pricing.md</automated>
    Baselines (measured at 0edd1c5): `python3 -I .planning/quick/261203-wao-capture-the-57-open-review-findings-of-p/check-open-findings.py | grep -c '^covered 11 of 57$'` [HEAD=0 EXPECT==1 @0edd1c5]; `node ~/.claude/gsd-core/bin/gsd-tools.cjs query audit-open --json --pick counts.todos` [HEAD=0 EXPECT==11 @0edd1c5]; `find .planning/todos/pending -name '*.md' -exec grep -l '^severity: minor$' {} + 2>/dev/null | wc -l` [HEAD=0 EXPECT==11 @0edd1c5]; `grep -c 'IncurredCost' .planning/todos/pending/2026-12-03-phase-2-wr-04-infrastructure-failures-with-no-answered-attem.md` [HEAD=error:2 EXPECT>=1 @0edd1c5]; `grep -c 'anthropic-2026-10-04' .planning/todos/pending/2026-12-03-phase-3-wr-04-cache-replay-labelled-with-the-current-pricing.md` [HEAD=error:2 EXPECT>=1 @0edd1c5].
  </verify>
  <done>Eleven minor todos exist, one per open warning, each with verbatim finding text (the script's line-by-line check passes), a re-checked current location and its source; the 02 WR-04 and 03 WR-04 status notes are measured; STATE.md lists 11 bullets; one commit.</done>
</task>

<task type="auto">
  <name>Task 3: Five per-phase info roll-ups, the Phase 7 usd8 resolution, and the full 57-count check</name>
  <files>.planning/todos/pending/2026-12-03-phase-1-open-review-info-findings-in-01-to-in-09.md, .planning/todos/pending/2026-12-03-phase-2-open-review-info-findings-in-01-to-in-08.md, .planning/todos/pending/2026-12-03-phase-3-open-review-info-findings-in-01-to-in-03.md, .planning/todos/pending/2026-12-03-phase-3-1-open-review-info-findings-in-01-to-in-18.md, .planning/todos/pending/2026-12-03-phase-4-open-review-info-findings-in-01-to-in-08.md, .planning/phases/07-deterministic-checks/deferred-items.md, .planning/STATE.md</files>
  <action>
1. Write the five roll-ups with the Write tool. Titles fixed by this plan: `Phase 1 open review info findings IN-01 to IN-09`, `Phase 2 open review info findings IN-01 to IN-08`, `Phase 3 open review info findings IN-01 to IN-03`, `Phase 3.1 open review info findings IN-01 to IN-18`, `Phase 4 open review info findings IN-01 to IN-08`. Frontmatter: `area: general`, `severity: cosmetic`, `source:` the ledger path, `findings:` every open info id of that ledger, `files:` the ledger path and its REVIEW.md path. Body: a summary line of at most 100 characters (for example `Phase 3.1 review: 18 info findings still open (cosmetic); details per id below`); `## Problem` naming the ledger path and stating that line numbers are as reviewed and may have moved, then one bullet per id in ledger order: the id, the ledger title verbatim, and either the `**File:**` locations from the current REVIEW.md with its heading line (for example `03.1-REVIEW.md:307`) or, for ids the ledger marks "(not in the current review)", `text in git show <sha>:.planning/phases/<dir>/<NN>-REVIEW.md` without copying the text (01 IN-01 to IN-07: c459e72; 02 IN-04 to IN-08: 28162c7; 03 IN-03: 16b0195); `## Solution` saying each finding's suggested fix is in the cited review text, and that a fixed id is marked `fixed` with its commit in the ledger, the bullet removed here, and the file moved to `.planning/todos/completed/` once no id is left open.

2. In `.planning/phases/07-deterministic-checks/deferred-items.md`, keep the existing heading and paragraph byte-identical and append, after the paragraph and a blank line, two bullets: `- **Status:** resolved` and `- **Resolution:** fixed on 2026-12-03 in quick task 261203-upp, commit 01b2511: ` followed by what the commit did (read `git show 01b2511 -- python/src/carimbo_evals/results.py python/tests/test_results.py`: `_usd` now prints fixed notation, so a zero renders as `0.00000000`, and name the test it added). The status bullet is required, not style: GSD's `parseDeferredItemsWithStatus` (`~/.claude/gsd-core/bin/lib/uat.cjs`) reads the file as zero entries today, and any bullet added under the heading turns it into an entry; without `status: resolved` that entry would surface in audit-open as a new open deferred item (checked at planning time). Confirm `git merge-base --is-ancestor 01b2511 HEAD` before writing.

3. Refresh STATE.md's Pending Todos exactly as in Task 1 step 3 (16 bullets). Leave the Deferred Items table alone: the milestone close fills it. Leave the stale Blockers/Concerns lines alone too (out of scope; report them in the SUMMARY).

4. Run the full check with `--complete`, then commit the five roll-ups, deferred-items.md and STATE.md: `docs(quick-261203-wao): capture the open review info findings as five todos and resolve the Phase 7 usd8 deferred item`.
  </action>
  <verify>
    <automated>python3 -I .planning/quick/261203-wao-capture-the-57-open-review-findings-of-p/check-open-findings.py --complete && test "$(node ~/.claude/gsd-core/bin/gsd-tools.cjs query audit-open --json --pick counts.todos)" = 16 && test "$(node ~/.claude/gsd-core/bin/gsd-tools.cjs query audit-open --json --pick counts.deferred_items)" = 0 && test "$(node -e 'const u=require(require("os").homedir()+"/.claude/gsd-core/bin/lib/uat.cjs");const it=u.parseDeferredItemsWithStatus(require("fs").readFileSync(".planning/phases/07-deterministic-checks/deferred-items.md","utf8"));console.log(it.length===1&&it[0].status==="resolved"?1:0)')" = 1 && test "$(grep -c 'Fix when next touching the results tool' .planning/phases/07-deterministic-checks/deferred-items.md)" = 1 && devenv shell -- uv run --project python pytest python/tests/test_readme_drift.py -q</automated>
    Baselines (measured at 0edd1c5): `python3 -I .planning/quick/261203-wao-capture-the-57-open-review-findings-of-p/check-open-findings.py --complete | grep -c '^OK: 16 todos cover 57 of 57 open findings (10+12+6+18+11)$'` [HEAD=0 EXPECT==1 @0edd1c5]; `node ~/.claude/gsd-core/bin/gsd-tools.cjs query audit-open --json --pick counts.todos` [HEAD=0 EXPECT==16 @0edd1c5]; the parser one-liner above (prints 1 for exactly one resolved entry) [HEAD=0 EXPECT==1 @0edd1c5]; `grep -c '^- \*\*Status:\*\* resolved' .planning/phases/07-deterministic-checks/deferred-items.md` [HEAD=0 EXPECT==1 @0edd1c5]; `node ~/.claude/gsd-core/bin/gsd-tools.cjs query audit-open --json --pick counts.deferred_items` [HEAD=0 EXPECT==0 @0edd1c5 GUARD MUTATION: a resolution bullet without the status bullet, which the parser reads as one open entry]; `grep -c 'Fix when next touching the results tool' .planning/phases/07-deterministic-checks/deferred-items.md` [HEAD=1 EXPECT==1 @0edd1c5 GUARD MUTATION: rewriting the original paragraph instead of appending]. test_readme_drift.py is a pass/fail test, not a count gate: it passes at 0edd1c5 and must still pass.
  </verify>
  <done>Sixteen todos cover the 57 open findings exactly; audit-open counts 16 todos and 0 deferred items; the usd8 item reads as resolved with its original text intact; STATE.md's Pending Todos matches init.todos; the README drift test passes; one commit.</done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| review text → todo files | finding text copied from committed review files into new planning files |
| init.todos output → STATE.md | tool output replaces a section of the project state file |
| deferred-items.md → audit-open | GSD's parser decides what the milestone close reports as open |

## STRIDE Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-261203-13 | Tampering | STATE.md Pending Todos replacement | medium | mitigate | add-todo.md fail-safe (replace only when init.todos parses, `pending_read_ok` is true and `pending_todos_markdown` is a string); the check script compares the section with a fresh init.todos after every task |
| T-261203-14 | Repudiation | todo set vs the five ledgers | medium | mitigate | check-open-findings.py asserts the planning-time open counts (10, 12, 6, 18, 11), exact coverage of the 57 with no double coverage, and verbatim warning text line by line |
| T-261203-15 | Tampering | deferred-items.md resolution | medium | mitigate | `- **Status:** resolved` bullet, verified by `parseDeferredItemsWithStatus` returning one resolved entry and audit-open `deferred_items` 0; a bare bullet would have added a phantom open item |
| T-261203-16 | Information disclosure | finding text copied into todos | low | accept | text comes from files already committed; all data is synthetic (D-14); no key is read, and no key-shaped string exists in the source reviews (`just secrets-check` covers tracked files in CI) |
| T-261203-17 | Tampering | check script subprocess calls | low | mitigate | argument lists only, no shell string; `python3 -I`; titles reach generate-slug as one argv element |
| T-261203-SC | Tampering | npm/pip/cargo installs | high | accept | no package is installed by this plan; the existing devenv and uv lock serve the README drift test |
</threat_model>

<verification>
Run from the checkout root after the three tasks:
- `python3 -I .planning/quick/261203-wao-capture-the-57-open-review-findings-of-p/check-open-findings.py --complete` exits 0 and prints the OK line with 16 todos and 57 findings.
- `node ~/.claude/gsd-core/bin/gsd-tools.cjs query audit-open --json` shows `counts.todos` 16 and `counts.deferred_items` 0 (`quick_tasks` lists this task until its SUMMARY exists; that is expected).
- `git diff --name-only 0edd1c5 HEAD -- . ':!.planning/quick'` lists exactly .planning/STATE.md, .planning/phases/07-deterministic-checks/deferred-items.md and the 16 todo files.
- `git diff 0edd1c5 HEAD -- .planning/STATE.md` touches only lines inside the Pending Todos section; `git diff 0edd1c5 HEAD -- .planning/phases/07-deterministic-checks/deferred-items.md` has no removed line.
- `devenv shell -- uv run --project python pytest python/tests/test_readme_drift.py -q` passes.
</verification>

<success_criteria>
- 16 pending todos: 11 `minor` (one per open warning, full text, current location, source commit where the text is only in history) and 5 `cosmetic` (one per phase, every open info id with title and location or commit).
- The 57-count is asserted by a committed script against the ledgers, not by hand.
- audit-open reports 16 todos, so the milestone close will ask the user to acknowledge them.
- The Phase 7 usd8 item is recorded as resolved by 01b2511 without rewriting its text, and audit-open still reports 0 deferred items.
- STATE.md's Pending Todos is the init.todos rendering; nothing else in STATE.md changed.
- Three commits, no change outside `.planning/`.
</success_criteria>

<output>
Create `.planning/quick/261203-wao-capture-the-57-open-review-findings-of-p/261203-wao-SUMMARY.md` when done. Include the OK line of the `--complete` check verbatim, the audit-open counts, the two status notes (02 WR-04, 03 WR-04) as written, any other `Status note:` a warning todo gained, and the stale STATE.md Blockers/Concerns lines left untouched (the Phase 7 usd8 line, and the Phase 2/3/4 review lines that name warnings since fixed).
</output>
