"""Phase 4 WR-03 (DEBT-07): the skeleton commands do not load the twin-only packages.

``carimbo-datagen build`` and ``check`` render the skeleton cases, which need fpdf2, but not
pypdfium2, zxing-cpp or reportlab: those belong to the dataset's image-only twins, which
``dataset-build`` and ``dataset-check`` import inside their own bodies. Each test runs a fresh
interpreter, because an in-process check would see whatever earlier tests already imported.

The check does not ask about numpy or Pillow: fpdf2, which renders the DANFE itself, loads both, so
no command avoids them (D-02).
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SKELETON = ROOT / "data" / "skeleton"
TWIN_ONLY = ("pypdfium2", "zxingcpp", "reportlab")

_COMMAND_PROGRAM = """
import json
import sys

from typer.testing import CliRunner

from carimbo_datagen import cli

result = CliRunner().invoke(cli.app, sys.argv[1:])
print(json.dumps({"exit_code": result.exit_code, "modules": sorted(sys.modules)}))
"""

_POSITIVE_CONTROL_PROGRAM = """
import json
import sys

import carimbo_datagen.dataset

print(json.dumps(sorted(sys.modules)))
"""


def _twin_only_loaded(modules: list[str]) -> list[str]:
    """The twin-only packages among the loaded modules, by top-level name, sorted."""
    return sorted({name.split(".")[0] for name in modules} & set(TWIN_ONLY))


def _run(program: str, *argv: str) -> str:
    completed = subprocess.run(
        [sys.executable, "-c", program, *argv],
        capture_output=True,
        text=True,
        check=True,
        cwd=ROOT,
    )
    return completed.stdout.strip().splitlines()[-1]


@pytest.mark.parametrize("command", ["check", "build"])
def test_a_skeleton_command_loads_no_twin_only_package(command: str, tmp_path: Path) -> None:
    argv = (
        ["check", "--dir", str(SKELETON)]
        if command == "check"
        else ["build", "--out", str(tmp_path / "skeleton")]
    )
    report = json.loads(_run(_COMMAND_PROGRAM, *argv))
    assert report["exit_code"] == 0, "skeleton drift or a generation error, see just datagen-check"
    assert _twin_only_loaded(report["modules"]) == []


def test_importing_the_dataset_module_loads_every_twin_only_package() -> None:
    """The positive control: it proves the probe above can see these packages when they load."""
    modules = json.loads(_run(_POSITIVE_CONTROL_PROGRAM))
    assert _twin_only_loaded(modules) == sorted(TWIN_ONLY)
