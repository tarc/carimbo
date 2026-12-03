"""Results blocks: a table is rendered from committed summaries into a marked block of a document.

The committed Phase 5 dev-split summaries are the real inputs; the edge cases use copies of one of
them rewritten under a temporary repository root.
"""

from __future__ import annotations

import copy
import json
import math
from collections import Counter
from collections.abc import Callable
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from carimbo_evals import compare, results
from carimbo_evals.cli import app
from carimbo_evals.slices import SLICES
from carimbo_evals.tags import TAG_ORDER

REPO_ROOT = Path(__file__).resolve().parents[2]
LIVE = "evals/results/dev-split-20261106T001800Z/summary.json"
REPLAY = "evals/results/dev-split-20261106T021526Z/summary.json"
END = "<!--results:end-->"


def begin(kind: str, **args: str) -> str:
    return f"<!--results:begin {kind} " + " ".join(f"{k}={v}" for k, v in args.items()) + "-->"


def document(marker: str, body: str = "") -> str:
    return f"before é\n\n{marker}\n{body}{END}\n\nafter  \n"


def load(relative: str) -> dict[str, Any]:
    return json.loads((REPO_ROOT / relative).read_text(encoding="utf-8"))


def write_summary(root: Path, name: str, summary: dict[str, Any]) -> str:
    """Store ``summary`` under ``root`` as evals/results/<name>/summary.json; its relative path."""
    relative = f"evals/results/{name}/summary.json"
    target = root / relative
    target.parent.mkdir(parents=True)
    target.write_text(json.dumps(summary), encoding="utf-8")
    return relative


def row_line(block: str, label: str) -> str:
    """The table line whose cells include ``label``, for a block with one line per row."""
    lines = [line for line in block.splitlines() if f"| {label} |" in line]
    assert len(lines) == 1, (label, block)
    return lines[0]


def expected_cost_per_correct(summary: dict[str, Any], correct: int) -> str:
    cases = [c for c in summary["cases"] if c["split"] == "dev" and c["rendering"] == "text"]
    total = sum((Decimal(c["cost_usd"]) for c in cases), Decimal(0))
    per = (total / correct).quantize(Decimal("0.0001"), ROUND_HALF_UP)
    return f"US${per}"


# --- task 1: a headline block rendered into a document and checked back ----------------------


def test_rewrite_fills_the_block_and_keeps_every_byte_outside_it() -> None:
    marker = begin("headline", sources=LIVE, scope="dev")
    text = document(marker)
    out = results.rewrite(text, REPO_ROOT)
    assert out != text
    assert out.startswith(f"before é\n\n{marker}\n")
    assert out.endswith(f"\n{END}\n\nafter  \n")
    assert results.rewrite(out, REPO_ROOT) == out


def test_headline_text_row_shows_counts_interval_and_cost_per_correct_invoice() -> None:
    block = results.render_block("headline", {"sources": LIVE, "scope": "dev"}, REPO_ROOT)
    line = row_line(block, "text")
    cost = expected_cost_per_correct(load(LIVE), 12)
    assert "| 30 | 30 | 12 | 40.0% | [24.6%, 57.7%] |" in line
    assert f"| {cost} |" in line
    assert "claude-haiku-4-5 (claude-haiku-4-5-20251001)" in line
    assert "effort not set" in line


def test_headline_block_names_the_confound_and_the_wrap_hazard_share() -> None:
    block = results.render_block("headline", {"sources": LIVE, "scope": "dev"}, REPO_ROOT)
    assert "image rows" in block and "D-51" in block
    assert "12 of 30 text cases carry a DANFE wrap hazard" in block


def test_block_problems_is_empty_for_a_written_block_and_names_a_drifted_one() -> None:
    marker = begin("headline", sources=LIVE, scope="dev")
    written = results.rewrite(document(marker), REPO_ROOT)
    assert results.block_problems(written, REPO_ROOT) == []
    drifted = written.replace("40.0%", "41.0%", 1)
    problems = results.block_problems(drifted, REPO_ROOT)
    assert len(problems) == 1
    assert "headline" in problems[0] and LIVE in problems[0]


def test_block_problems_reports_malformed_markers_and_unusable_sources() -> None:
    unclosed = f"{begin('headline', sources=LIVE, scope='dev')}\n"
    assert any("unclosed" in p for p in results.block_problems(unclosed, REPO_ROOT))
    assert any("without" in p for p in results.block_problems(f"x\n{END}\n", REPO_ROOT))
    unknown = document(begin("nope", sources=LIVE, scope="dev"))
    assert any("unknown block kind" in p for p in results.block_problems(unknown, REPO_ROOT))
    for source in ("README.md", "evals/results/missing/summary.json", "../etc/passwd"):
        bad = document(begin("headline", sources=source, scope="dev"))
        problems = results.block_problems(bad, REPO_ROOT)
        assert len(problems) == 1 and source in problems[0], problems


def run_cli(*args: str) -> Any:
    return CliRunner().invoke(app, ["results", *args])


def test_cli_write_then_check_exits_zero_and_a_drifted_copy_exits_one(tmp_path: Path) -> None:
    doc = tmp_path / "doc.md"
    doc.write_text(document(begin("headline", sources=LIVE, scope="dev")), encoding="utf-8")
    written = run_cli("--write", str(doc))
    assert written.exit_code == 0, written.output
    assert run_cli("--check", str(doc)).exit_code == 0
    doc.write_text(doc.read_text(encoding="utf-8").replace("40.0%", "41.0%", 1), encoding="utf-8")
    drifted = run_cli("--check", str(doc))
    assert drifted.exit_code == 1
    assert "headline" in drifted.output and LIVE in drifted.output


def test_cli_needs_exactly_one_mode_and_refuses_a_missing_file(tmp_path: Path) -> None:
    doc = tmp_path / "doc.md"
    doc.write_text("no blocks\n", encoding="utf-8")
    assert run_cli().exit_code == 2
    assert run_cli("--write", str(doc), "--check", str(doc)).exit_code == 2
    assert run_cli("--check", str(tmp_path / "absent.md")).exit_code == 2


def test_formats_render_the_named_shapes() -> None:
    f = results.FORMATS
    assert f["int"](12) == "12"
    assert f["pct1"](0.4) == "40.0%"
    assert f["rate4"](0.4) == "0.4000"
    assert f["ci4"]([0.2459, 0.5768]) == "[0.2459, 0.5768]"
    assert f["cipct1"]([0.2459, 0.5768]) == "[24.6%, 57.7%]"
    assert f["usd2"]("2.30699480") == "US$2.31"
    assert f["usd4"]("0.02396390") == "US$0.0240"
    assert f["usd8"]("2.30699480") == "US$2.30699480"
    assert [f[name]("0") for name in ("usd2", "usd4", "usd8")] == [
        "US$0.00",
        "US$0.0000",
        "US$0.00000000",
    ]
    assert f["usd8"](0) == "US$0.00000000"
    assert f["usd8"]("0.00000000") == "US$0.00000000"
    assert f["usd8"]("0.00000001") == "US$0.00000001"
    assert f["sec1"](125670) == "125.7 s"
    assert f["ms"](125670) == "125670 ms"


# --- task 2: the other kinds, the derived metrics and the empty, tie and collision edges ----------


def variant(root: Path, name: str, edit: Callable[[dict[str, Any]], None]) -> str:
    """A copy of the live dev-split summary, edited, stored under ``root``; its relative path."""
    summary = copy.deepcopy(load(LIVE))
    edit(summary)
    return write_summary(root, name, summary)


def cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def test_paired_block_shows_b_c_the_exact_p_value_and_the_verdict() -> None:
    args = {"first": LIVE, "second": REPLAY, "scope": "dev", "row": "text"}
    block = results.render_block("paired", args, REPO_ROOT)
    verdict = compare.compare_summaries(load(LIVE), load(REPLAY))["verdict"]
    line = row_line(block, "dev text")
    assert f"| {verdict['b']} | {verdict['c']} |" in line
    assert verdict["p"] in line and verdict["verdict"] in line
    assert compare.SCOPE in block


def test_paired_block_refuses_runs_that_cannot_be_compared(tmp_path: Path) -> None:
    def other_dataset(summary: dict[str, Any]) -> None:
        summary["dataset"]["manifest_sha256"] = "0" * 64

    other = variant(tmp_path, "other", other_dataset)
    live = write_summary(tmp_path, "live", load(LIVE))
    args = {"first": live, "second": other, "scope": "dev", "row": "text"}
    with pytest.raises(results.ResultsError, match="dataset manifests differ"):
        results.render_block("paired", args, tmp_path)
    block = document(begin("paired", first=live, second=other, scope="dev", row="text"))
    assert any("dataset manifests differ" in p for p in results.block_problems(block, tmp_path))
    with pytest.raises(results.ResultsError, match="text row"):
        results.render_block("paired", {**args, "second": live, "row": "image"}, tmp_path)
    with pytest.raises(results.ResultsError, match="test text"):
        results.render_block("paired", {**args, "second": live, "scope": "test"}, tmp_path)


def test_headline_of_two_sources_of_one_model_and_scope_is_refused_naming_both() -> None:
    args = {"sources": f"{LIVE},{REPLAY}", "scope": "dev"}
    with pytest.raises(results.ResultsError) as refused:
        results.render_block("headline", args, REPO_ROOT)
    assert LIVE in str(refused.value) and REPLAY in str(refused.value)
    problems = results.block_problems(document(begin("headline", **args)), REPO_ROOT)
    assert len(problems) == 1 and LIVE in problems[0] and REPLAY in problems[0]


def test_a_row_with_no_correct_invoice_has_no_cost_per_correct_invoice(tmp_path: Path) -> None:
    def nothing_correct(summary: dict[str, Any]) -> None:
        summary["headline"]["dev"]["text"]["correct"] = 0
        summary["headline"]["dev"]["text"]["rate"] = 0.0
        for case in summary["cases"]:
            case["correct"] = False

    source = variant(tmp_path, "none", nothing_correct)
    block = results.render_block("headline", {"sources": source, "scope": "dev"}, tmp_path)
    assert "n/a (0 correct)" in row_line(block, "text")


def test_a_row_with_no_case_shows_dashes_and_does_not_divide_by_zero(tmp_path: Path) -> None:
    def no_image(summary: dict[str, Any]) -> None:
        summary["cases"] = [c for c in summary["cases"] if c["rendering"] == "text"]
        summary["headline"]["dev"]["image"] = {
            "cases": 0,
            "invoices": 0,
            "excluded": 0,
            "correct": 0,
            "rate": None,
            "ci95": None,
        }

    source = variant(tmp_path, "noimage", no_image)
    block = results.render_block("headline", {"sources": source, "scope": "dev"}, tmp_path)
    line = cells(row_line(block, "image"))
    assert line[3:10] == ["0", "0", "0", "-", "-", "n/a (0 correct)", "-"]


def test_a_case_without_a_cost_makes_the_row_unpriced(tmp_path: Path) -> None:
    def unpriced(summary: dict[str, Any]) -> None:
        next(c for c in summary["cases"] if c["rendering"] == "text")["cost_usd"] = None

    source = variant(tmp_path, "unpriced", unpriced)
    block = results.render_block("headline", {"sources": source, "scope": "dev"}, tmp_path)
    assert "n/a (unpriced)" in row_line(block, "text")


def test_a_summary_without_supplementary_rows_renders_that_row_as_dashes_with_a_note() -> None:
    block = results.render_block("headline", {"sources": LIVE, "scope": "dev"}, REPO_ROOT)
    row = cells(row_line(block, "image_without_recipient_name"))
    assert row[3:] == ["-"] * 9
    assert "predates" in block


def test_supplementary_row_and_efforts_come_from_the_summary(tmp_path: Path) -> None:
    def supplemented(summary: dict[str, Any]) -> None:
        summary["config"]["efforts"] = ["medium"]
        summary["supplementary_rows"] = {
            "version": "supplementary-rows-1",
            "definition": "test",
            "rows": {
                "dev": {
                    "image_without_recipient_name": {
                        "cases": 21,
                        "invoices": 3,
                        "excluded": 0,
                        "correct": 6,
                        "rate": 0.2857,
                        "ci95": [0.1, 0.5],
                    }
                }
            },
        }

    source = variant(tmp_path, "supplemented", supplemented)
    block = results.render_block("headline", {"sources": source, "scope": "dev"}, tmp_path)
    row = cells(row_line(block, "image_without_recipient_name"))
    assert row[1] == "effort medium"
    assert row[3:8] == ["21", "3", "6", "28.6%", "[10.0%, 50.0%]"]
    assert "predates" not in block


def test_rows_keep_the_order_of_the_marker_sources_and_never_sort_by_value(tmp_path: Path) -> None:
    def renamed(model: str) -> Callable[[dict[str, Any]], None]:
        def edit(summary: dict[str, Any]) -> None:
            summary["config"]["models_requested"] = [model]

        return edit

    first = variant(tmp_path, "a", renamed("model-a"))
    second = variant(tmp_path, "b", renamed("model-b"))
    forward = results.render_block(
        "headline", {"sources": f"{first},{second}", "scope": "dev"}, tmp_path
    )
    backward = results.render_block(
        "headline", {"sources": f"{second},{first}", "scope": "dev"}, tmp_path
    )
    assert forward.index("model-a") < forward.index("model-b")
    assert backward.index("model-b") < backward.index("model-a")
    rows = [cells(line)[2] for line in forward.splitlines() if line.startswith("| model-")]
    assert rows == ["text", "image", "image_without_recipient_name"] * 2


def test_slices_block_lists_the_slices_in_declared_order() -> None:
    block = results.render_block("slices", {"source": LIVE, "scope": "dev"}, REPO_ROOT)
    order = [line.split("|")[1].strip() for line in block.splitlines()[2:]]
    declared = [s.slice_id for s in SLICES if s.slice_id in load(LIVE)["slices"]["dev"]]
    assert order == declared
    short = cells(row_line(block, "length=short"))
    assert short[1:] == ["26", "10", "4", "15.4%", "[3.7%, 46.3%]"]


def test_fields_block_lists_the_fields_in_the_summary_order() -> None:
    block = results.render_block("fields", {"source": LIVE, "scope": "dev"}, REPO_ROOT)
    order = [line.split("|")[1].strip() for line in block.splitlines()[2:]]
    assert order == list(load(LIVE)["field_stats"]["dev"])
    assert cells(row_line(block, "access_key"))[1:4] == ["21", "51", "30"]


def test_tags_block_counts_wrong_values_per_tag_in_taxonomy_order() -> None:
    block = results.render_block("tags", {"sources": LIVE, "scope": "dev"}, REPO_ROOT)
    header = cells(block.splitlines()[0])
    assert header[2:] == list(TAG_ORDER)
    for row in ("text", "image"):
        wanted: Counter[str] = Counter()
        for case in load(LIVE)["cases"]:
            if (case["rendering"] == "text") == (row == "text"):
                wanted.update(entry["tag"] for entry in case["wrong"])
        line = cells(row_line(block, row))
        assert [int(n) for n in line[2:]] == [wanted[tag] for tag in TAG_ORDER]


def test_derived_names_are_the_six_the_anchors_use() -> None:
    assert set(results.DERIVED) == {
        "cost_per_correct",
        "p95_latency_ms",
        "silent",
        "tag",
        "hazard_cases",
        "row_cases",
    }


def test_derived_metrics_agree_with_the_grader_and_with_the_headline_block() -> None:
    summary = load(LIVE)
    derived = results.DERIVED
    cost = derived["cost_per_correct"](summary, ["dev", "text"])
    block = results.render_block("headline", {"sources": LIVE, "scope": "dev"}, REPO_ROOT)
    assert results.FORMATS["usd4"](cost) in row_line(block, "text")
    latencies = sorted(c["latency_ms"] for c in summary["cases"] if c["rendering"] == "text")
    assert (
        derived["p95_latency_ms"](summary, ["dev", "text"])
        == latencies[math.ceil(0.95 * len(latencies)) - 1]
    )
    silent = summary["silent_errors"]["dev"]
    for kind in ("payment", "other", "all"):
        total = sum(
            int(derived["silent"](summary, ["dev", row, kind])) for row in ("text", "image")
        )
        assert total == (silent["silent"] if kind == "all" else silent[kind])
    for tag in TAG_ORDER:
        total = sum(int(derived["tag"](summary, ["dev", row, tag])) for row in ("text", "image"))
        assert total == summary["failure_tags"]["counts"][tag]
    assert (
        derived["hazard_cases"](summary, ["dev", "text"])
        == summary["render_hazards"]["dev"]["any"]["cases"]
    )
    assert (
        derived["row_cases"](summary, ["dev", "text"])
        == summary["headline"]["dev"]["text"]["cases"]
    )


@pytest.mark.parametrize(
    ("name", "args"),
    [
        ("cost_per_correct", ["dev"]),
        ("cost_per_correct", ["nowhere", "text"]),
        ("cost_per_correct", ["dev", "pooled"]),
        ("silent", ["dev", "text", "most"]),
        ("tag", ["dev", "text", "not_a_tag"]),
        ("row_cases", ["dev", "text", "extra"]),
    ],
)
def test_derived_metrics_refuse_bad_arguments(name: str, args: list[str]) -> None:
    with pytest.raises(results.ResultsError):
        results.DERIVED[name](load(LIVE), args)


# --- Phase 7: the key_source table -----------------------------------------------------------


def _key_summary() -> dict[str, Any]:
    """A copy of the committed dev summary with a key_source block (the grader's shape)."""

    def row(cases: int, correct: int) -> dict[str, Any]:
        return {
            "cases": cases,
            "invoices": cases,
            "excluded": 0,
            "correct": correct,
            "rate": correct / cases,
            "ci95": [0.25, 0.75],
        }

    summary = copy.deepcopy(load(LIVE))
    summary["key_source"] = {
        "dev": {
            "rows": {
                "model_fallback": row(4, 1),
                "barcode_agreed": row(20, 11),
                "barcode_corrected": row(3, 3),
            },
            "unassigned": 2,
            "model_key_correct": {"correct": 21, "n": 27},
            "by_barcode_readable": {"true": {"barcode_agreed": 20}, "false": {}},
        }
    }
    return summary


def _key_root(tmp_path: Path, summary: dict[str, Any]) -> tuple[Path, str]:
    return tmp_path, write_summary(tmp_path, "phase7", summary)


def test_key_source_block_lists_the_sources_in_declared_order_with_the_summary_counts(
    tmp_path: Path,
) -> None:
    root, source = _key_root(tmp_path, _key_summary())

    block = results.render_block("key_source", {"source": source, "scope": "dev"}, root)

    lines = block.splitlines()
    assert cells(lines[0]) == ["key source", "cases", "invoices", "correct", "rate", "95% CI"]
    order = [line.split("|")[1].strip() for line in lines[2:5]]
    assert order == ["barcode_agreed", "barcode_corrected", "model_fallback"]
    assert cells(row_line(block, "barcode_agreed"))[1:] == [
        "20",
        "20",
        "11",
        "55.0%",
        "[25.0%, 75.0%]",
    ]
    assert cells(row_line(block, "model_fallback"))[1:] == [
        "4",
        "4",
        "1",
        "25.0%",
        "[25.0%, 75.0%]",
    ]
    assert "Unassigned: 2" in block
    assert "model's own key correct on 21 of 27 cases" in block


def test_key_source_block_omits_a_source_that_does_not_occur(tmp_path: Path) -> None:
    summary = _key_summary()
    del summary["key_source"]["dev"]["rows"]["barcode_corrected"]
    root, source = _key_root(tmp_path, summary)

    block = results.render_block("key_source", {"source": source, "scope": "dev"}, root)

    assert "barcode_corrected" not in block


def test_a_summary_without_a_key_source_block_is_refused_not_rendered_as_zeros() -> None:
    with pytest.raises(results.ResultsError, match="key_source"):
        results.render_block("key_source", {"source": LIVE, "scope": "dev"}, REPO_ROOT)


def test_key_source_refuses_a_scope_the_block_lacks_and_malformed_rows(tmp_path: Path) -> None:
    summary = _key_summary()
    root, source = _key_root(tmp_path, summary)
    with pytest.raises(results.ResultsError, match="key_source"):
        results.render_block("key_source", {"source": source, "scope": "test"}, root)

    broken = _key_summary()
    del broken["key_source"]["dev"]["rows"]["barcode_agreed"]["ci95"]
    other, source = tmp_path / "other", None
    other.mkdir()
    source = write_summary(other, "broken", broken)
    with pytest.raises(results.ResultsError, match="barcode_agreed"):
        results.render_block("key_source", {"source": source, "scope": "dev"}, other)


@pytest.mark.parametrize(
    "args",
    [{"scope": "dev"}, {"source": LIVE}, {"source": LIVE, "scope": "dev", "row": "text"}],
)
def test_key_source_refuses_missing_and_unknown_arguments(args: dict[str, str]) -> None:
    with pytest.raises(results.ResultsError, match="block key_source"):
        results.render_block("key_source", args, REPO_ROOT)


def test_key_source_block_round_trips_through_rewrite(tmp_path: Path) -> None:
    root, source = _key_root(tmp_path, _key_summary())
    text = document(begin("key_source", source=source, scope="dev"))

    written = results.rewrite(text, root)

    assert written != text
    assert results.block_problems(written, root) == []


# --- Phase 7: the repair_effect table ----------------------------------------------------------


def _repair_summary() -> dict[str, Any]:
    """A copy of the committed dev summary with a repair_effect block (the grader's shape)."""

    def row(correct: int) -> dict[str, Any]:
        return {
            "cases": 40,
            "invoices": 38,
            "excluded": 0,
            "correct": correct,
            "rate": correct / 40,
            "ci95": [0.25, 0.75],
        }

    summary = copy.deepcopy(load(LIVE))
    summary["repair_effect"] = {
        "dev": {
            "definition": "first_pass is attempt 0 ... not an independent run (D-66)",
            "first_pass": row(10),
            "final": row(18),
            "left_out": 0,
            "repaired_cases": 31,
            "repair_fixed": 9,
            "repair_damaged_cases": 2,
            "repair_fixed_values": 14,
            "repair_damaged_values": 3,
            "fixed_fields": {"issuer.cnpj": 5},
            "damaged_fields": {"items[].quantity": 3},
        }
    }
    return summary


def test_repair_effect_block_labels_the_first_pass_as_the_same_answers_not_a_second_run(
    tmp_path: Path,
) -> None:
    summary = _repair_summary()
    summary["config"]["max_repairs"] = [2]
    root, source = _key_root(tmp_path, summary)

    block = results.render_block("repair_effect", {"source": source, "scope": "dev"}, root)

    lines = block.splitlines()
    assert cells(lines[0]) == ["row", "cases", "invoices", "correct", "rate", "95% CI"]
    first = row_line(block, "first pass (repair budget 0 on the same answers)")
    assert cells(first)[1:] == ["40", "38", "10", "25.0%", "[25.0%, 75.0%]"]
    final = row_line(block, "final (repair budget 2)")
    assert cells(final)[1:] == ["40", "38", "18", "45.0%", "[25.0%, 75.0%]"]
    assert "Repaired cases: 31." in block
    assert "Fixed: 9 cases, 14 values." in block
    assert "Damaged: 2 cases, 3 values." in block
    assert "not an independent repair-0 run" in block


def test_repair_effect_refuses_a_summary_without_the_block_naming_it() -> None:
    with pytest.raises(results.ResultsError, match="repair_effect"):
        results.render_block("repair_effect", {"source": LIVE, "scope": "dev"}, REPO_ROOT)


def test_repair_effect_refuses_a_malformed_block(tmp_path: Path) -> None:
    summary = _repair_summary()
    del summary["repair_effect"]["dev"]["final"]["rate"]
    root, source = _key_root(tmp_path, summary)

    with pytest.raises(results.ResultsError, match="repair_effect"):
        results.render_block("repair_effect", {"source": source, "scope": "dev"}, root)
