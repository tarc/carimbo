#!/usr/bin/env python3
"""Regrade every published extraction run and compare its schema-validity flags (Phase 8, D-02).

This is the D-02 verification driver, not a test: it is not part of `just check`. It proves
that the stricter Phase 8 grader (plan 08-01) and the stricter parse boundary move no
published schema verdict. `replay.score_projection` leaves `schema_validity` out, so only a
regrade of the stored outputs can show a moved count.

Run from the repo root, inside `devenv shell` (the replay recipes need `just` and `dotnet`):

    python3 -I .planning/phases/08-grader-and-test-findings/regrade-schema-flags.py \
        --scratch DIR [--old-src DIR] [--only NAME ...]

For every run under evals/results and evals/reports (decision runs excluded) it grades the
stored outputs with the Phase 8 code into DIR/new/NAME and, with --old-src (the python/src
of a pre-phase checkout), with the pre-phase code into DIR/old/NAME. A report holds no
cases.jsonl, so it is first rebuilt keylessly through the replay-mode Api into
DIR/replays/NAME. Nothing is written under evals/ or data/; DIR must be a scratch directory.

It compares, per run, the committed summary's `schema_validity` block and each case's
`schema_valid_jsonschema` and `schema_valid_pydantic` with the new summary (published_diff),
and the new summary with the old one (old_diff). Output lines:

    regrade: NAME: cases=N published_diff=A old_diff=B
        CASE published=(j, p) new=(j, p) old=(j, p)
    regrade: runs=R cases=C published_diff=A old_diff=B

Exit 0 when both totals are 0, 1 on any difference, 2 on a harness error. Standard library
only; subprocess calls use argument lists, never a shell string. No provider key is read: the
replay recipe starts the Api with both key variables unset.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path.cwd()
FLAGS = ("schema_valid_jsonschema", "schema_valid_pydantic")
DECISION_VERSION = "decision-summary-1"
SKELETON_CASES = Path("data/skeleton")
DATASET_CASES = Path("data/dataset")
OLD_CMD = ["from carimbo_evals.cli import app; app()"]


class HarnessError(Exception):
    """A path, a subprocess or a file the driver relies on is not what it expects."""


def load(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise HarnessError(f"cannot read {path}: {exc}") from exc


def discover(only: list[str]) -> list[tuple[str, str, Path, Path]]:
    """Return (kind, name, published dir, cases dir) for every extraction run."""
    runs: list[tuple[str, str, Path, Path]] = []
    for kind in ("results", "reports"):
        base = ROOT / "evals" / kind
        for summary in sorted(base.glob("*/summary.json")):
            directory = summary.parent
            name = directory.name
            if name.startswith("decisions-") or load(summary).get("summary_version") == DECISION_VERSION:
                continue
            if kind == "reports" or name.startswith("dev-split-"):
                cases = DATASET_CASES
            elif name.startswith("skeleton-"):
                cases = SKELETON_CASES
            else:
                raise HarnessError(f"cannot name the cases directory of {kind}/{name}")
            runs.append((kind, name, directory, cases))
    names = {name for _, name, _, _ in runs}
    for wanted in only:
        if wanted not in names:
            raise HarnessError(f"unknown run {wanted!r}; known: {', '.join(sorted(names))}")
    if only:
        runs = [run for run in runs if run[1] in only]
    return runs


def tail(text: str, lines: int = 25) -> str:
    return "\n".join(text.strip().splitlines()[-lines:])


def run_cmd(argv: list[str], env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(argv, cwd=ROOT, env=env, capture_output=True, text=True, check=False)


def rebuild_report(name: str, scratch: Path) -> Path:
    out = scratch / "replays" / name
    argv = [
        "just", "_with-replay-api", f"evals/fixtures/{name}",
        "uv", "run", "--project", "python", "carimbo-evals", "replay",
        "--report", f"evals/reports/{name}", "--cases", str(DATASET_CASES), "--out", str(out),
    ]  # fmt: skip
    done = run_cmd(argv)
    if done.returncode != 0:
        raise HarnessError(
            f"replay of {name} exited {done.returncode}\n{tail(done.stdout)}\n{tail(done.stderr)}"
        )
    if not (out / "cases.jsonl").is_file():
        raise HarnessError(f"replay of {name} left no cases.jsonl in {out}")
    return out


def grade(run_dir: Path, cases: Path, out: Path, old_src: Path | None) -> Path:
    if old_src is None:
        argv = ["uv", "run", "--project", "python", "carimbo-evals", "grade"]
        env = None
    else:
        argv = ["python/.venv/bin/python", "-c", OLD_CMD[0], "grade"]
        env = {**os.environ, "PYTHONPATH": str(old_src)}
    argv += ["--run", str(run_dir), "--cases", str(cases), "--out", str(out)]
    done = run_cmd(argv, env)
    if done.returncode != 0 or not (out / "summary.json").is_file():
        raise HarnessError(
            f"grade into {out} exited {done.returncode}\n{tail(done.stdout)}\n{tail(done.stderr)}"
        )
    return out / "summary.json"


def case_flags(summary: dict) -> dict[str, tuple]:
    return {
        case["case_id"]: tuple(case.get(flag) for flag in FLAGS) for case in summary.get("cases", [])
    }


def compare(left: dict, right: dict) -> tuple[int, list[tuple[str, tuple, tuple]], bool]:
    """Count the differing cases (a missing case counts) and report a schema_validity change."""
    lf, rf = case_flags(left), case_flags(right)
    differing = [
        (case_id, lf.get(case_id, "absent"), rf.get(case_id, "absent"))
        for case_id in sorted(set(lf) | set(rf))
        if lf.get(case_id, "absent") != rf.get(case_id, "absent")
    ]
    block = left.get("schema_validity") != right.get("schema_validity")
    return len(differing) + (1 if block and not differing else 0), differing, block


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--scratch", type=Path, required=True, help="empty scratch directory (mktemp -d)")
    parser.add_argument("--old-src", type=Path, help="python/src of a pre-phase checkout")
    parser.add_argument("--only", action="append", default=[], help="run name; repeatable")
    args = parser.parse_args()

    scratch = args.scratch.resolve()
    if not scratch.is_dir():
        print(f"regrade: error: scratch {scratch} is not a directory", file=sys.stderr)
        return 2
    if (ROOT / "evals") in (scratch, *scratch.parents) or (ROOT / "data") in (scratch, *scratch.parents):
        print("regrade: error: scratch must not be under evals/ or data/", file=sys.stderr)
        return 2
    old_src = args.old_src.resolve() if args.old_src else None

    total_cases = total_pub = total_old = 0
    runs = discover(args.only)
    for kind, name, directory, cases in runs:
        published = load(directory / "summary.json")
        run_dir = directory if kind == "results" else rebuild_report(name, scratch)
        new = load(grade(run_dir, cases, scratch / "new" / name, None))
        old = load(grade(run_dir, cases, scratch / "old" / name, old_src)) if old_src else None

        pub_n, pub_cases, pub_block = compare(published, new)
        old_n: int | str = "n/a"
        old_cases: list = []
        old_block = False
        if old is not None:
            old_n, old_cases, old_block = compare(new, old)
        total_cases += len(case_flags(published))
        total_pub += pub_n
        if isinstance(old_n, int):
            total_old += old_n

        print(f"regrade: {name}: cases={len(case_flags(published))} published_diff={pub_n} old_diff={old_n}")
        new_flags, old_flags = case_flags(new), case_flags(old) if old else {}
        for case_id, pub_flags, nw in pub_cases:
            old_value = old_flags.get(case_id, "absent") if old else "n/a"
            print(f"    {case_id} published={pub_flags} new={nw} old={old_value}")
        if pub_block:
            print(f"    schema_validity published={published.get('schema_validity')} new={new.get('schema_validity')}")
        for case_id, nw, ol in old_cases:
            if case_id not in {c for c, _, _ in pub_cases}:
                print(f"    {case_id} new={new_flags.get(case_id, 'absent')} old={ol} (old differs from new)")
        if old_block:
            print(f"    schema_validity new={new.get('schema_validity')} old={old.get('schema_validity') if old else None}")

    old_total: int | str = total_old if old_src else "n/a"
    print(f"regrade: runs={len(runs)} cases={total_cases} published_diff={total_pub} old_diff={old_total}")
    return 1 if total_pub or total_old else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except HarnessError as exc:
        print(f"regrade: error: {exc}", file=sys.stderr)
        sys.exit(2)
