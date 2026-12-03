#!/usr/bin/env python3
"""Check that the pending todos capture the open review findings of phases 1 to 4.

Run from the checkout root: python3 -I <this file> [--complete]

Standard library only. Subprocess calls use argument lists, never a shell string.
Checks: the five ledgers' open counts, the format of every pending todo, the
verbatim text of every warning finding, exact coverage with no double coverage,
and that STATE.md's Pending Todos body equals the init.todos rendering.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path.cwd()
GSD_TOOLS = os.path.expanduser("~/.claude/gsd-core/bin/gsd-tools.cjs")
PENDING = ROOT / ".planning" / "todos" / "pending"
STATE = ROOT / ".planning" / "STATE.md"
DATE_PREFIX = "2026-12-03-"

# (phase label, ledger path, review path, planning-time open count)
LEDGERS = [
    ("1", ".planning/phases/01-walking-skeleton/01-REVIEW-DISPOSITION.md",
     ".planning/phases/01-walking-skeleton/01-REVIEW.md", 10),
    ("2", ".planning/phases/02-validated-extraction/02-REVIEW-DISPOSITION.md",
     ".planning/phases/02-validated-extraction/02-REVIEW.md", 12),
    ("3", ".planning/phases/03-replayable-runs/03-REVIEW-DISPOSITION.md",
     ".planning/phases/03-replayable-runs/03-REVIEW.md", 6),
    ("3.1", ".planning/phases/03.1-thin-agent-slice/03.1-REVIEW-DISPOSITION.md",
     ".planning/phases/03.1-thin-agent-slice/03.1-REVIEW.md", 18),
    ("4", ".planning/phases/04-synthetic-dataset/04-REVIEW-DISPOSITION.md",
     ".planning/phases/04-synthetic-dataset/04-REVIEW.md", 11),
]
TOTAL = sum(c for *_, c in LEDGERS)

failures: list[str] = []


def fail(msg: str) -> None:
    failures.append(msg)


def run(args: list[str]) -> str:
    res = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        raise RuntimeError(f"{' '.join(args[:4])} failed: {res.stderr.strip()[:200]}")
    return res.stdout


def frontmatter_lines(text: str) -> tuple[list[str], list[str]]:
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return [], lines
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return lines[1:i], lines[i + 1:]
    return [], lines


def parse_ledger(path: str) -> tuple[list[dict], int, dict[str, str]]:
    text = (ROOT / path).read_text(encoding="utf-8")
    fm, body = frontmatter_lines(text)
    entries: list[dict] = []
    open_count = -1
    for line in fm:
        m = re.match(r"^  - id: (.+)$", line)
        if m:
            entries.append({"id": m.group(1).strip()})
            continue
        m = re.match(r"^    (\w+): (.*)$", line)
        if m and entries:
            key, val = m.group(1), m.group(2)
            if key == "title" and val.startswith('"'):
                val = json.loads(val)
            entries[-1][key] = val
            continue
        m = re.match(r"^open: (\d+)$", line)
        if m:
            open_count = int(m.group(1))
    sources: dict[str, str] = {}
    for line in body:
        if line.startswith("|") and not line.startswith("|--") and not line.startswith("| Finding"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) >= 4:
                sources[cells[0]] = "|".join(cells[3:])
    return entries, open_count, sources


def heading_block(text: str, heading: str) -> list[str] | None:
    lines = text.split("\n")
    for i, line in enumerate(lines):
        if line.rstrip() == heading:
            block = [heading]
            for nxt in lines[i + 1:]:
                if nxt.startswith("### ") or nxt.startswith("## "):
                    break
                if nxt.strip() == "---":
                    continue
                block.append(nxt)
            return block
    return None


def find_source(review: str, finding_id: str, title: str) -> tuple[str, str, list[str]] | None:
    """Return (kind, ref, block): kind is 'current' or 'history'."""
    heading = f"### {finding_id}: {title}"
    current = (ROOT / review).read_text(encoding="utf-8")
    block = heading_block(current, heading)
    if block is not None:
        return "current", Path(review).name, block
    log = run(["git", "log", "--format=%h", "--", review]).split()
    for sha in log:
        old = subprocess.run(["git", "show", f"{sha}:{review}"], cwd=ROOT,
                             capture_output=True, text=True, check=False)
        if old.returncode != 0:
            continue
        block = heading_block(old.stdout, heading)
        if block is not None:
            return "history", sha, block
    return None


def parse_todo(path: Path) -> tuple[dict, list[str]]:
    fm, body = frontmatter_lines(path.read_text(encoding="utf-8"))
    meta: dict = {}
    key = None
    for line in fm:
        m = re.match(r"^  - (.*)$", line)
        if m and key is not None:
            meta.setdefault(key, [])
            if isinstance(meta[key], list):
                meta[key].append(m.group(1))
            continue
        if line.endswith(":") and ": " not in line:
            key = line[:-1]
            meta[key] = []
            continue
        if ": " in line:
            k, v = line.split(": ", 1)
            meta[k] = v
            key = k
    return meta, body


def slug(title: str) -> str:
    return run(["node", GSD_TOOLS, "query", "generate-slug", title, "--raw"]).strip()


def main() -> int:
    complete = "--complete" in sys.argv[1:]

    # Ledgers
    ledger_data: dict[str, dict] = {}
    for label, lpath, rpath, planned in LEDGERS:
        entries, open_count, sources = parse_ledger(lpath)
        opens = [e for e in entries if e.get("disposition") == "open"]
        if len(opens) != open_count:
            fail(f"ledger {lpath}: {len(opens)} open entries but open: {open_count}")
        if len(opens) != planned:
            fail(f"ledger {lpath}: {len(opens)} open entries, planning-time value {planned}")
        by_id = {e["id"]: e for e in entries}
        found: dict[str, tuple[str, str, list[str]]] = {}
        for e in opens:
            src = find_source(rpath, e["id"], e["title"])
            if src is None:
                fail(f"{lpath} {e['id']}: heading not found in {rpath} or its history")
                continue
            found[e["id"]] = src
            cell = sources.get(e["id"])
            if cell is not None:
                marked = "(not in the current review)" in cell
                if marked != (src[0] == "history"):
                    fail(f"{lpath} {e['id']}: Source cell marker disagrees with where the heading was found ({src[0]})")
        ledger_data[lpath] = {"label": label, "review": rpath, "by_id": by_id,
                              "opens": opens, "found": found}

    # Todos
    todos = sorted(PENDING.glob("*.md")) if PENDING.is_dir() else []
    covered: set[tuple[str, str]] = set()
    n_minor = n_cosmetic = 0
    ts_re = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{3})?Z$")
    for tp in todos:
        name = tp.name
        meta, body = parse_todo(tp)
        if not ts_re.match(str(meta.get("created", ""))):
            fail(f"{name}: created is missing or not ISO-8601 UTC")
        title = str(meta.get("title", ""))
        if not title:
            fail(f"{name}: empty title")
            continue
        if meta.get("area") not in ("general", "testing"):
            fail(f"{name}: area {meta.get('area')!r}")
        severity = meta.get("severity")
        if severity not in ("minor", "cosmetic"):
            fail(f"{name}: severity {severity!r}")
        source = meta.get("source")
        if source not in ledger_data:
            fail(f"{name}: source {source!r} is not one of the five ledgers")
            continue
        findings = meta.get("findings")
        if not isinstance(findings, list) or not findings:
            fail(f"{name}: findings missing or empty")
            continue
        files = meta.get("files")
        if not isinstance(files, list) or not files:
            fail(f"{name}: files missing or empty")
        else:
            for f in files:
                p = f.split(":", 1)[0]
                if not (ROOT / p).exists():
                    fail(f"{name}: files entry {f!r}: path {p} does not exist")
        expected_name = DATE_PREFIX + slug(title) + ".md"
        if name != expected_name:
            fail(f"{name}: file name should be {expected_name}")

        first = next((ln for ln in body if ln.strip()), "")
        if first.startswith("#") or len(first) > 100:
            fail(f"{name}: summary line is a heading or longer than 100 characters ({len(first)})")

        ld = ledger_data[source]
        body_set = {ln.rstrip() for ln in body}
        body_text = "\n".join(body)
        for fid in findings:
            ent = ld["by_id"].get(fid)
            if ent is None or ent.get("disposition") != "open":
                fail(f"{name}: {fid} is not open in {source}")
                continue
            if (source, fid) in covered:
                fail(f"{name}: {fid} of {source} is covered twice")
            covered.add((source, fid))
            if ent["title"] not in body_text:
                fail(f"{name}: ledger title of {fid} not found verbatim in the body")
            src = ld["found"].get(fid)
            if src is not None:
                ref = ld["review"].split("/")[-1] if src[0] == "current" else src[1]
                if ref not in body_text:
                    fail(f"{name}: body does not name the source {ref} for {fid}")

        label = ld["label"]
        if severity == "minor":
            n_minor += 1
            if len(findings) != 1:
                fail(f"{name}: a minor todo must have exactly one finding")
                continue
            fid = findings[0]
            ent = ld["by_id"].get(fid, {})
            if ent.get("severity") != "warning":
                fail(f"{name}: {fid} is not a warning in the ledger")
            if not title.startswith(f"Phase {label} {fid}: "):
                fail(f"{name}: title must start with 'Phase {label} {fid}: '")
            for hdr in ("## Problem", "## Solution"):
                if hdr not in body_set:
                    fail(f"{name}: missing {hdr}")
            src = ld["found"].get(fid)
            if src is not None:
                for ln in src[2][1:]:
                    if ln.strip() and ln.rstrip() not in body_set:
                        fail(f"{name}: finding line missing verbatim: {ln.rstrip()[:90]!r}")
        elif severity == "cosmetic":
            n_cosmetic += 1
            open_info = {e["id"] for e in ld["opens"] if e.get("severity") == "info"}
            if set(findings) != open_info:
                fail(f"{name}: findings {sorted(findings)} != open info ids of ledger {sorted(open_info)}")
            for fid in findings:
                if ld["by_id"].get(fid, {}).get("severity") != "info":
                    fail(f"{name}: {fid} is not info")
            if not title.startswith(f"Phase {label} open review info findings"):
                fail(f"{name}: title must start with 'Phase {label} open review info findings'")

    # STATE.md Pending Todos
    try:
        raw = run(["node", GSD_TOOLS, "query", "init.todos"]).strip()
        if raw.startswith("@file:"):
            raw = Path(raw[len("@file:"):]).read_text(encoding="utf-8")
        init = json.loads(raw)
        if init.get("pending_read_ok") is not True or not isinstance(init.get("pending_todos_markdown"), str):
            fail("init.todos: pending_read_ok not true or pending_todos_markdown not a string")
        else:
            lines = STATE.read_text(encoding="utf-8").split("\n")
            try:
                start = next(i for i, ln in enumerate(lines) if ln.rstrip() == "### Pending Todos")
            except StopIteration:
                fail("STATE.md has no '### Pending Todos' heading")
            else:
                end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("### ")), len(lines))
                section = "\n".join(lines[start + 1:end]).strip()
                if section != init["pending_todos_markdown"].strip():
                    fail("STATE.md Pending Todos body differs from init.todos pending_todos_markdown")
    except (RuntimeError, json.JSONDecodeError) as exc:
        fail(f"init.todos: {exc}")

    if complete:
        all_open = {(lp, e["id"]) for lp, d in ledger_data.items() for e in d["opens"]}
        if covered != all_open:
            missing = sorted(all_open - covered)
            extra = sorted(covered - all_open)
            fail(f"coverage differs from the open findings: missing {missing}, extra {extra}")
        if len(todos) != 16:
            fail(f"expected 16 todos, found {len(todos)}")
        if n_minor != 11 or n_cosmetic != 5:
            fail(f"expected 11 minor and 5 cosmetic, found {n_minor} and {n_cosmetic}")

    for f in failures:
        print(f"FAIL: {f}")
    if failures:
        return 1
    if complete:
        print(f"OK: {len(todos)} todos cover {len(covered)} of {TOTAL} open findings (10+12+6+18+11)")
    else:
        print(f"covered {len(covered)} of {TOTAL}")
        print(f"OK: {len(todos)} todos cover {len(covered)} of {TOTAL} open findings (10+12+6+18+11)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
