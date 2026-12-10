"""E2E: the committed skeleton cases over real HTTP to a graded summary, against a scripted model.

Starts the real ASP.NET composition (``dotnet/tests/Carimbo.ScriptedHost``) with a scripted
``ILlmGateway`` and drives it through the documented commands: ``carimbo-evals run`` and then
``carimbo-evals grade``, as subprocesses.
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

from carimbo_evals.grader import GroundTruth, load_ground_truth, total_within_tolerance
from carimbo_evals.runner import new_traceparent
from carimbo_evals.summary import FIELDS

pytestmark = pytest.mark.e2e

REPO_ROOT = Path(__file__).resolve().parents[2]
CASES_DIR = REPO_ROOT / "data" / "skeleton"
SCHEMA = REPO_ROOT / "schema" / "invoice.schema.json"
STARTUP_TIMEOUT_S = 180.0
# 32 integer digits: parses as a money string but does not fit in a decimal.
OVERSIZED_AMOUNT = "99999999999999999999999999999999.00"
ALL_FIELDS = list(FIELDS)
# The skeleton manifest as_of_date, which the runner sends as reference_date (D-11).
AS_OF_DATE = "2026-10-01"


def _invoice_json(truth: GroundTruth, total: Decimal) -> str:
    """The scripted answer: the ground-truth invoice with ``totals.invoice_total`` replaced."""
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


@pytest.fixture
def responses_dir(tmp_path: Path) -> Path:
    """Scripted model replies keyed by the SHA-256 of each committed skeleton PDF.

    case-001 is answered correctly, case-002 with a total that is 1.00 too high (caught by the
    validators: validation_failed), case-003 refused.
    """
    directory = tmp_path / "responses"
    directory.mkdir()
    truths = {case_id: load_ground_truth(CASES_DIR / f"{case_id}.xml") for case_id in _CASE_IDS}
    scripted = {
        "case-001": _scripted(
            "end_turn", _invoice_json(truths["case-001"], truths["case-001"].invoice_total)
        ),
        "case-002": _scripted(
            "end_turn",
            _invoice_json(truths["case-002"], truths["case-002"].invoice_total + Decimal("1.00")),
        ),
        "case-003": _scripted("refusal", ""),
    }
    for case_id in _CASE_IDS:
        digest = hashlib.sha256((CASES_DIR / f"{case_id}.pdf").read_bytes()).hexdigest()
        (directory / f"{digest}.json").write_text(json.dumps(scripted[case_id]), encoding="utf-8")
    return directory


_CASE_IDS = ("case-001", "case-002", "case-003")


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


@pytest.fixture
def host(tmp_path: Path, responses_dir: Path) -> Iterator[tuple[str, str]]:
    if shutil.which("dotnet") is None:
        pytest.fail(
            "dotnet is not on PATH; run this test inside `nix shell nixpkgs#dotnet-sdk_10 -c ...`"
        )
    port = _free_port()
    base_url = f"http://127.0.0.1:{port}"
    api_key = secrets.token_urlsafe(32)
    env = {
        **os.environ,
        "ASPNETCORE_ENVIRONMENT": "Development",
        # The response cache is on by default in Development (D-27); every scripted host gets its
        # own directory so no test reads entries another test or a developer run left behind.
        "Llm__Cache__Directory": str(tmp_path / "llm-cache"),
        "Llm__Cache__Mode": "read_write",
        "CARIMBO_EVAL_API_KEY": api_key,
        "CARIMBO_SCRIPTED_RESPONSES_DIR": str(responses_dir),
        "DOTNET_NOLOGO": "1",
        "DOTNET_CLI_TELEMETRY_OPTOUT": "1",
    }
    out_path = tmp_path / "host.out.log"
    err_path = tmp_path / "host.err.log"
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
    env = {k: v for k, v in os.environ.items() if k != "CARIMBO_EVAL_API_KEY"}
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


def test_skeleton_cases_over_http_through_the_documented_commands(
    tmp_path: Path, host: tuple[str, str]
) -> None:
    base_url, api_key = host

    # No key: 401, and nothing is echoed back.
    anonymous = httpx2.post(
        f"{base_url}/eval/extractions",
        json={
            "contract_version": "4",
            "case_id": "x",
            "document": {"media_type": "application/pdf", "content_base64": "JVBERg=="},
        },
    )
    assert anonymous.status_code == 401
    assert api_key not in anonymous.text
    # Wrong key: 401 as well.
    wrong = httpx2.post(
        f"{base_url}/eval/extractions",
        headers={"X-Api-Key": "not-the-key"},
        json={"contract_version": "4", "case_id": "x"},
    )
    assert wrong.status_code == 401

    # The runner refuses to start without the key.
    run_dir = tmp_path / "runs" / "run-e2e"
    keyless = _evals("run", "--base-url", base_url, "--out", str(run_dir))
    assert keyless.returncode == 2, keyless.stderr

    run = _evals(
        "run",
        "--cases",
        str(CASES_DIR),
        "--base-url",
        base_url,
        "--out",
        str(run_dir),
        "--run-id",
        "run-e2e",
        api_key=api_key,
    )
    assert run.returncode == 0, f"{run.stdout}\n{run.stderr}"
    for case_id in _CASE_IDS:
        assert case_id in run.stdout

    lines = (run_dir / "cases.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 3
    records = {r["case_id"]: r for r in map(json.loads, lines)}
    assert set(records) == set(_CASE_IDS)
    for record in records.values():
        assert record["record_version"] == 3
        assert record["request"]["reference_date"] == AS_OF_DATE
        assert record["status"] == "completed"
        assert record["http"]["status"] == 200
        response = record["response"]
        assert response["contract_version"] == "4"
        assert response["effective"]["reference_date"] == AS_OF_DATE
        assert response["attempts"][0]["index"] == 0
        assert response["attempts"][0]["kind"] == "initial"
        assert response["case_id"] == record["case_id"]
        assert response["trace_id"] == record["request"]["trace_id"]
        assert record["request"]["traceparent"].split("-")[1] == response["trace_id"]
        assert response["usage"]["input_tokens"] == 1200 * len(response["attempts"])
        assert response["usage"]["cache_write_5m_tokens"] == 300 * len(response["attempts"])
        assert response["effective"]["model"] == "claude-haiku-4-5"
        assert response["model_returned"] == "scripted-model-1"
        assert "raw_output" in response["outcome"]
    first = records["case-001"]["response"]["outcome"]
    assert first["status"] == "success"
    assert not [f for f in first["findings"] if f["severity"] == "error"]
    caught = records["case-002"]["response"]
    assert caught["outcome"]["status"] == "validation_failed"
    assert "TOTAL_VNF_FORMULA" in {f["rule_id"] for f in caught["outcome"]["findings"]}
    assert all(f["severity"] == "error" for f in caught["outcome"]["findings"])
    assert caught["outcome"]["invoice"] is not None  # the candidate is returned and graded
    assert caught["attempts"][0]["status"] == "validation_failed"
    # The same wrong answer on every call exhausts the repair budget: 1 initial + 2 repairs.
    assert [a["kind"] for a in caught["attempts"]] == ["initial", "repair", "repair"]
    assert [a["status"] for a in caught["attempts"]] == ["validation_failed"] * 3
    assert records["case-003"]["response"]["outcome"]["status"] == "refused"
    assert records["case-003"]["response"]["stop_reason"] == "refusal"
    run_json = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    assert run_json["stopped_reason"] is None
    assert run_json["completed"] == 3

    grade = _evals(
        "grade",
        "--run",
        str(run_dir),
        "--cases",
        str(CASES_DIR),
        "--schema",
        str(SCHEMA),
    )
    assert grade.returncode == 0, f"{grade.stdout}\n{grade.stderr}"
    assert "case-001" in grade.stdout

    summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    assert (run_dir / "summary.md").is_file()
    counts = summary["counts"]
    assert (counts["success"], counts["validation_failed"], counts["refused"]) == (1, 1, 1)
    assert counts["total"] == 3
    assert counts["harness_error"] == 0
    graded = {c["case_id"]: c for c in summary["cases"]}
    assert graded["case-001"]["fields"] == dict.fromkeys(ALL_FIELDS, True)
    assert graded["case-001"]["caught"] is False
    assert graded["case-001"]["validator"]["errors"] == 0
    assert graded["case-001"]["attempt_count"] == 1
    assert graded["case-002"]["attempt_count"] == 3
    assert graded["case-001"]["schema_valid_jsonschema"] is True
    assert graded["case-001"]["schema_valid_pydantic"] is True
    assert graded["case-002"]["status"] == "validation_failed"
    assert graded["case-002"]["caught"] is True
    assert "TOTAL_VNF_FORMULA" in graded["case-002"]["validator"]["rule_ids"]
    assert graded["case-002"]["fields"]["totals.invoice_total"] is False
    assert graded["case-002"]["total_delta"] == "1.00"
    assert [f for f, ok in graded["case-002"]["fields"].items() if not ok] == [
        "totals.invoice_total"
    ]
    assert graded["case-003"]["status"] == "refused"
    assert "fields" not in graded["case-003"]
    assert summary["field_accuracy"]["access_key"] == {"correct": 2, "n": 2}
    assert summary["field_accuracy"]["totals.invoice_total"] == {"correct": 1, "n": 2}
    assert summary["validation"]["caught"] == 1
    assert summary["validation"]["rule_counts"]["TOTAL_VNF_FORMULA"] == 1
    assert summary["dataset"]["version"] == "skeleton-002"
    assert summary["totals"]["input_tokens"] == 1200 * (1 + 3 + 1)

    for path in run_dir.rglob("*"):
        if path.is_file():
            assert api_key not in path.read_text(encoding="utf-8", errors="replace"), path.name


def _run_records(run_dir: Path) -> dict[str, dict[str, Any]]:
    lines = (run_dir / "cases.jsonl").read_text(encoding="utf-8").splitlines()
    return {r["case_id"]: r for r in map(json.loads, lines)}


def _cache_entries(tmp_path: Path) -> list[Path]:
    return sorted((tmp_path / "llm-cache").glob("*.json"))


def test_a_read_only_rerun_replays_the_recorded_run_with_zero_model_calls(
    tmp_path: Path, host: tuple[str, str]
) -> None:
    base_url, api_key = host
    first_dir = tmp_path / "runs" / "run-a"
    replay_dir = tmp_path / "runs" / "run-b"

    # Run A: the host default (read_write) calls the scripted model and stores what it may.
    first = _evals(
        "run", "--cases", str(CASES_DIR), "--base-url", base_url,
        "--out", str(first_dir), "--run-id", "run-a", api_key=api_key,
    )  # fmt: skip
    assert first.returncode == 0, f"{first.stdout}\n{first.stderr}"
    run_a = _run_records(first_dir)
    assert set(run_a) == set(_CASE_IDS)
    for case_id in ("case-001", "case-002"):
        response = run_a[case_id]["response"]
        assert response["effective"]["cache_mode"] == "read_write"
        assert response["effective"]["replicate_salt"] is None
        for attempt in response["attempts"]:
            assert attempt["http_attempts"] == 1
            assert attempt["cache"]["mode"] == "read_write"
            assert attempt["cache"]["status"] == "miss"
            assert attempt["cache"]["stored"] is True
    refused = run_a["case-003"]["response"]
    assert refused["outcome"]["status"] == "refused"
    assert refused["attempts"][0]["cache"]["stored"] is True
    # 1 attempt for case-001, 3 for case-002 (initial + 2 repairs)
    # and the refusal of case-003 (D-54).
    assert len(_cache_entries(tmp_path)) == 5
    for record in run_a.values():
        assert record["request"]["overrides"] is None
    # The recording run pays for every call: incurred equals the notional cost everywhere.
    for record in run_a.values():
        response = record["response"]
        assert response["incurred_cost_usd"] == response["cost_usd"]
        for attempt in response["attempts"]:
            assert attempt["incurred_cost_usd"] == attempt["cost_usd"]
    run_a_json = json.loads((first_dir / "run.json").read_text(encoding="utf-8"))
    assert Decimal(run_a_json["spent_usd"]) == Decimal(run_a_json["notional_usd"]) > 0

    # Run B: the same cases, read_only, into a new directory: zero model calls.
    replay = _evals(
        "run", "--cases", str(CASES_DIR), "--base-url", base_url,
        "--out", str(replay_dir), "--run-id", "run-b", "--cache-mode", "read_only",
        api_key=api_key,
    )  # fmt: skip
    assert replay.returncode == 0, f"{replay.stdout}\n{replay.stderr}"
    run_b = _run_records(replay_dir)
    assert set(run_b) == set(_CASE_IDS)
    for record in run_b.values():
        assert record["record_version"] == 3
        assert record["request"]["overrides"] == {"cache_mode": "read_only"}
        assert record["response"]["contract_version"] == "4"
        assert record["response"]["effective"]["cache_mode"] == "read_only"
    for case_id in ("case-001", "case-002"):
        original = run_a[case_id]["response"]
        replayed = run_b[case_id]["response"]
        assert replayed["outcome"]["status"] == original["outcome"]["status"]
        assert len(replayed["attempts"]) == len(original["attempts"])
        for before, after in zip(original["attempts"], replayed["attempts"], strict=True):
            assert after["cache"]["status"] == "hit"
            assert after["cache"]["mode"] == "read_only"
            assert after["http_attempts"] == 0
            assert after["latency_ms"] == before["latency_ms"] == 1234
            assert after["cost_usd"] == before["cost_usd"]
    # A stored refusal replays as the refusal it was, not as a cache miss (D-13, D-54).
    replayed_refusal = run_b["case-003"]["response"]
    assert replayed_refusal["outcome"]["status"] == "refused"
    assert replayed_refusal["stop_reason"] == "refusal"
    assert replayed_refusal["attempts"][0]["cache"]["status"] == "hit"
    assert replayed_refusal["attempts"][0]["http_attempts"] == 0
    assert len(_cache_entries(tmp_path)) == 5
    run_json = json.loads((replay_dir / "run.json").read_text(encoding="utf-8"))
    assert run_json["overrides"] == {"cache_mode": "read_only"}
    # A replay costs nothing against the cap while its notional cost stays visible (D-19, D-29).
    for case_id in ("case-001", "case-002"):
        replayed = run_b[case_id]["response"]
        assert replayed["incurred_cost_usd"] == "0.00000000"
        assert replayed["cost_usd"] == run_a[case_id]["response"]["cost_usd"]
        assert [a["incurred_cost_usd"] for a in replayed["attempts"]] == ["0.00000000"] * len(
            replayed["attempts"]
        )
    refusal_response = run_b["case-003"]["response"]
    assert refusal_response["cost_usd"] == run_a["case-003"]["response"]["cost_usd"]
    assert refusal_response["incurred_cost_usd"] == "0.00000000"
    assert refusal_response["attempts"][0]["incurred_cost_usd"] == "0.00000000"
    assert Decimal(run_json["spent_usd"]) == 0
    assert Decimal(run_json["assumed_usd"]) == 0
    assert run_json["unpriced_cases"] == 0
    assert Decimal(run_json["notional_usd"]) == sum(
        (
            Decimal(run_a[case_id]["response"]["cost_usd"])
            for case_id in ("case-001", "case-002", "case-003")
        ),
        Decimal(0),
    )
    assert Decimal(run_json["notional_usd"]) > 0

    # Graded, the recording run shows no hits and the replay shows all of them with zero incurred
    # cost, the original cost and the original model latency (D-19).
    summaries: dict[str, dict[str, Any]] = {}
    for label, directory in (("a", first_dir), ("b", replay_dir)):
        graded_run = _evals(
            "grade", "--run", str(directory), "--cases", str(CASES_DIR), "--schema", str(SCHEMA)
        )
        assert graded_run.returncode == 0, f"{graded_run.stdout}\n{graded_run.stderr}"
        summaries[label] = json.loads((directory / "summary.json").read_text(encoding="utf-8"))
    recorded, replayed_summary = summaries["a"], summaries["b"]
    assert recorded["summary_version"] == replayed_summary["summary_version"] == 4
    assert recorded["cache"] == {"hits": 0, "answered_attempts": 5, "hit_rate": 0.0}
    assert recorded["totals"]["incurred_cost_usd"] == recorded["totals"]["cost_usd"]
    assert recorded["config"]["cache_modes"] == ["read_write"]
    assert replayed_summary["cache"] == {"hits": 5, "answered_attempts": 5, "hit_rate": 1.0}
    assert Decimal(replayed_summary["totals"]["incurred_cost_usd"]) == 0
    assert Decimal(replayed_summary["totals"]["cost_usd"]) > 0
    assert replayed_summary["totals"]["unpriced_incurred_cases"] == 0
    assert replayed_summary["config"]["cache_modes"] == ["read_only"]
    recorded_cases = {c["case_id"]: c for c in recorded["cases"]}
    replayed_cases = {c["case_id"]: c for c in replayed_summary["cases"]}
    for case_id in ("case-001", "case-002"):
        assert replayed_cases[case_id]["cost_usd"] == recorded_cases[case_id]["cost_usd"]
        assert Decimal(replayed_cases[case_id]["incurred_cost_usd"]) == 0
        assert replayed_cases[case_id]["cache_hits"] == replayed_cases[case_id]["answered_attempts"]
    assert replayed_cases["case-001"]["model_latency_ms"] == 1234
    assert replayed_cases["case-002"]["model_latency_ms"] == 3 * 1234
    assert recorded_cases["case-001"]["model_latency_ms"] == 1234
    assert replayed_cases["case-003"]["answered_attempts"] == 1
    assert replayed_cases["case-003"]["cache_hits"] == 1
    assert replayed_cases["case-003"]["status"] == recorded_cases["case-003"]["status"] == "refused"
    assert replayed_summary["model_latency_ms"]["max"] == 3 * 1234
    markdown = (replay_dir / "summary.md").read_text(encoding="utf-8")
    assert "incurred, US$" in markdown
    assert "- cache: 5/5 answered attempts from the cache" in markdown

    # Run C: another replicate salt changes every key, so a read_only rerun misses every case.
    salted_dir = tmp_path / "runs" / "run-c"
    salted = _evals(
        "run", "--cases", str(CASES_DIR), "--base-url", base_url,
        "--out", str(salted_dir), "--run-id", "run-c",
        "--cache-mode", "read_only", "--replicate-salt", "r2",
        api_key=api_key,
    )  # fmt: skip
    assert salted.returncode == 0, f"{salted.stdout}\n{salted.stderr}"
    run_c = _run_records(salted_dir)
    for record in run_c.values():
        assert record["request"]["overrides"] == {"cache_mode": "read_only", "replicate_salt": "r2"}
        assert record["response"]["effective"]["replicate_salt"] == "r2"
        outcome = record["response"]["outcome"]
        assert outcome["status"] == "infrastructure_failure"
        assert outcome["failure"]["kind"] == "cache_miss"
    assert len(_cache_entries(tmp_path)) == 5

    # Run D: refresh ignores the stored answers and calls the scripted model again.
    refresh_dir = tmp_path / "runs" / "run-d"
    refreshed = _evals(
        "run", "--cases", str(CASES_DIR), "--base-url", base_url,
        "--out", str(refresh_dir), "--run-id", "run-d", "--cache-mode", "refresh",
        api_key=api_key,
    )  # fmt: skip
    assert refreshed.returncode == 0, f"{refreshed.stdout}\n{refreshed.stderr}"
    run_d = _run_records(refresh_dir)
    for case_id in ("case-001", "case-002"):
        response = run_d[case_id]["response"]
        assert response["effective"]["cache_mode"] == "refresh"
        assert response["outcome"]["status"] == run_a[case_id]["response"]["outcome"]["status"]
        for attempt in response["attempts"]:
            assert attempt["http_attempts"] == 1
            assert attempt["cache"]["status"] == "refresh"
            assert attempt["cache"]["mode"] == "refresh"
    assert run_d["case-003"]["response"]["outcome"]["status"] == "refused"
    assert len(_cache_entries(tmp_path)) == 5

    # A resume keeps the run's cache configuration: other overrides are a usage error.
    mixed = _evals(
        "run", "--cases", str(CASES_DIR), "--base-url", base_url,
        "--out", str(replay_dir), "--run-id", "run-b", "--resume", "--cache-mode", "refresh",
        api_key=api_key,
    )  # fmt: skip
    assert mixed.returncode == 2, f"{mixed.stdout}\n{mixed.stderr}"
    assert len(_run_records(replay_dir)) == 3


def test_model_prompt_version_and_repair_budget_overrides_keep_each_configuration_apart(
    tmp_path: Path, host: tuple[str, str]
) -> None:
    """Through the documented commands: each override changes the cache key or the attempt count."""
    base_url, api_key = host

    def run_into(name: str, *flags: str) -> dict[str, dict[str, Any]]:
        directory = tmp_path / "runs" / name
        done = _evals(
            "run", "--cases", str(CASES_DIR), "--base-url", base_url,
            "--out", str(directory), "--run-id", name, *flags, api_key=api_key,
        )  # fmt: skip
        assert done.returncode == 0, f"{done.stdout}\n{done.stderr}"
        return _run_records(directory)

    # The recording run under the host defaults: extract-003, the host model, two repairs.
    recorded = run_into("run-a")
    assert len(_cache_entries(tmp_path)) == 5
    for record in recorded.values():
        assert record["response"]["effective"]["prompt_version"] == "extract-003"
        assert record["response"]["effective"]["model"] == "claude-haiku-4-5"

    # Another prompt version is another key: a read_only rerun misses every case and echoes it.
    other_prompt = run_into("run-b", "--prompt-version", "extract-002", "--cache-mode", "read_only")
    for record in other_prompt.values():
        assert record["request"]["overrides"] == {
            "prompt_version": "extract-002",
            "cache_mode": "read_only",
        }
        response = record["response"]
        assert response["effective"]["prompt_version"] == "extract-002"
        assert response["effective"]["repair_prompt_version"] == "repair-001"
        assert response["outcome"]["status"] == "infrastructure_failure"
        assert response["outcome"]["failure"]["kind"] == "cache_miss"
        assert response["attempts"][0]["prompt_version"] == "extract-002"

    # Another model is another key as well.
    other_model = run_into("run-c", "--model", "claude-sonnet-5-5", "--cache-mode", "read_only")
    for record in other_model.values():
        response = record["response"]
        assert record["request"]["overrides"] == {
            "model": "claude-sonnet-5-5",
            "cache_mode": "read_only",
        }
        assert response["effective"]["model"] == "claude-sonnet-5-5"
        assert response["outcome"]["status"] == "infrastructure_failure"
        assert response["outcome"]["failure"]["kind"] == "cache_miss"
    assert len(_cache_entries(tmp_path)) == 5  # a miss in read_only stores nothing

    # Recorded under extract-002, the same configuration is a hit from then on.
    run_into("run-d", "--prompt-version", "extract-002")
    assert len(_cache_entries(tmp_path)) == 10
    replay = run_into("run-e", "--prompt-version", "extract-002", "--cache-mode", "read_only")
    for case_id in ("case-001", "case-002"):
        response = replay[case_id]["response"]
        assert response["effective"]["prompt_version"] == "extract-002"
        assert [a["cache"]["status"] for a in response["attempts"]] == ["hit"] * len(
            response["attempts"]
        )

    # A repair budget of 0 gives case-002 exactly one attempt, and the document is no longer cached
    # for the provider, which is a new key: a miss that is stored.
    no_repairs = run_into("run-f", "--max-repairs", "0")
    caught = no_repairs["case-002"]["response"]
    assert caught["effective"]["max_repairs"] == 0
    assert [a["kind"] for a in caught["attempts"]] == ["initial"]
    assert caught["outcome"]["status"] == "validation_failed"
    assert caught["attempts"][0]["cache"]["status"] == "miss"
    assert no_repairs["case-001"]["response"]["outcome"]["status"] == "success"
    for record in no_repairs.values():
        assert record["request"]["overrides"] == {"max_repairs": 0}


class TestTypedEdgeOutcomesOverHttp:
    """Model answers the schema forbids end as typed ``schema_invalid`` records, never HTTP 5xx.

    Covers both gap truths of the phase verification across the HTTP boundary: an amount too large
    for a decimal (CR-01) and a lowercase issuer CNPJ, which breaks the uppercase-only pattern
    (WR-03 family). The class-level ``responses_dir`` replaces the module fixture for the module
    ``host`` fixture, so the ScriptedHost serves these replies.
    """

    @pytest.fixture
    def responses_dir(self, tmp_path: Path) -> Path:
        directory = tmp_path / "responses"
        directory.mkdir()
        replies: dict[str, str] = {}
        for case_id in _CASE_IDS:
            truth = load_ground_truth(CASES_DIR / f"{case_id}.xml")
            answer = json.loads(_invoice_json(truth, truth.invoice_total))
            if case_id == "case-001":
                answer["totals"]["invoice_total"] = OVERSIZED_AMOUNT
            elif case_id == "case-003":
                answer["issuer"]["cnpj"] = answer["issuer"]["cnpj"].lower()
            replies[case_id] = json.dumps(answer)
        for case_id in _CASE_IDS:
            digest = hashlib.sha256((CASES_DIR / f"{case_id}.pdf").read_bytes()).hexdigest()
            (directory / f"{digest}.json").write_text(
                json.dumps(_scripted("end_turn", replies[case_id])), encoding="utf-8"
            )
        self.replies = replies
        return directory

    def test_unrepresentable_amount_and_pattern_violation_are_schema_invalid_end_to_end(
        self, tmp_path: Path, host: tuple[str, str]
    ) -> None:
        base_url, api_key = host
        assert len(OVERSIZED_AMOUNT.split(".")[0]) == 32
        lowercase_cnpj = json.loads(self.replies["case-003"])["issuer"]["cnpj"]
        assert lowercase_cnpj != lowercase_cnpj.upper()  # case-003 has an alphanumeric issuer CNPJ

        run_dir = tmp_path / "runs" / "run-e2e-edge"
        run = _evals(
            "run",
            "--cases",
            str(CASES_DIR),
            "--base-url",
            base_url,
            "--out",
            str(run_dir),
            "--run-id",
            "run-e2e-edge",
            api_key=api_key,
        )
        assert run.returncode == 0, f"{run.stdout}\n{run.stderr}"

        lines = (run_dir / "cases.jsonl").read_text(encoding="utf-8").splitlines()
        records = {r["case_id"]: r for r in map(json.loads, lines)}
        assert set(records) == set(_CASE_IDS)
        costs: list[Decimal] = []
        for record in records.values():
            assert record["status"] == "completed"
            assert record["http"]["status"] == 200
            cost = Decimal(record["response"]["cost_usd"])
            assert cost > 0
            costs.append(cost)
        outcomes = {case_id: r["response"]["outcome"] for case_id, r in records.items()}
        for case_id, fragment in (("case-001", "fits in a decimal"), ("case-003", "issuer.cnpj")):
            outcome = outcomes[case_id]
            assert outcome["status"] == "schema_invalid"
            assert outcome["failure"]["kind"] == "schema_invalid"
            assert fragment in outcome["failure"]["message"]
            assert outcome["raw_output"] == self.replies[case_id]
        assert outcomes["case-002"]["status"] == "success"
        assert outcomes["case-002"]["findings"] == []

        run_json = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
        assert run_json["harness_errors"] == 0
        assert run_json["completed"] == 3
        assert run_json["stopped_reason"] is None
        assert Decimal(run_json["assumed_usd"]) == 0
        assert Decimal(run_json["spent_usd"]) == sum(costs, Decimal(0))

        grade = _evals(
            "grade",
            "--run",
            str(run_dir),
            "--cases",
            str(CASES_DIR),
            "--schema",
            str(SCHEMA),
        )
        assert grade.returncode == 0, f"{grade.stdout}\n{grade.stderr}"

        summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
        counts = summary["counts"]
        assert (counts["success"], counts["schema_invalid"]) == (1, 2)
        assert (counts["harness_error"], counts["total"]) == (0, 3)
        graded = {c["case_id"]: c for c in summary["cases"]}
        assert graded["case-001"]["fields"] == dict.fromkeys(ALL_FIELDS, False)
        assert graded["case-002"]["fields"] == dict.fromkeys(ALL_FIELDS, True)
        assert graded["case-003"]["fields"] == dict.fromkeys(ALL_FIELDS, False)
        # The grader's verdict agrees with .NET for case-003's lowercase CNPJ, which both checks
        # grade schema-invalid as .NET's Patterns.IsFullMatch does. Trailing newlines, impossible
        # dates, duplicate keys and integral or int32-overflowing integer fields are pinned by the
        # grader tests in python/tests/test_grader.py (D-69). The oversized amount of case-001 is
        # not asserted: the money pattern has no length bound, so Python grades an amount beyond
        # the .NET decimal range schema-valid while .NET reports schema_invalid. That difference is
        # known and left unfixed. A second one is stated in D-69's amendment: the pydantic flag
        # still accepts an integer beyond the int32 range that jsonschema and .NET refuse.
        assert graded["case-003"]["schema_valid_jsonschema"] is False
        assert graded["case-003"]["schema_valid_pydantic"] is False
        assert summary["field_accuracy"]["issuer.cnpj"] == {"correct": 1, "n": 3}

        for path in run_dir.rglob("*"):
            if path.is_file():
                assert api_key not in path.read_text(encoding="utf-8", errors="replace"), path.name


class TestRepairOverHttp:
    """The bounded repair loop over real HTTP: a repaired case and an exhausted case, graded.

    case-001 answers a wrong total on all three attempts (budget exhausted, validation_failed),
    case-002 a wrong total and then the correct invoice (repaired, success after two attempts),
    case-003 the correct invoice as a single-object script (first-try success).
    """

    @pytest.fixture
    def responses_dir(self, tmp_path: Path) -> Path:
        directory = tmp_path / "responses"
        directory.mkdir()
        truths = {case_id: load_ground_truth(CASES_DIR / f"{case_id}.xml") for case_id in _CASE_IDS}

        def wrong(case_id: str) -> dict[str, Any]:
            truth = truths[case_id]
            return _scripted(
                "end_turn", _invoice_json(truth, truth.invoice_total + Decimal("1.00"))
            )

        def right(case_id: str) -> dict[str, Any]:
            truth = truths[case_id]
            return _scripted("end_turn", _invoice_json(truth, truth.invoice_total))

        scripts: dict[str, dict[str, Any]] = {
            "case-001": {"attempts": [wrong("case-001")] * 3},
            "case-002": {"attempts": [wrong("case-002"), right("case-002")]},
            "case-003": right("case-003"),
        }
        for case_id in _CASE_IDS:
            digest = hashlib.sha256((CASES_DIR / f"{case_id}.pdf").read_bytes()).hexdigest()
            (directory / f"{digest}.json").write_text(
                json.dumps(scripts[case_id]), encoding="utf-8"
            )
        return directory

    def test_repaired_and_exhausted_cases_are_recorded_and_graded(
        self, tmp_path: Path, host: tuple[str, str]
    ) -> None:
        base_url, api_key = host
        run_dir = tmp_path / "runs" / "run-e2e-repair"
        run = _evals(
            "run",
            "--cases",
            str(CASES_DIR),
            "--base-url",
            base_url,
            "--out",
            str(run_dir),
            "--run-id",
            "run-e2e-repair",
            api_key=api_key,
        )
        assert run.returncode == 0, f"{run.stdout}\n{run.stderr}"

        lines = (run_dir / "cases.jsonl").read_text(encoding="utf-8").splitlines()
        records = {r["case_id"]: r["response"] for r in map(json.loads, lines)}
        assert set(records) == set(_CASE_IDS)
        for response in records.values():
            assert response["effective"]["max_repairs"] == 2
            assert response["effective"]["repair_prompt_version"] == "repair-001"
            assert response["usage"]["input_tokens"] == 1200 * len(response["attempts"])

        repaired = records["case-002"]
        assert repaired["outcome"]["status"] == "success"
        assert [a["status"] for a in repaired["attempts"]] == ["validation_failed", "success"]
        assert [a["kind"] for a in repaired["attempts"]] == ["initial", "repair"]
        assert [a["prompt_version"] for a in repaired["attempts"]] == ["extract-003", "repair-001"]

        exhausted = records["case-001"]
        assert exhausted["outcome"]["status"] == "validation_failed"
        assert len(exhausted["attempts"]) == 3
        assert [a["kind"] for a in exhausted["attempts"]] == ["initial", "repair", "repair"]
        assert "TOTAL_VNF_FORMULA" in {f["rule_id"] for f in exhausted["outcome"]["findings"]}

        first_try = records["case-003"]
        assert first_try["outcome"]["status"] == "success"
        assert len(first_try["attempts"]) == 1

        grade = _evals(
            "grade",
            "--run",
            str(run_dir),
            "--cases",
            str(CASES_DIR),
            "--schema",
            str(SCHEMA),
        )
        assert grade.returncode == 0, f"{grade.stdout}\n{grade.stderr}"
        summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
        graded = {c["case_id"]: c for c in summary["cases"]}
        assert graded["case-002"]["status"] == "success"
        assert graded["case-002"]["fields"] == dict.fromkeys(ALL_FIELDS, True)
        assert graded["case-002"]["caught"] is False
        assert graded["case-002"]["attempt_count"] == 2
        assert graded["case-001"]["status"] == "validation_failed"
        assert graded["case-001"]["caught"] is True
        assert graded["case-001"]["attempt_count"] == 3
        assert graded["case-003"]["attempt_count"] == 1
        assert summary["counts"]["success"] == 2
        assert summary["counts"]["validation_failed"] == 1


def test_traceparent_shape() -> None:
    traceparent, trace_id = new_traceparent()
    version, tid, span, flags = traceparent.split("-")
    assert (version, flags) == ("00", "01")
    assert tid == trace_id
    assert len(tid) == 32 and len(span) == 16
    assert int(tid, 16) != 0


def test_decimal_tolerance_is_inclusive() -> None:
    assert total_within_tolerance("100.01", Decimal("100.00"), Decimal("0.01"))
    assert not total_within_tolerance("100.02", Decimal("100.00"), Decimal("0.01"))
    assert not total_within_tolerance("not-a-number", Decimal("100.00"), Decimal("0.01"))
