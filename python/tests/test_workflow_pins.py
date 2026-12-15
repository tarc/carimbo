"""CI supply-chain guard (D-17): every action is pinned to a commit, and just is pinned.

A mutable tag such as ``@v7`` can be repointed upstream, so each ``uses:`` line in a
workflow names a full 40-hex commit SHA followed by a ``# vX.Y.Z`` comment that says which
release the commit is. ``extractions/setup-just`` installs the latest just unless
``just-version`` is given, so every such step pins the version devenv provides. Both checks
are pure functions returning a list of problems, so the negative tests can feed them a
mutated copy and prove they report it.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS_DIR = REPO_ROOT / ".github" / "workflows"

USES_LINE = re.compile(r"^(?P<indent>\s*)(?:-\s+)?uses:\s*(?P<rest>\S.*)$")
PINNED_USES = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_./-]+@[0-9a-f]{40} +# v\d+\.\d+\.\d+$")
JUST_VERSION = re.compile(r"^\s*just-version:\s*'\d+\.\d+\.\d+'\s*$")
SETUP_JUST = "extractions/setup-just@"


def unpinned_uses(text: str) -> list[str]:
    """Every ``uses:`` line whose ref is not a 40-hex commit followed by ``# vX.Y.Z``."""
    problems: list[str] = []
    for number, line in enumerate(text.splitlines(), start=1):
        match = USES_LINE.match(line)
        if match is None:
            continue
        if PINNED_USES.match(match.group("rest").rstrip()) is None:
            problems.append(f"line {number}: {line.strip()}")
    return problems


def _step_blocks(text: str) -> list[tuple[int, list[str]]]:
    """Each ``- ...`` step of a workflow as (first line number, its lines)."""
    blocks: list[tuple[int, list[str]]] = []
    current: list[str] | None = None
    start = 0
    step_indent = -1
    for number, line in enumerate(text.splitlines(), start=1):
        stripped = line.lstrip()
        indent = len(line) - len(stripped)
        if stripped.startswith("- "):
            if current is not None and indent <= step_indent:
                blocks.append((start, current))
                current = None
            if current is None:
                current, start, step_indent = [line], number, indent
                continue
        elif current is not None and stripped and indent <= step_indent:
            blocks.append((start, current))
            current = None
            continue
        if current is not None:
            current.append(line)
    if current is not None:
        blocks.append((start, current))
    return blocks


def setup_just_without_version(text: str) -> list[str]:
    """Every ``extractions/setup-just`` step whose ``with:`` lacks ``just-version: 'X.Y.Z'``."""
    problems: list[str] = []
    for start, lines in _step_blocks(text):
        if not any(SETUP_JUST in line and "uses:" in line for line in lines):
            continue
        if not any(JUST_VERSION.match(line) for line in lines):
            problems.append(f"line {start}: {lines[0].strip()}")
    return problems


def _workflow_files() -> list[Path]:
    return sorted(WORKFLOWS_DIR.glob("*.yml"))


def test_workflows_exist() -> None:
    assert _workflow_files(), "no .github/workflows/*.yml found: the pin guard would check nothing"


@pytest.mark.parametrize("path", _workflow_files(), ids=lambda p: p.name)
def test_every_action_is_pinned_to_a_commit(path: Path) -> None:
    problems = unpinned_uses(path.read_text(encoding="utf-8"))
    assert not problems, (
        f"{path.name} has actions not pinned to a 40-hex commit with a '# vX.Y.Z' comment "
        f"(D-17): {problems}; resolve the tag with git ls-remote --tags and pin the commit"
    )


@pytest.mark.parametrize("path", _workflow_files(), ids=lambda p: p.name)
def test_every_setup_just_step_pins_just(path: Path) -> None:
    problems = setup_just_without_version(path.read_text(encoding="utf-8"))
    assert not problems, (
        f"{path.name} has setup-just steps without just-version (D-17): {problems}; add "
        "'with: just-version: '1.58.0'' so CI runs the devenv just"
    )


SHA = "3d3c42e5aac5ba805825da76410c181273ba90b1"


def _steps(*lines: str) -> str:
    return "jobs:\n  a:\n    steps:\n" + "\n".join(f"      {line}" for line in lines) + "\n"


def test_floating_major_tag_is_flagged() -> None:
    assert unpinned_uses(_steps("- uses: actions/checkout@v7")) != []


def test_39_hex_ref_is_flagged() -> None:
    assert unpinned_uses(_steps(f"- uses: actions/checkout@{SHA[:39]} # v7.0.1")) != []


def test_41_hex_ref_is_flagged() -> None:
    assert unpinned_uses(_steps(f"- uses: actions/checkout@{SHA}0 # v7.0.1")) != []


def test_commit_without_version_comment_is_flagged() -> None:
    assert unpinned_uses(_steps(f"- uses: actions/checkout@{SHA}")) != []


def test_commit_with_loose_version_comment_is_flagged() -> None:
    assert unpinned_uses(_steps(f"- uses: actions/checkout@{SHA} # v7")) != []


def test_commit_with_version_comment_passes() -> None:
    assert unpinned_uses(_steps(f"- uses: actions/checkout@{SHA} # v7.0.1")) == []


def test_setup_just_without_with_block_is_flagged() -> None:
    text = _steps(
        f"- uses: extractions/setup-just@{SHA} # v4.0.0",
        "- run: just py-check",
    )
    assert len(setup_just_without_version(text)) == 1


def test_setup_just_with_other_input_only_is_flagged() -> None:
    text = _steps(
        f"- uses: extractions/setup-just@{SHA} # v4.0.0",
        "  with:",
        "    github-token: x",
        "- run: just py-check",
    )
    assert len(setup_just_without_version(text)) == 1


def test_setup_just_with_version_passes() -> None:
    text = _steps(
        f"- uses: extractions/setup-just@{SHA} # v4.0.0",
        "  with:",
        "    just-version: '1.58.0'",
        "- run: just py-check",
    )
    assert setup_just_without_version(text) == []


def test_just_version_of_a_neighbour_step_does_not_count() -> None:
    text = _steps(
        f"- uses: extractions/setup-just@{SHA} # v4.0.0",
        f"- uses: other/action@{SHA} # v1.0.0",
        "  with:",
        "    just-version: '1.58.0'",
    )
    assert len(setup_just_without_version(text)) == 1


def test_unfloated_just_version_is_flagged() -> None:
    text = _steps(
        f"- uses: extractions/setup-just@{SHA} # v4.0.0",
        "  with:",
        "    just-version: '1'",
    )
    assert len(setup_just_without_version(text)) == 1
