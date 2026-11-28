"""Results blocks: a table is rendered from committed summaries into a marked block of a document.

The committed Phase 5 dev-split summaries are the real inputs; the edge cases use copies of one of
them rewritten under a temporary repository root.
"""

from __future__ import annotations

import json
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any

from typer.testing import CliRunner

from carimbo_evals import results
from carimbo_evals.cli import app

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
    """Store ``summary`` as ``evals/results/<name>/summary.json`` under ``root``; the relative path."""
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
    assert f["sec1"](125670) == "125.7 s"
    assert f["ms"](125670) == "125670 ms"
