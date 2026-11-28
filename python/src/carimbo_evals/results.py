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

import re
from collections.abc import Callable
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from carimbo_evals import compare
from carimbo_evals.stats import nearest_rank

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
    return lambda value: f"US${_round(_dec(value), places)}"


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
    rate = (
        "-" if counts["cases"] == 0 or counts["rate"] is None else FORMATS["pct1"](counts["rate"])
    )
    interval = (
        "-" if counts["cases"] == 0 or counts["ci95"] is None else FORMATS["cipct1"](counts["ci95"])
    )
    return [
        model,
        effort,
        row,
        str(counts["cases"]),
        str(counts["invoices"]),
        str(counts["correct"]),
        rate,
        interval,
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
        f"- {name}: {_hazard_cases(summary, scope, 'text')} of "
        f"{len(_row_cases(summary, scope, 'text'))} text cases carry a DANFE wrap hazard (D-47).",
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


# --- blocks --------------------------------------------------------------------------------


@dataclass(frozen=True)
class Kind:
    required: tuple[str, ...]
    render: Callable[[dict[str, str], Path], str]
    optional: tuple[str, ...] = ()


KINDS: dict[str, Kind] = {
    "headline": Kind(("sources", "scope"), _render_headline),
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
