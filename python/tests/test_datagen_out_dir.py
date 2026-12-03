"""Neither datagen build deletes or unlists a file it did not write (04 WR-01, 01 WR-04).

``dataset-build --out DIR`` removes only files its previous dataset manifest listed and refuses a
directory it does not own, and ``build --case X`` merges into the existing manifest instead of
replacing it with a one-entry list.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from carimbo_datagen.cli import app as cli_app
from carimbo_datagen.spec import CASE_IDS

_RUNNER = CliRunner()
_REPO_ROOT = Path(__file__).resolve().parents[2]
_SKELETON = _REPO_ROOT / "data" / "skeleton"


def _snapshot(directory: Path) -> dict[str, bytes]:
    return {path.name: path.read_bytes() for path in sorted(directory.iterdir()) if path.is_file()}


def _manifest(directory: Path) -> dict[str, Any]:
    loaded: dict[str, Any] = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    return loaded


def _listed_cases(directory: Path) -> list[str]:
    return [entry["case_id"] for entry in _manifest(directory)["cases"]]


def _dataset_manifest(names: list[str]) -> str:
    cases = [{"case_id": name, "xml": f"{name}.xml", "pdf": f"{name}.pdf"} for name in names]
    return json.dumps({"dataset": "dataset", "cases": cases})


def test_dataset_build_refuses_a_directory_of_unowned_files(tmp_path: Path) -> None:
    (tmp_path / "x.xml").write_text("<x/>\n", encoding="utf-8")
    (tmp_path / "x.pdf").write_text("x\n", encoding="utf-8")
    before = _snapshot(tmp_path)
    result = _RUNNER.invoke(cli_app, ["dataset-build", "--out", str(tmp_path)])
    assert result.exit_code == 2
    assert _snapshot(tmp_path) == before
    assert not (tmp_path / "manifest.json").exists()


def test_dataset_build_refuses_a_copy_of_the_skeleton(tmp_path: Path) -> None:
    copy = tmp_path / "skeleton"
    shutil.copytree(_SKELETON, copy)
    before = _snapshot(copy)
    result = _RUNNER.invoke(cli_app, ["dataset-build", "--out", str(copy)])
    assert result.exit_code == 2
    assert "skeleton" in result.output
    assert _snapshot(copy) == before


def test_remove_stale_files_deletes_only_what_the_previous_manifest_listed(
    tmp_path: Path,
) -> None:
    from carimbo_datagen.dataset import _owned_files, _remove_stale_files

    names = ["a.xml", "a.pdf", "b.xml", "b.pdf", "x.xml", "x.pdf"]
    for name in names:
        (tmp_path / name).write_text(name, encoding="utf-8")
    (tmp_path / "manifest.json").write_text(_dataset_manifest(["a", "b"]), encoding="utf-8")
    previous = _owned_files(tmp_path)
    assert previous == {"a.xml", "a.pdf", "b.xml", "b.pdf"}
    _remove_stale_files(tmp_path, previous, {"a.xml", "a.pdf"})
    assert sorted(path.name for path in tmp_path.iterdir()) == [
        "a.pdf",
        "a.xml",
        "manifest.json",
        "x.pdf",
        "x.xml",
    ]


def test_owned_files_refuses_a_listed_name_that_escapes_the_directory(tmp_path: Path) -> None:
    from carimbo_datagen.dataset import _owned_files

    (tmp_path / "manifest.json").write_text(_dataset_manifest(["../escape"]), encoding="utf-8")
    with pytest.raises(ValueError, match="escape"):
        _owned_files(tmp_path)


def test_owned_files_is_empty_for_a_missing_or_empty_directory(tmp_path: Path) -> None:
    from carimbo_datagen.dataset import _owned_files

    assert _owned_files(tmp_path / "absent") == frozenset()
    assert _owned_files(tmp_path) == frozenset()


def test_build_case_keeps_every_other_manifest_entry(tmp_path: Path) -> None:
    built = _RUNNER.invoke(cli_app, ["build", "--out", str(tmp_path)])
    assert built.exit_code == 0, built.output
    rebuilt = _RUNNER.invoke(cli_app, ["build", "--out", str(tmp_path), "--case", "case-002"])
    assert rebuilt.exit_code == 0, rebuilt.output
    assert _listed_cases(tmp_path) == list(CASE_IDS)
    checked = _RUNNER.invoke(cli_app, ["check", "--dir", str(tmp_path)])
    assert checked.exit_code == 0, checked.output


def test_build_case_refuses_a_manifest_with_another_header(tmp_path: Path) -> None:
    built = _RUNNER.invoke(cli_app, ["build", "--out", str(tmp_path)])
    assert built.exit_code == 0, built.output
    manifest = _manifest(tmp_path)
    manifest["master_seed"] = manifest["master_seed"] + 1
    (tmp_path / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    (tmp_path / "case-001.xml").unlink()
    before = _snapshot(tmp_path)
    result = _RUNNER.invoke(cli_app, ["build", "--out", str(tmp_path), "--case", "case-001"])
    assert result.exit_code == 2
    assert "master_seed" in result.output
    assert _snapshot(tmp_path) == before
    assert not (tmp_path / "case-001.xml").exists()


def test_build_case_refuses_a_copied_dataset_manifest(tmp_path: Path) -> None:
    (tmp_path / "manifest.json").write_text(_dataset_manifest(["a"]), encoding="utf-8")
    before = _snapshot(tmp_path)
    result = _RUNNER.invoke(cli_app, ["build", "--out", str(tmp_path), "--case", "case-001"])
    assert result.exit_code == 2
    assert _snapshot(tmp_path) == before


def test_build_case_into_an_empty_directory_lists_exactly_that_case(tmp_path: Path) -> None:
    result = _RUNNER.invoke(cli_app, ["build", "--out", str(tmp_path), "--case", "case-001"])
    assert result.exit_code == 0, result.output
    assert _listed_cases(tmp_path) == ["case-001"]


def test_build_validates_every_case_id_before_writing(tmp_path: Path) -> None:
    result = _RUNNER.invoke(
        cli_app, ["build", "--out", str(tmp_path), "--case", "case-001", "--case", "nope"]
    )
    assert result.exit_code == 2
    assert not (tmp_path / "case-001.xml").exists()
