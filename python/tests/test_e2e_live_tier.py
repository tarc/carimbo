"""E2E: the live tier's own run arguments stop at their budget, against a scripted model (D-57).

``just live-ci`` runs the 20 CI-subset dev cases with a cap of at most US$0.25 and an explicit
per-model reserve. Nothing here calls a provider: the scripted host answers every case with the
ground truth and a usage that prices each case at about US$0.10 on claude-haiku-5-5, so the runner
must stop at the cap with exit 3 well before the 20th case. The arguments are read from the body of
the ``_live-ci-run`` recipe, so this proof and the recipe cannot drift apart.
"""

from __future__ import annotations

import json
import os
import re
import secrets
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import time
from collections.abc import Iterator
from decimal import Decimal
from pathlib import Path
from typing import Any

import httpx2
import pytest

from carimbo_evals.grader import load_ground_truth
from carimbo_evals.runner import read_ci_subset

pytestmark = pytest.mark.e2e

REPO_ROOT = Path(__file__).resolve().parents[2]
CASES_DIR = REPO_ROOT / "data" / "dataset"
STARTUP_TIMEOUT_S = 180.0
# 200,000 output tokens at US$0.50 per MTok is US$0.10 on claude-haiku-5-5 (pricing.json).
SCRIPTED_OUTPUT_TOKENS = 200_000
HAIKU = "claude-haiku-5-5"


def _recipe_body(name: str) -> str:
    """The indented body of the justfile recipe ``name`` (header excluded)."""
    lines = (REPO_ROOT / "justfile").read_text(encoding="utf-8").splitlines()
    start = next(i for i, line in enumerate(lines) if re.match(rf"^{re.escape(name)}\b.*:$", line))
    body: list[str] = []
    for line in lines[start + 1 :]:
        if line and not line[0].isspace():
            break
        body.append(line)
    return "\n".join(body)


def _live_run_arguments(run_dir: Path) -> list[str]:
    """The arguments of ``carimbo-evals run`` in ``_live-ci-run`` for the Haiku default.

    The shell variables are replaced by the values the recipe itself gives them for Haiku: the
    effort and reserve literals of its case statement and the default cap of ``live-ci``.
    """
    body = _recipe_body("_live-ci-run")
    invocation = re.search(
        r"carimbo-evals run (?P<args>.*?)\|\| run_rc=\$\?", body, flags=re.DOTALL
    )
    assert invocation, "_live-ci-run has no carimbo-evals run invocation"
    literals = re.search(
        rf"{HAIKU}\) effort=(?P<effort>[a-z]+); reserve=(?P<reserve>[0-9.]+) ;;", body
    )
    assert literals, "_live-ci-run has no effort and reserve literals for claude-haiku-5-5"
    cap = re.search(r"LIVE_MAX_COST_USD:-(?P<cap>[0-9.]+)\}", _recipe_body("live-ci"))
    assert cap, "live-ci has no default cap"
    values = {
        "${model}": HAIKU,
        "${effort}": literals["effort"],
        "${reserve}": literals["reserve"],
        "${cap}": cap["cap"],
        "${run_dir}": str(run_dir),
    }
    tokens = shlex.split(invocation["args"].replace("\\\n", " "))
    return [values.get(token, token) for token in tokens]


def _option(arguments: list[str], flag: str) -> str:
    return arguments[arguments.index(flag) + 1]


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _tail(path: Path, lines: int = 40) -> str:
    if not path.exists():
        return "<no output>"
    return "\n".join(path.read_text(encoding="utf-8", errors="replace").splitlines()[-lines:])


def _stop(process: subprocess.Popen[bytes]) -> None:
    if process.poll() is not None:
        return
    try:
        os.killpg(process.pid, signal.SIGTERM)
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        process.wait()
    except ProcessLookupError:
        pass


def _scripted_answers(responses: Path) -> None:
    """One ``<pdf sha256>.json`` per manifest case: the ground truth, priced at about US$0.10."""
    manifest = json.loads((CASES_DIR / "manifest.json").read_text(encoding="utf-8"))
    for case in manifest["cases"]:
        invoice = load_ground_truth(CASES_DIR / case["xml"]).invoice
        script: dict[str, Any] = {
            "stop_reason": "end_turn",
            "text": json.dumps(invoice),
            "stop_detail": None,
            "model": HAIKU,
            "latency_ms": 1234,
            "usage": {
                "input_tokens": 1200,
                "output_tokens": SCRIPTED_OUTPUT_TOKENS,
                "cache_read_tokens": 0,
                "cache_write_5m_tokens": 0,
                "cache_write_1h_tokens": 0,
            },
        }
        (responses / f"{case['pdf_sha256']}.json").write_text(json.dumps(script), encoding="utf-8")


@pytest.fixture(scope="module")
def work_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return tmp_path_factory.mktemp("live-tier")


@pytest.fixture(scope="module")
def host(work_dir: Path) -> Iterator[tuple[str, str]]:
    """The scripted Api as ``_live-ci-run`` starts the real one: Development, response cache off."""
    if shutil.which("dotnet") is None:
        pytest.fail(
            "dotnet is not on PATH; run this test inside `nix shell nixpkgs#dotnet-sdk_10 -c ...`"
        )
    responses = work_dir / "responses"
    responses.mkdir()
    _scripted_answers(responses)
    port = _free_port()
    base_url = f"http://127.0.0.1:{port}"
    api_key = secrets.token_urlsafe(32)
    # Neither provider key variable is set: the scripted host never reads one.
    env = {
        k: v
        for k, v in os.environ.items()
        if k not in ("CARIMBO_ANTHROPIC_API_KEY", "ANTHROPIC_API_KEY")
    }
    env.update(
        {
            "ASPNETCORE_ENVIRONMENT": "Development",
            "Llm__Cache__Mode": "off",
            "CARIMBO_EVAL_API_KEY": api_key,
            "CARIMBO_SCRIPTED_RESPONSES_DIR": str(responses),
            "DOTNET_NOLOGO": "1",
            "DOTNET_CLI_TELEMETRY_OPTOUT": "1",
        }
    )
    out_path = work_dir / "host.out.log"
    err_path = work_dir / "host.err.log"
    with out_path.open("wb") as out, err_path.open("wb") as err:
        process = subprocess.Popen(
            [
                "dotnet",
                "run",
                "--project",
                "dotnet/tests/Carimbo.ScriptedHost",
                "--no-launch-profile",
                "--",
                "--urls",
                base_url,
            ],
            cwd=REPO_ROOT,
            env=env,
            stdout=out,
            stderr=err,
            start_new_session=True,
        )
        try:
            deadline = time.monotonic() + STARTUP_TIMEOUT_S
            while True:
                if process.poll() is not None:
                    pytest.fail(
                        f"ScriptedHost exited early ({process.returncode}):\n"
                        f"{_tail(err_path)}\n{_tail(out_path)}"
                    )
                try:
                    if httpx2.get(f"{base_url}/healthz", timeout=2.0).status_code == 200:
                        break
                except httpx2.TransportError:
                    pass
                if time.monotonic() > deadline:
                    pytest.fail(
                        f"ScriptedHost not healthy after {STARTUP_TIMEOUT_S}s:\n{_tail(out_path)}"
                    )
                time.sleep(0.5)
            yield base_url, api_key
        finally:
            _stop(process)


def _evals(*args: str, api_key: str | None = None) -> subprocess.CompletedProcess[str]:
    """Run the documented ``carimbo-evals`` console script from the repo root."""
    executable = Path(sys.executable).parent / "carimbo-evals"
    env = {
        k: v
        for k, v in os.environ.items()
        if k not in ("CARIMBO_EVAL_API_KEY", "CARIMBO_ANTHROPIC_API_KEY", "ANTHROPIC_API_KEY")
    }
    if api_key is not None:
        env["CARIMBO_EVAL_API_KEY"] = api_key
    return subprocess.run(
        [str(executable), *args],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def test_the_live_tier_arguments_are_the_ones_the_recipe_fixes(tmp_path: Path) -> None:
    # The proof below runs these exact arguments, so each one is pinned to its recipe value here.
    arguments = _live_run_arguments(tmp_path / "run")
    assert _option(arguments, "--split") == "dev"
    assert "--ci-subset" in arguments
    assert _option(arguments, "--cases") == "data/dataset"
    assert _option(arguments, "--cache-mode") == "off"
    assert _option(arguments, "--model") == HAIKU
    assert _option(arguments, "--effort") == "medium"
    assert _option(arguments, "--prompt-version") == "extract-003"
    assert _option(arguments, "--max-repairs") == "2"
    assert _option(arguments, "--max-tokens") == "32000"
    assert _option(arguments, "--max-cost-usd") == "0.25"
    assert Decimal("0") < Decimal(_option(arguments, "--reserve-usd")) < Decimal("0.25")
    assert "--allow-test-split" not in arguments
    assert not any("${" in argument for argument in arguments), arguments
    # The twenty cases the run selects are dev cases of the manifest's CI subset.
    assert len(read_ci_subset(CASES_DIR)) == 20


def test_the_live_tier_stops_at_its_budget_with_exit_3_and_an_incomplete_summary(
    work_dir: Path, host: tuple[str, str]
) -> None:
    base_url, api_key = host
    run_dir = work_dir / "runs" / "live-budget"
    arguments = _live_run_arguments(run_dir)
    run = _evals(
        "run",
        *arguments,
        "--base-url",
        base_url,
        "--run-id",
        "live-budget",
        api_key=api_key,
    )
    assert run.returncode == 3, f"{run.stdout}\n{run.stderr}"

    lines = (run_dir / "cases.jsonl").read_text(encoding="utf-8").splitlines()
    assert 0 < len(lines) < 20, f"{len(lines)} records were written"
    run_json = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    assert run_json["stopped_reason"] == "cost_cap"
    assert Decimal(run_json["spent_usd"]) <= Decimal("0.25") + Decimal("0.11")
    assert Decimal(run_json["spent_usd"]) >= Decimal("0.10"), "the scripted cases were not priced"

    grade = _evals("grade", "--run", str(run_dir), "--cases", str(CASES_DIR), "--resamples", "500")
    assert grade.returncode == 0, f"{grade.stdout}\n{grade.stderr}"
    summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    assert summary["incomplete"] is True
    assert summary["incomplete_detail"]["stopped_reason"] == "cost_cap"
    assert "INCOMPLETE" in (run_dir / "summary.md").read_text(encoding="utf-8")
