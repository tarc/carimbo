"""E2E: record a scripted decision run, publish it, replay it keyless on the real Api (D-06, D-65).

The recording runs on the scripted host (``dotnet/tests/Carimbo.ScriptedHost``, no provider
reachable) behind the real Tools host, over the eight committed decision cases; dc-004 is answered
``approve`` so the recipient guard overrides it. ``publish`` copies the graded run and the cache
entries its model steps used into temporary reports and fixtures roots. The real ``Carimbo.Api``
then starts in replay mode over those fixtures with a provider-key variable set to a non-key string
and the same Tools host behind it, and ``replay --report`` must reproduce the published decision
projection. Nothing is spent: no provider is reachable from here.
"""

from __future__ import annotations

import csv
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
from contextlib import contextmanager
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any

import httpx2
import pytest

from carimbo_evals.publish import DECISION_SCORES_COLUMNS

pytestmark = pytest.mark.e2e

REPO_ROOT = Path(__file__).resolve().parents[2]
DECISION_DIR = REPO_ROOT / "data" / "decision"
STARTUP_TIMEOUT_S = 180.0
NAME = "scripted-decisions"
MODEL = "claude-haiku-5-5"
CASE_IDS = tuple(f"dc-00{n}" for n in range(1, 9))
RECIPIENT_CASE = "dc-004"
# A string that is not a key. The replay Api must never read it (D-12).
NOT_A_KEY = "not-a-provider-key"
PROVIDER_KEY_VARIABLES = ("CARIMBO_ANTHROPIC_API_KEY", "ANTHROPIC_API_KEY")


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


def _environment(extra: dict[str, str]) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k not in PROVIDER_KEY_VARIABLES}
    env.update(
        {
            "ASPNETCORE_ENVIRONMENT": "Development",
            "DOTNET_NOLOGO": "1",
            "DOTNET_CLI_TELEMETRY_OPTOUT": "1",
            **extra,
        }
    )
    return env


@contextmanager
def _dotnet_host(project: str, base_url: str, env: dict[str, str], log_dir: Path) -> Iterator[Path]:
    """Run ``dotnet run --project <project>`` on ``base_url`` until /healthz answers."""
    if shutil.which("dotnet") is None:
        pytest.fail(
            "dotnet is not on PATH; run this test inside `nix shell nixpkgs#dotnet-sdk_10 -c ...`"
        )
    name = Path(project).name
    log_dir.mkdir(parents=True, exist_ok=True)
    out_path = log_dir / f"{name}.out.log"
    err_path = log_dir / f"{name}.err.log"
    with out_path.open("wb") as out, err_path.open("wb") as err:
        process = subprocess.Popen(
            [
                "dotnet",
                "run",
                "--project",
                project,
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
                        f"{name} exited early ({process.returncode}):\n"
                        f"{_tail(err_path)}\n{_tail(out_path)}"
                    )
                try:
                    if httpx2.get(f"{base_url}/healthz", timeout=2.0).status_code == 200:
                        break
                except httpx2.TransportError:
                    pass
                if time.monotonic() > deadline:
                    pytest.fail(
                        f"{name} not healthy after {STARTUP_TIMEOUT_S}s:\n{_tail(out_path)}"
                    )
                time.sleep(0.5)
            yield out_path
        finally:
            _stop(process)


def _evals(*args: str, api_key: str | None = None) -> subprocess.CompletedProcess[str]:
    """Run the documented ``carimbo-evals`` console script from the repo root."""
    executable = Path(sys.executable).parent / "carimbo-evals"
    env = {
        k: v
        for k, v in os.environ.items()
        if k not in ("CARIMBO_EVAL_API_KEY", *PROVIDER_KEY_VARIABLES)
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


# --- scripted model answers ---------------------------------------------------------------------


def _expected() -> dict[str, dict[str, Any]]:
    document = json.loads((DECISION_DIR / "expected.json").read_text(encoding="utf-8"))
    return {entry["case_id"]: entry for entry in document["cases"]}


def _buyer_cnpj() -> str:
    policy = json.loads((DECISION_DIR / "policy.json").read_text(encoding="utf-8"))
    return str(policy["buyer_cnpj"])


def _usage(input_tokens: int, output_tokens: int) -> dict[str, int]:
    return {
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cache_read_tokens": 0,
        "cache_write_5m_tokens": 0,
        "cache_write_1h_tokens": 0,
    }


def _read_case_step(case_id: str) -> dict[str, Any]:
    """The tool_use turn that reads the whole case: status, invoice, findings and the policy."""
    calls = [
        ("get_extraction_status", {"case_id": case_id}),
        ("get_invoice", {"case_id": case_id}),
        ("get_validator_findings", {"case_id": case_id}),
        ("get_policy", {}),
    ]
    return {
        "stop_reason": "tool_use",
        "text": "",
        "tool_calls": [
            {"id": f"toolu_{case_id.replace('-', '')}_0_{index}", "name": name, "input": arguments}
            for index, (name, arguments) in enumerate(calls)
        ],
        "model": "scripted-model-1",
        "latency_ms": 700,
        "usage": _usage(1500, 120),
    }


def _answer_step(outcome: str, cause: str) -> dict[str, Any]:
    decision = {
        "evidence": [{"source": "get_policy", "ref": "buyer_cnpj", "value": _buyer_cnpj()}],
        "reason": f"Scripted {outcome} ({cause}).",
        "outcome": outcome,
        "cause": cause,
    }
    return {
        "stop_reason": "end_turn",
        "text": json.dumps(decision),
        "model": "scripted-model-1",
        "latency_ms": 500,
        "usage": _usage(1900, 90),
    }


def _write_scripts(directory: Path) -> None:
    """Each case reads the case, then answers its label; dc-004 answers approve instead."""
    target = directory / "decisions"
    target.mkdir(parents=True, exist_ok=True)
    for case_id, entry in _expected().items():
        if case_id == RECIPIENT_CASE:
            answer = _answer_step("approve", "none")
        else:
            answer = _answer_step(entry["decision"], entry["cause"])
        steps = [_read_case_step(case_id), answer]
        (target / f"{case_id}.json").write_text(json.dumps({"steps": steps}), encoding="utf-8")


# --- the recording, the publication and the replay host ------------------------------------------


@dataclass(frozen=True)
class Published:
    """What the recording produced: the graded run and the outcome of ``publish``."""

    run_dir: Path
    reports_root: Path
    fixtures_root: Path
    publish: subprocess.CompletedProcess[str]

    @property
    def report(self) -> Path:
        return self.reports_root / NAME

    @property
    def fixtures(self) -> Path:
        return self.fixtures_root / NAME


@pytest.fixture(scope="module")
def work_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return tmp_path_factory.mktemp("decision-replay-e2e")


@pytest.fixture(scope="module")
def tools_mcp_url(work_dir: Path) -> Iterator[str]:
    """One Tools host for the module: read-only, stateless, serving the committed decision cases."""
    base_url = f"http://127.0.0.1:{_free_port()}"
    env = _environment({"Tools__CasesDirectory": str(DECISION_DIR)})
    with _dotnet_host("dotnet/src/Carimbo.Tools", base_url, env, work_dir / "tools-host"):
        yield f"{base_url}/mcp"


@pytest.fixture(scope="module")
def scripted_host(work_dir: Path, tools_mcp_url: str) -> Iterator[tuple[str, str]]:
    """The scripted host (a live host as far as ``/eval/mode`` goes), recording into the cache."""
    responses = work_dir / "responses"
    responses.mkdir()
    _write_scripts(responses)
    base_url = f"http://127.0.0.1:{_free_port()}"
    api_key = secrets.token_urlsafe(32)
    env = _environment(
        {
            "Llm__Cache__Directory": str(work_dir / "llm-cache"),
            "Llm__Cache__Mode": "read_write",
            "CARIMBO_EVAL_API_KEY": api_key,
            "CARIMBO_SCRIPTED_RESPONSES_DIR": str(responses),
            "Agent__ToolsUrl": tools_mcp_url,
        }
    )
    with _dotnet_host("dotnet/tests/Carimbo.ScriptedHost", base_url, env, work_dir / "scripted"):
        yield base_url, api_key


@pytest.fixture(scope="module")
def published(work_dir: Path, scripted_host: tuple[str, str]) -> Published:
    """Record the eight cases on the scripted host, grade them, publish into temporary roots."""
    base_url, api_key = scripted_host
    run_dir = work_dir / "runs" / "record"
    run = _evals(
        "decisions", "--cases", str(DECISION_DIR), "--base-url", base_url,
        "--out", str(run_dir), "--run-id", "record", "--model", MODEL,
        "--cache-mode", "read_write",
        api_key=api_key,
    )  # fmt: skip
    assert run.returncode == 0, f"{run.stdout}\n{run.stderr}"
    grade = _evals("grade-decisions", "--run", str(run_dir), "--cases", str(DECISION_DIR))
    assert grade.returncode == 0, f"{grade.stdout}\n{grade.stderr}"
    reports_root, fixtures_root = work_dir / "reports", work_dir / "fixtures"
    publish = _evals(
        "publish", "--run", str(run_dir), "--name", NAME,
        "--cache", str(work_dir / "llm-cache"),
        "--reports-root", str(reports_root), "--fixtures-root", str(fixtures_root),
    )  # fmt: skip
    return Published(run_dir, reports_root, fixtures_root, publish)


@pytest.fixture(scope="module")
def replay_api(
    work_dir: Path, published: Published, tools_mcp_url: str
) -> Iterator[tuple[str, str, Path]]:
    """The real Api in replay mode over the published fixtures, with a provider-key variable set."""
    assert published.publish.returncode == 0, published.publish.stderr
    base_url = f"http://127.0.0.1:{_free_port()}"
    api_key = secrets.token_urlsafe(32)
    env = _environment(
        {
            "Llm__Replay": "true",
            "Llm__Cache__Directory": str(published.fixtures),
            "CARIMBO_EVAL_API_KEY": api_key,
            "Agent__ToolsUrl": tools_mcp_url,
        }
    )
    env.pop("CARIMBO_SCRIPTED_RESPONSES_DIR", None)
    env["CARIMBO_ANTHROPIC_API_KEY"] = NOT_A_KEY
    with _dotnet_host("dotnet/src/Carimbo.Api", base_url, env, work_dir / "replay-api") as log:
        yield base_url, api_key, log


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _records(run_dir: Path) -> dict[str, dict[str, Any]]:
    lines = (run_dir / "cases.jsonl").read_text(encoding="utf-8").splitlines()
    return {record["case_id"]: record for record in map(json.loads, lines)}


def _tree_hashes(directory: Path) -> dict[str, str]:
    return {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(directory.iterdir())
    }


def _replay(
    published: Published, base_url: str, api_key: str, out: Path
) -> subprocess.CompletedProcess[str]:
    """``replay --report`` with neither ``--cases`` nor ``--fixtures``: the decision defaults."""
    return _evals(
        "replay", "--report", str(published.report), "--fixtures", str(published.fixtures),
        "--base-url", base_url, "--out", str(out),
        api_key=api_key,
    )  # fmt: skip


def test_publish_writes_the_decision_report_and_the_fixtures_of_every_model_step(
    published: Published,
) -> None:
    assert published.publish.returncode == 0, (
        f"{published.publish.stdout}{published.publish.stderr}"
    )
    assert sorted(path.name for path in published.report.iterdir()) == [
        "run.json",
        "scores.csv",
        "summary.json",
        "summary.md",
    ]
    with (published.report / "scores.csv").open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        assert tuple(reader.fieldnames or ()) == DECISION_SCORES_COLUMNS
        rows = {row["case_id"]: row for row in reader}
    assert tuple(rows) == CASE_IDS
    assert rows[RECIPIENT_CASE]["decided_by"] == "recipient_guard"
    assert rows[RECIPIENT_CASE]["correct"] == "true"
    assert rows[RECIPIENT_CASE]["model_decision_correct"] == "false"
    assert rows[RECIPIENT_CASE]["recipient_guard_overridden"] == "true"

    step_keys = {
        step["cache"]["key"]
        for record in _records(published.run_dir).values()
        for step in record["response"]["steps"]
    }
    manifest = _read_json(published.fixtures / "MANIFEST.json")
    assert set(manifest["entries"]) == step_keys
    assert len(step_keys) == 16
    assert manifest["cases_without_answer"] == []
    assert not list(published.fixtures_root.rglob("cases.jsonl"))


def test_the_real_api_in_replay_mode_logs_replay_only_with_a_provider_key_variable_set(
    replay_api: tuple[str, str, Path],
) -> None:
    base_url, _, out_path = replay_api
    assert "model gateway: replay-only" in out_path.read_text(encoding="utf-8", errors="replace")
    assert httpx2.get(f"{base_url}/eval/mode", timeout=5.0).json() == {"mode": "replay"}


def test_replay_reproduces_the_published_decision_projection_keyless(
    work_dir: Path, published: Published, replay_api: tuple[str, str, Path]
) -> None:
    base_url, api_key, _ = replay_api
    before = _tree_hashes(published.fixtures)
    out = work_dir / "runs" / "replay-ok"
    replayed = _replay(published, base_url, api_key, out)
    assert replayed.returncode == 0, f"{replayed.stdout}\n{replayed.stderr}"
    assert f"replay matches {NAME}: 8 cases" in replayed.stdout

    summary = _read_json(out / "summary.json")
    assert summary["summary_version"] == "decision-summary-1"
    assert summary["config"]["models"] == [MODEL]
    assert summary["accuracy"]["correct"] == 8
    assert summary["model_accuracy"]["correct"] == 7
    assert summary["recipient_guard"] == {"checked": 3, "overridden": 1}
    graded = {case["case_id"]: case for case in summary["cases"]}
    assert graded[RECIPIENT_CASE]["decided_by"] == "recipient_guard"

    for case_id, record in _records(out).items():
        assert record["request"]["overrides"] == {"model": MODEL, "cache_mode": "read_only"}, (
            case_id
        )
        for step in record["response"]["steps"]:
            assert step["cache"]["status"] == "hit", case_id
            assert step["http_attempts"] == 0, case_id
        assert record["response"]["incurred_cost_usd"] == "0.00000000", case_id
    run = _read_json(out / "run.json")
    assert Decimal(run["spent_usd"]) == 0
    assert _tree_hashes(published.fixtures) == before


def test_replay_against_a_live_host_exits_2_naming_the_mode_before_any_case_is_sent(
    work_dir: Path, published: Published, scripted_host: tuple[str, str]
) -> None:
    base_url, api_key = scripted_host
    out = work_dir / "runs" / "replay-live"
    refused = _replay(published, base_url, api_key, out)
    assert refused.returncode == 2, f"{refused.stdout}\n{refused.stderr}"
    assert "live" in refused.stderr
    assert not out.exists()
