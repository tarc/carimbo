"""Results tables rendered from committed summaries, and the prose-figure check (D-20, D-22).

A document holds blocks that a tool builds::

    <!--results:begin KIND key=value ...-->
    ...generated table...
    <!--results:end-->

``rewrite`` replaces every block body with a fresh render and keeps every byte outside the blocks;
``block_problems`` reports a body that differs from its render. Sources are repo-relative paths of
a committed ``summary.json`` under ``evals/results`` or ``evals/reports``, so a marker cannot make
the tool open an arbitrary file (T-06-07). Counts and intervals are copied from the grader's
output, never recomputed; only the columns no summary carries (cost per correct invoice, p95
latency, silent errors per row) are derived here, from ``cases[]``.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from carimbo_evals import compare
from carimbo_evals.slices import SLICES
from carimbo_evals.stats import nearest_rank
from carimbo_evals.summary import KEY_SOURCES
from carimbo_evals.tags import TAG_ORDER

REPO_ROOT = Path(__file__).resolve().parents[3]
# Where a marker may read from (T-06-07): committed, reviewed run output only.
PUBLISHED_ROOTS = ("evals/results", "evals/reports")
SCOPES = ("test", "dev", "full")
ROWS = ("text", "image", "image_without_recipient_name")
SUPPLEMENTARY_ROW = "image_without_recipient_name"
PREDATES_NOTE = "the summary predates this row (it has no supplementary_rows)"

BEGIN_RE = re.compile(r"<!--results:begin (?P<kind>[a-z_]+)(?P<args>(?: [a-z_]+=[^\s<>]+)*)-->")
MARKER_RE = re.compile(r"<!--results:(?:begin|end)")
END_MARKER = "<!--results:end-->"


class ResultsError(ValueError):
    """A marker, a source or a summary that the results tool refuses."""


# --- formats -------------------------------------------------------------------------------


def _dec(value: Any) -> Decimal:
    """A number as a Decimal; floats enter through their shortest text (``Decimal(str(x))``)."""
    if isinstance(value, bool) or not isinstance(value, int | float | str | Decimal):
        raise ResultsError(f"{value!r} is not a number")
    try:
        number = Decimal(str(value)) if isinstance(value, float) else Decimal(value)
    except InvalidOperation:
        raise ResultsError(f"{value!r} is not a number") from None
    if not number.is_finite():
        raise ResultsError(f"{value!r} is not a finite number")
    return number


def _round(number: Decimal, places: str) -> Decimal:
    return number.quantize(Decimal(places), ROUND_HALF_UP)


def _int(value: Any) -> str:
    number = _dec(value)
    if number != number.to_integral_value():
        raise ResultsError(f"{value!r} is not a whole number")
    return str(int(number))


def _pct1(value: Any) -> str:
    return f"{_round(_dec(value) * 100, '0.1')}%"


def _pair(value: Any) -> tuple[Decimal, Decimal]:
    if not isinstance(value, list | tuple) or len(value) != 2:
        raise ResultsError(f"{value!r} is not an interval of two numbers")
    return _dec(value[0]), _dec(value[1])


def _usd(places: str) -> Callable[[Any], str]:
    return lambda value: f"US${format(_round(_dec(value), places), 'f')}"


def _ci4(value: Any) -> str:
    low, high = _pair(value)
    return f"[{_round(low, '0.0001')}, {_round(high, '0.0001')}]"


def _cipct1(value: Any) -> str:
    low, high = _pair(value)
    return f"[{_pct1(low)}, {_pct1(high)}]"


# The named formatters of block cells and of figure anchors (D-22). ROUND_HALF_UP from the text.
FORMATS: dict[str, Callable[[Any], str]] = {
    "int": _int,
    "pct1": _pct1,
    "rate4": lambda value: str(_round(_dec(value), "0.0001")),
    "ci4": _ci4,
    "cipct1": _cipct1,
    "usd2": _usd("0.01"),
    "usd4": _usd("0.0001"),
    "usd8": _usd("0.00000001"),
    "sec1": lambda value: f"{_round(_dec(value) / 1000, '0.1')} s",
    "ms": lambda value: f"{_int(value)} ms",
}


# --- sources -------------------------------------------------------------------------------


def _published_file(relative: str, repo_root: Path, names: tuple[str, ...]) -> Path:
    """The committed file ``relative`` names, or a refusal (T-06-07)."""
    if not relative or Path(relative).is_absolute() or "\\" in relative:
        raise ResultsError(f"{relative or '(empty)'}: a source is a repo-relative path")
    target = (repo_root / relative).resolve()
    roots = [(repo_root / root).resolve() for root in PUBLISHED_ROOTS]
    if not any(target.is_relative_to(root) for root in roots):
        raise ResultsError(f"{relative}: not under {' or '.join(PUBLISHED_ROOTS)}")
    if target.name not in names:
        raise ResultsError(f"{relative}: must be a file named {' or '.join(names)}")
    if not target.is_file():
        raise ResultsError(f"{relative}: no such file")
    return target


def _load_summary(relative: str, repo_root: Path) -> dict[str, Any]:
    path = _published_file(relative, repo_root, ("summary.json",))
    try:
        return compare.load_summary(path)
    except compare.CompareRefusal as exc:
        raise ResultsError(f"{relative}: {exc}") from exc


def _scope(value: str) -> str:
    if value not in SCOPES:
        raise ResultsError(f"scope {value!r} must be one of {', '.join(SCOPES)}")
    return value


def _row_name(value: str) -> str:
    if value not in ROWS:
        raise ResultsError(f"row {value!r} must be one of {', '.join(ROWS)}")
    return value


# --- derived columns -----------------------------------------------------------------------


def _scope_cases(summary: dict[str, Any], scope: str) -> list[dict[str, Any]]:
    cases = summary["cases"]
    return cases if scope == "full" else [c for c in cases if c.get("split") == scope]


def _row_cases(summary: dict[str, Any], scope: str, row: str) -> list[dict[str, Any]]:
    """The cases of one row: ``text`` is rendering text, the image rows any other rendering."""
    members = _scope_cases(summary, scope)
    if row == "text":
        return [c for c in members if c.get("rendering") == "text"]
    return [c for c in members if c.get("rendering") not in (None, "text")]


_COUNT_KEYS = ("cases", "invoices", "correct", "rate", "ci95")


def _checked_counts(where: str, counts: Any) -> dict[str, Any]:
    if not isinstance(counts, dict) or any(key not in counts for key in _COUNT_KEYS):
        raise ResultsError(f"{where}: expected an object with {', '.join(_COUNT_KEYS)}")
    return counts


def _row_counts(summary: dict[str, Any], scope: str, row: str) -> dict[str, Any] | None:
    """The grader's counts of one row, or None for a supplementary row the summary predates."""
    run = summary["run_id"]
    headline = summary.get("headline")
    block = headline.get(scope) if isinstance(headline, dict) else None
    if not isinstance(block, dict):
        raise ResultsError(f"run {run} has no headline for scope {scope}")
    if row != SUPPLEMENTARY_ROW:
        return _checked_counts(f"run {run} headline.{scope}.{row}", block.get(row))
    supplementary = summary.get("supplementary_rows")
    if not isinstance(supplementary, dict):
        return None
    rows = supplementary.get("rows")
    entry = rows.get(scope, {}).get(row) if isinstance(rows, dict) else None
    where = f"run {run} supplementary_rows.rows.{scope}.{row}"
    return _checked_counts(where, entry)


def _cost_per_correct(summary: dict[str, Any], scope: str, row: str) -> Decimal | str:
    """The recorded notional cost of every case of the row over its correct count (D-56).

    Excluded cases are included, since their money was spent. ``n/a (0 correct)`` when nothing is
    correct and ``n/a (unpriced)`` when a case of the row carries no cost; ``-`` for a row the
    summary predates.
    """
    counts = _row_counts(summary, scope, row)
    if counts is None:
        return "-"
    if counts["correct"] == 0:
        return "n/a (0 correct)"
    costs = [case.get("cost_usd") for case in _row_cases(summary, scope, row)]
    if any(cost is None for cost in costs):
        return "n/a (unpriced)"
    total = sum((_dec(cost) for cost in costs), Decimal(0))
    return _round(total / counts["correct"], "0.0001")


def _p95_latency(summary: dict[str, Any], scope: str, row: str) -> int | None:
    latencies = sorted(
        case["latency_ms"]
        for case in _row_cases(summary, scope, row)
        if case.get("latency_ms") is not None
    )
    return nearest_rank(latencies, 95)


def _silent(summary: dict[str, Any], scope: str, row: str) -> tuple[int, int]:
    """Success cases that still carry a wrong value, as (payment, other)."""
    silent = [
        case
        for case in _row_cases(summary, scope, row)
        if case["status"] == "success" and case["wrong"]
    ]
    payment = sum(1 for case in silent if any(w.get("payment") is True for w in case["wrong"]))
    return payment, len(silent) - payment


def _hazard_cases(summary: dict[str, Any], scope: str, row: str) -> int:
    return sum(1 for case in _row_cases(summary, scope, row) if case.get("render_hazards"))


def _tag_count(summary: dict[str, Any], scope: str, row: str, tag: str) -> int:
    """Wrong values carrying ``tag`` in the cases of one row."""
    return sum(
        1
        for case in _row_cases(summary, scope, row)
        for wrong in case["wrong"]
        if wrong.get("tag") == tag
    )


def _shape(name: str, args: list[str], extra: int) -> tuple[str, str, list[str]]:
    """``scope``, ``row`` and ``extra`` more arguments of a derived metric, validated."""
    if len(args) != 2 + extra:
        raise ResultsError(f"{name} takes {2 + extra} arguments (scope, row, ...), got {len(args)}")
    return _scope(args[0]), _row_name(args[1]), args[2:]


def _derived_cost(summary: dict[str, Any], args: list[str]) -> Decimal | str:
    scope, row, _ = _shape("cost_per_correct", args, 0)
    return _cost_per_correct(summary, scope, row)


def _derived_p95(summary: dict[str, Any], args: list[str]) -> int | str:
    scope, row, _ = _shape("p95_latency_ms", args, 0)
    p95 = _p95_latency(summary, scope, row)
    return "-" if p95 is None else p95


SILENT_KINDS = ("payment", "other", "all")


def _derived_silent(summary: dict[str, Any], args: list[str]) -> int:
    scope, row, (kind,) = _shape("silent", args, 1)
    if kind not in SILENT_KINDS:
        raise ResultsError(f"silent kind {kind!r} must be one of {', '.join(SILENT_KINDS)}")
    payment, other = _silent(summary, scope, row)
    return {"payment": payment, "other": other, "all": payment + other}[kind]


def _derived_tag(summary: dict[str, Any], args: list[str]) -> int:
    scope, row, (tag,) = _shape("tag", args, 1)
    if tag not in TAG_ORDER:
        raise ResultsError(f"unknown failure tag {tag!r}")
    return _tag_count(summary, scope, row, tag)


def _derived_hazard_cases(summary: dict[str, Any], args: list[str]) -> int:
    scope, row, _ = _shape("hazard_cases", args, 0)
    return _hazard_cases(summary, scope, row)


def _derived_row_cases(summary: dict[str, Any], args: list[str]) -> int:
    scope, row, _ = _shape("row_cases", args, 0)
    return len(_row_cases(summary, scope, row))


# Named metrics a figure anchor can ask for as ``@name:arg:arg`` (D-22). The block renderers call
# the same functions, so a table and an anchored figure can never disagree. A str result is final
# text (``n/a (0 correct)`` or ``-``); a number goes through the anchor's format.
DERIVED: dict[str, Callable[[dict[str, Any], list[str]], int | Decimal | str]] = {
    "cost_per_correct": _derived_cost,
    "p95_latency_ms": _derived_p95,
    "silent": _derived_silent,
    "tag": _derived_tag,
    "hazard_cases": _derived_hazard_cases,
    "row_cases": _derived_row_cases,
}


# --- tables --------------------------------------------------------------------------------


def _table(header: list[str], rows: list[list[str]]) -> list[str]:
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    return lines + ["| " + " | ".join(cells) + " |" for cells in rows]


def _model(summary: dict[str, Any]) -> str:
    requested = summary["config"].get("models_requested")
    if not isinstance(requested, list) or not requested:
        raise ResultsError(f"run {summary['run_id']} records no requested model")
    returned = summary["config"].get("models_returned")
    shown = ", ".join(returned) if isinstance(returned, list) and returned else ""
    return f"{requested[0]} ({shown})" if shown else str(requested[0])


def _effort(summary: dict[str, Any]) -> str:
    efforts = summary["config"].get("efforts")
    if isinstance(efforts, list) and efforts:
        return "effort " + ", ".join(str(effort) for effort in efforts)
    return "effort not set"


def _sources(args: dict[str, str]) -> list[str]:
    return [part for part in args["sources"].split(",") if part]


def _distinct_models(loaded: list[tuple[str, dict[str, Any]]], scope: str) -> None:
    """Refuse two sources of one model and scope: they are never merged into one table."""
    seen: dict[str, str] = {}
    for relative, summary in loaded:
        requested = summary["config"].get("models_requested")
        model = requested[0] if isinstance(requested, list) and requested else None
        if model is None:
            raise ResultsError(f"{relative}: records no requested model")
        if model in seen:
            raise ResultsError(
                f"{seen[model]} and {relative} share model {model} and scope {scope}; "
                "they are never merged into one table"
            )
        seen[model] = relative


def _headline_row(summary: dict[str, Any], scope: str, row: str) -> list[str]:
    model, effort = _model(summary), _effort(summary)
    counts = _row_counts(summary, scope, row)
    if counts is None:
        return [model, effort, row, *["-"] * 9]
    cost = _cost_per_correct(summary, scope, row)
    p95 = _p95_latency(summary, scope, row)
    payment, other = _silent(summary, scope, row)
    return [
        model,
        effort,
        row,
        *_counts_cells(counts),
        FORMATS["usd4"](cost) if isinstance(cost, Decimal) else cost,
        "-" if p95 is None else FORMATS["sec1"](p95),
        str(payment),
        str(other),
    ]


HEADLINE_HEADER = [
    "model (returned id)",
    "effort",
    "row",
    "cases",
    "invoices",
    "correct",
    "rate",
    "95% interval",
    "cost per correct invoice",
    "p95 latency",
    "silent payment",
    "silent other",
]


def _headline_notes(summary: dict[str, Any], scope: str) -> list[str]:
    name = str(summary["config"]["models_requested"][0])
    image = _row_counts(summary, scope, "image")
    text = _row_counts(summary, scope, "text")
    assert image is not None and text is not None
    notes = [
        f"- {name}: the image rows rest on {image['invoices']} distinct invoices against "
        f"{text['invoices']} for the text row, and the image rendering replaces recipient.name "
        "with a homologation notice, so the image rows differ from the text row in input as "
        f"well as in format; {SUPPLEMENTARY_ROW} is the supplementary row that ignores that "
        "field (D-51).",
        f"- {name}: {DERIVED['hazard_cases'](summary, [scope, 'text'])} of "
        f"{DERIVED['row_cases'](summary, [scope, 'text'])} text cases carry a DANFE wrap hazard "
        "(D-47).",
    ]
    if _row_counts(summary, scope, SUPPLEMENTARY_ROW) is None:
        notes.append(f"- {name}: {SUPPLEMENTARY_ROW}: {PREDATES_NOTE}.")
    return notes


def _render_headline(args: dict[str, str], repo_root: Path) -> str:
    scope = _scope(args["scope"])
    loaded = [(relative, _load_summary(relative, repo_root)) for relative in _sources(args)]
    if not loaded:
        raise ResultsError("sources names no summary")
    _distinct_models(loaded, scope)
    rows = [_headline_row(summary, scope, row) for _, summary in loaded for row in ROWS]
    notes = [note for _, summary in loaded for note in _headline_notes(summary, scope)]
    return "\n".join([*_table(HEADLINE_HEADER, rows), "", *notes])


def _counts_cells(counts: dict[str, Any]) -> list[str]:
    """cases, invoices, correct, rate and interval of one row, with dashes for an empty row."""
    empty = counts["cases"] == 0 or counts["rate"] is None
    return [
        str(counts["cases"]),
        str(counts["invoices"]),
        str(counts["correct"]),
        "-" if empty else FORMATS["pct1"](counts["rate"]),
        "-" if empty or counts["ci95"] is None else FORMATS["cipct1"](counts["ci95"]),
    ]


def _render_paired(args: dict[str, str], repo_root: Path) -> str:
    scope, row = _scope(args["scope"]), args["row"]
    if row != "text":
        raise ResultsError(
            f"the paired test covers the text row only, not {row!r}: compare runs the exact "
            "McNemar test on text-layer cases"
        )
    first = _load_summary(args["first"], repo_root)
    second = _load_summary(args["second"], repo_root)
    try:
        compare.check_comparable(first, second)
        comparison = compare.compare_summaries(first, second)
    except compare.CompareRefusal as exc:
        raise ResultsError(str(exc)) from exc
    verdict = comparison["verdict"]
    label = f"{scope} {row}"
    if verdict["row"] != label:
        raise ResultsError(
            f"the paired test ran on row {verdict['row']!r}, not {label!r}: compare picks the "
            "test split's text cases when there are any"
        )
    header = ["row", "cases", "b", "c", "exact p", "verdict"]
    line = [
        label,
        str(verdict["cases"]),
        str(verdict["b"]),
        str(verdict["c"]),
        f"{verdict['p']} (about {verdict['p_value']:.4f})",
        str(verdict["verdict"]),
    ]
    legend = (
        "b: correct in the first run only; c: correct in the second run only; "
        f"exact McNemar test, alpha {verdict['alpha']}."
    )
    return "\n".join([*_table(header, [line]), "", legend, "", f"This covers {compare.SCOPE}."])


def _scope_block(summary: dict[str, Any], key: str, scope: str) -> dict[str, Any]:
    section = summary.get(key)
    block = section.get(scope) if isinstance(section, dict) else None
    if not isinstance(block, dict):
        raise ResultsError(f"run {summary['run_id']} has no {key} for scope {scope}")
    return block


def _render_slices(args: dict[str, str], repo_root: Path) -> str:
    scope = _scope(args["scope"])
    summary = _load_summary(args["source"], repo_root)
    block = _scope_block(summary, "slices", scope)
    declared = [declared.slice_id for declared in SLICES]
    order = [name for name in declared if name in block]
    order += [name for name in block if name not in declared]
    header = ["slice", "cases", "invoices", "correct", "rate", "95% interval"]
    rows = [
        [name, *_counts_cells(_checked_counts(f"slices.{scope}.{name}", block[name]))]
        for name in order
    ]
    return "\n".join(_table(header, rows))


_FIELD_KEYS = ("correct", "n", "invoices", "rate", "ci95")


def _render_fields(args: dict[str, str], repo_root: Path) -> str:
    scope = _scope(args["scope"])
    summary = _load_summary(args["source"], repo_root)
    block = _scope_block(summary, "field_stats", scope)
    header = ["field", "correct", "n", "invoices", "rate", "95% interval"]
    rows: list[list[str]] = []
    for name, stats in block.items():
        if not isinstance(stats, dict) or any(key not in stats for key in _FIELD_KEYS):
            raise ResultsError(f"field_stats.{scope}.{name}: expected {', '.join(_FIELD_KEYS)}")
        empty = stats["n"] == 0 or stats["rate"] is None
        rows.append(
            [
                name,
                str(stats["correct"]),
                str(stats["n"]),
                str(stats["invoices"]),
                "-" if empty else FORMATS["pct1"](stats["rate"]),
                "-" if empty or stats["ci95"] is None else FORMATS["cipct1"](stats["ci95"]),
            ]
        )
    return "\n".join(_table(header, rows))


def _render_tags(args: dict[str, str], repo_root: Path) -> str:
    scope = _scope(args["scope"])
    loaded = [(relative, _load_summary(relative, repo_root)) for relative in _sources(args)]
    if not loaded:
        raise ResultsError("sources names no summary")
    _distinct_models(loaded, scope)
    rows: list[list[str]] = []
    for _, summary in loaded:
        known = set(TAG_ORDER)
        for case in _scope_cases(summary, scope):
            stray = [w.get("tag") for w in case["wrong"] if w.get("tag") not in known]
            if stray:
                raise ResultsError(
                    f"case {case['case_id']} has an unknown failure tag {stray[0]!r}"
                )
        for row in ("text", "image"):
            counts = [str(_tag_count(summary, scope, row, tag)) for tag in TAG_ORDER]
            rows.append([str(summary["config"]["models_requested"][0]), row, *counts])
    return "\n".join(_table(["model", "row", *TAG_ORDER], rows))


def _render_key_source(args: dict[str, str], repo_root: Path) -> str:
    """One row per key source that occurs, then the unassigned and model-key counts (D-03, D-11).

    A summary without a ``key_source`` block (a Phase 6 run) is refused, never shown as zeros.
    """
    scope = _scope(args["scope"])
    summary = _load_summary(args["source"], repo_root)
    block = _scope_block(summary, "key_source", scope)
    rows = block.get("rows")
    if not isinstance(rows, dict):
        raise ResultsError(f"run {summary['run_id']} key_source.{scope}: expected a rows object")
    stray = [name for name in rows if name not in KEY_SOURCES]
    if stray:
        raise ResultsError(f"key_source.{scope}: unknown key source {stray[0]!r}")
    header = ["key source", "cases", "invoices", "correct", "rate", "95% CI"]
    lines = _table(
        header,
        [
            [name, *_counts_cells(_checked_counts(f"key_source.{scope}.{name}", rows[name]))]
            for name in KEY_SOURCES
            if name in rows
        ],
    )
    model = block.get("model_key_correct")
    if not isinstance(model, dict) or "correct" not in model or "n" not in model:
        raise ResultsError(f"key_source.{scope}.model_key_correct: expected correct and n")
    unassigned = block.get("unassigned")
    if unassigned is None:
        raise ResultsError(f"key_source.{scope}: expected unassigned")
    return "\n".join(
        [
            *lines,
            "",
            f"Unassigned: {_int(unassigned)} cases ran with the barcode on and have no key source.",
            f"The model's own key correct on {_int(model['correct'])} of {_int(model['n'])} cases "
            "that carry one.",
        ]
    )


def _render_repair_effect(args: dict[str, str], repo_root: Path) -> str:
    """First pass against final over the same cases, then what repair fixed and damaged (D-66).

    The first-pass row is labelled as what repair budget 0 yields on the same answers, and a line
    below the table says it is not an independent repair-0 run. A summary without a
    ``repair_effect`` block (before Phase 7) is refused, never shown as zeros.
    """
    scope = _scope(args["scope"])
    summary = _load_summary(args["source"], repo_root)
    block = _scope_block(summary, "repair_effect", scope)
    where = f"run {summary['run_id']} repair_effect.{scope}"
    first = _checked_counts(f"{where}.first_pass", block.get("first_pass"))
    final = _checked_counts(f"{where}.final", block.get("final"))
    for key in ("repaired_cases", "repair_fixed", "repair_damaged_cases"):
        if key not in block:
            raise ResultsError(f"{where}: expected {key}")
    for key in ("repair_fixed_values", "repair_damaged_values"):
        if key not in block:
            raise ResultsError(f"{where}: expected {key}")
    budgets = summary.get("config", {}).get("max_repairs")
    budget = budgets[0] if isinstance(budgets, list) and len(budgets) == 1 else None
    final_label = "final" if budget is None else f"final (repair budget {_int(budget)})"
    lines = _table(
        ["row", "cases", "invoices", "correct", "rate", "95% CI"],
        [
            ["first pass (repair budget 0 on the same answers)", *_counts_cells(first)],
            [final_label, *_counts_cells(final)],
        ],
    )
    return "\n".join(
        [
            *lines,
            "",
            f"Repaired cases: {_int(block['repaired_cases'])}.",
            f"Fixed: {_int(block['repair_fixed'])} cases, {_int(block['repair_fixed_values'])} "
            "values.",
            f"Damaged: {_int(block['repair_damaged_cases'])} cases, "
            f"{_int(block['repair_damaged_values'])} values.",
            "",
            "The first pass is attempt 0 graded like the final answer: what repair budget 0 "
            "yields on the same first answers, not an independent repair-0 run (D-66).",
        ]
    )


# --- blocks --------------------------------------------------------------------------------


@dataclass(frozen=True)
class Kind:
    required: tuple[str, ...]
    render: Callable[[dict[str, str], Path], str]
    optional: tuple[str, ...] = ()


KINDS: dict[str, Kind] = {
    "headline": Kind(("sources", "scope"), _render_headline),
    "paired": Kind(("first", "second", "scope", "row"), _render_paired),
    "slices": Kind(("source", "scope"), _render_slices),
    "fields": Kind(("source", "scope"), _render_fields),
    "tags": Kind(("sources", "scope"), _render_tags),
    "key_source": Kind(("source", "scope"), _render_key_source),
    "repair_effect": Kind(("source", "scope"), _render_repair_effect),
}


def render_block(kind: str, args: dict[str, str], repo_root: Path = REPO_ROOT) -> str:
    """The generated text of one block, without the markers; a refusal is a ResultsError."""
    declared = KINDS.get(kind)
    if declared is None:
        raise ResultsError(f"unknown block kind {kind!r}; known: {', '.join(KINDS)}")
    missing = [key for key in declared.required if key not in args]
    unknown = [key for key in args if key not in (*declared.required, *declared.optional)]
    if missing or unknown:
        problem = f"missing {', '.join(missing)}" if missing else f"unknown {', '.join(unknown)}"
        raise ResultsError(f"block {kind}: {problem}")
    return declared.render(args, repo_root)


@dataclass(frozen=True)
class Block:
    kind: str
    args: dict[str, str]
    body_start: int
    body_end: int
    line: int

    @property
    def label(self) -> str:
        named = [
            self.args[key] for key in ("sources", "source", "first", "second") if key in self.args
        ]
        return f"{self.kind} ({'; '.join(named)})" if named else self.kind


def _line_of(text: str, index: int) -> int:
    return text.count("\n", 0, index) + 1


def _parse_args(raw: str) -> dict[str, str]:
    args: dict[str, str] = {}
    for token in raw.split():
        key, _, value = token.partition("=")
        if key in args:
            raise ResultsError(f"argument {key} is given twice")
        args[key] = value
    return args


def scan_blocks(text: str) -> tuple[list[Block], list[str]]:
    """Every well-formed block of ``text`` and a problem for each malformed or unclosed marker."""
    blocks: list[Block] = []
    problems: list[str] = []
    open_at: int | None = None
    open_match: re.Match[str] | None = None
    for token in MARKER_RE.finditer(text):
        line = _line_of(text, token.start())
        if text.startswith("<!--results:end", token.start()):
            if open_at is None or not text.startswith(END_MARKER, token.start()):
                what = "a malformed" if open_at is not None else "an end marker without a begin"
                problems.append(f"line {line}: {what} results marker")
            elif open_match is not None:
                try:
                    args = _parse_args(open_match["args"])
                except ResultsError as exc:
                    problems.append(f"line {_line_of(text, open_at)}: {exc}")
                else:
                    blocks.append(
                        Block(open_match["kind"], args, open_match.end(), token.start(), line)
                    )
            open_at, open_match = None, None
            continue
        if open_at is not None:
            problems.append(f"line {_line_of(text, open_at)}: unclosed results block")
        strict = BEGIN_RE.match(text, token.start())
        if strict is None:
            problems.append(f"line {line}: malformed results begin marker")
        open_at, open_match = token.start(), strict
    if open_at is not None:
        problems.append(f"line {_line_of(text, open_at)}: unclosed results block")
    return blocks, problems


def _body(rendered: str) -> str:
    return f"\n{rendered}\n"


def rewrite(text: str, repo_root: Path = REPO_ROOT) -> str:
    """``text`` with every block body re-rendered and every byte outside the blocks unchanged."""
    blocks, problems = scan_blocks(text)
    if problems:
        raise ResultsError("; ".join(problems))
    out: list[str] = []
    cursor = 0
    for block in blocks:
        try:
            rendered = render_block(block.kind, block.args, repo_root)
        except ResultsError as exc:
            raise ResultsError(f"line {block.line}: {block.label}: {exc}") from exc
        out += [text[cursor : block.body_start], _body(rendered)]
        cursor = block.body_end
    out.append(text[cursor:])
    return "".join(out)


def block_problems(text: str, repo_root: Path = REPO_ROOT) -> list[str]:
    """Why the blocks of ``text`` are not what the tool would write; empty when they match."""
    blocks, problems = scan_blocks(text)
    for block in blocks:
        try:
            expected = _body(render_block(block.kind, block.args, repo_root))
        except ResultsError as exc:
            problems.append(f"results block {block.label}: {exc}")
            continue
        if text[block.body_start : block.body_end] != expected:
            problems.append(
                f"results block {block.label} (line {block.line}) differs from its render; "
                "run carimbo-evals results --write on the file"
            )
    return problems


# --- figure anchors and the every-number lint (D-22, D-56) --------------------------------------

ANCHOR_RE = re.compile(r"<!--fig (?P<source>\S+) (?P<key>\S+) (?P<format>\S+)-->")
ANCHOR_OPEN_RE = re.compile(r"<!--fig\b")
FIGURES_BEGIN = "<!--figures:begin-->"
FIGURES_END = "<!--figures:end-->"
UNMEASURED_MARK = "<!--unmeasured-->"
UNMEASURED_BEGIN = "<!--unmeasured:begin-->"
UNMEASURED_END = "<!--unmeasured:end-->"

# The classes of digits that need no mark in a linted region, in the order they are removed. This is
# the one list the behaviour tests, D-56 and the docs name (D-56). A class is a shape that carries a
# number as a name or a label, never as a measured figure.
DIGIT_EXCLUSIONS: dict[str, re.Pattern[str]] = {
    "iso_date": re.compile(r"\b\d{4}-\d{2}-\d{2}\b"),
    "utc_stamp": re.compile(r"\b\d{8}T\d{6}Z\b"),
    "decision_id": re.compile(r"\bD-\d+\b"),
    "threat_id": re.compile(r"\bT-\d+-(?:\d+|SC)\b"),
    "requirement_id": re.compile(r"\b[A-Z]{2,5}-\d{2}\b"),
    "plan_number": re.compile(r"\b\d{2}(?:\.\d)?-\d{2}\b"),
    "phase_ref": re.compile(r"\b[Pp]hase \d+(?:\.\d+)?\b"),
    "model_name": re.compile(r"\b(?:Haiku|Sonnet|Opus|Fable) \d+(?:\.\d+)?\b"),
    "percentile_label": re.compile(r"\bp\d{2}\b"),
    "identifier": re.compile(r"\b(?=[A-Za-z0-9_.-]*\d)[a-z][A-Za-z0-9]*(?:[-_.][A-Za-z0-9]+)+\b"),
    "list_marker": re.compile(r"^\s*\d+\.\s", re.MULTILINE),
}

_RESULTS_BLOCK_RE = re.compile(r"<!--results:begin .*?<!--results:end-->", re.DOTALL)
_UNMEASURED_SPAN_RE = re.compile(f"{UNMEASURED_BEGIN}.*?{UNMEASURED_END}", re.DOTALL)
_UNMEASURED_RUN_RE = re.compile(rf"\S*{re.escape(UNMEASURED_MARK)}")
_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
_CODE_SPAN_RE = re.compile(r"`[^`\n]*`")
_LINK_TARGET_RE = re.compile(r"(?<=\])\([^)\n]*\)")
_FIGURE_RE = re.compile(r"\d+(?:[.,]\d+)*")
_FIGURES_REGION_RE = re.compile(
    f"{re.escape(FIGURES_BEGIN)}(.*?){re.escape(FIGURES_END)}", re.DOTALL
)


def _pointer(document: Any, key: str) -> Any:
    """The value an RFC 6901 JSON pointer names, or a ResultsError when it does not resolve."""
    value = document
    for raw in key.split("/")[1:]:
        part = raw.replace("~1", "/").replace("~0", "~")
        if isinstance(value, dict) and part in value:
            value = value[part]
        elif isinstance(value, list) and part.isdigit() and int(part) < len(value):
            value = value[int(part)]
        else:
            raise ResultsError(f"pointer {key} does not resolve")
    return value


def _read_json(path: Path) -> Any:
    try:
        if path.stat().st_size > compare.MAX_SUMMARY_BYTES:
            raise ResultsError(f"{path.name}: the file is larger than the size bound")
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError) as exc:
        raise ResultsError(f"{path.name}: cannot be read as JSON ({exc})") from exc


def _anchor_text(source: str, key: str, name: str, repo_root: Path) -> str:
    """The text a figure anchor stands for: its value, formatted."""
    if name not in FORMATS:
        raise ResultsError(f"unknown format {name!r}; known: {', '.join(FORMATS)}")
    path = _published_file(source, repo_root, ("summary.json", "run.json"))
    if key.startswith("@"):
        metric, *args = key[1:].split(":")
        derived = DERIVED.get(metric)
        if derived is None:
            raise ResultsError(f"unknown derived metric {metric!r}; known: {', '.join(DERIVED)}")
        if path.name != "summary.json":
            raise ResultsError(f"derived metric {metric} needs a summary.json, not {path.name}")
        value = derived(_load_summary(source, repo_root), args)
        return value if isinstance(value, str) else FORMATS[name](value)
    if not key.startswith("/"):
        raise ResultsError(f"key {key!r} must be a JSON pointer (/...) or a derived metric (@...)")
    return FORMATS[name](_pointer(_read_json(path), key))


def _blank(chars: list[str], start: int, end: int) -> None:
    """Replace ``chars[start:end]`` by spaces, keeping newlines so positions and lines stay put."""
    for index in range(start, end):
        if chars[index] != "\n":
            chars[index] = " "


def _blank_all(chars: list[str], pattern: re.Pattern[str]) -> None:
    for found in list(pattern.finditer("".join(chars))):
        _blank(chars, found.start(), found.end())


def _verify_anchors(text: str, repo_root: Path) -> tuple[list[str], list[tuple[int, int]]]:
    """A problem for each drifted or unusable anchor, and the span each anchor accounts for.

    A verified anchor accounts for the value just before it. A failed one accounts for the figure
    it was meant to verify, so the lint reports the anchor once and not its digits again.
    """
    problems: list[str] = []
    spans: list[tuple[int, int]] = []
    anchors = list(ANCHOR_RE.finditer(text))
    matched = {found.start() for found in anchors}
    for opened in ANCHOR_OPEN_RE.finditer(text):
        if opened.start() not in matched:
            line = _line_of(text, opened.start())
            problems.append(f"line {line}: malformed figure anchor (SOURCE KEY FORMAT expected)")
            spans.append((opened.start(), opened.start()))
    for found in anchors:
        line = _line_of(text, found.start())
        label = f"line {line}: figure anchor {found['source']} {found['key']} {found['format']}"
        try:
            expected = _anchor_text(found["source"], found["key"], found["format"], repo_root)
        except ResultsError as exc:
            problems.append(f"{label}: {exc}")
            expected = ""
        else:
            before = text[max(0, found.start() - len(expected)) : found.start()]
            if before == expected:
                spans.append((found.start() - len(expected), found.end()))
                continue
            problems.append(f"{label}: expected '{expected}' before the anchor, found '{before}'")
        start = max(0, found.start() - len(expected))
        while start > 0 and not text[start - 1].isspace():
            start -= 1
        spans.append((start, found.end()))
    return problems, spans


def _lint_region(text: str, start: int, end: int, spans: list[tuple[int, int]]) -> list[str]:
    """Every run of digits in ``text[start:end]`` that nothing accounts for (D-56)."""
    chars = list(text[start:end])
    _blank_all(chars, _RESULTS_BLOCK_RE)
    for span_start, span_end in spans:
        if span_start >= start and span_end <= end:
            _blank(chars, span_start - start, span_end - start)
    for pattern in (
        _UNMEASURED_SPAN_RE,
        _UNMEASURED_RUN_RE,
        _COMMENT_RE,
        _CODE_SPAN_RE,
        _LINK_TARGET_RE,
        *DIGIT_EXCLUSIONS.values(),
    ):
        _blank_all(chars, pattern)
    problems: list[str] = []
    for found in _FIGURE_RE.finditer("".join(chars)):
        line = _line_of(text, start + found.start())
        # Split on "\n" only, as _line_of counts: str.splitlines also breaks on \r, \x0b, \x0c,
        # \x1c to \x1e, \x85, U+2028 and U+2029, and would quote another line.
        shown = text.split("\n")[line - 1].strip()
        problems.append(
            f"line {line}: figure {found.group()} is not anchored, marked not measured or "
            f"excluded: {shown}"
        )
    return problems


def figure_problems(text: str, repo_root: Path = REPO_ROOT, lint_whole: bool = False) -> list[str]:
    """Why the figures of ``text`` are not all traced to a committed summary (D-22).

    Every ``<!--fig SOURCE KEY FORMAT-->`` anchor must be preceded by the value it recomputes.
    The every-number lint runs over the whole text when ``lint_whole`` is true (docs/RESULTS.md),
    otherwise over each span between ``<!--figures:begin-->`` and ``<!--figures:end-->``.
    """
    problems, spans = _verify_anchors(text, repo_root)
    begins, ends = text.count(FIGURES_BEGIN), text.count(FIGURES_END)
    regions = [(0, len(text))]
    if not lint_whole:
        regions = [(found.start(1), found.end(1)) for found in _FIGURES_REGION_RE.finditer(text)]
        if begins != ends or begins != len(regions):
            problems.append(
                f"the figures markers are unbalanced: {begins} {FIGURES_BEGIN} and "
                f"{ends} {FIGURES_END}"
            )
    for start, end in regions:
        problems += _lint_region(text, start, end, spans)
    return problems
