"""E2E: record a scripted run, publish it with its fixtures, replay it keyless on the real Api.

The recording runs on the scripted host (``dotnet/tests/Carimbo.ScriptedHost``, no provider
reachable) over the 20 cases of the dataset's CI subset: one refusal, one truncation, one answer
whose invoice total is off by 1.00, every other case answered with its ground truth. ``publish``
copies the graded run and the cache entries it used into a temporary reports root and fixtures
root. The real ``Carimbo.Api`` then starts in replay mode over those fixtures with a provider-key
variable set to a non-key string, and ``replay`` must reproduce the published score projection
(CI-04, D-11, D-12). Nothing is spent: no provider is reachable from here.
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
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any

import httpx2
import pytest

from carimbo_evals.grader import load_ground_truth

pytestmark = pytest.mark.e2e

REPO_ROOT = Path(__file__).resolve().parents[2]
CASES_DIR = REPO_ROOT / "data" / "dataset"
STARTUP_TIMEOUT_S = 180.0
MAX_COST_USD = "100"
NAME = "scripted-ci"
MODEL = "claude-haiku-5-5"
EFFORT = "medium"
# The published runs pin one output cap (D-59); it is in every cache key, so a replay re-sends it.
MAX_TOKENS = "32000"
PROMPT_VERSION = "extract-003"
REFUSED = "nfe-0011"
TRUNCATED = "nfe-0017"
WRONG_TOTAL = "nfe-0029"
# A string that is not a key. The replay Api must never read it (D-12).
NOT_A_KEY = "not-a-provider-key"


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


def _manifest() -> dict[str, Any]:
    return json.loads((CASES_DIR / "manifest.json").read_text(encoding="utf-8"))


def _subset() -> list[str]:
    return sorted(_manifest()["ci_subset"])


def _answers() -> dict[str, dict[str, Any]]:
    """The scripted reply per CI-subset case id."""
    answers: dict[str, dict[str, Any]] = {}
    for case_id in _subset():
        invoice = load_ground_truth(CASES_DIR / f"{case_id}.xml").invoice
        if case_id == REFUSED:
            answers[case_id] = _scripted("refusal", "")
        elif case_id == TRUNCATED:
            answers[case_id] = _scripted("max_tokens", "{")
        else:
            if case_id == WRONG_TOTAL:
                total = Decimal(invoice["totals"]["invoice_total"]) + Decimal("1.00")
                invoice = {
                    **invoice,
                    "totals": {**invoice["totals"], "invoice_total": f"{total:.2f}"},
                }
            answers[case_id] = _scripted("end_turn", json.dumps(invoice))
    return answers


def _start(
    command: list[str], env: dict[str, str], base_url: str, work_dir: Path, label: str
) -> tuple[subprocess.Popen[bytes], Path]:
    out_path = work_dir / f"{label}.out.log"
    err_path = work_dir / f"{label}.err.log"
    with out_path.open("wb") as out, err_path.open("wb") as err:
        process = subprocess.Popen(
            command,
            cwd=REPO_ROOT,
            env=env,
            stdout=out,
            stderr=err,
            start_new_session=True,
        )
    deadline = time.monotonic() + STARTUP_TIMEOUT_S
    while True:
        if process.poll() is not None:
            pytest.fail(
                f"{label} exited early ({process.returncode}):\n"
                f"{_tail(err_path)}\n{_tail(out_path)}"
            )
        try:
            if httpx2.get(f"{base_url}/healthz", timeout=2.0).status_code == 200:
                return process, out_path
        except httpx2.TransportError:
            pass
        if time.monotonic() > deadline:
            _stop(process)
            pytest.fail(f"{label} not healthy after {STARTUP_TIMEOUT_S}s:\n{_tail(out_path)}")
        time.sleep(0.5)


def _require_dotnet() -> None:
    if shutil.which("dotnet") is None:
        pytest.fail(
            "dotnet is not on PATH; run this test inside `nix shell nixpkgs#dotnet-sdk_10 -c ...`"
        )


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


@dataclass(frozen=True)
class Published:
    """What the recording produced: the graded run and the outcome of ``publish``."""

    run_dir: Path
    reports_root: Path
    fixtures_root: Path
    cache_dir: Path
    publish: subprocess.CompletedProcess[str]

    @property
    def report(self) -> Path:
        return self.reports_root / NAME

    @property
    def fixtures(self) -> Path:
        return self.fixtures_root / NAME


@pytest.fixture(scope="module")
def work_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return tmp_path_factory.mktemp("replay-e2e")


@pytest.fixture(scope="module")
def scripted_host(work_dir: Path) -> Iterator[tuple[str, str]]:
    """The scripted host (a live host as far as ``/eval/mode`` goes), recording into the cache."""
    _require_dotnet()
    responses = work_dir / "responses"
    responses.mkdir()
    pdf_sha = {case["case_id"]: case["pdf_sha256"] for case in _manifest()["cases"]}
    for case_id, script in _answers().items():
        (responses / f"{pdf_sha[case_id]}.json").write_text(json.dumps(script), encoding="utf-8")
    port = _free_port()
    base_url = f"http://127.0.0.1:{port}"
    api_key = secrets.token_urlsafe(32)
    env = {
        **os.environ,
        "ASPNETCORE_ENVIRONMENT": "Development",
        "Llm__Cache__Directory": str(work_dir / "llm-cache"),
        "Llm__Cache__Mode": "read_write",
        "CARIMBO_EVAL_API_KEY": api_key,
        "CARIMBO_SCRIPTED_RESPONSES_DIR": str(responses),
        "DOTNET_NOLOGO": "1",
        "DOTNET_CLI_TELEMETRY_OPTOUT": "1",
    }
    command = [
        "dotnet",
        "run",
        "--project",
        "dotnet/tests/Carimbo.ScriptedHost",
        "--no-launch-profile",
        "--",
        "--urls",
        base_url,
    ]
    process, _ = _start(command, env, base_url, work_dir, "scripted-host")
    try:
        yield base_url, api_key
    finally:
        _stop(process)


@pytest.fixture(scope="module")
def published(work_dir: Path, scripted_host: tuple[str, str]) -> Published:
    """Record the CI subset on the scripted host, grade it, publish it into temporary roots."""
    base_url, api_key = scripted_host
    run_dir = work_dir / "runs" / "record"
    run = _evals(
        "run",
        "--cases",
        str(CASES_DIR),
        "--split",
        "dev",
        "--ci-subset",
        "--base-url",
        base_url,
        "--out",
        str(run_dir),
        "--run-id",
        "record",
        "--model",
        MODEL,
        "--effort",
        EFFORT,
        "--prompt-version",
        PROMPT_VERSION,
        "--max-repairs",
        "2",
        "--max-tokens",
        MAX_TOKENS,
        "--cache-mode",
        "read_write",
        "--max-cost-usd",
        MAX_COST_USD,
        api_key=api_key,
    )
    assert run.returncode == 0, f"{run.stdout}\n{run.stderr}"
    grade = _evals("grade", "--run", str(run_dir), "--cases", str(CASES_DIR), "--resamples", "500")
    assert grade.returncode == 0, f"{grade.stdout}\n{grade.stderr}"
    reports_root, fixtures_root = work_dir / "reports", work_dir / "fixtures"
    cache_dir = work_dir / "llm-cache"
    publish = _evals(
        "publish",
        "--run",
        str(run_dir),
        "--name",
        NAME,
        "--cache",
        str(cache_dir),
        "--reports-root",
        str(reports_root),
        "--fixtures-root",
        str(fixtures_root),
    )
    return Published(run_dir, reports_root, fixtures_root, cache_dir, publish)


@pytest.fixture(scope="module")
def replay_api(work_dir: Path, published: Published) -> Iterator[tuple[str, str, Path]]:
    """The real Api in replay mode over the published fixtures, with a provider-key variable set."""
    _require_dotnet()
    assert published.publish.returncode == 0, published.publish.stderr
    port = _free_port()
    base_url = f"http://127.0.0.1:{port}"
    api_key = secrets.token_urlsafe(32)
    env = {
        k: v
        for k, v in os.environ.items()
        if k not in ("CARIMBO_SCRIPTED_RESPONSES_DIR", "ANTHROPIC_API_KEY")
    }
    env.update(
        {
            "ASPNETCORE_ENVIRONMENT": "Development",
            "Llm__Replay": "true",
            "Llm__Cache__Directory": str(published.fixtures),
            "CARIMBO_EVAL_API_KEY": api_key,
            "CARIMBO_ANTHROPIC_API_KEY": NOT_A_KEY,
            "DOTNET_NOLOGO": "1",
            "DOTNET_CLI_TELEMETRY_OPTOUT": "1",
        }
    )
    command = [
        "dotnet",
        "run",
        "--project",
        "dotnet/src/Carimbo.Api",
        "--no-launch-profile",
        "--",
        "--urls",
        base_url,
    ]
    process, out_path = _start(command, env, base_url, work_dir, "replay-api")
    try:
        yield base_url, api_key, out_path
    finally:
        _stop(process)


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _records(run_dir: Path) -> list[dict[str, Any]]:
    lines = (run_dir / "cases.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines]


def _tree_hashes(directory: Path) -> dict[str, str]:
    return {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(directory.iterdir())
    }


def _replay(
    published: Published,
    base_url: str,
    api_key: str,
    out: Path,
    *extra: str,
    fixtures: Path | None = None,
) -> subprocess.CompletedProcess[str]:
    return _evals(
        "replay",
        "--report",
        str(published.report),
        "--fixtures",
        str(fixtures or published.fixtures),
        "--cases",
        str(CASES_DIR),
        "--base-url",
        base_url,
        "--out",
        str(out),
        *extra,
        api_key=api_key,
    )


def test_publish_writes_the_report_and_the_fixtures_but_never_the_raw_jsonl(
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
    for name in ("summary.json", "summary.md", "run.json"):
        assert (published.report / name).read_bytes() == (published.run_dir / name).read_bytes()
    with (published.report / "scores.csv").open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert [row["case_id"] for row in rows] == _subset()
    manifest = _read_json(published.fixtures / "MANIFEST.json")
    assert manifest["manifest_version"] == "fixtures-manifest-1"
    entries = sorted(path.stem for path in published.fixtures.glob("*.json"))
    assert entries == sorted([*manifest["entries"], "MANIFEST"])
    assert not list(published.fixtures_root.rglob("cases.jsonl"))
    assert not list(published.reports_root.rglob("*.jsonl"))


def test_the_real_api_in_replay_mode_logs_replay_only_with_a_provider_key_variable_set(
    replay_api: tuple[str, str, Path],
) -> None:
    base_url, _, out_path = replay_api
    assert "model gateway: replay-only" in out_path.read_text(encoding="utf-8", errors="replace")
    assert httpx2.get(f"{base_url}/eval/mode", timeout=5.0).json() == {"mode": "replay"}


def test_replay_reproduces_the_published_projection_refusal_and_truncation_included(
    work_dir: Path, published: Published, replay_api: tuple[str, str, Path]
) -> None:
    base_url, api_key, _ = replay_api
    before = _tree_hashes(published.fixtures)
    out = work_dir / "runs" / "replay-ok"
    replayed = _replay(published, base_url, api_key, out)
    assert replayed.returncode == 0, f"{replayed.stdout}\n{replayed.stderr}"
    assert f"replay matches {NAME}: 20 cases" in replayed.stdout

    summary = _read_json(out / "summary.json")
    assert summary["counts"]["refused"] == 1
    assert summary["counts"]["truncated"] == 1
    assert summary["counts"]["total"] == 20
    assert summary["config"]["efforts"] == [EFFORT]
    # Config values are strings, like max_repairs. The replay re-sent the recorded cap: max_tokens
    # is in every cache key, so another value would miss.
    assert summary["config"]["max_tokens"] == [MAX_TOKENS]
    statuses = {case["case_id"]: case["status"] for case in summary["cases"]}
    assert statuses[REFUSED] == "refused"
    assert statuses[TRUNCATED] == "truncated"

    answered = 0
    for record in _records(out):
        for attempt in record["response"]["attempts"]:
            if attempt["cache"] is None:
                continue
            answered += 1
            assert attempt["cache"]["status"] == "hit", record["case_id"]
            assert attempt["http_attempts"] == 0, record["case_id"]
    assert answered >= 20
    run = _read_json(out / "run.json")
    assert Decimal(run["spent_usd"]) == 0
    assert run["overrides"]["cache_mode"] == "read_only"
    assert run["overrides"]["max_tokens"] == int(MAX_TOKENS)
    recorded = _read_json(published.report / "run.json")
    assert recorded["overrides"]["max_tokens"] == int(MAX_TOKENS)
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


def test_replay_after_one_fixture_byte_changed_exits_2_naming_the_key(
    work_dir: Path, published: Published, replay_api: tuple[str, str, Path]
) -> None:
    base_url, api_key, _ = replay_api
    tampered = work_dir / "fixtures-tampered"
    shutil.copytree(published.fixtures, tampered)
    key = sorted(_read_json(tampered / "MANIFEST.json")["entries"])[0]
    target = tampered / f"{key}.json"
    data = bytearray(target.read_bytes())
    data[5] ^= 0x01
    target.write_bytes(bytes(data))
    out = work_dir / "runs" / "replay-tampered"
    refused = _replay(published, base_url, api_key, out, fixtures=tampered)
    assert refused.returncode == 2, f"{refused.stdout}\n{refused.stderr}"
    assert key in refused.stderr
    assert not out.exists()


# --- the gate (CI-02, D-08 to D-10) over the same recording -------------------------------------

FLIPPED = "nfe-0002"


@dataclass(frozen=True)
class GateFiles:
    """A baseline built through init, a baseline replay and update, and what init wrote first."""

    baseline: Path
    initial: dict[str, Any]
    init: subprocess.CompletedProcess[str]
    update: subprocess.CompletedProcess[str]


def _replay_baseline(
    baseline: Path, base_url: str, api_key: str, out: Path
) -> subprocess.CompletedProcess[str]:
    return _evals(
        "replay",
        "--baseline",
        str(baseline),
        "--cases",
        str(CASES_DIR),
        "--base-url",
        base_url,
        "--out",
        str(out),
        api_key=api_key,
    )


@pytest.fixture(scope="module")
def gate_files(
    work_dir: Path, published: Published, replay_api: tuple[str, str, Path]
) -> GateFiles:
    base_url, api_key, _ = replay_api
    baseline = work_dir / "gate" / "ci-subset.json"
    init = _evals(
        "gate",
        "init",
        "--report",
        str(published.report),
        "--fixtures",
        str(published.fixtures),
        "--cases",
        str(CASES_DIR),
        "--baseline",
        str(baseline),
    )
    assert init.returncode == 0, f"{init.stdout}\n{init.stderr}"
    initial = _read_json(baseline)
    out = work_dir / "runs" / "gate-record"
    replayed = _replay_baseline(baseline, base_url, api_key, out)
    assert replayed.returncode == 0, f"{replayed.stdout}\n{replayed.stderr}"
    summary = str(out / "summary.json")
    update = _evals("gate", "update", "--summary", summary, "--baseline", str(baseline))
    return GateFiles(baseline, initial, init, update)


@pytest.fixture(scope="module")
def fresh_summary(work_dir: Path, gate_files: GateFiles, replay_api: tuple[str, str, Path]) -> Path:
    """A second, independent replay of the baseline: what CI would produce."""
    base_url, api_key, _ = replay_api
    out = work_dir / "runs" / "gate-fresh"
    replayed = _replay_baseline(gate_files.baseline, base_url, api_key, out)
    assert replayed.returncode == 0, f"{replayed.stdout}\n{replayed.stderr}"
    return out / "summary.json"


def _check(baseline: Path, summary: Path) -> subprocess.CompletedProcess[str]:
    return _evals("gate", "check", "--summary", str(summary), "--baseline", str(baseline))


def test_gate_init_names_the_source_and_the_subset_and_leaves_the_metrics_null(
    published: Published, gate_files: GateFiles
) -> None:
    assert gate_files.init.stdout.splitlines()[0] == "gate: declared exclusions: 0"
    initial = gate_files.initial
    assert initial["baseline_version"] == "gate-baseline-1"
    assert initial["cases"] == _subset()
    assert initial["declared_exclusions"] == []
    assert initial["metrics"] is None
    assert initial["identity"]["config"]["efforts"] == [EFFORT]
    assert Path(initial["source"]) == published.report
    assert Path(initial["fixtures"]) == published.fixtures


def test_gate_update_fills_the_metrics_and_check_passes_on_a_fresh_replay(
    gate_files: GateFiles, fresh_summary: Path
) -> None:
    assert gate_files.update.returncode == 0, (
        f"{gate_files.update.stdout}{gate_files.update.stderr}"
    )
    metrics = _read_json(gate_files.baseline)["metrics"]
    assert metrics["counts"]["refused"] == 1
    assert metrics["counts"]["truncated"] == 1
    assert metrics["cases"][REFUSED]["status"] == "refused"
    checked = _check(gate_files.baseline, fresh_summary)
    assert checked.returncode == 0, f"{checked.stdout}\n{checked.stderr}"
    lines = checked.stdout.splitlines()
    assert lines[0] == "gate: declared exclusions: 0"
    assert "20 cases" in checked.stdout


def test_gate_check_refuses_a_baseline_that_init_wrote_and_update_has_not_filled(
    work_dir: Path, gate_files: GateFiles, fresh_summary: Path
) -> None:
    unfilled = work_dir / "gate" / "unfilled.json"
    unfilled.write_text(json.dumps(gate_files.initial), encoding="utf-8")
    refused = _check(unfilled, fresh_summary)
    assert refused.returncode == 2, f"{refused.stdout}\n{refused.stderr}"
    assert "gate update" in refused.stderr


def test_gate_check_fails_naming_the_case_when_one_correct_flag_is_flipped(
    work_dir: Path, gate_files: GateFiles, fresh_summary: Path
) -> None:
    baseline = _read_json(gate_files.baseline)
    flag = baseline["metrics"]["cases"][FLIPPED]["correct"]
    baseline["metrics"]["cases"][FLIPPED]["correct"] = not flag
    changed = work_dir / "gate" / "flipped.json"
    changed.write_text(json.dumps(baseline), encoding="utf-8")
    failed = _check(changed, fresh_summary)
    assert failed.returncode == 1, f"{failed.stdout}\n{failed.stderr}"
    assert FLIPPED in failed.stdout
    assert failed.stdout.splitlines()[0] == "gate: declared exclusions: 0"


def test_gate_check_fails_printing_both_values_when_one_metric_differs_by_one(
    work_dir: Path, gate_files: GateFiles, fresh_summary: Path
) -> None:
    baseline = _read_json(gate_files.baseline)
    actual = baseline["metrics"]["counts"]["success"]
    baseline["metrics"]["counts"]["success"] = actual + 1
    changed = work_dir / "gate" / "moved.json"
    changed.write_text(json.dumps(baseline), encoding="utf-8")
    failed = _check(changed, fresh_summary)
    assert failed.returncode == 1, f"{failed.stdout}\n{failed.stderr}"
    assert f"counts.success: baseline {actual + 1}, actual {actual}" in failed.stdout


def test_gate_check_fails_on_a_replay_that_missed_the_cache(
    work_dir: Path, gate_files: GateFiles, fresh_summary: Path
) -> None:
    """A fixtures directory short of one entry cannot even start a replay; an Api that serves it
    would report a cache miss. Here the summary of a replay is edited to say what a miss says."""
    summary = _read_json(fresh_summary)
    summary["incomplete"] = True
    summary["incomplete_detail"] = {**summary["incomplete_detail"], "cache_miss": 1}
    missed = work_dir / "gate" / "missed-summary.json"
    missed.write_text(json.dumps(summary), encoding="utf-8")
    failed = _check(gate_files.baseline, missed)
    assert failed.returncode == 1, f"{failed.stdout}\n{failed.stderr}"
    assert "just eval-run" in failed.stdout
    assert "just replay-gate update" in failed.stdout
