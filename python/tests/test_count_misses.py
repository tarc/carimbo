"""``carimbo-evals count-misses``: a counts-only, keyless look at which recorded requests the
current pipeline would re-ask (DECISIONS D-67, D-08, D-10).

The host is a mock transport that answers a cache miss for chosen cases; nothing here starts an Api
or reads a provider key.
"""

from __future__ import annotations

import functools
import hashlib
import json
import re
from collections.abc import Callable
from decimal import Decimal
from pathlib import Path
from typing import Any

import httpx2
import pytest
from typer.testing import CliRunner

from carimbo_evals import cli, replay
from carimbo_evals.cli import app
from carimbo_evals.replay import MissCount, ReplayRefusal, count_misses

REPO_ROOT = Path(__file__).resolve().parents[2]
CASES_DIR = REPO_ROOT / "data" / "dataset"
REFUSED_BODY = REPO_ROOT / "data" / "contract" / "eval-responses" / "refused.json"
API_KEY = "test-eval-key-do-not-leak-0123456789"
BASE_URL = "http://127.0.0.1:5080"

# The line the command prints, and the only thing it prints on success.
LINE = re.compile(
    r"^count-misses demo: cases=\d+ with_miss=\d+ first_miss_at=0:\d+,1:\d+,2:\d+ "
    r"new_attempts_at_most=\d+$"
)


def _dev_ids(count: int) -> list[str]:
    manifest = json.loads((CASES_DIR / "manifest.json").read_text(encoding="utf-8"))
    return [case["case_id"] for case in manifest["cases"] if case["split"] == "dev"][:count]


def _test_ids(count: int) -> list[str]:
    manifest = json.loads((CASES_DIR / "manifest.json").read_text(encoding="utf-8"))
    return [case["case_id"] for case in manifest["cases"] if case["split"] == "test"][:count]


class MissHost:
    """A mock Api: GET /eval/mode, and POST /eval/extractions that misses the cache for some cases.

    ``miss_at`` maps a case id to the attempt index its cache miss happens at; every other case is
    answered with a stored refusal (a hit).
    """

    def __init__(
        self,
        miss_at: dict[str, int] | None = None,
        *,
        mode: str | None = "replay",
        status: int = 200,
    ) -> None:
        self.miss_at = miss_at or {}
        self.mode = mode
        self.status = status
        self.posts: list[dict[str, Any]] = []
        self.mode_requests = 0
        self.transport = httpx2.MockTransport(self.handle)

    def body(self, case_id: str) -> dict[str, Any]:
        body = json.loads(REFUSED_BODY.read_text(encoding="utf-8"))
        body["case_id"] = case_id
        body["incurred_cost_usd"] = "0.00000000"
        first = body["attempts"][0]
        first["incurred_cost_usd"] = "0.00000000"
        first["http_attempts"] = 0
        first["cache"] = {"mode": "read_only", "status": "hit", "key": "a" * 64, "stored": False}
        if case_id not in self.miss_at:
            return body
        index = self.miss_at[case_id]
        failure = {"kind": "cache_miss", "http_status": None, "request_id": None, "message": "m"}
        body["outcome"]["status"] = "infrastructure_failure"
        body["outcome"]["failure"] = failure
        attempts = []
        for position in range(index + 1):
            attempt = json.loads(json.dumps(first))
            attempt["index"] = position
            attempt["kind"] = "initial" if position == 0 else "repair"
            if position == index:
                attempt["status"] = "infrastructure_failure"
                attempt["failure"] = failure
                attempt["cache"] = {
                    "mode": "read_only",
                    "status": "miss",
                    "key": "b" * 64,
                    "stored": False,
                }
            attempts.append(attempt)
        body["attempts"] = attempts
        return body

    def handle(self, request: httpx2.Request) -> httpx2.Response:
        if request.method == "GET" and request.url.path == "/eval/mode":
            self.mode_requests += 1
            if self.mode is None:
                return httpx2.Response(404)
            return httpx2.Response(200, json={"mode": self.mode})
        payload = json.loads(request.content)
        self.posts.append(payload)
        if self.status != 200:
            return httpx2.Response(self.status, json={"error": "boom"})
        return httpx2.Response(200, json=self.body(payload["case_id"]))


def _fixtures(tmp_path: Path, *, tampered: bool = False) -> Path:
    fixtures = tmp_path / "fixtures" / "demo"
    fixtures.mkdir(parents=True)
    data = b'{"entry": 1}'
    (fixtures / ("a" * 64 + ".json")).write_bytes(data + (b" " if tampered else b""))
    manifest = {
        "manifest_version": "fixtures-manifest-1",
        "entries": {"a" * 64: {"sha256": hashlib.sha256(data).hexdigest(), "cases": []}},
    }
    (fixtures / "MANIFEST.json").write_text(json.dumps(manifest), encoding="utf-8")
    return fixtures


def _report(
    tmp_path: Path, case_ids: list[str], *, barcode_switches: list[str] | None = None
) -> Path:
    """A published report of ``case_ids``: just the members the replay side reads."""
    report = tmp_path / "reports" / "demo"
    report.mkdir(parents=True)
    config: dict[str, Any] = {
        "models_requested": ["claude-haiku-5-5"],
        "prompt_versions": ["extract-003"],
        "max_repairs": ["2"],
    }
    if barcode_switches is not None:
        config["access_key_barcodes"] = barcode_switches
    summary = {"config": config, "cases": [{"case_id": case_id} for case_id in case_ids]}
    (report / "summary.json").write_text(json.dumps(summary), encoding="utf-8")
    run = {"overrides": {"model": "claude-haiku-5-5"}, "reference_date": "2026-10-01"}
    (report / "run.json").write_text(json.dumps(run), encoding="utf-8")
    return report


def _count(tmp_path: Path, report: Path, host: MissHost, fixtures: Path | None = None) -> MissCount:
    return count_misses(
        report,
        fixtures if fixtures is not None else _fixtures(tmp_path),
        cases_dir=CASES_DIR,
        base_url=BASE_URL,
        api_key=API_KEY,
        work_dir=tmp_path / "work",
        transport=host.transport,
    )


# --- count_misses --------------------------------------------------------------------------


def test_tracer_two_misses_of_five_are_counted_by_the_attempt_they_happen_at(
    tmp_path: Path,
) -> None:
    ids = _dev_ids(5)
    host = MissHost({ids[1]: 0, ids[3]: 1})
    result = _count(tmp_path, _report(tmp_path, ids), host)
    assert result == MissCount(
        cases=5, with_miss=2, first_miss_at={0: 1, 1: 1, 2: 0}, new_attempts_at_most=5
    )


def test_a_replay_with_no_miss_counts_zero_everywhere(tmp_path: Path) -> None:
    ids = _dev_ids(3)
    result = _count(tmp_path, _report(tmp_path, ids), MissHost())
    assert result == MissCount(
        cases=3, with_miss=0, first_miss_at={0: 0, 1: 0, 2: 0}, new_attempts_at_most=0
    )


def test_a_miss_at_the_last_attempt_adds_one_new_attempt(tmp_path: Path) -> None:
    ids = _dev_ids(2)
    result = _count(tmp_path, _report(tmp_path, ids), MissHost({ids[0]: 2}))
    assert result.first_miss_at == {0: 0, 1: 0, 2: 1}
    assert result.new_attempts_at_most == 1


def test_every_request_carries_the_barcode_on_read_only_and_a_zero_cost_cap(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ids = _dev_ids(3)
    seen: dict[str, Any] = {}
    real = replay.run_cases

    def spy(*args: Any, **kwargs: Any) -> Any:
        seen.update(kwargs)
        return real(*args, **kwargs)

    monkeypatch.setattr(replay, "run_cases", spy)
    host = MissHost()
    _count(tmp_path, _report(tmp_path, ids), host)
    assert sorted(post["case_id"] for post in host.posts) == sorted(ids)
    for post in host.posts:
        assert post["overrides"]["access_key_barcode"] is True
        assert post["overrides"]["cache_mode"] == "read_only"
        assert post["overrides"]["model"] == "claude-haiku-5-5"
        assert post["reference_date"] == "2026-10-01"
    assert seen["max_cost_usd"] == Decimal(0)
    assert seen["reserve_usd"] == Decimal(0)
    assert seen["on_record"] is None


def test_a_mixed_barcode_switch_report_is_counted_not_refused(tmp_path: Path) -> None:
    """count_misses sets the switch itself, so the recorded ``["false","true"]`` is not needed."""
    ids = _dev_ids(3)
    host = MissHost({ids[0]: 0})
    report = _report(tmp_path, ids, barcode_switches=["false", "true"])
    result = _count(tmp_path, report, host)
    assert result.cases == 3
    assert result.with_miss == 1
    assert [post["overrides"]["access_key_barcode"] for post in host.posts] == [True] * 3


def test_replay_itself_still_refuses_a_mixed_barcode_switch(tmp_path: Path) -> None:
    report = _report(tmp_path, _dev_ids(2), barcode_switches=["false", "true"])
    summary = json.loads((report / "summary.json").read_text(encoding="utf-8"))
    run_json = json.loads((report / "run.json").read_text(encoding="utf-8"))
    with pytest.raises(ReplayRefusal, match="access_key_barcodes holds 2 values"):
        replay.build_overrides(run_json, summary)


def test_a_graded_case_without_case_files_is_refused_with_a_count_and_no_id(
    tmp_path: Path,
) -> None:
    ids = _test_ids(2)
    missing = ["nfe-missing-held-out-1", "nfe-missing-held-out-2"]
    host = MissHost()
    with pytest.raises(ReplayRefusal) as raised:
        _count(tmp_path, _report(tmp_path, [*ids, *missing]), host)
    message = str(raised.value)
    assert "2 graded case(s) have no case files" in message
    for case_id in [*ids, *missing]:
        assert case_id not in message
    assert host.posts == []


@pytest.mark.parametrize("mode", ["live", None], ids=["live-host", "host-without-mode-route"])
def test_a_host_that_does_not_answer_replay_is_refused_before_any_case_is_sent(
    tmp_path: Path, mode: str | None
) -> None:
    host = MissHost(mode=mode)
    with pytest.raises(ReplayRefusal):
        _count(tmp_path, _report(tmp_path, _dev_ids(2)), host)
    assert host.posts == []
    assert host.mode_requests == 1


def test_fixtures_that_fail_verification_are_refused_before_any_request(tmp_path: Path) -> None:
    host = MissHost()
    with pytest.raises(ReplayRefusal, match="failed verification"):
        _count(
            tmp_path,
            _report(tmp_path, _dev_ids(2)),
            host,
            _fixtures(tmp_path, tampered=True),
        )
    assert host.posts == []
    assert host.mode_requests == 0


def test_a_harness_error_is_not_a_count(tmp_path: Path) -> None:
    with pytest.raises(replay.MissCountIncomplete):
        _count(tmp_path, _report(tmp_path, _dev_ids(2)), MissHost(status=502))


# --- the command ---------------------------------------------------------------------------


@pytest.fixture
def count_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Callable[..., Any]:
    """Invoke ``carimbo-evals count-misses`` whose HTTP layer is ``host``'s mock transport, from a
    scratch working directory with a scratch temporary directory."""
    monkeypatch.setenv("CARIMBO_EVAL_API_KEY", API_KEY)
    scratch = tmp_path / "scratch"
    (scratch / "tmp").mkdir(parents=True)
    monkeypatch.chdir(scratch)
    monkeypatch.setenv("TMPDIR", str(scratch / "tmp"))
    monkeypatch.setattr("tempfile.tempdir", str(scratch / "tmp"))

    def invoke(host: MissHost, report: Path, fixtures: Path, *args: str) -> Any:
        monkeypatch.setattr(
            cli, "count_misses", functools.partial(count_misses, transport=host.transport)
        )
        return CliRunner().invoke(
            app,
            [
                "count-misses",
                "--report",
                str(report),
                "--fixtures",
                str(fixtures),
                "--cases",
                str(CASES_DIR),
                "--base-url",
                BASE_URL,
                *args,
            ],
        )

    return invoke


def test_the_command_prints_exactly_one_counts_line_and_leaves_nothing_behind(
    tmp_path: Path, count_cli: Callable[..., Any]
) -> None:
    ids = _dev_ids(5)
    result = count_cli(
        MissHost({ids[1]: 0, ids[3]: 1}), _report(tmp_path, ids), _fixtures(tmp_path)
    )
    assert result.exit_code == 0, result.output
    lines = result.output.splitlines()
    assert len(lines) == 1
    assert LINE.fullmatch(lines[0]), lines[0]
    assert lines[0] == (
        "count-misses demo: cases=5 with_miss=2 first_miss_at=0:1,1:1,2:0 new_attempts_at_most=5"
    )
    scratch = tmp_path / "scratch"
    assert list((scratch / "tmp").iterdir()) == []
    assert not (scratch / "evals").exists()
    assert [path for path in scratch.rglob("*") if path != scratch / "tmp"] == []


def test_the_output_names_no_case_id_status_or_score_even_for_test_split_cases(
    tmp_path: Path, count_cli: Callable[..., Any]
) -> None:
    ids = _test_ids(3)
    assert len(ids) == 3
    result = count_cli(MissHost({ids[0]: 1}), _report(tmp_path, ids), _fixtures(tmp_path))
    assert result.exit_code == 0, result.output
    for case_id in ids:
        assert case_id not in result.output
    for word in ("success", "refused", "validation_failed", "completed", "infrastructure"):
        assert word not in result.output
    assert len(result.output.splitlines()) == 1


def test_a_live_host_exits_2_with_no_request(tmp_path: Path, count_cli: Callable[..., Any]) -> None:
    host = MissHost(mode="live")
    result = count_cli(host, _report(tmp_path, _dev_ids(2)), _fixtures(tmp_path))
    assert result.exit_code == 2, result.output
    assert host.posts == []
    assert "count-misses demo" not in result.output


def test_a_refusal_for_missing_case_files_exits_2_and_prints_no_case_id(
    tmp_path: Path, count_cli: Callable[..., Any]
) -> None:
    ids = _test_ids(2)
    missing = ["nfe-missing-held-out-1"]
    host = MissHost()
    result = count_cli(host, _report(tmp_path, [*ids, *missing]), _fixtures(tmp_path))
    assert result.exit_code == 2, result.output
    assert "1 graded case(s) have no case files" in result.output
    for case_id in [*ids, *missing]:
        assert case_id not in result.output
    assert host.posts == []


def test_a_harness_error_exits_4_and_prints_no_per_case_line(
    tmp_path: Path, count_cli: Callable[..., Any]
) -> None:
    ids = _dev_ids(2)
    result = count_cli(MissHost(status=502), _report(tmp_path, ids), _fixtures(tmp_path))
    assert result.exit_code == 4, result.output
    for case_id in ids:
        assert case_id not in result.output
    assert "count-misses demo" not in result.output
    assert list((tmp_path / "scratch" / "tmp").iterdir()) == []


def test_the_command_needs_the_eval_key_and_has_no_key_or_waiver_option(
    tmp_path: Path, count_cli: Callable[..., Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("CARIMBO_EVAL_API_KEY")
    host = MissHost()
    result = count_cli(host, _report(tmp_path, _dev_ids(1)), _fixtures(tmp_path))
    assert result.exit_code == 2
    assert "CARIMBO_EVAL_API_KEY" in result.output
    assert host.posts == []
    help_text = CliRunner().invoke(app, ["count-misses", "--help"]).output.lower()
    for word in ("allow", "skip", "waive", "key-file", "--api-key"):
        assert word not in help_text
