"""DEBT-12: the runner's inputs stay local (D-13) and its defaults work from anywhere (D-14)."""

from __future__ import annotations

import pytest
from typer.testing import CliRunner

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
