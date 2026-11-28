"""Results tables rendered from committed summaries, and the prose-figure check (D-20, D-22).

Stub for the RED step of plan 06-04 task 1: the real renderer replaces it in the next commit.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]

FORMATS: dict[str, Callable[[Any], str]] = {}


def render_block(kind: str, args: dict[str, str], repo_root: Path = REPO_ROOT) -> str:
    return ""


def rewrite(text: str, repo_root: Path = REPO_ROOT) -> str:
    return text


def block_problems(text: str, repo_root: Path = REPO_ROOT) -> list[str]:
    return []
