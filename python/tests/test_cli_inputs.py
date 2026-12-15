"""DEBT-12: the runner's inputs stay local (D-13) and its defaults work from anywhere (D-14)."""

from __future__ import annotations

from pathlib import Path

import click
import pytest
import typer.main
from typer.testing import CliRunner

from carimbo_evals import cli, grader, paths
from carimbo_evals.cli import API_KEY_ENV, app

# Plain output: on CI, Rich colours the error box and the ANSI codes split the option name.
PLAIN = {"NO_COLOR": "1", "COLUMNS": "200", "TERM": "dumb"}
BASE_URL_MESSAGE = "--base-url must be https, or http to 127.0.0.1, ::1 or localhost"
KEY_MESSAGE = f"set {API_KEY_ENV}"

# Every command that takes --base-url, with the options it needs besides it.
COMMANDS = {
    "run": ["run"],
    "replay": ["replay", "--report", "evals/reports/none"],
    "count-misses": ["count-misses", "--report", "evals/reports/none"],
    "decisions": ["decisions"],
}
REFUSED = [
    "http://example.com",
    "http://10.0.0.1:5080",
    "http://user:secret@example.com:5080",
    "ftp://127.0.0.1",
    "127.0.0.1:5080",
    "localhost:5080",
    "http://",
    "https://",
    "",
]
ACCEPTED = [
    "http://127.0.0.1:5080",
    "http://[::1]:5080",
    "http://localhost:5080",
    "http://LOCALHOST:5080",
    "https://example.com",
]


def _invoke(command: str, base_url: str, monkeypatch: pytest.MonkeyPatch) -> tuple[int, str]:
    monkeypatch.delenv(API_KEY_ENV, raising=False)
    result = CliRunner().invoke(app, [*COMMANDS[command], "--base-url", base_url], env=PLAIN)
    return result.exit_code, result.output


@pytest.mark.parametrize("command", sorted(COMMANDS))
@pytest.mark.parametrize("base_url", REFUSED)
def test_a_remote_plain_http_or_malformed_base_url_is_refused_before_the_key(
    command: str, base_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    code, output = _invoke(command, base_url, monkeypatch)
    assert code == 2, output
    assert BASE_URL_MESSAGE in output
    # The key check comes after, so it never ran; and the value, which may carry credentials, is
    # not repeated.
    assert KEY_MESSAGE not in output
    if base_url:
        assert base_url not in output
    assert "secret" not in output


@pytest.mark.parametrize("command", sorted(COMMANDS))
@pytest.mark.parametrize("base_url", ACCEPTED)
def test_a_loopback_http_or_any_https_base_url_goes_on_to_the_key_check(
    command: str, base_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    code, output = _invoke(command, base_url, monkeypatch)
    assert code == 2, output
    assert KEY_MESSAGE in output
    assert BASE_URL_MESSAGE not in output


def test_there_is_no_option_that_lifts_the_base_url_refusal() -> None:
    for command in COMMANDS:
        result = CliRunner().invoke(app, [command, "--help"], env=PLAIN)
        assert result.exit_code == 0, result.output
        assert "insecure" not in result.output.lower()
        assert "allow-remote" not in result.output.lower()


# D-14: the committed inputs resolve from the repository root, not the working directory.
CASE_DEFAULTS = {
    "run": ("cases", paths.SKELETON_DIR),
    "grade": ("cases", paths.SKELETON_DIR),
    "count-misses": ("cases", paths.DATASET_DIR),
    "decisions": ("cases", paths.DECISION_DIR),
    "grade-decisions": ("cases", paths.DECISION_DIR),
}


def _option_default(command: click.Command, name: str) -> object:
    param = next(p for p in command.params if p.name == name)
    return param.default


def test_the_committed_input_defaults_are_absolute_and_exist(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    assert paths.REPO_ROOT == Path(__file__).resolve().parents[2]
    for path in (
        paths.SCHEMA_PATH,
        paths.SKELETON_DIR,
        paths.DATASET_DIR,
        paths.DECISION_DIR,
    ):
        assert path.is_absolute()
        assert path.exists()
        assert path.is_relative_to(paths.REPO_ROOT)
    assert paths.SCHEMA_PATH.is_file()
    assert grader.DEFAULT_SCHEMA_PATH == paths.SCHEMA_PATH


def test_the_cli_defaults_come_from_paths_whatever_the_working_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    root = typer.main.get_command(app)
    assert isinstance(root, click.Group)
    for name, (option, expected) in CASE_DEFAULTS.items():
        assert Path(str(_option_default(root.commands[name], option))) == expected, name
    gate_group = root.commands["gate"]
    assert isinstance(gate_group, click.Group)
    assert Path(str(_option_default(gate_group.commands["init"], "cases"))) == paths.DATASET_DIR
    assert Path(str(_option_default(root.commands["grade"], "schema"))) == paths.SCHEMA_PATH
    # replay's cases option has no default of its own: the body picks DATASET_DIR or DECISION_DIR.
    assert _option_default(root.commands["replay"], "cases") is None


def test_the_cli_names_no_relative_committed_input_directory() -> None:
    source = Path(cli.__file__).read_text(encoding="utf-8")
    for relative in ('"data/skeleton"', '"data/dataset"', '"data/decision"'):
        assert relative not in source


def test_the_grader_has_one_schema_default() -> None:
    assert not hasattr(grader, "_REPO_SCHEMA_PATH")
    assert "_REPO_SCHEMA_PATH" not in Path(grader.__file__).read_text(encoding="utf-8")
