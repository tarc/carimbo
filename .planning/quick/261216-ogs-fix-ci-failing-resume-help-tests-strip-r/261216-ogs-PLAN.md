---
phase: quick-261216-ogs
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  - python/tests/test_runner.py
  - python/tests/test_decision_runner.py
autonomous: true
requirements:
  - QUICK-261216-ogs
estimate:
  tokens: 30000
  raw_tokens: 30000
  tasks: 2
  confidence: low
must_haves:
  truths:
    - "python/tests/test_runner.py::test_the_resume_help_says_how_assumed_money_is_rebuilt passes with GITHUB_ACTIONS=true (the CI condition that forces Rich to 80 columns) and with GITHUB_ACTIONS unset"
    - "python/tests/test_decision_runner.py::test_the_decisions_resume_help_says_how_assumed_money_is_rebuilt passes with GITHUB_ACTIONS=true and with GITHUB_ACTIONS unset"
    - "Each of the two tests still asserts exit code 0 and both phrases, 'rebuilt from every earlier record in cases.jsonl' and 'a fresh run directory starts from zero', unchanged"
    - "The whole Python suite run with GITHUB_ACTIONS=true has 0 failures (HEAD at planning: 2 failed, 3991 passed, 1 skipped, 42 deselected)"
    - "`just py-check` passes (ruff check, ruff format --check, pyright, pytest)"
    - "No file under python/src changes: the CLI code and its help text stay as they are"
  artifacts:
    - path: python/tests/test_runner.py
      provides: "run --help test that blanks Unicode box-drawing characters (U+2500 to U+257F) before flattening"
    - path: python/tests/test_decision_runner.py
      provides: "decisions --help test with the same blanking, plus `import re`"
  key_links:
    - from: python/tests/test_runner.py
      to: python/src/carimbo_evals/cli.py
      via: "CliRunner().invoke(app, ['run', '--help']) renders the --resume help (cli.py line 252) inside a Rich panel"
    - from: python/tests/test_decision_runner.py
      to: python/src/carimbo_evals/cli.py
      via: "CliRunner().invoke(app, ['decisions', '--help']) renders the --resume help (cli.py line 990) inside a Rich panel"
---

<objective>
Make the two resume-help tests pass on GitHub Actions, where they fail today on PR #21 (CI job `python`).

Cause, reproduced at planning time: with GITHUB_ACTIONS set, typer's rich_utils sets FORCE_TERMINAL at import; Rich treats the console as a terminal and, with TERM=dumb, sizes it 80x25, ignoring COLUMNS=400. The help wraps inside the Rich options panel at 80 columns, a border character (U+2502) lands inside the asserted phrase, and the whitespace-flattened text no longer contains it. `GITHUB_ACTIONS=true uv run --project python pytest python/tests -q` gives exactly these 2 failures (2 failed, 3991 passed) at HEAD c2629b6; without the variable both pass.

Fix: in each test, replace every Unicode box-drawing character (U+2500 to U+257F) with a space before flattening. Test-only: no CLI code or help text changes, and the assertions stay as they are.

Purpose: unblock CI on PR #21 without weakening what the tests check.
Output: two edited test files, two commits on the current branch `gsd/phase-10-pipeline-findings` (no quick branch, no push: the orchestrator pushes and watches CI).
</objective>

<execution_context>
@~/.claude/gsd-core/workflows/execute-plan.md
@~/.claude/gsd-core/templates/summary.md
</execution_context>

<context>
@.planning/STATE.md
@AGENTS.md
@python/pyproject.toml

Relevant source, read only the named ranges:
- python/tests/test_runner.py lines 1-35 (imports; `import re` is already at line 8) and lines 1292-1298 (the run help test)
- python/tests/test_decision_runner.py lines 1-25 (imports; no `import re` today) and lines 850-856 (the decisions help test)

Planning-time facts (verified by running them):
- Python's `re` accepts `─` and `╿` escapes inside a raw-string pattern; the class `r"[─-╿]"` makes both phrases appear in the flattened help for `run` and `decisions`, at COLUMNS 80 and 400, with and without GITHUB_ACTIONS=true.
- ruff (rules E, F, W, I, B, UP, SIM, RUF; line length 100) does not flag the pattern.
- There is no conftest.py or shared helper module in python/tests, and the two tests live in different files, so the change is inlined in each test (no shared helper).
</context>

<tasks>

<task type="tracer">
  <name>Task 1: run --help test blanks Rich box-drawing borders before flattening (one path, proven under the CI condition)</name>
  <precondition>`git rev-parse --abbrev-ref HEAD` prints gsd/phase-10-pipeline-findings; halt otherwise (the user asked for commits on this branch, not a quick branch).</precondition>
  <files>python/tests/test_runner.py</files>
  <read_first>python/tests/test_runner.py lines 1-35 and 1292-1298</read_first>
  <action>
In `test_the_resume_help_says_how_assumed_money_is_rebuilt`, change only the line that assigns `flat`: pass `result.output` through `re.sub(r"[─-╿]", " ", ...)` first, then split on whitespace and join with single spaces as today. Write the range with the `─`/`╿` escapes rather than the literal glyphs, so the class is readable in review (choice made at planner discretion; both forms pass ruff). `re` is already imported at the top of the file; add no import.

Directly above that line add a short comment (one or two lines, at most 100 columns) saying why: Rich draws the help inside panels; when the text wraps, a border character can fall inside a phrase, as at the 80 columns Rich forces under GitHub Actions (it ignores COLUMNS there), so box-drawing characters U+2500 to U+257F are blanked before flattening.

Keep the env dict, the invoke call and the three asserts byte-for-byte unchanged. Touch no other test and no file under python/src.

Commit on the current branch with `test(quick-261216-ogs): run help test blanks Rich box-drawing borders before flattening`, ending with the attribution lines from the session. Do not push.
  </action>
  <verify>
    <automated>GITHUB_ACTIONS=true uv run --project python pytest python/tests/test_runner.py::test_the_resume_help_says_how_assumed_money_is_rebuilt -q && env -u GITHUB_ACTIONS uv run --project python pytest python/tests/test_runner.py::test_the_resume_help_says_how_assumed_money_is_rebuilt -q && uv run --project python ruff check python/tests/test_runner.py && uv run --project python ruff format --check python/tests/test_runner.py</automated>
    Gates (run from the repo root):
    - `grep -cF 'u2500-' python/tests/test_runner.py` [HEAD=0 EXPECT==1 @c2629b6]
    - `grep -v '^\s*#' python/tests/test_runner.py | grep -cF '" ".join(result.output.split())'` [HEAD=1 EXPECT==0 @c2629b6]
    - `grep -cF 'rebuilt from every earlier record in cases.jsonl' python/tests/test_runner.py` [HEAD=1 EXPECT==1 @c2629b6 GUARD MUTATION: deleting or rewording the assert at python/tests/test_runner.py:1297]
    - `grep -cF 'a fresh run directory starts from zero' python/tests/test_runner.py` [HEAD=1 EXPECT==1 @c2629b6 GUARD MUTATION: deleting or rewording the assert at python/tests/test_runner.py:1298]
  </verify>
  <done>The run help test passes with GITHUB_ACTIONS=true (it failed at HEAD) and with it unset; ruff check and format check pass on the file; the asserts are unchanged; one commit on gsd/phase-10-pipeline-findings.</done>
</task>

<task type="auto">
  <name>Task 2: decisions --help test gets the same blanking; full suite green under the CI condition and `just py-check` green</name>
  <files>python/tests/test_decision_runner.py</files>
  <read_first>python/tests/test_decision_runner.py lines 1-25 and 850-856</read_first>
  <action>
Add `import re` to the standard-library import block of python/tests/test_decision_runner.py, right after `import json` and before the `from collections.abc import Callable` line, so ruff's isort rule (I) stays satisfied.

In `test_the_decisions_resume_help_says_how_assumed_money_is_rebuilt`, make the same change as Task 1: the `flat` assignment passes `result.output` through `re.sub(r"[─-╿]", " ", ...)` before the whitespace split and single-space join, with the same short why-comment directly above it (wording may match Task 1's comment). Keep the env dict, the invoke call and the three asserts unchanged. Do not touch `test_cli_has_no_prompt_version_or_max_repairs_options` or any other test, and no file under python/src.

Then run the full gates below. If the full suite under GITHUB_ACTIONS=true shows any failure other than these two tests, stop and report it rather than widening this task.

Commit on the current branch with `test(quick-261216-ogs): decisions help test blanks Rich box-drawing borders before flattening`, ending with the attribution lines from the session. Do not push.
  </action>
  <verify>
    <automated>GITHUB_ACTIONS=true uv run --project python pytest python/tests/test_runner.py::test_the_resume_help_says_how_assumed_money_is_rebuilt python/tests/test_decision_runner.py::test_the_decisions_resume_help_says_how_assumed_money_is_rebuilt -q && env -u GITHUB_ACTIONS uv run --project python pytest python/tests/test_runner.py::test_the_resume_help_says_how_assumed_money_is_rebuilt python/tests/test_decision_runner.py::test_the_decisions_resume_help_says_how_assumed_money_is_rebuilt -q && just py-check && GITHUB_ACTIONS=true uv run --project python pytest python/tests -q</automated>
    Timing: `just py-check` and the full suite each take about 2 minutes (full suite measured at 113 s).
    Gates (run from the repo root):
    - `grep -c '^import re$' python/tests/test_decision_runner.py` [HEAD=0 EXPECT==1 @c2629b6]
    - `grep -cF 'u2500-' python/tests/test_decision_runner.py` [HEAD=0 EXPECT==1 @c2629b6]
    - `grep -v '^\s*#' python/tests/test_decision_runner.py | grep -cF '" ".join(result.output.split())'` [HEAD=1 EXPECT==0 @c2629b6]
    - `grep -cF 'rebuilt from every earlier record in cases.jsonl' python/tests/test_decision_runner.py` [HEAD=1 EXPECT==1 @c2629b6 GUARD MUTATION: deleting or rewording the assert at python/tests/test_decision_runner.py:855]
    - `grep -cF 'a fresh run directory starts from zero' python/tests/test_decision_runner.py` [HEAD=1 EXPECT==1 @c2629b6 GUARD MUTATION: deleting or rewording the assert at python/tests/test_decision_runner.py:856]
    - The last command of the automated line (full suite with GITHUB_ACTIONS=true) reported 2 failed at c2629b6 (exit 1) and must report 0 failed (exit 0).
    - `git diff --quiet c2629b6 HEAD -- python/src; echo $?` prints git's own status (0 no change, 1 a change, 128 an error) [HEAD=0 EXPECT==0 @c2629b6 GUARD MUTATION: any edit under python/src, e.g. the --resume help string at python/src/carimbo_evals/cli.py:252]
  </verify>
  <done>Both help tests pass with and without GITHUB_ACTIONS=true; `just py-check` passes; the full Python suite with GITHUB_ACTIONS=true reports 0 failures; nothing under python/src changed; a second commit on gsd/phase-10-pipeline-findings; nothing pushed.</done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| CI environment to test process | GITHUB_ACTIONS, COLUMNS and TERM shape how Rich renders help; no untrusted input, no key, no network |

## STRIDE Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-261216-01 | Repudiation | the two help assertions | low | mitigate | the substitution blanks only U+2500 to U+257F, so the phrases must still appear word for word in order; the asserts stay byte-for-byte (count gates on both phrases stay 1 per file), and both tests run with and without GITHUB_ACTIONS=true so they still guard the help text in both renderings |
| T-261216-02 | Tampering | python/src/carimbo_evals/cli.py help text | low | mitigate | test-only change; Task 2 gate `git diff --quiet c2629b6 HEAD -- python/src` must exit 0 |
| T-261216-03 | Information disclosure | test run output | low | accept | the help tests read no provider key and make no network call; all data is synthetic (D-14) |
| T-261216-SC | Tampering | npm/pip/cargo installs | high | accept | no package is installed or upgraded; `just py-check` runs `uv sync --locked` against the committed lock |
</threat_model>

<verification>
- Both target tests pass with GITHUB_ACTIONS=true and with it unset.
- `GITHUB_ACTIONS=true uv run --project python pytest python/tests -q` reports 0 failed (HEAD: 2 failed).
- `just py-check` exits 0.
- `git diff --quiet c2629b6 HEAD -- python/src` exits 0 (nothing under python/src changed).
- Two commits on gsd/phase-10-pipeline-findings, prefixed `test(quick-261216-ogs):`; nothing pushed.
</verification>

<success_criteria>
The CI job `python` failure on PR #21 is fixed at the source: the resume help tests no longer depend on Rich's terminal width, the asserted phrases and the CLI help text are unchanged, and every Python gate passes locally under the same GITHUB_ACTIONS condition CI sets.
</success_criteria>

<output>
Create `.planning/quick/261216-ogs-fix-ci-failing-resume-help-tests-strip-r/261216-ogs-SUMMARY.md` when done
</output>
