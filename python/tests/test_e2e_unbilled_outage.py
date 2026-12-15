"""E2E: an unbilled outage costs US$0 over HTTP; a may-be-billed one stops on the cap.

Starts the real ASP.NET composition (``dotnet/tests/Carimbo.ScriptedHost``) with a scripted
``ILlmGateway`` whose failure carries per-attempt billing evidence (``failure.http_attempts``) and
drives it with the documented ``carimbo-evals run``, as a subprocess, with a US$0.10 cap and a
US$0.05 reserve.

* Every attempt of every case was never sent: each case is an ``infrastructure_failure`` with
  ``incurred_cost_usd`` ``"0.00000000"``, nothing is spent or assumed and the run does not stop
  on the cap.
* One attempt never sent and one that may have been sent: the cost is unknown, each case is charged
  the reserve, and exactly two cases are dispatched before the run stops on ``cost_cap``
  (D-01, D-03, D-06).

Nothing here calls a provider; the scripted host needs only an ephemeral eval key.
"""

from __future__ import annotations

import hashlib
import json
import os
import secrets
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

pytestmark = pytest.mark.e2e

REPO_ROOT = Path(__file__).resolve().parents[2]
CASES_DIR = REPO_ROOT / "data" / "skeleton"
STARTUP_TIMEOUT_S = 180.0
CASE_IDS = ("case-001", "case-002", "case-003")
EXIT_COST_CAP = 3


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


@pytest.fixture(scope="module")
def work_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return tmp_path_factory.mktemp("unbilled-outage")


@pytest.fixture(scope="module")
def host(work_dir: Path) -> Iterator[tuple[str, str, Path]]:
    """The scripted Api with the response cache off, so no run reads another run's answers.

    The host reads each script per call, so the tests rewrite the responses directory between runs.
    """
    if shutil.which("dotnet") is None:
        pytest.fail(
            "dotnet is not on PATH; run this test inside `nix shell nixpkgs#dotnet-sdk_10 -c ...`"
        )
    responses = work_dir / "responses"
    responses.mkdir()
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
            yield base_url, api_key, responses
        finally:
            _stop(process)


def _evals(*args: str, api_key: str) -> subprocess.CompletedProcess[str]:
    """Run the documented ``carimbo-evals`` console script from the repo root."""
    executable = Path(sys.executable).parent / "carimbo-evals"
    env = {
        k: v
        for k, v in os.environ.items()
        if k not in ("CARIMBO_EVAL_API_KEY", "CARIMBO_ANTHROPIC_API_KEY", "ANTHROPIC_API_KEY")
    }
    env["CARIMBO_EVAL_API_KEY"] = api_key
    return subprocess.run(
        [str(executable), *args],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def _script_outage(responses: Path, http_attempts: list[str | int]) -> None:
    """One ``<pdf sha256>.json`` per skeleton case: every call fails with this evidence."""
    script: dict[str, Any] = {"failure": {"kind": "network", "http_attempts": http_attempts}}
    for case_id in CASE_IDS:
        digest = hashlib.sha256((CASES_DIR / f"{case_id}.pdf").read_bytes()).hexdigest()
        (responses / f"{digest}.json").write_text(json.dumps(script), encoding="utf-8")


def _run(base_url: str, api_key: str, out_dir: Path) -> subprocess.CompletedProcess[str]:
    return _evals(
        "run",
        "--cases",
        str(CASES_DIR),
        "--base-url",
        base_url,
        "--out",
        str(out_dir),
        "--concurrency",
        "1",
        "--max-cost-usd",
        "0.10",
        "--reserve-usd",
        "0.05",
        api_key=api_key,
    )


def _records(run_dir: Path) -> list[dict[str, Any]]:
    lines = (run_dir / "cases.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines]


def test_an_outage_where_no_attempt_was_sent_costs_nothing_and_runs_every_case(
    work_dir: Path, host: tuple[str, str, Path]
) -> None:
    base_url, api_key, responses = host
    _script_outage(responses, ["not_sent", "not_sent", "not_sent"])
    run_dir = work_dir / "runs" / "never-sent"

    run = _run(base_url, api_key, run_dir)

    assert run.returncode == 0, f"{run.stdout}\n{run.stderr}"
    run_json = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    assert run_json["stopped_reason"] is None
    # Exact decimals: the wire carries a string and the run total parses to Decimal zero.
    assert Decimal(run_json["spent_usd"]) == 0
    assert Decimal(run_json["assumed_usd"]) == 0
    records = _records(run_dir)
    assert sorted(r["case_id"] for r in records) == list(CASE_IDS)
    for record in records:
        response = record["response"]
        assert response["outcome"]["status"] == "infrastructure_failure"
        assert response["incurred_cost_usd"] == "0.00000000"
        for attempt in response["attempts"]:
            assert attempt["incurred_cost_usd"] == "0.00000000"


def test_an_outage_that_may_have_been_billed_still_stops_on_the_cost_cap(
    work_dir: Path, host: tuple[str, str, Path]
) -> None:
    base_url, api_key, responses = host
    _script_outage(responses, ["not_sent", "maybe_sent"])
    run_dir = work_dir / "runs" / "maybe-sent"

    run = _run(base_url, api_key, run_dir)

    assert run.returncode == EXIT_COST_CAP, f"{run.stdout}\n{run.stderr}"
    run_json = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    assert run_json["stopped_reason"] == "cost_cap"
    # spent + assumed + reserve may equal the cap, so exactly two cases are dispatched.
    records = _records(run_dir)
    assert len(records) == 2
    for record in records:
        response = record["response"]
        assert response["outcome"]["status"] == "infrastructure_failure"
        assert response["incurred_cost_usd"] is None
    assert Decimal(run_json["spent_usd"]) == 0
    assert Decimal(run_json["assumed_usd"]) == Decimal("0.10")
    assert run_json["assumed_unknown_calls"] == 2
