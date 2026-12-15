"""``carimbo-evals replay``: overrides from the record, the host check, the D-11 exemption and the
score projection (CI-04, D-11, D-12, D-53)."""

from __future__ import annotations

import asyncio
import copy
import functools
import hashlib
import inspect
import json
import os
import stat
from collections.abc import Callable, Iterator
from decimal import Decimal
from pathlib import Path
from typing import Any

import httpx2
import pytest
from typer.testing import CliRunner

from carimbo_evals import cli, decision_grader, decision_summary, replay
from carimbo_evals.cli import app
from carimbo_evals.grader import DEFAULT_TOLERANCE, grade_run
from carimbo_evals.replay import (
    ReplayRefusal,
    build_decision_overrides,
    build_overrides,
    check_replay_host,
    decision_projection,
    projection_differences,
    replay_decision_report,
    replay_report,
    score_projection,
    select_case_ids,
)
from carimbo_evals.runner import DECISION_SPEC, discover_cases, discover_decision_cases, run_cases
from carimbo_evals.summary import write_summary

REPO_ROOT = Path(__file__).resolve().parents[2]
CASES_DIR = REPO_ROOT / "data" / "dataset"
REFUSED_BODY = REPO_ROOT / "data" / "contract" / "eval-responses" / "refused.json"
DEV_SUMMARY = REPO_ROOT / "evals" / "results" / "dev-split-20261106T001800Z" / "summary.json"
API_KEY = "test-eval-key-do-not-leak-0123456789"
BASE_URL = "http://127.0.0.1:5080"
OVERRIDES = {"model": "claude-haiku-4-5", "prompt_version": "extract-003", "max_repairs": 2}


def _manifest() -> dict[str, Any]:
    return json.loads((CASES_DIR / "manifest.json").read_text(encoding="utf-8"))


def _split_ids(split: str, count: int) -> list[str]:
    return [case["case_id"] for case in _manifest()["cases"] if case["split"] == split][:count]


# --- build_overrides -----------------------------------------------------------------------


def _summary(**config: list[Any]) -> dict[str, Any]:
    return {"config": config, "cases": []}


def test_overrides_keep_the_recorded_ones_minus_the_cache_mode_and_force_read_only() -> None:
    run_json = {
        "overrides": {
            "model": "claude-haiku-5-5",
            "effort": "medium",
            "replicate_salt": "r1",
            "cache_mode": "read_write",
        }
    }
    overrides = build_overrides(run_json, _summary(models_requested=["claude-haiku-4-5"]))
    assert overrides == {
        "model": "claude-haiku-5-5",
        "effort": "medium",
        "replicate_salt": "r1",
        "access_key_barcode": False,
        "cache_mode": "read_only",
    }


def test_missing_overrides_are_filled_from_single_valued_config_lists() -> None:
    summary = _summary(
        models_requested=["claude-haiku-4-5"],
        prompt_versions=["extract-003"],
        max_repairs=["2"],
        efforts=["high"],
    )
    overrides = build_overrides({"overrides": {"cache_mode": "read_write"}}, summary)
    assert overrides == {
        "model": "claude-haiku-4-5",
        "prompt_version": "extract-003",
        "max_repairs": 2,
        "effort": "high",
        "access_key_barcode": False,
        "cache_mode": "read_only",
    }
    assert type(overrides["max_repairs"]) is int


def test_empty_optional_config_lists_leave_the_member_out_so_the_host_default_applies() -> None:
    summary = _summary(models_requested=["claude-haiku-4-5"], efforts=[], prompt_versions=[])
    assert build_overrides({"overrides": None}, summary) == {
        "model": "claude-haiku-4-5",
        "access_key_barcode": False,
        "cache_mode": "read_only",
    }


@pytest.mark.parametrize(
    ("config_key", "member"),
    [
        ("models_requested", "model"),
        ("prompt_versions", "prompt_version"),
        ("max_repairs", "max_repairs"),
        ("efforts", "effort"),
    ],
)
def test_a_needed_config_list_with_more_than_one_value_is_refused(
    config_key: str, member: str
) -> None:
    config: dict[str, list[Any]] = {"models_requested": ["claude-haiku-4-5"]}
    config[config_key] = ["1", "2"]
    with pytest.raises(ReplayRefusal, match=f"overrides.{member}"):
        build_overrides({"overrides": {}}, _summary(**config))


def test_a_model_found_in_neither_run_json_nor_the_config_is_refused() -> None:
    with pytest.raises(ReplayRefusal, match=r"overrides\.model"):
        build_overrides({"overrides": {"cache_mode": "read_write"}}, _summary(models_requested=[]))


def test_a_config_list_is_not_consulted_when_run_json_already_has_the_override() -> None:
    summary = _summary(models_requested=["a", "b"], efforts=["low", "high"])
    run_json = {"overrides": {"model": "claude-haiku-5-5", "effort": "low"}}
    assert build_overrides(run_json, summary)["model"] == "claude-haiku-5-5"


# --- the barcode switch (D-64) ------------------------------------------------------------


def test_a_phase_6_summary_without_access_key_barcodes_replays_with_the_barcode_off() -> None:
    summary = _summary(models_requested=["claude-haiku-5-5"])
    assert build_overrides({"overrides": {}}, summary)["access_key_barcode"] is False


def test_an_empty_access_key_barcodes_list_replays_with_the_barcode_off() -> None:
    summary = _summary(models_requested=["claude-haiku-5-5"], access_key_barcodes=[])
    assert build_overrides({"overrides": {}}, summary)["access_key_barcode"] is False


@pytest.mark.parametrize(("value", "expected"), [("true", True), ("false", False)])
def test_a_single_valued_access_key_barcodes_entry_is_sent_as_that_boolean(
    value: str, expected: bool
) -> None:
    summary = _summary(models_requested=["claude-haiku-5-5"], access_key_barcodes=[value])
    overrides = build_overrides({"overrides": {}}, summary)
    assert overrides["access_key_barcode"] is expected


@pytest.mark.parametrize("values", [["true", "false"], ["yes"], ["True"]])
def test_an_access_key_barcodes_entry_with_two_values_or_another_value_is_refused(
    values: list[str],
) -> None:
    summary = _summary(models_requested=["claude-haiku-5-5"], access_key_barcodes=values)
    with pytest.raises(ReplayRefusal, match="access_key_barcode"):
        build_overrides({"overrides": {}}, summary)


def test_a_recorded_access_key_barcode_override_is_kept() -> None:
    summary = _summary(models_requested=["claude-haiku-5-5"], access_key_barcodes=["false"])
    run_json = {"overrides": {"access_key_barcode": True}}
    assert build_overrides(run_json, summary)["access_key_barcode"] is True


def test_the_gate_baseline_replay_sends_the_same_barcode_value_as_the_report_replay(
    tmp_path: Path,
) -> None:
    ids = _split_ids("dev", 2)
    report = _published(tmp_path, ids)
    fixtures = _fixtures(tmp_path)
    by_report, by_baseline = MockHost(), MockHost()
    replay_report(
        report,
        fixtures,
        cases_dir=CASES_DIR,
        base_url=BASE_URL,
        api_key=API_KEY,
        out_dir=tmp_path / "out-report",
        transport=by_report.transport,
    )
    replay.replay_baseline(
        {
            "source": str(report),
            "fixtures": str(fixtures),
            "declared_exclusions": [],
            "cases": ids,
        },
        cases_dir=CASES_DIR,
        base_url=BASE_URL,
        api_key=API_KEY,
        out_dir=tmp_path / "out-baseline",
        transport=by_baseline.transport,
    )
    sent_by_report = {post["overrides"]["access_key_barcode"] for post in by_report.posts}
    sent_by_baseline = {post["overrides"]["access_key_barcode"] for post in by_baseline.posts}
    published = json.loads((report / "summary.json").read_text(encoding="utf-8"))
    recorded = {value == "true" for value in published["config"]["access_key_barcodes"]}
    assert sent_by_report == sent_by_baseline == recorded
    assert len(recorded) == 1


def test_every_committed_report_without_access_key_barcodes_replays_with_the_barcode_off() -> None:
    """A report directory added later cannot silently replay with the barcode on (D-64)."""
    summaries = sorted((REPO_ROOT / "evals" / "reports").glob("*/summary.json"))
    assert summaries
    for path in summaries:
        summary = json.loads(path.read_text(encoding="utf-8"))
        run_json = json.loads((path.parent / "run.json").read_text(encoding="utf-8"))
        overrides = build_overrides(run_json, summary)
        if "access_key_barcodes" in summary.get("config", {}):
            assert isinstance(overrides["access_key_barcode"], bool), path
        else:
            assert overrides["access_key_barcode"] is False, path


# --- the selection -------------------------------------------------------------------------


def _graded(ids: list[str]) -> dict[str, Any]:
    return {"cases": [{"case_id": case_id} for case_id in ids]}


def test_the_selection_is_the_cases_the_published_summary_graded_not_run_json() -> None:
    ids = ["nfe-0001", "nfe-0002", "nfe-0100"]
    assert select_case_ids(_graded(ids), CASES_DIR) == ids


def test_ci_subset_intersects_with_the_manifest_subset_and_exclude_removes_cases() -> None:
    subset = _manifest()["ci_subset"]
    ids = [*subset[:4], "nfe-0001"]
    assert "nfe-0001" not in subset
    assert select_case_ids(_graded(ids), CASES_DIR, ci_subset=True) == subset[:4]
    assert select_case_ids(_graded(ids), CASES_DIR, exclude=(subset[0],)) == ids[1:]


def test_an_exclude_that_names_a_case_outside_the_selection_is_refused() -> None:
    with pytest.raises(ReplayRefusal, match="nfe-0099"):
        select_case_ids(_graded(["nfe-0001"]), CASES_DIR, exclude=("nfe-0099",))


def test_a_selection_emptied_by_exclude_is_refused() -> None:
    with pytest.raises(ReplayRefusal, match="no case left"):
        select_case_ids(_graded(["nfe-0001"]), CASES_DIR, exclude=("nfe-0001",))


# --- check_replay_host ---------------------------------------------------------------------


def _mode_transport(response: Callable[[httpx2.Request], httpx2.Response]) -> httpx2.MockTransport:
    return httpx2.MockTransport(response)


def test_a_host_that_answers_replay_is_accepted() -> None:
    transport = _mode_transport(lambda request: httpx2.Response(200, json={"mode": "replay"}))
    check_replay_host(BASE_URL, transport=transport)


def test_a_live_host_is_refused_naming_the_mode() -> None:
    transport = _mode_transport(lambda request: httpx2.Response(200, json={"mode": "live"}))
    with pytest.raises(ReplayRefusal, match="live"):
        check_replay_host(BASE_URL, transport=transport)


def test_a_host_with_no_mode_route_is_refused() -> None:
    transport = _mode_transport(lambda request: httpx2.Response(404))
    with pytest.raises(ReplayRefusal, match="404"):
        check_replay_host(BASE_URL, transport=transport)


def test_a_host_that_does_not_answer_is_refused() -> None:
    def down(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("no route", request=request)

    with pytest.raises(ReplayRefusal, match="did not answer"):
        check_replay_host(BASE_URL, transport=_mode_transport(down))


@pytest.mark.parametrize("body", [b"not json", b'["replay"]', b'{"mode": 1}', b"{}"])
def test_a_body_that_is_not_the_mode_object_is_refused(body: bytes) -> None:
    transport = _mode_transport(lambda request: httpx2.Response(200, content=body))
    with pytest.raises(ReplayRefusal):
        check_replay_host(BASE_URL, transport=transport)


# --- the projection ------------------------------------------------------------------------


@pytest.fixture(scope="module")
def dev_summary() -> dict[str, Any]:
    return json.loads(DEV_SUMMARY.read_text(encoding="utf-8"))


def _floats(value: Any) -> list[Any]:
    if isinstance(value, float):
        return [value]
    if isinstance(value, dict):
        return [found for child in value.values() for found in _floats(child)]
    if isinstance(value, list):
        return [found for child in value for found in _floats(child)]
    return []


def test_the_projection_holds_no_rate_interval_or_other_float(dev_summary: dict[str, Any]) -> None:
    projection = score_projection(dev_summary)
    assert _floats(projection) == []
    assert projection["counts"]["total"] == 51
    assert projection["headline"]["dev"]["text"]["cases"] == 30
    assert projection["field_accuracy"]["number"] == {"correct": 41, "n": 51}
    assert projection["items"]["dev"] == {"matched": 691, "predicted_rows": 862, "true_rows": 828}
    assert projection["silent_errors"]["dev"] == {"silent": 4, "payment": 0, "other": 4}
    assert projection["failure_tag_counts"]["invented_row"] == 172
    case = projection["cases"]["nfe-0001"]
    assert case["status"] == "validation_failed"
    assert case["wrong"] == [["issuer.cnpj", "untagged"]]


def test_the_projection_ignores_run_identity_cache_cost_latency_and_pricing(
    dev_summary: dict[str, Any],
) -> None:
    other = copy.deepcopy(dev_summary)
    other["run_id"] = "another-run"
    other["meta"] = {"graded_at": "2030-01-01T00:00:00Z"}
    other["cache"] = {"answered_attempts": 125, "hit_rate": 1.0, "hits": 125}
    other["totals"]["cost_usd"] = "0.00000000"
    other["latency_ms"] = {"p50": 1, "p95": 2}
    other["model_latency_ms"] = {"p50": 1, "p95": 2}
    other["config"]["cache_modes"] = ["read_only"]
    other["config"]["pricing_versions"] = ["anthropic-2030-01-01"]
    for case in other["cases"]:
        case["cost_usd"], case["latency_ms"], case["cache_hits"] = "0.00000000", 1, 9
    assert score_projection(other) == score_projection(dev_summary)


def test_infrastructure_failure_and_harness_error_are_one_excluded_status(
    dev_summary: dict[str, Any],
) -> None:
    first, second = copy.deepcopy(dev_summary), copy.deepcopy(dev_summary)
    for summary, status in ((first, "infrastructure_failure"), (second, "harness_error")):
        summary["cases"][0]["status"] = status
        summary["cases"][0]["correct"] = None
        summary["counts"]["validation_failed"] -= 1
        summary["counts"][status] += 1
    assert score_projection(first) == score_projection(second)
    assert score_projection(first)["counts"]["excluded"] == 1
    assert score_projection(first)["cases"]["nfe-0001"]["status"] == "excluded"


def test_a_summary_without_the_supplementary_block_is_not_compared_on_it(
    dev_summary: dict[str, Any],
) -> None:
    expected = score_projection(dev_summary)
    assert "supplementary" not in expected
    actual = copy.deepcopy(expected)
    actual["supplementary"] = {"dev": {"image_without_recipient_name": {"cases": 21}}}
    assert projection_differences(expected, actual) == []
    assert projection_differences(actual, expected) != []


def test_differences_name_each_differing_case_and_key_with_both_values(
    dev_summary: dict[str, Any],
) -> None:
    expected = score_projection(dev_summary)
    actual = copy.deepcopy(expected)
    actual["cases"]["nfe-0001"]["status"] = "success"
    actual["cases"]["nfe-0001"]["wrong"] = []
    actual["cases"]["nfe-0002"]["correct"] = True
    del actual["cases"]["nfe-0004"]
    actual["headline"]["dev"]["text"]["correct"] += 1
    actual["failure_tag_counts"]["invented_row"] += 3
    lines = projection_differences(expected, actual)
    assert 'case nfe-0001 status: expected "validation_failed", actual "success"' in lines
    assert 'case nfe-0001 wrong: expected [["issuer.cnpj", "untagged"]], actual []' in lines
    assert any(line.startswith("case nfe-0002 correct: expected ") for line in lines)
    assert "case nfe-0004: in the published summary, absent from the replay" in lines
    assert "headline.dev.text.correct: expected 12, actual 13" in lines
    assert "failure_tag_counts.invented_row: expected 172, actual 175" in lines
    assert len(lines) == 6


def test_equal_projections_have_no_differences(dev_summary: dict[str, Any]) -> None:
    projection = score_projection(dev_summary)
    assert projection_differences(projection, copy.deepcopy(projection)) == []


# --- replay_report and the CLI over a mock host --------------------------------------------


class MockHost:
    """A mock Api: GET /eval/mode, and POST /eval/extractions answered with a stored refusal."""

    def __init__(self, mode: str | None = "replay", incurred: str = "0.00000000") -> None:
        self.mode = mode
        self.incurred = incurred
        self.posts: list[dict[str, Any]] = []
        self.mode_requests = 0
        self.transport = httpx2.MockTransport(self.handle)

    def body(self, case_id: str) -> dict[str, Any]:
        body = json.loads(REFUSED_BODY.read_text(encoding="utf-8"))
        body["case_id"] = case_id
        body["incurred_cost_usd"] = self.incurred
        attempt = body["attempts"][0]
        attempt["incurred_cost_usd"] = self.incurred
        attempt["http_attempts"] = 0
        attempt["cache"] = {"mode": "read_only", "status": "hit", "key": "a" * 64, "stored": False}
        return body

    def handle(self, request: httpx2.Request) -> httpx2.Response:
        if request.method == "GET" and request.url.path == "/eval/mode":
            self.mode_requests += 1
            if self.mode is None:
                return httpx2.Response(404)
            return httpx2.Response(200, json={"mode": self.mode})
        payload = json.loads(request.content)
        self.posts.append(payload)
        return httpx2.Response(200, json=self.body(payload["case_id"]))


def _fixtures(tmp_path: Path, entries: dict[str, bytes] | None = None) -> Path:
    fixtures = tmp_path / "fixtures" / "demo"
    fixtures.mkdir(parents=True)
    manifest: dict[str, Any] = {"manifest_version": "fixtures-manifest-1", "entries": {}}
    for key, data in (entries or {}).items():
        (fixtures / f"{key}.json").write_bytes(data)
        manifest["entries"][key] = {"sha256": hashlib.sha256(data).hexdigest(), "cases": []}
    (fixtures / "MANIFEST.json").write_text(json.dumps(manifest), encoding="utf-8")
    return fixtures


def _published(tmp_path: Path, case_ids: list[str]) -> Path:
    """A published report of ``case_ids``: graded from records the mock host produced."""
    host = MockHost()
    prep = tmp_path / "prep"
    cases = {case.case_id: case for case in discover_cases(CASES_DIR)}
    asyncio.run(
        run_cases(
            [cases[case_id] for case_id in case_ids],
            base_url=BASE_URL,
            api_key=API_KEY,
            out_dir=prep,
            run_id="published",
            reference_date="2026-10-01",
            overrides={**OVERRIDES, "cache_mode": "read_write"},
            transport=host.transport,
        )
    )
    write_summary(prep, grade_run(prep, CASES_DIR, resamples=50))
    report = tmp_path / "reports" / "demo"
    report.mkdir(parents=True)
    for name in ("summary.json", "summary.md", "run.json"):
        (report / name).write_bytes((prep / name).read_bytes())
    return report


@pytest.fixture
def replay_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Callable[..., Any]:
    """Invoke ``carimbo-evals replay`` whose HTTP layer is ``host``'s mock transport."""
    monkeypatch.setenv("CARIMBO_EVAL_API_KEY", API_KEY)

    def invoke(host: MockHost, report: Path, fixtures: Path, *args: str) -> Any:
        monkeypatch.setattr(
            cli, "replay_report", functools.partial(replay_report, transport=host.transport)
        )
        return CliRunner().invoke(
            app,
            [
                "replay",
                "--report",
                str(report),
                "--fixtures",
                str(fixtures),
                "--cases",
                str(CASES_DIR),
                "--base-url",
                BASE_URL,
                "--out",
                str(tmp_path / "replay-out"),
                *args,
            ],
        )

    return invoke


def test_test_split_cases_replay_on_a_replay_mode_host_without_any_allow_flag(
    tmp_path: Path, replay_cli: Callable[..., Any]
) -> None:
    ids = _split_ids("test", 2)
    assert len(ids) == 2
    report = _published(tmp_path, ids)
    published = json.loads((report / "summary.json").read_text(encoding="utf-8"))
    assert {case["split"] for case in published["cases"]} == {"test"}
    host = MockHost("replay")
    result = replay_cli(host, report, _fixtures(tmp_path))
    assert result.exit_code == 0, result.output
    assert "replay matches demo: 2 cases" in result.output
    assert sorted(post["case_id"] for post in host.posts) == sorted(ids)
    assert all(post["overrides"]["cache_mode"] == "read_only" for post in host.posts)
    assert all(post["overrides"]["model"] == "claude-haiku-4-5" for post in host.posts)
    assert all(post["reference_date"] == "2026-10-01" for post in host.posts)
    records = (tmp_path / "replay-out" / "cases.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(records) == 2
    assert (tmp_path / "replay-out" / "summary.json").is_file()


@pytest.mark.parametrize("mode", ["live", None], ids=["live-host", "host-without-mode-route"])
def test_test_split_cases_are_refused_on_a_live_or_mode_less_host_with_no_request_and_no_out(
    tmp_path: Path, replay_cli: Callable[..., Any], mode: str | None
) -> None:
    ids = _split_ids("test", 2)
    report = _published(tmp_path, ids)
    host = MockHost(mode)
    result = replay_cli(host, report, _fixtures(tmp_path))
    assert result.exit_code == 2, result.output
    assert host.posts == []
    assert host.mode_requests == 1
    assert not (tmp_path / "replay-out").exists()


def test_run_still_refuses_a_test_split_case_without_the_flag_and_replay_has_no_such_option(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CARIMBO_EVAL_API_KEY", API_KEY)
    [test_id] = _split_ids("test", 1)
    out = tmp_path / "run-refused"
    refused = CliRunner().invoke(
        app, ["run", "--cases", str(CASES_DIR), "--case", test_id, "--out", str(out)]
    )
    assert refused.exit_code == 2
    assert "D-48" in refused.output
    assert not out.exists()
    help_text = CliRunner().invoke(app, ["replay", "--help"]).output
    assert "--allow-test-split" not in help_text
    assert "allow" not in help_text.lower()


def test_run_cases_has_no_allow_parameter() -> None:
    assert not [name for name in inspect.signature(run_cases).parameters if "allow" in name]


def test_replay_calls_run_cases_with_a_cost_cap_and_reserve_of_zero_and_the_recorded_date(
    tmp_path: Path, replay_cli: Callable[..., Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    report = _published(tmp_path, _split_ids("dev", 2))
    seen: dict[str, Any] = {}
    real = replay.run_cases

    def spy(*args: Any, **kwargs: Any) -> Any:
        seen.update(kwargs)
        return real(*args, **kwargs)

    monkeypatch.setattr(replay, "run_cases", spy)
    result = replay_cli(MockHost(), report, _fixtures(tmp_path))
    assert result.exit_code == 0, result.output
    assert seen["max_cost_usd"] == Decimal(0)
    assert seen["reserve_usd"] == Decimal(0)
    assert seen["reference_date"] == "2026-10-01"
    assert seen["overrides"]["cache_mode"] == "read_only"


def test_an_incurred_cost_stops_the_replay_at_once_and_exits_4(
    tmp_path: Path, replay_cli: Callable[..., Any]
) -> None:
    report = _published(tmp_path, _split_ids("dev", 3))
    host = MockHost(incurred="0.00011000")
    result = replay_cli(host, report, _fixtures(tmp_path), "--concurrency", "1")
    assert result.exit_code == 4, result.output
    assert len(host.posts) == 1
    assert "cost_cap" in result.output


def test_a_projection_difference_exits_1_listing_each_on_its_own_line(
    tmp_path: Path, replay_cli: Callable[..., Any]
) -> None:
    ids = _split_ids("dev", 2)
    report = _published(tmp_path, ids)
    published = json.loads((report / "summary.json").read_text(encoding="utf-8"))
    published["cases"][0]["status"] = "success"
    (report / "summary.json").write_text(json.dumps(published), encoding="utf-8")
    result = replay_cli(MockHost(), report, _fixtures(tmp_path))
    assert result.exit_code == 1, result.output
    lines = result.output.splitlines()
    assert any(line.startswith(f'case {ids[0]} status: expected "success"') for line in lines)
    assert "replay matches" not in result.output


def test_a_published_summary_without_a_tolerance_is_regraded_at_the_grader_default(
    tmp_path: Path, replay_cli: Callable[..., Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    # IN-01: the fallback used to be 0.01, a tolerance the grader never defaults to.
    report = _published(tmp_path, _split_ids("dev", 1))
    published = json.loads((report / "summary.json").read_text(encoding="utf-8"))
    del published["tolerance"]
    (report / "summary.json").write_text(json.dumps(published), encoding="utf-8")
    seen: dict[str, Any] = {}
    real = replay.grade_run

    def spy(*args: Any, **kwargs: Any) -> Any:
        seen.update(kwargs)
        return real(*args, **kwargs)

    monkeypatch.setattr(replay, "grade_run", spy)
    result = replay_cli(MockHost(), report, _fixtures(tmp_path))
    assert result.exit_code == 0, result.output
    assert seen["tolerance"] == DEFAULT_TOLERANCE == Decimal("0.00")


@pytest.mark.parametrize(
    ("member", "value"),
    [("headline", [1]), ("field_accuracy", "all"), ("failure_tags", {"counts": [1]})],
)
def test_a_published_summary_with_a_malformed_projected_member_is_refused_before_any_request(
    tmp_path: Path, replay_cli: Callable[..., Any], member: str, value: Any
) -> None:
    # IN-03: a refusal (exit 2), not an AttributeError out of the projection.
    report = _published(tmp_path, _split_ids("dev", 1))
    published = json.loads((report / "summary.json").read_text(encoding="utf-8"))
    published[member] = value
    (report / "summary.json").write_text(json.dumps(published), encoding="utf-8")
    host = MockHost()
    result = replay_cli(host, report, _fixtures(tmp_path))
    assert result.exit_code == 2, result.output
    assert "not an object" in result.output
    assert host.posts == [] and host.mode_requests == 0
    assert not (tmp_path / "replay-out").exists()


def test_a_narrowed_replay_compares_only_the_selected_cases(
    tmp_path: Path, replay_cli: Callable[..., Any]
) -> None:
    ids = _split_ids("dev", 3)
    report = _published(tmp_path, ids)
    host = MockHost()
    result = replay_cli(host, report, _fixtures(tmp_path), "--exclude", ids[2])
    assert result.exit_code == 0, result.output
    assert "replay matches demo: 2 of 3 published cases" in result.output
    assert sorted(post["case_id"] for post in host.posts) == sorted(ids[:2])


def test_a_fixture_that_fails_verification_is_refused_naming_the_key_before_any_request(
    tmp_path: Path, replay_cli: Callable[..., Any]
) -> None:
    report = _published(tmp_path, _split_ids("dev", 1))
    key = "e" * 64
    fixtures = _fixtures(tmp_path, {key: b'{"entry_version": "x"}\n'})
    (fixtures / f"{key}.json").write_bytes(b'{"entry_version": "y"}\n')
    host = MockHost()
    result = replay_cli(host, report, fixtures)
    assert result.exit_code == 2, result.output
    assert key in result.output
    assert host.posts == [] and host.mode_requests == 0
    assert not (tmp_path / "replay-out").exists()


def test_a_report_without_run_json_is_refused(
    tmp_path: Path, replay_cli: Callable[..., Any]
) -> None:
    report = _published(tmp_path, _split_ids("dev", 1))
    (report / "run.json").unlink()
    result = replay_cli(MockHost(), report, _fixtures(tmp_path))
    assert result.exit_code == 2
    assert "run.json" in result.output


def test_the_key_is_required_and_there_is_no_key_option(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("CARIMBO_EVAL_API_KEY", raising=False)
    result = CliRunner().invoke(app, ["replay", "--report", str(tmp_path)])
    assert result.exit_code == 2
    assert "CARIMBO_EVAL_API_KEY" in result.output


@pytest.fixture
def read_only_tree() -> Iterator[Callable[[Path], None]]:
    changed: list[tuple[Path, int]] = []

    def lock(root: Path) -> None:
        for path in (*sorted(root.rglob("*")), root):
            changed.append((path, stat.S_IMODE(path.stat().st_mode)))
            path.chmod(0o555 if path.is_dir() else 0o444)

    yield lock
    for path, mode in reversed(changed):
        path.chmod(mode)


@pytest.mark.skipif(os.geteuid() == 0, reason="root ignores file permissions")
def test_replay_never_writes_to_the_fixtures_directory(
    tmp_path: Path,
    replay_cli: Callable[..., Any],
    read_only_tree: Callable[[Path], None],
) -> None:
    report = _published(tmp_path, _split_ids("dev", 2))
    key = "f" * 64
    fixtures = _fixtures(tmp_path, {key: b'{"entry_version": "llm-cache-entry-3"}\n'})
    before = {path.name: path.read_bytes() for path in fixtures.iterdir()}
    read_only_tree(fixtures)
    result = replay_cli(MockHost(), report, fixtures)
    assert result.exit_code == 0, result.output
    assert {path.name: path.read_bytes() for path in fixtures.iterdir()} == before


# --- decision reports (D-06, D-65) ---------------------------------------------------------

DECISION_DIR = REPO_ROOT / "data" / "decision"
DECISION_RESPONSES = REPO_ROOT / "data" / "contract" / "decision-responses"
DECISION_MODEL = "claude-haiku-5-5"
DECISION_OVERRIDES = {"model": DECISION_MODEL, "replicate_salt": "r1"}
# dc-001 is approved by the model; the recipient guard overrides the scripted approve of dc-004.
DECISION_IDS = ["dc-001", "dc-004"]


def _golden(name: str) -> dict[str, Any]:
    return json.loads((DECISION_RESPONSES / f"{name}.json").read_text(encoding="utf-8"))


def _decision_body(case_id: str, *, decided_by: str | None = None) -> dict[str, Any]:
    """The stored answer of a replay host: a golden response whose model steps are cache hits."""
    body = _golden("recipient_guard_override" if case_id == "dc-004" else "cache_hit")
    body["case_id"] = case_id
    body["incurred_cost_usd"] = "0.00000000"
    for index, step in enumerate(body["steps"]):
        key = hashlib.sha256(f"{case_id}-{index}".encode()).hexdigest()
        step["cache"] = {"mode": "read_only", "status": "hit", "key": key, "stored": False}
        step["http_attempts"] = 0
    if decided_by is not None:
        body["outcome"]["decided_by"] = decided_by
    return body


class MockDecisionHost:
    """A mock Api: GET /eval/mode and POST /eval/decisions answered from the golden responses."""

    def __init__(self, mode: str | None = "replay", changed: dict[str, str] | None = None) -> None:
        self.mode = mode
        self.changed = changed or {}
        self.posts: list[dict[str, Any]] = []
        self.mode_requests = 0
        self.transport = httpx2.MockTransport(self.handle)

    def handle(self, request: httpx2.Request) -> httpx2.Response:
        if request.method == "GET" and request.url.path == "/eval/mode":
            self.mode_requests += 1
            if self.mode is None:
                return httpx2.Response(404)
            return httpx2.Response(200, json={"mode": self.mode})
        assert request.url.path == "/eval/decisions"
        payload = json.loads(request.content)
        self.posts.append(payload)
        case_id = payload["case_id"]
        return httpx2.Response(
            200, json=_decision_body(case_id, decided_by=self.changed.get(case_id))
        )


def _published_decisions(tmp_path: Path, case_ids: list[str] | None = None) -> Path:
    """A published decision report of ``case_ids``, graded from records the mock host produced."""
    prep = tmp_path / "prep"
    cases = {case.case_id: case for case in discover_decision_cases(DECISION_DIR)}
    asyncio.run(
        run_cases(
            [cases[case_id] for case_id in case_ids or DECISION_IDS],
            spec=DECISION_SPEC,
            base_url=BASE_URL,
            api_key=API_KEY,
            out_dir=prep,
            run_id="published",
            overrides={**DECISION_OVERRIDES, "cache_mode": "read_write"},
            transport=MockDecisionHost().transport,
        )
    )
    decision_summary.write_summary(prep, decision_grader.grade_run(prep, DECISION_DIR))
    report = tmp_path / "reports" / "demo"
    report.mkdir(parents=True)
    for name in ("summary.json", "summary.md", "run.json"):
        (report / name).write_bytes((prep / name).read_bytes())
    return report


@pytest.fixture
def decision_replay_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Callable[..., Any]:
    """Invoke ``carimbo-evals replay`` on a decision report whose HTTP layer is a mock host."""
    monkeypatch.setenv("CARIMBO_EVAL_API_KEY", API_KEY)

    def invoke(host: MockDecisionHost, report: Path, fixtures: Path, *args: str) -> Any:
        monkeypatch.setattr(
            cli,
            "replay_decision_report",
            functools.partial(replay_decision_report, transport=host.transport),
        )
        return CliRunner().invoke(
            app,
            [
                "replay",
                "--report",
                str(report),
                "--fixtures",
                str(fixtures),
                "--base-url",
                BASE_URL,
                "--out",
                str(tmp_path / "replay-out"),
                *args,
            ],
        )

    return invoke


def test_a_decision_replay_sends_the_recorded_model_and_salt_read_only_and_matches(
    tmp_path: Path, decision_replay_cli: Callable[..., Any]
) -> None:
    report = _published_decisions(tmp_path)
    host = MockDecisionHost()
    result = decision_replay_cli(host, report, _fixtures(tmp_path))
    assert result.exit_code == 0, result.output
    assert "replay matches demo: 2 cases" in result.output
    assert sorted(post["case_id"] for post in host.posts) == DECISION_IDS
    for post in host.posts:
        assert post["contract_version"] == "decision-2"
        assert post["overrides"] == {**DECISION_OVERRIDES, "cache_mode": "read_only"}
    run = json.loads((tmp_path / "replay-out" / "run.json").read_text(encoding="utf-8"))
    assert Decimal(run["spent_usd"]) == 0
    assert (tmp_path / "replay-out" / "summary.json").is_file()


def test_a_decision_replay_refuses_a_host_that_does_not_answer_replay_before_any_case(
    tmp_path: Path, decision_replay_cli: Callable[..., Any]
) -> None:
    report = _published_decisions(tmp_path)
    host = MockDecisionHost(mode="live")
    result = decision_replay_cli(host, report, _fixtures(tmp_path))
    assert result.exit_code == 2, result.output
    assert "live" in result.output
    assert host.posts == [] and host.mode_requests == 1
    assert not (tmp_path / "replay-out").exists()


def test_a_decision_replay_refuses_fixtures_that_fail_verification_before_any_request(
    tmp_path: Path, decision_replay_cli: Callable[..., Any]
) -> None:
    report = _published_decisions(tmp_path)
    key = "e" * 64
    fixtures = _fixtures(tmp_path, {key: b'{"entry_version": "x"}\n'})
    (fixtures / f"{key}.json").write_bytes(b'{"entry_version": "y"}\n')
    host = MockDecisionHost()
    result = decision_replay_cli(host, report, fixtures)
    assert result.exit_code == 2, result.output
    assert key in result.output
    assert host.posts == [] and host.mode_requests == 0
    assert not (tmp_path / "replay-out").exists()


def test_a_changed_decided_by_is_a_difference_naming_the_case_and_the_key(
    tmp_path: Path, decision_replay_cli: Callable[..., Any]
) -> None:
    report = _published_decisions(tmp_path)
    host = MockDecisionHost(changed={"dc-004": "model"})
    result = decision_replay_cli(host, report, _fixtures(tmp_path))
    assert result.exit_code == 1, result.output
    lines = result.output.splitlines()
    assert 'case dc-004 decided_by: expected "recipient_guard", actual "model"' in lines
    assert not any(line.startswith("case dc-001") for line in lines)
    assert "replay matches" not in result.output


def test_identical_decision_projections_have_no_difference(tmp_path: Path) -> None:
    published = _published_decisions(tmp_path)
    summary = json.loads((published / "summary.json").read_text(encoding="utf-8"))
    assert projection_differences(decision_projection(summary), decision_projection(summary)) == []


@pytest.mark.parametrize("option", [["--ci-subset"], ["--exclude", "dc-001"]])
def test_a_decision_report_refuses_ci_subset_and_exclude_before_any_request(
    tmp_path: Path, decision_replay_cli: Callable[..., Any], option: list[str]
) -> None:
    report = _published_decisions(tmp_path)
    host = MockDecisionHost()
    result = decision_replay_cli(host, report, _fixtures(tmp_path), *option)
    assert result.exit_code == 2, result.output
    assert "decision report" in result.output
    assert host.posts == [] and host.mode_requests == 0


def test_replay_decision_report_refuses_an_extraction_summary(tmp_path: Path) -> None:
    report = tmp_path / "report"
    report.mkdir()
    (report / "summary.json").write_text(json.dumps({"summary_version": 4}), encoding="utf-8")
    (report / "run.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ReplayRefusal, match="not a decision summary"):
        replay_decision_report(
            report,
            _fixtures(tmp_path),
            cases_dir=DECISION_DIR,
            base_url=BASE_URL,
            api_key=API_KEY,
            out_dir=tmp_path / "out",
        )


def test_decision_overrides_keep_the_recorded_ones_minus_the_cache_mode_plus_read_only() -> None:
    run_json = {"overrides": {**DECISION_OVERRIDES, "cache_mode": "read_write"}}
    overrides = build_decision_overrides(run_json, {"config": {"models": ["other"]}})
    assert overrides == {**DECISION_OVERRIDES, "cache_mode": "read_only"}


def test_a_missing_decision_model_is_filled_from_a_single_valued_config() -> None:
    summary = {"config": {"models": [DECISION_MODEL]}}
    overrides = build_decision_overrides({"overrides": {"cache_mode": "off"}}, summary)
    assert overrides == {"model": DECISION_MODEL, "cache_mode": "read_only"}


@pytest.mark.parametrize("models", [[], ["a", "b"]])
def test_a_decision_model_found_nowhere_or_ambiguous_is_refused(models: list[str]) -> None:
    with pytest.raises(ReplayRefusal, match=r"overrides\.model|models"):
        build_decision_overrides({"overrides": None}, {"config": {"models": models}})


def test_the_decision_projection_keeps_the_integer_scores_and_nothing_that_moves() -> None:
    summary = {
        "accuracy": {"n": 2, "correct": 2, "rate": 1.0},
        "model_accuracy": {"n": 2, "correct": 1, "rate": 0.5},
        "guard": {"checked": 1, "overridden": 0},
        "recipient_guard": {"checked": 2, "overridden": 1},
        "totals": {"cost_usd": "0.01"},
        "cases": [
            {
                "case_id": "dc-001",
                "status": "infrastructure_failure",
                "latency_ms": 5,
                "cost_usd": "0.01",
            },
            {
                "case_id": "dc-004",
                "status": "decided",
                "decision": "reject",
                "cause": "none",
                "decision_correct": True,
                "model_decision_correct": False,
                "decided_by": "recipient_guard",
                "guard_overridden": False,
                "recipient_guard_overridden": True,
                "latency_ms": 9,
            },
        ],
    }
    projection = decision_projection(summary)
    assert projection["accuracy"] == {"n": 2, "correct": 2}
    assert projection["model_accuracy"] == {"n": 2, "correct": 1}
    assert projection["guard"] == {"checked": 1, "overridden": 0}
    assert projection["recipient_guard"] == {"checked": 2, "overridden": 1}
    assert projection["cases"]["dc-001"]["status"] == "excluded"
    assert projection["cases"]["dc-004"] == {
        "status": "decided",
        "decision": "reject",
        "cause": "none",
        "correct": True,
        "model_decision_correct": False,
        "decided_by": "recipient_guard",
        "guard_overridden": False,
        "recipient_guard_overridden": True,
    }
    assert "latency_ms" not in json.dumps(projection)
