"""Figure drift checks (D-22): every measured number in the results prose traces to a summary.

A figure is followed by ``<!--fig SOURCE KEY FORMAT-->`` and the check recomputes it from the
committed summary. Inside ``docs/RESULTS.md`` and the README region between ``<!--figures:begin-->``
and ``<!--figures:end-->`` every other run of digits must be marked not measured or fall in a class
of ``results.DIGIT_EXCLUSIONS`` (D-56). Each check is a pure function returning problems, so the
negative tests feed it a drifted copy, as ``test_readme_drift.py`` does.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from carimbo_evals import results
from carimbo_evals.cli import app

REPO_ROOT = Path(__file__).resolve().parents[2]
LIVE = "evals/results/dev-split-20261106T001800Z/summary.json"
RUN = "evals/results/dev-split-20261106T001800Z/run.json"
CORRECT = f"<!--fig {LIVE} /headline/dev/text/correct int-->"
RATE = f"<!--fig {LIVE} /headline/dev/text/rate pct1-->"
INTERVAL = f"<!--fig {LIVE} /headline/dev/text/ci95 cipct1-->"


def figures(text: str) -> list[str]:
    return results.figure_problems(text, REPO_ROOT)


def lint(text: str) -> list[str]:
    return results.figure_problems(text, REPO_ROOT, lint_whole=True)


def load(relative: str) -> dict[str, Any]:
    return json.loads((REPO_ROOT / relative).read_text(encoding="utf-8"))


# --- anchors -------------------------------------------------------------------------------------


def test_an_anchor_preceded_by_its_value_has_no_problem() -> None:
    assert figures(f"12{CORRECT}") == []
    assert figures(f"Of the cases, 12{CORRECT} were correct, 40.0%{RATE}.") == []


def test_a_drifted_value_is_one_problem_naming_the_anchor_the_expected_value_and_the_source() -> (
    None
):
    problems = figures(f"13{CORRECT}")
    assert len(problems) == 1
    assert "/headline/dev/text/correct" in problems[0]
    assert "'12'" in problems[0] and LIVE in problems[0]


def test_a_derived_anchor_is_preceded_by_exactly_the_headline_blocks_value() -> None:
    block = results.render_block("headline", {"sources": LIVE, "scope": "dev"}, REPO_ROOT)
    text_row = next(line for line in block.splitlines() if "| text |" in line)
    cost = text_row.split("|")[9].strip()
    anchor = f"<!--fig {LIVE} @cost_per_correct:dev:text usd4-->"
    assert figures(f"{cost}{anchor}") == []
    assert len(figures(f"US$0.0001{anchor}")) == 1


def test_a_derived_anchor_can_stand_for_a_row_without_a_cost() -> None:
    anchor = f"<!--fig {LIVE} @cost_per_correct:dev:image usd4-->"
    assert figures(f"n/a (0 correct){anchor}") == []


def test_the_run_json_spend_resolves_with_usd8() -> None:
    assert figures(f"US$2.30699480<!--fig {RUN} /spent_usd usd8-->") == []


def test_an_interval_is_one_figure_with_one_anchor() -> None:
    assert figures(f"[24.6%, 57.7%]{INTERVAL}") == []
    assert len(figures(f"[24.5%, 57.7%]{INTERVAL}")) == 1


def test_a_pointer_escapes_a_slash_in_a_key() -> None:
    cases = load(LIVE)["slices"]["dev"]["rendering=rotation/mild"]["cases"]
    anchor = f"<!--fig {LIVE} /slices/dev/rendering=rotation~1mild/cases int-->"
    assert figures(f"{cases}{anchor}") == []


@pytest.mark.parametrize(
    "anchor",
    [
        f"<!--fig {LIVE} /headline/dev/text/correct nonsense-->",
        f"<!--fig {LIVE} @no_such_metric:dev:text int-->",
        f"<!--fig {LIVE} /headline/dev/text/missing int-->",
        f"<!--fig {LIVE} /config/models_requested/0 int-->",
        f"<!--fig {LIVE} headline/dev int-->",
        f"<!--fig {RUN} @row_cases:dev:text int-->",
        "<!--fig README.md /x int-->",
        "<!--fig docs/DECISIONS.md /x int-->",
        "<!--fig evals/results/dev-split-20261106T001800Z/cases.jsonl /x int-->",
        "<!--fig ../outside/summary.json /x int-->",
        "<!--fig /etc/passwd /x int-->",
        "<!--fig evals/results/absent/summary.json /x int-->",
    ],
)
def test_an_unusable_anchor_is_exactly_one_problem(anchor: str) -> None:
    assert len(figures(f"12{anchor}")) == 1


def test_a_malformed_anchor_is_a_problem() -> None:
    assert len(figures(f"12<!--fig {LIVE} /headline/dev/text/correct-->")) == 1


# --- the every-number rule ---------------------------------------------------------------------


def test_a_bare_count_is_one_problem_per_figure() -> None:
    assert len(lint("12 of 30 cases")) == 2
    assert len(lint("about 40.0% of cases")) == 1


def test_a_figure_followed_by_its_anchor_passes_the_lint() -> None:
    assert lint(f"40.0%{RATE} of the cases") == []
    assert lint(f"12{CORRECT} of cases") == []


def test_the_not_measured_marks_pass_the_lint() -> None:
    assert lint("US$12<!--unmeasured--> cap") == []
    assert lint("<!--unmeasured:begin-->60 text and 40 image cases<!--unmeasured:end-->") == []
    assert lint("<!--unmeasured:begin-->\n60 text\n40 image\n<!--unmeasured:end-->") == []


def test_text_inside_a_results_block_is_not_linted() -> None:
    block = (
        f"<!--results:begin headline sources={LIVE} scope=dev-->\n| 30 | 12 |\n<!--results:end-->"
    )
    assert lint(f"Intro.\n{block}\nOutro.") == []
    assert len(lint(f"Intro 3.\n{block}\nOutro.")) == 1


def test_a_problem_quotes_the_line_and_its_number() -> None:
    problems = lint("fine line\nthe run had 12 cases\n")
    assert len(problems) == 1
    assert "line 2" in problems[0] and "the run had 12 cases" in problems[0]


@pytest.mark.parametrize(
    "separator", ["\r", "\x0b", "\x0c", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029"]
)
def test_a_problem_quotes_the_line_it_numbers_when_the_text_holds_another_line_separator(
    separator: str,
) -> None:
    # IN-02: the number counts "\n" only, so the quoted line must be split on "\n" only.
    problems = lint(f"first{separator}second\nthe run had 12 cases\nlast")
    assert len(problems) == 1
    assert "line 2" in problems[0] and "the run had 12 cases" in problems[0]
    assert "second" not in problems[0]


# One entry per class of DIGIT_EXCLUSIONS: lines that pass unmarked, and near misses that fail.
CLASS_CASES: dict[str, tuple[list[str], list[str]]] = {
    "iso_date": (["on 2026-11-13 it ran"], ["in 2026", "in 2026-11"]),
    "utc_stamp": (["run 20261106T001800Z ended"], ["run 20261106 ended", "run 20261106T0018Z"]),
    "decision_id": (["see D-58"], ["see D 58", "see 58"]),
    "threat_id": (["T-06-12 and T-06-SC"], ["T-6 holds", "T-06- holds"]),
    "requirement_id": (["EVAL-09 holds"], ["EVAL-9 holds", "E-09 holds"]),
    "plan_number": (["plan 06-08 holds"], ["plan 6-8 holds", "plan 06-8 holds"]),
    "phase_ref": (["Phase 6 and Phase 3.1"], ["criterion 3", "Phases 6"]),
    "model_name": (["Haiku 5.5 and Sonnet 5.5"], ["5.5 times", "haiku 5.5 times"]),
    "percentile_label": (["the p95 latency"], ["p 95", "p9"]),
    "identifier": (
        ["claude-haiku-5-5", "extract-003", "nfe-0002", "llm-cache-key-3"],
        ["12-case", "Claude-5"],
    ),
    "list_marker": (["1. first", "  2. second", "intro\n10. tenth"], ["see 1. first", "95%"]),
}


def test_every_exclusion_class_is_named_once_and_tested_both_ways() -> None:
    assert list(results.DIGIT_EXCLUSIONS) == list(CLASS_CASES)
    assert len(results.DIGIT_EXCLUSIONS) == 11


@pytest.mark.parametrize(
    ("name", "line"), [(n, v) for n, (ok, _) in CLASS_CASES.items() for v in ok]
)
def test_an_excluded_class_passes_unmarked(name: str, line: str) -> None:
    assert lint(line) == [], name


@pytest.mark.parametrize(
    ("name", "line"), [(n, v) for n, (_, bad) in CLASS_CASES.items() for v in bad]
)
def test_a_near_miss_of_an_excluded_class_fails(name: str, line: str) -> None:
    assert lint(line), name


@pytest.mark.parametrize(
    "line",
    [
        "digits in `code 12` pass",
        "digits in [a link](evals/results/dev-12/summary.json) target pass",
        "digits in <!-- 12 --> a comment pass",
        "digits in <!--\nmulti 12\n--> a comment pass",
    ],
)
def test_structural_exclusions_pass_unmarked(line: str) -> None:
    assert lint(line) == []


@pytest.mark.parametrize(
    "line",
    ["digits in [12 link](x) text fail", "an unclosed `tick 12 fails", "US$12", "criterion 3"],
)
def test_digits_next_to_structure_still_fail(line: str) -> None:
    assert lint(line)


# --- the region of the README --------------------------------------------------------------------

REGION = "<!--figures:begin-->\n{}\n<!--figures:end-->"


def test_only_the_figures_region_is_linted_unless_the_whole_file_is() -> None:
    text = "Phase 1 had 95% of 12 cases\n" + REGION.format("about 40.0% of cases")
    assert len(figures(text)) == 1
    assert len(lint(text)) == 3
    assert figures("no region, 95% of 12 cases") == []


def test_a_figures_region_with_anchored_figures_passes() -> None:
    assert figures(REGION.format(f"40.0%{RATE} of cases, 12{CORRECT} correct")) == []


def test_an_unbalanced_figures_marker_is_a_problem() -> None:
    assert len(figures("<!--figures:begin-->\ntext")) == 1
    assert len(figures("text\n<!--figures:end-->")) == 1


def test_anchors_are_verified_outside_the_figures_region_too() -> None:
    assert len(figures(f"before 13{CORRECT} {REGION.format('none')}")) == 1


# --- the command and the repository --------------------------------------------------------------


def run_check(path: Path) -> Any:
    return CliRunner().invoke(app, ["results", "--check", str(path)])


def test_the_command_reports_figure_problems_and_lints_a_file_named_results_md(
    tmp_path: Path,
) -> None:
    drifted = tmp_path / "doc.md"
    drifted.write_text(f"13{CORRECT}\n", encoding="utf-8")
    outcome = run_check(drifted)
    assert outcome.exit_code == 1 and "/headline/dev/text/correct" in outcome.output
    bare = tmp_path / "doc2.md"
    bare.write_text("12 of 30 cases\n", encoding="utf-8")
    assert run_check(bare).exit_code == 0
    whole = tmp_path / "RESULTS.md"
    whole.write_text("12 of 30 cases\n", encoding="utf-8")
    assert run_check(whole).exit_code == 1
    clean = tmp_path / "clean.md"
    clean.write_text(f"12{CORRECT}\n", encoding="utf-8")
    assert run_check(clean).exit_code == 0


def repo_problems(relative: str, *, lint_whole: bool) -> list[str]:
    path = REPO_ROOT / relative
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8")
    return results.block_problems(text, REPO_ROOT) + results.figure_problems(
        text, REPO_ROOT, lint_whole=lint_whole
    )


def test_docs_results_md_has_current_blocks_and_every_figure_anchored() -> None:
    assert repo_problems("docs/RESULTS.md", lint_whole=True) == []


def test_readme_has_current_blocks_and_every_figure_in_its_region_anchored() -> None:
    assert (REPO_ROOT / "README.md").exists()
    assert repo_problems("README.md", lint_whole=False) == []


def test_a_readme_figures_region_with_an_unanchored_percentage_fails() -> None:
    text = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    drifted = text + "\n" + REGION.format("About 40.0% of the cases were correct.") + "\n"
    assert results.figure_problems(drifted, REPO_ROOT)
