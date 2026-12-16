"""The negative-amount scan (CONTEXT D-12) kept as a committed guard.

The AMOUNT_NEGATIVE rule (Phase 1 IN-05) reports a negative money amount. Published verdicts
must not move because of it, so every committed model answer is scanned here for a negative
number or a string such as "-12.50": the evals/fixtures entries (text and tool-call inputs),
the raw_output of every evals/results case and of every data/contract file. The local
.cache/llm is mutable and git-ignored; it is scanned only when CARIMBO_NEGSCAN_CACHE_DIR names
a directory (a worktree checkout has none: point the variable at the main checkout's absolute
.cache/llm path).
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]

NEGATIVE_STRING = re.compile(r"^-\s*\d+([.,]\d+)?$")
CACHE_DIR_VARIABLE = "CARIMBO_NEGSCAN_CACHE_DIR"


def negative_values(node: Any) -> Iterator[Any]:
    """Every negative number and every negative-looking string in a parsed JSON value."""
    if isinstance(node, dict):
        for value in node.values():
            yield from negative_values(value)
    elif isinstance(node, list):
        for value in node:
            yield from negative_values(value)
    elif isinstance(node, bool):
        return
    elif isinstance(node, (int, float)):
        if node < 0:
            yield node
    elif isinstance(node, str) and NEGATIVE_STRING.match(node.strip()):
        yield node


def _raw_outputs(node: Any) -> Iterator[str]:
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "raw_output" and isinstance(value, str):
                yield value
            else:
                yield from _raw_outputs(value)
    elif isinstance(node, list):
        for value in node:
            yield from _raw_outputs(value)


def answers(mode: str, root: Path) -> Iterator[Any]:
    """The model answers under ``root``: raw text, not yet parsed.

    ``cache`` reads cache entries (response text and each tool call's input_json), ``cases``
    reads the raw_output of every line of every cases.jsonl, ``contract`` reads the raw_output
    of every JSON file.
    """
    for directory, _, files in os.walk(root):
        for name in sorted(files):
            path = Path(directory) / name
            if mode == "cache" and name.endswith(".json") and name != "MANIFEST.json":
                response = json.loads(path.read_text(encoding="utf-8"))["response"]
                yield response.get("text")
                for block in response.get("blocks") or []:
                    if block.get("tool_call"):
                        yield block["tool_call"].get("input_json")
            elif mode == "cases" and name == "cases.jsonl":
                for line in path.read_text(encoding="utf-8").splitlines():
                    if line.strip():
                        yield from _raw_outputs(json.loads(line))
            elif mode == "contract" and name.endswith(".json"):
                yield from _raw_outputs(json.loads(path.read_text(encoding="utf-8")))


def scan(mode: str, root: Path) -> tuple[int, int, int]:
    """(answers, not_json, negative_values) for a directory."""
    count = not_json = negatives = 0
    for text in answers(mode, root):
        count += 1
        try:
            negatives += len(list(negative_values(json.loads(text))))
        except (TypeError, ValueError):
            not_json += 1
    return count, not_json, negatives


COMMITTED_LOCATIONS = [
    pytest.param("cache", "evals/fixtures", id="evals-fixtures"),
    pytest.param("cases", "evals/results", id="evals-results"),
    pytest.param("contract", "data/contract", id="data-contract"),
]


@pytest.mark.parametrize(("mode", "relative"), COMMITTED_LOCATIONS)
def test_committed_answers_carry_no_negative_amount(mode: str, relative: str) -> None:
    count, not_json, negatives = scan(mode, REPO_ROOT / relative)
    print(f"{relative}: answers={count} not_json={not_json} negative_values={negatives}")
    assert count > 0
    assert negatives == 0


def test_the_local_cache_carries_no_negative_amount() -> None:
    named = os.environ.get(CACHE_DIR_VARIABLE)
    if not named:
        pytest.skip(f"{CACHE_DIR_VARIABLE} is not set")
    root = Path(named)
    if not root.is_dir():
        pytest.skip(f"{CACHE_DIR_VARIABLE} names no directory: {named}")
    count, not_json, negatives = scan("cache", root)
    print(f"{named}: answers={count} not_json={not_json} negative_values={negatives}")
    assert negatives == 0


def test_the_scan_counts_a_planted_negative(tmp_path: Path) -> None:
    entry = {
        "response": {
            "text": json.dumps({"totals": {"freight": "-12.50"}, "items": [{"total": "3.00"}]}),
            "blocks": [{"tool_call": {"input_json": json.dumps({"amount": -3})}}],
        }
    }
    (tmp_path / "entry.json").write_text(json.dumps(entry), encoding="utf-8")

    assert scan("cache", tmp_path) == (2, 0, 2)


def test_the_scan_passes_zero_and_a_clean_answer(tmp_path: Path) -> None:
    text = json.dumps({"freight": "0.00", "n": 0, "ok": True})
    entry = {"response": {"text": text, "blocks": []}}
    (tmp_path / "entry.json").write_text(json.dumps(entry), encoding="utf-8")

    assert scan("cache", tmp_path) == (1, 0, 0)
