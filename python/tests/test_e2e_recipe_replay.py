"""E2E: the read_only modes of ``just skeleton``, ``just dev-split`` and ``just decisions``.

They need no key (CONTEXT D-12, user decision 2026-11-13): replay never needs or reaches a provider
key. These tests run the recipes themselves, as a reviewer would, with both key variables set to
strings that are not keys and the provider base URL pointed at a listener the test owns. The recipes
must replay (or miss) without that listener ever accepting a connection. Nothing is spent: no
provider is reachable.

``just skeleton`` replays a scripted recording of the three skeleton cases made on the scripted
host. ``just dev-split`` and ``just decisions`` run over an empty replay cache: every request
misses, which is exactly the case where a host holding a key would call the provider.

The tests never touch the repository's ``.cache/llm`` (plan 06-16 reads it) and delete the
``evals/runs`` directories they cause the recipes to create.
"""

from __future__ import annotations

import copy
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

from carimbo_evals.grader import GroundTruth, load_ground_truth

pytestmark = pytest.mark.e2e

REPO_ROOT = Path(__file__).resolve().parents[2]
SKELETON_DIR = REPO_ROOT / "data" / "skeleton"
RUNS_DIR = REPO_ROOT / "evals" / "runs"
REPO_CACHE_DIR = REPO_ROOT / ".cache"
STARTUP_TIMEOUT_S = 180.0
RECIPE_TIMEOUT_S = 1500.0
SKELETON_CASES = ("case-001", "case-002", "case-003")
# Strings that are not keys: the recipes must never read them (D-12).
NOT_A_KEY = "not-a-provider-key"
GATEWAY_LINE = "model gateway: replay-only"


# --- the scripted recording (copied from test_e2e_fake.py: modules cannot import each other) --


def _invoice_json(truth: GroundTruth, total: Decimal) -> str:
    invoice = copy.deepcopy(truth.invoice)
    invoice["totals"]["invoice_total"] = format(total, ".2f")
    return json.dumps(invoice)


def _scripted(stop_reason: str, text: str) -> dict[str, Any]:
    return {
        "stop_reason": stop_reason,
        "text": text,
        "stop_detail": "scripted refusal" if stop_reason == "refusal" else None,
        "model": "scripted-model-1",
        "latency_ms": 1234,
        "usage": {
            "input_tokens": 1200,
            "output_tokens": 80,
            "cache_read_tokens": 0,
            "cache_write_5m_tokens": 300,
            "cache_write_1h_tokens": 0,
        },
    }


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


def _require(tool: str) -> None:
    if shutil.which(tool) is None:
        pytest.fail(f"{tool} is not on PATH; run this test inside `devenv shell`")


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


@pytest.fixture(scope="module")
def recorded_skeleton_cache(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The three skeleton cases recorded on the scripted host in read_write, host defaults.

    case-001 is answered correctly, case-002 with a total 1.00 too high (it exhausts the repair
    budget: three attempts), case-003 is refused: five cache entries in all.
    """
    _require("dotnet")
    work = tmp_path_factory.mktemp("recipe-replay-record")
    responses = work / "responses"
    responses.mkdir()
    truths = {
        case_id: load_ground_truth(SKELETON_DIR / f"{case_id}.xml") for case_id in SKELETON_CASES
    }
    scripts = {
        "case-001": _scripted(
            "end_turn", _invoice_json(truths["case-001"], truths["case-001"].invoice_total)
        ),
        "case-002": _scripted(
            "end_turn",
            _invoice_json(truths["case-002"], truths["case-002"].invoice_total + Decimal("1.00")),
        ),
        "case-003": _scripted("refusal", ""),
    }
    for case_id in SKELETON_CASES:
        digest = hashlib.sha256((SKELETON_DIR / f"{case_id}.pdf").read_bytes()).hexdigest()
        (responses / f"{digest}.json").write_text(json.dumps(scripts[case_id]), encoding="utf-8")

    cache_dir = work / "llm-cache"
    port = _free_port()
    base_url = f"http://127.0.0.1:{port}"
    api_key = secrets.token_urlsafe(32)
    env = {
        **os.environ,
        "ASPNETCORE_ENVIRONMENT": "Development",
        "Llm__Cache__Directory": str(cache_dir),
        "Llm__Cache__Mode": "read_write",
        "CARIMBO_EVAL_API_KEY": api_key,
        "CARIMBO_SCRIPTED_RESPONSES_DIR": str(responses),
        "DOTNET_NOLOGO": "1",
        "DOTNET_CLI_TELEMETRY_OPTOUT": "1",
    }
    out_path, err_path = work / "host.out.log", work / "host.err.log"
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
        recording = _evals(
            "run", "--cases", str(SKELETON_DIR), "--base-url", base_url,
            "--out", str(work / "runs" / "record"), "--run-id", "record",
            "--cache-mode", "read_write", api_key=api_key,
        )  # fmt: skip
        assert recording.returncode == 0, f"{recording.stdout}\n{recording.stderr}"
    finally:
        _stop(process)
    # 1 attempt for case-001, 3 for case-002 (initial + 2 repairs) and the refusal of case-003.
    assert len(list(cache_dir.glob("*.json"))) == 5
    return cache_dir


# --- the recipe runs ---------------------------------------------------------------------------


def _snapshot(root: Path) -> dict[str, tuple[int, int]]:
    """Path to (size, mtime in ns) for every file under ``root``: what a write would change."""
    if not root.exists():
        return {}
    return {
        str(path.relative_to(root)): (path.stat().st_size, path.stat().st_mtime_ns)
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


@pytest.fixture
def clean_runs() -> Iterator[list[Path]]:
    """Yield the list that collects the run directories a test created, delete them afterwards.

    Also proves the repository's ``.cache`` was neither written nor read into a new file.
    """
    existing = {path.name for path in RUNS_DIR.iterdir()} if RUNS_DIR.exists() else set()
    cache_before = _snapshot(REPO_CACHE_DIR)
    created: list[Path] = []
    try:
        yield created
    finally:
        if RUNS_DIR.exists():
            for path in RUNS_DIR.iterdir():
                if path.name not in existing:
                    created.append(path)
        for path in created:
            shutil.rmtree(path, ignore_errors=True)
    assert _snapshot(REPO_CACHE_DIR) == cache_before, "the repository's .cache was changed"


@pytest.fixture
def provider_listener() -> Iterator[socket.socket]:
    """A stand-in for the provider: a recipe that reached it would leave a connection pending."""
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listener.bind(("127.0.0.1", 0))
    listener.listen(16)
    listener.setblocking(False)
    try:
        yield listener
    finally:
        listener.close()


def _accepted_connections(listener: socket.socket) -> int:
    count = 0
    while True:
        try:
            connection, _ = listener.accept()
        except BlockingIOError:
            return count
        connection.close()
        count += 1


def _run_recipe(
    args: list[str], replay_cache: Path, listener: socket.socket
) -> subprocess.CompletedProcess[str]:
    """``just <args>`` from the repo root with a key present, the provider URL on the listener."""
    _require("just")
    port = listener.getsockname()[1]
    env = {
        **{k: v for k, v in os.environ.items() if k != "CARIMBO_EVAL_API_KEY"},
        "CARIMBO_ANTHROPIC_API_KEY": NOT_A_KEY,
        "ANTHROPIC_API_KEY": NOT_A_KEY,
        "Llm__Anthropic__BaseUrl": f"http://127.0.0.1:{port}",
        "CARIMBO_REPLAY_CACHE_DIR": str(replay_cache),
        "DOTNET_NOLOGO": "1",
        "DOTNET_CLI_TELEMETRY_OPTOUT": "1",
    }
    return subprocess.run(
        ["just", *args],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=RECIPE_TIMEOUT_S,
    )


def _new_run_dir(created: list[Path], prefix: str, before: set[str]) -> Path:
    """The one run directory a recipe made; registered for deletion before it is inspected."""
    now = {path.name for path in RUNS_DIR.iterdir()} if RUNS_DIR.exists() else set()
    fresh = sorted(name for name in now - before if name.startswith(prefix))
    created.extend(RUNS_DIR / name for name in fresh)
    assert len(fresh) == 1, f"expected one new {prefix}* run directory, found {fresh}"
    return RUNS_DIR / fresh[0]


def _run_names() -> set[str]:
    return {path.name for path in RUNS_DIR.iterdir()} if RUNS_DIR.exists() else set()


def _records(run_dir: Path) -> dict[str, dict[str, Any]]:
    lines = (run_dir / "cases.jsonl").read_text(encoding="utf-8").splitlines()
    return {r["case_id"]: r for r in map(json.loads, lines)}


def _run_json(run_dir: Path) -> dict[str, Any]:
    return json.loads((run_dir / "run.json").read_text(encoding="utf-8"))


def _assert_every_case_missed(records: dict[str, dict[str, Any]]) -> None:
    for case_id, record in records.items():
        outcome = record["response"]["outcome"]
        assert outcome["status"] == "infrastructure_failure", case_id
        assert outcome["failure"]["kind"] == "cache_miss", case_id
        assert outcome.get("decision") is None, case_id


# --- just skeleton 1.00 2 read_only ------------------------------------------------------------


def test_skeleton_read_only_replays_a_scripted_recording_with_a_key_present_and_no_connection(
    recorded_skeleton_cache: Path, provider_listener: socket.socket, clean_runs: list[Path]
) -> None:
    before = _run_names()
    done = _run_recipe(
        ["skeleton", "1.00", "2", "read_only"], recorded_skeleton_cache, provider_listener
    )
    run_dir = _new_run_dir(clean_runs, "skeleton-", before)

    assert done.returncode == 0, f"{done.stdout}\n{done.stderr}"
    assert GATEWAY_LINE in done.stdout
    assert NOT_A_KEY not in done.stdout + done.stderr
    records = _records(run_dir)
    assert set(records) == set(SKELETON_CASES)
    answered = 0
    for case_id, record in records.items():
        for attempt in record["response"]["attempts"]:
            if attempt["cache"] is None:
                continue
            answered += 1
            assert attempt["cache"]["status"] == "hit", case_id
            assert attempt["http_attempts"] == 0, case_id
    assert answered == 5
    assert Decimal(_run_json(run_dir)["spent_usd"]) == 0
    assert (run_dir / "summary.json").is_file()
    assert _accepted_connections(provider_listener) == 0


def test_skeleton_read_only_over_an_empty_cache_misses_every_case_and_reaches_no_provider(
    tmp_path: Path, provider_listener: socket.socket, clean_runs: list[Path]
) -> None:
    empty = tmp_path / "empty-cache"
    empty.mkdir()
    before = _run_names()
    done = _run_recipe(["skeleton", "1.00", "2", "read_only"], empty, provider_listener)
    run_dir = _new_run_dir(clean_runs, "skeleton-", before)

    assert done.returncode == 0, f"{done.stdout}\n{done.stderr}"
    assert GATEWAY_LINE in done.stdout
    records = _records(run_dir)
    assert set(records) == set(SKELETON_CASES)
    _assert_every_case_missed(records)
    assert Decimal(_run_json(run_dir)["spent_usd"]) == 0
    assert list(empty.iterdir()) == []
    assert _accepted_connections(provider_listener) == 0


def test_skeleton_read_only_with_a_missing_replay_directory_stops_the_api_naming_the_setting(
    tmp_path: Path, provider_listener: socket.socket, clean_runs: list[Path]
) -> None:
    missing = tmp_path / "no-such-cache"
    before = _run_names()
    done = _run_recipe(["skeleton", "1.00", "2", "read_only"], missing, provider_listener)
    created = _run_names() - before
    clean_runs.extend(RUNS_DIR / name for name in created)

    assert done.returncode != 0, f"{done.stdout}\n{done.stderr}"
    assert "Llm:Cache:Directory" in done.stderr
    assert not missing.exists()
    assert created == set()
    assert _accepted_connections(provider_listener) == 0


# --- just dev-split 2.50 read_only --------------------------------------------------------------


def test_dev_split_read_only_over_an_empty_cache_misses_all_54_cases_and_reaches_no_provider(
    tmp_path: Path, provider_listener: socket.socket, clean_runs: list[Path]
) -> None:
    empty = tmp_path / "empty-cache"
    empty.mkdir()
    before = _run_names()
    done = _run_recipe(["dev-split", "2.50", "read_only"], empty, provider_listener)
    run_dir = _new_run_dir(clean_runs, "dev-split-", before)

    assert done.returncode == 0, f"{done.stdout}\n{done.stderr}"
    assert GATEWAY_LINE in done.stdout
    assert NOT_A_KEY not in done.stdout + done.stderr
    records = _records(run_dir)
    assert len(records) == 54
    _assert_every_case_missed(records)
    assert Decimal(_run_json(run_dir)["spent_usd"]) == 0
    assert list(empty.iterdir()) == []
    assert _accepted_connections(provider_listener) == 0


# --- just decisions 1.00 read_only --------------------------------------------------------------


def test_decisions_read_only_over_an_empty_cache_misses_every_case_and_reaches_no_provider(
    tmp_path: Path, provider_listener: socket.socket, clean_runs: list[Path]
) -> None:
    empty = tmp_path / "empty-cache"
    empty.mkdir()
    before = _run_names()
    done = _run_recipe(["decisions", "1.00", "read_only"], empty, provider_listener)
    run_dir = _new_run_dir(clean_runs, "decisions-", before)

    assert done.returncode == 0, f"{done.stdout}\n{done.stderr}"
    assert GATEWAY_LINE in done.stdout
    assert NOT_A_KEY not in done.stdout + done.stderr
    records = _records(run_dir)
    assert len(records) == 8
    _assert_every_case_missed(records)
    assert Decimal(_run_json(run_dir)["spent_usd"]) == 0
    assert list(empty.iterdir()) == []
    assert _accepted_connections(provider_listener) == 0
