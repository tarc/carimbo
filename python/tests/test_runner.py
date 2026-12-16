"""EVAL-01: bounded concurrency, a tested cost cap, resume, and a CLI with defined exit codes."""

from __future__ import annotations

import asyncio
import functools
import json
import re
from collections.abc import Callable
from decimal import Decimal
from pathlib import Path
from typing import Any

import httpx2
import pytest
from typer.testing import CliRunner

from carimbo_evals import cli, runner
from carimbo_evals.cli import app
from carimbo_evals.grader import grade_run
from carimbo_evals.paths import DECISION_DIR, SKELETON_DIR, recorded_dir
from carimbo_evals.runner import (
    CaseRef,
    RunConfigMismatchError,
    RunReport,
    discover_cases,
    discover_decision_cases,
    read_as_of_date,
    run_cases,
    tally_records,
)
from carimbo_evals.summary import render_markdown

API_KEY = "test-eval-key-do-not-leak-0123456789"
TRACEPARENT_RE = re.compile(r"^00-[0-9a-f]{32}-[0-9a-f]{16}-01$")


def _make_cases(directory: Path, count: int) -> list[CaseRef]:
    directory.mkdir(parents=True, exist_ok=True)
    cases: list[CaseRef] = []
    for index in range(1, count + 1):
        case_id = f"case-{index:03d}"
        pdf = directory / f"{case_id}.pdf"
        xml = directory / f"{case_id}.xml"
        pdf.write_bytes(f"%PDF-1.4\n% synthetic {case_id}\n%%EOF\n".encode())
        xml.write_text("<NFe/>", encoding="utf-8")
        cases.append(CaseRef(case_id, pdf, xml))
    return cases


def _body(case_id: str, cost: str | None) -> dict[str, Any]:
    return {
        "contract_version": "4",
        "case_id": case_id,
        "trace_id": "0" * 31 + "1",
        "outcome": {"status": "success", "invoice": {}, "failure": None, "raw_output": "{}"},
        "usage": {"input_tokens": 1, "output_tokens": 1},
        "cost_usd": cost,
        "latency_ms": 5,
    }


def _transport(
    costs: dict[str, str | None] | str | None = "0.01",
    *,
    on_request: Callable[[httpx2.Request], None] | None = None,
    status: Callable[[str], int] | None = None,
    delay: float = 0.0,
) -> tuple[httpx2.MockTransport, list[str]]:
    """A mock endpoint. Returns the transport and the list of case ids it was asked for."""
    seen: list[str] = []

    async def handler(request: httpx2.Request) -> httpx2.Response:
        payload = json.loads(request.content)
        case_id = payload["case_id"]
        seen.append(case_id)
        if on_request is not None:
            on_request(request)
        if delay:
            await asyncio.sleep(delay)
        code = status(case_id) if status is not None else 200
        if code != 200:
            return httpx2.Response(code, json={"error": "nope"})
        cost = costs.get(case_id) if isinstance(costs, dict) else costs
        return httpx2.Response(200, json=_body(case_id, cost))

    return httpx2.MockTransport(handler), seen


async def _run(
    tmp_path: Path,
    cases: list[CaseRef],
    transport: httpx2.MockTransport,
    **kwargs: Any,
) -> RunReport:
    return await run_cases(
        cases,
        base_url="http://eval.test",
        api_key=API_KEY,
        out_dir=tmp_path / "run",
        run_id="run-test",
        transport=transport,
        **kwargs,
    )


def _records(run_dir: Path) -> list[dict[str, Any]]:
    text = (run_dir / "cases.jsonl").read_text(encoding="utf-8")
    return [json.loads(line) for line in text.splitlines() if line.strip()]


# --- concurrency ----------------------------------------------------------------------------


async def test_in_flight_requests_never_exceed_concurrency(tmp_path: Path) -> None:
    cases = _make_cases(tmp_path / "cases", 6)
    in_flight = 0
    peak = 0

    async def handler(request: httpx2.Request) -> httpx2.Response:
        nonlocal in_flight, peak
        in_flight += 1
        peak = max(peak, in_flight)
        try:
            await asyncio.sleep(0.02)
        finally:
            in_flight -= 1
        case_id = json.loads(request.content)["case_id"]
        return httpx2.Response(200, json=_body(case_id, "0.01"))

    report = await _run(tmp_path, cases, httpx2.MockTransport(handler), concurrency=2)
    assert report.completed == 6
    assert peak == 2


# --- cost cap -------------------------------------------------------------------------------


async def test_dispatch_continues_when_spent_plus_reserve_equals_the_cap(tmp_path: Path) -> None:
    cases = _make_cases(tmp_path / "cases", 6)
    transport, seen = _transport("0.10")
    report = await _run(
        tmp_path,
        cases,
        transport,
        concurrency=1,
        max_cost_usd=Decimal("0.30"),
        reserve_usd=Decimal("0.05"),
    )
    # Third dispatch sees spent 0.20 + reserve 0.10 (the largest cost seen) == cap 0.30: allowed.
    assert seen == ["case-001", "case-002", "case-003"]
    assert report.spent_usd == Decimal("0.30")
    assert report.stopped_reason == "cost_cap"


async def test_dispatch_stops_when_spent_plus_reserve_is_one_cent_over_the_cap(
    tmp_path: Path,
) -> None:
    cases = _make_cases(tmp_path / "cases", 6)
    transport, seen = _transport("0.10")
    report = await _run(
        tmp_path,
        cases,
        transport,
        concurrency=1,
        max_cost_usd=Decimal("0.29"),
        reserve_usd=Decimal("0.05"),
    )
    # Third dispatch would need 0.20 + 0.10 = 0.30 > 0.29: stop before it.
    assert seen == ["case-001", "case-002"]
    assert report.spent_usd == Decimal("0.20")
    assert report.stopped_reason == "cost_cap"
    assert report.completed == 2
    assert len(_records(tmp_path / "run")) == 2


async def test_a_run_that_fits_under_the_cap_is_not_stopped(tmp_path: Path) -> None:
    cases = _make_cases(tmp_path / "cases", 3)
    transport, seen = _transport("0.01")
    report = await _run(tmp_path, cases, transport, max_cost_usd=Decimal("1.00"))
    assert len(seen) == 3
    assert report.stopped_reason is None


async def test_costs_are_summed_as_decimal_never_float(tmp_path: Path) -> None:
    cases = _make_cases(tmp_path / "cases", 2)
    transport, _ = _transport({"case-001": "0.1", "case-002": "0.2"})
    report = await _run(tmp_path, cases, transport, concurrency=1)
    assert report.spent_usd == Decimal("0.3")
    run_json = json.loads((tmp_path / "run" / "run.json").read_text(encoding="utf-8"))
    assert run_json["spent_usd"] == "0.3"
    assert isinstance(run_json["max_cost_usd"], str)


async def test_a_null_cost_counts_as_the_reserve_for_the_cap_and_is_reported(
    tmp_path: Path,
) -> None:
    cases = _make_cases(tmp_path / "cases", 5)
    transport, seen = _transport(None)
    report = await _run(
        tmp_path,
        cases,
        transport,
        concurrency=1,
        max_cost_usd=Decimal("0.10"),
        reserve_usd=Decimal("0.05"),
    )
    # Unpriced cases are assumed to cost the reserve: 0+.05 and .05+.05 pass, .10+.05 does not.
    assert seen == ["case-001", "case-002"]
    assert report.unpriced_cases == 2
    assert report.spent_usd == Decimal("0")
    assert report.stopped_reason == "cost_cap"


# --- cost cap: incurred versus notional cost (D-29, LLM-05) ---------------------------------

_ABSENT = object()


def _priced_transport(
    cost: str | None,
    incurred: object = _ABSENT,
) -> tuple[httpx2.MockTransport, list[str]]:
    """A mock endpoint answering ``cost_usd`` and, unless ``_ABSENT``, ``incurred_cost_usd``."""
    seen: list[str] = []

    async def handler(request: httpx2.Request) -> httpx2.Response:
        case_id = json.loads(request.content)["case_id"]
        seen.append(case_id)
        body = _body(case_id, cost)
        if incurred is not _ABSENT:
            body["incurred_cost_usd"] = incurred
        return httpx2.Response(200, json=body)

    return httpx2.MockTransport(handler), seen


async def test_replayed_cases_add_nothing_to_spend_so_ten_of_them_fit_under_the_cap(
    tmp_path: Path,
) -> None:
    cases = _make_cases(tmp_path / "cases", 10)
    transport, seen = _priced_transport("0.30", "0.00000000")
    report = await _run(tmp_path, cases, transport, concurrency=1, max_cost_usd=Decimal("1.00"))
    assert len(seen) == 10
    assert report.completed == 10
    assert report.stopped_reason is None
    assert report.spent_usd == Decimal(0)
    assert report.notional_usd == Decimal("3.00")
    assert report.unpriced_cases == 0
    assert report.assumed_usd == Decimal(0)
    run_json = json.loads((tmp_path / "run" / "run.json").read_text(encoding="utf-8"))
    assert Decimal(run_json["spent_usd"]) == 0
    assert Decimal(run_json["notional_usd"]) == Decimal("3.00")


async def test_a_null_incurred_cost_is_charged_the_reserve_even_when_the_notional_cost_is_known(
    tmp_path: Path,
) -> None:
    cases = _make_cases(tmp_path / "cases", 5)
    transport, seen = _priced_transport("0.01", None)
    report = await _run(
        tmp_path,
        cases,
        transport,
        concurrency=1,
        max_cost_usd=Decimal("0.10"),
        reserve_usd=Decimal("0.05"),
    )
    assert seen == ["case-001", "case-002"]
    assert report.unpriced_cases == 2
    assert report.assumed_usd == Decimal("0.10")
    assert report.spent_usd == Decimal(0)
    assert report.notional_usd == Decimal("0.02")
    assert report.stopped_reason == "cost_cap"


async def test_incurred_spend_is_what_the_cap_counts_when_it_differs_from_the_notional_cost(
    tmp_path: Path,
) -> None:
    cases = _make_cases(tmp_path / "cases", 3)
    transport, _ = _priced_transport("0.50", "0.10")
    report = await _run(tmp_path, cases, transport, concurrency=1)
    assert report.spent_usd == Decimal("0.30")
    assert report.notional_usd == Decimal("1.50")


async def test_a_record_without_incurred_cost_is_accounted_on_cost_usd(tmp_path: Path) -> None:
    cases = _make_cases(tmp_path / "cases", 2)
    transport, _ = _priced_transport("0.10")
    report = await _run(tmp_path, cases, transport, concurrency=1)
    assert report.spent_usd == Decimal("0.20")
    assert report.notional_usd == Decimal("0.20")


async def test_a_cache_miss_with_no_cost_and_zero_incurred_is_free_not_unpriced(
    tmp_path: Path,
) -> None:
    cases = _make_cases(tmp_path / "cases", 2)
    transport, _ = _priced_transport(None, "0.00000000")
    report = await _run(tmp_path, cases, transport, concurrency=1)
    assert report.unpriced_cases == 0
    assert report.spent_usd == Decimal(0)
    assert report.notional_usd == Decimal(0)
    assert report.assumed_usd == Decimal(0)


def _attempts_transport(
    case_incurred: str | None,
    attempts: list[dict[str, Any]],
    *,
    cost: str | None = None,
    steps_key: str = "attempts",
) -> tuple[httpx2.MockTransport, list[str]]:
    """A mock endpoint whose case-level and per-call incurred costs are given (WR-01)."""
    seen: list[str] = []

    async def handler(request: httpx2.Request) -> httpx2.Response:
        case_id = json.loads(request.content)["case_id"]
        seen.append(case_id)
        body = _body(case_id, cost)
        body["incurred_cost_usd"] = case_incurred
        body[steps_key] = attempts
        return httpx2.Response(200, json=body)

    return httpx2.MockTransport(handler), seen


async def test_a_billed_attempt_before_an_unknown_one_is_spent_and_only_the_unknown_is_reserved(
    tmp_path: Path,
) -> None:
    # nfe-0036's shape: the first attempt was answered and billed, the repair attempt failed without
    # a known cost, so the case-level incurred cost is null (D-61). The billed attempt is spend.
    cases = _make_cases(tmp_path / "cases", 1)
    transport, _ = _attempts_transport(
        None,
        [{"incurred_cost_usd": "0.13862650"}, {"incurred_cost_usd": None}],
        cost="0.13862650",
    )
    report = await _run(tmp_path, cases, transport, concurrency=1, reserve_usd=Decimal("0.18"))
    assert report.spent_usd == Decimal("0.13862650")
    assert report.assumed_usd == Decimal("0.18")  # one unknown attempt, one reserve
    assert report.unpriced_cases == 1
    assert report.notional_usd == Decimal("0.13862650")
    run_json = json.loads((tmp_path / "run" / "run.json").read_text(encoding="utf-8"))
    assert Decimal(run_json["spent_usd"]) == Decimal("0.13862650")


async def test_every_unknown_attempt_is_reserved_and_every_known_one_is_spent(
    tmp_path: Path,
) -> None:
    cases = _make_cases(tmp_path / "cases", 1)
    transport, _ = _attempts_transport(
        None,
        [
            {"incurred_cost_usd": "0.10"},
            {"incurred_cost_usd": None},
            {"incurred_cost_usd": "0.05"},
            {"incurred_cost_usd": None},
        ],
    )
    report = await _run(tmp_path, cases, transport, concurrency=1, reserve_usd=Decimal("0.20"))
    assert report.spent_usd == Decimal("0.15")
    assert report.assumed_usd == Decimal("0.40")
    assert report.unpriced_cases == 1


async def test_a_null_case_cost_with_no_attempt_detail_is_charged_one_reserve(
    tmp_path: Path,
) -> None:
    cases = _make_cases(tmp_path / "cases", 1)
    transport, _ = _attempts_transport(None, [])
    report = await _run(tmp_path, cases, transport, concurrency=1, reserve_usd=Decimal("0.20"))
    assert report.spent_usd == Decimal(0)
    assert report.assumed_usd == Decimal("0.20")


async def test_decision_steps_are_accounted_like_extraction_attempts(tmp_path: Path) -> None:
    cases = _make_cases(tmp_path / "cases", 1)
    transport, _ = _attempts_transport(
        None,
        [{"incurred_cost_usd": "0.04"}, {"incurred_cost_usd": None}],
        steps_key="steps",
    )
    report = await _run(tmp_path, cases, transport, concurrency=1, reserve_usd=Decimal("0.20"))
    assert report.spent_usd == Decimal("0.04")
    assert report.assumed_usd == Decimal("0.20")


async def test_a_known_case_cost_is_not_recomputed_from_its_attempts(tmp_path: Path) -> None:
    cases = _make_cases(tmp_path / "cases", 1)
    transport, _ = _attempts_transport("0.30", [{"incurred_cost_usd": "0.10"}])
    report = await _run(tmp_path, cases, transport, concurrency=1)
    assert report.spent_usd == Decimal("0.30")
    assert report.assumed_usd == Decimal(0)


async def test_a_billed_attempt_counts_against_the_cap_before_the_next_dispatch(
    tmp_path: Path,
) -> None:
    # Case 1 leaves 0.10 of billed spend and one 0.05 reserve: 0.15 + 0.05 > 0.18, so the run
    # stops after one case. Before WR-01 the billed 0.10 was missing from the spend.
    cases = _make_cases(tmp_path / "cases", 3)
    transport, seen = _attempts_transport(
        None, [{"incurred_cost_usd": "0.10"}, {"incurred_cost_usd": None}]
    )
    report = await _run(
        tmp_path,
        cases,
        transport,
        concurrency=1,
        max_cost_usd=Decimal("0.18"),
        reserve_usd=Decimal("0.05"),
    )
    assert seen == ["case-001"]
    assert report.stopped_reason == "cost_cap"
    assert report.spent_usd == Decimal("0.10")


async def test_many_http_400_infrastructure_failures_do_not_stop_a_run_at_the_cap(
    tmp_path: Path,
) -> None:
    # D-61: a provider that refuses every call with HTTP 400 (a spend limit) reached no model and
    # billed nothing. The endpoint reports incurred 0 for such an attempt (WR-02), so the run must
    # record every failure and not stop at the cap on assumed reserve.
    cases = _make_cases(tmp_path / "cases", 40)
    seen: list[str] = []

    async def handler(request: httpx2.Request) -> httpx2.Response:
        case_id = json.loads(request.content)["case_id"]
        seen.append(case_id)
        body = _body(case_id, None)
        body["outcome"] = {
            "status": "infrastructure_failure",
            "invoice": None,
            "failure": {"kind": "bad_request", "http_status": 400, "message": "limit"},
            "raw_output": None,
        }
        body["incurred_cost_usd"] = "0.00000000"
        body["attempts"] = [{"incurred_cost_usd": "0.00000000"}]
        return httpx2.Response(200, json=body)

    report = await _run(
        tmp_path,
        cases,
        httpx2.MockTransport(handler),
        concurrency=1,
        max_cost_usd=Decimal("0.25"),
        reserve_usd=Decimal("0.18"),
    )
    assert len(seen) == 40
    assert report.completed == 40
    assert report.stopped_reason is None
    assert report.spent_usd == Decimal(0)
    assert report.assumed_usd == Decimal(0)
    assert report.unpriced_cases == 0


async def test_a_resumed_replay_charges_earlier_records_on_incurred_cost(tmp_path: Path) -> None:
    cases = _make_cases(tmp_path / "cases", 4)
    first, _ = _priced_transport("0.30", "0.00000000")
    await _run(tmp_path, cases[:2], first, concurrency=1)
    second, seen = _priced_transport("0.30", "0.00000000")
    report = await _run(tmp_path, cases, second, concurrency=1, resume=True)
    assert seen == ["case-003", "case-004"]
    assert report.spent_usd == Decimal(0)
    assert report.notional_usd == Decimal("1.20")  # the whole run, earlier invocations included


# --- cost cap: harness errors that may have been paid for (WR-02) ---------------------------


def _raising_transport(
    make_error: Callable[[httpx2.Request], Exception],
) -> tuple[httpx2.MockTransport, list[str]]:
    """A mock endpoint whose every request fails with a transport-level exception."""
    seen: list[str] = []

    async def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(json.loads(request.content)["case_id"])
        raise make_error(request)

    return httpx2.MockTransport(handler), seen


async def test_a_server_error_is_charged_the_reserve_against_the_cap(tmp_path: Path) -> None:
    cases = _make_cases(tmp_path / "cases", 4)
    transport, seen = _transport(status=lambda _case_id: 500)
    report = await _run(
        tmp_path,
        cases,
        transport,
        concurrency=1,
        max_cost_usd=Decimal("0.10"),
        reserve_usd=Decimal("0.05"),
    )
    # A 500 may have come after the provider call: each is charged the reserve (0.05 + 0.05 = cap).
    assert seen == ["case-001", "case-002"]
    assert report.harness_errors == 2
    assert report.stopped_reason == "cost_cap"
    assert report.assumed_usd == Decimal("0.10")
    assert report.spent_usd == Decimal("0")


@pytest.mark.parametrize("status_code", [400, 401, 404, 413, 415])
async def test_rejections_before_any_provider_call_are_not_charged(
    tmp_path: Path, status_code: int
) -> None:
    cases = _make_cases(tmp_path / "cases", 4)
    transport, seen = _transport(status=lambda _case_id: status_code)
    report = await _run(
        tmp_path,
        cases,
        transport,
        concurrency=1,
        max_cost_usd=Decimal("0.10"),
        reserve_usd=Decimal("0.05"),
    )
    assert len(seen) == 4
    assert report.harness_errors == 4
    assert report.stopped_reason is None
    assert report.assumed_usd == Decimal("0")
    for record in _records(tmp_path / "run"):
        assert record["http"]["status"] == status_code
        assert record["http"]["error_type"] is None


@pytest.mark.parametrize(
    ("error_class", "expected_dispatches"),
    [
        (httpx2.ReadTimeout, 2),
        (httpx2.WriteTimeout, 2),
        (httpx2.RemoteProtocolError, 2),
        (httpx2.ConnectError, 4),
        (httpx2.ConnectTimeout, 4),
        (httpx2.PoolTimeout, 4),
    ],
)
async def test_transport_errors_are_charged_unless_the_request_never_left_the_client(
    tmp_path: Path, error_class: type[httpx2.TransportError], expected_dispatches: int
) -> None:
    cases = _make_cases(tmp_path / "cases", 4)
    transport, seen = _raising_transport(lambda request: error_class("boom", request=request))
    report = await _run(
        tmp_path,
        cases,
        transport,
        concurrency=1,
        max_cost_usd=Decimal("0.10"),
        reserve_usd=Decimal("0.05"),
    )
    assert len(seen) == expected_dispatches
    expect_stop = expected_dispatches < 4
    assert (report.stopped_reason == "cost_cap") is expect_stop
    for record in _records(tmp_path / "run"):
        assert record["http"]["error_type"] == error_class.__name__
        assert record["http"]["status"] is None


async def test_resume_charges_every_prior_harness_error_not_only_the_last(tmp_path: Path) -> None:
    cases = _make_cases(tmp_path / "cases", 1)
    for attempt in range(2):
        failing, _ = _transport(status=lambda _case_id: 500)
        report = await _run(tmp_path, cases, failing, resume=attempt > 0)
        assert report.harness_errors == 1
    assert len(_records(tmp_path / "run")) == 2

    healthy, seen = _transport()
    report = await _run(
        tmp_path,
        cases,
        healthy,
        resume=True,
        max_cost_usd=Decimal("0.14"),
        reserve_usd=Decimal("0.05"),
    )
    # Both prior 500s were possibly paid: 0.05 + 0.05 + the next reserve 0.05 > 0.14.
    # Counting only the last record per case would allow the dispatch (0.05 + 0.05 <= 0.14).
    assert seen == []
    assert report.stopped_reason == "cost_cap"
    assert report.assumed_usd == Decimal("0.10")


# --- cost cap: the bound charged for unknown calls and possibly-paid errors (D-04) ---------------


def _fail_first_case(case_id: str) -> int:
    return 500 if case_id == "case-001" else 200


async def test_a_harness_error_recorded_before_a_costly_case_is_charged_the_final_bound(
    tmp_path: Path,
) -> None:
    # The HTTP 500 was recorded first, when the running bound was the 0.25 reserve. The reported
    # total is the order-independent tally: the 0.40 case is the largest, so the error is 0.40.
    cases = _make_cases(tmp_path / "cases", 2)
    transport, seen = _transport({"case-002": "0.40"}, status=_fail_first_case)
    report = await _run(
        tmp_path,
        cases,
        transport,
        concurrency=1,
        max_cost_usd=Decimal("1.00"),
        reserve_usd=Decimal("0.25"),
    )
    assert seen == ["case-001", "case-002"]
    records = _records(tmp_path / "run")
    assert [record["case_id"] for record in records] == ["case-001", "case-002"]
    assert records[0]["status"] != "completed"
    assert report.assumed_usd == Decimal("0.40")
    assert report.assumed_harness_errors == 1
    assert report.assumed_unknown_calls == 0
    assert report.spent_usd == Decimal("0.40")
    run_json = json.loads((tmp_path / "run" / "run.json").read_text(encoding="utf-8"))
    assert run_json["assumed_usd"] == "0.40"
    assert run_json["assumed_harness_errors"] == 1
    assert run_json["assumed_unknown_calls"] == 0


async def test_an_unknown_attempt_after_a_costly_known_one_is_charged_the_bound(
    tmp_path: Path,
) -> None:
    cases = _make_cases(tmp_path / "cases", 1)
    transport, _ = _attempts_transport(
        None,
        [{"incurred_cost_usd": "0.40"}, {"incurred_cost_usd": None}],
        cost="0.40",
    )
    report = await _run(tmp_path, cases, transport, concurrency=1, reserve_usd=Decimal("0.25"))
    assert report.spent_usd == Decimal("0.40")
    assert report.assumed_usd == Decimal("0.40")  # max(reserve 0.25, largest 0.40), one call
    assert report.assumed_unknown_calls == 1
    assert report.assumed_harness_errors == 0
    assert report.unpriced_cases == 1


def test_tally_records_does_not_depend_on_record_order() -> None:
    error = {"case_id": "a", "status": "harness_error", "http": {"status": 500}}
    unreached = {"case_id": "b", "status": "harness_error", "http": {"status": 400}}
    costly = {"case_id": "c", "status": "completed", "response": {"cost_usd": "0.40"}}
    unknown = {
        "case_id": "d",
        "status": "completed",
        "response": {
            "cost_usd": None,
            "incurred_cost_usd": None,
            "attempts": [{"incurred_cost_usd": "0.10"}, {"incurred_cost_usd": None}],
        },
    }
    forward = tally_records([error, unreached, costly, unknown], Decimal("0.25"))
    backward = tally_records([unknown, costly, unreached, error], Decimal("0.25"))
    assert forward == backward
    assert forward.spent == Decimal("0.50")
    assert forward.largest == Decimal("0.40")
    assert forward.assumed == Decimal("0.80")  # the possibly-paid error and one unknown call
    assert forward.assumed_harness_errors == 1  # the 400 never reached the provider
    assert forward.assumed_unknown_calls == 1
    assert forward.unpriced == 1


def test_tally_records_charges_the_reserve_when_it_exceeds_every_known_cost() -> None:
    error = {"case_id": "a", "status": "harness_error", "http": {"status": 503}}
    cheap = {"case_id": "b", "status": "completed", "response": {"cost_usd": "0.01"}}
    tally = tally_records([cheap, error], Decimal("0.25"))
    assert tally.assumed == Decimal("0.25")
    assert tally_records([], Decimal("0.25")).assumed == Decimal(0)


async def test_run_json_of_a_new_run_holds_both_breakdown_keys(tmp_path: Path) -> None:
    cases = _make_cases(tmp_path / "cases", 1)
    transport, _ = _transport("0.01")
    await _run(tmp_path, cases, transport)
    run_json = json.loads((tmp_path / "run" / "run.json").read_text(encoding="utf-8"))
    assert run_json["assumed_harness_errors"] == 0
    assert run_json["assumed_unknown_calls"] == 0


def test_cli_run_line_shows_the_assumed_breakdown(cli_env: Callable[..., Any]) -> None:
    transport, _ = _transport("0.01")
    result = cli_env(transport)
    assert result.exit_code == 0, result.output
    assert "assumed_harness_errors=0" in result.output
    assert "assumed_unknown_calls=0" in result.output


def _outage_transport(
    case_incurred: str | None, attempt_incurred: str | None
) -> tuple[httpx2.MockTransport, list[str]]:
    """A mock endpoint whose every case is a completed infrastructure_failure (an outage)."""
    seen: list[str] = []

    async def handler(request: httpx2.Request) -> httpx2.Response:
        case_id = json.loads(request.content)["case_id"]
        seen.append(case_id)
        body = _body(case_id, None)
        body["outcome"] = {
            "status": "infrastructure_failure",
            "invoice": None,
            "failure": {"kind": "provider_unavailable"},
            "raw_output": None,
        }
        body["incurred_cost_usd"] = case_incurred
        body["attempts"] = [{"incurred_cost_usd": attempt_incurred}]
        return httpx2.Response(200, json=body)

    return httpx2.MockTransport(handler), seen


async def test_an_unbilled_outage_adds_no_spend_assumed_money_or_cap_stop(tmp_path: Path) -> None:
    # incurred "0.00000000" is a known cost of zero: under a cap the flat reserve would exhaust
    # (0.25 + 0.25 > 0.30) every case is still dispatched and nothing is assumed.
    cases = _make_cases(tmp_path / "cases", 4)
    transport, seen = _outage_transport("0.00000000", "0.00000000")
    report = await _run(
        tmp_path,
        cases,
        transport,
        concurrency=1,
        max_cost_usd=Decimal("0.30"),
        reserve_usd=Decimal("0.25"),
    )
    assert len(seen) == 4
    assert report.completed == 4
    assert report.stopped_reason is None
    assert report.spent_usd == Decimal(0)
    assert report.unpriced_cases == 0
    assert report.assumed_usd == Decimal(0)
    assert (report.assumed_harness_errors, report.assumed_unknown_calls) == (0, 0)


async def test_a_may_be_billed_outage_charges_the_bound_and_stops_on_the_cap(
    tmp_path: Path,
) -> None:
    cases = _make_cases(tmp_path / "cases", 4)
    transport, seen = _outage_transport(None, None)
    report = await _run(
        tmp_path,
        cases,
        transport,
        concurrency=1,
        max_cost_usd=Decimal("0.30"),
        reserve_usd=Decimal("0.25"),
    )
    assert seen == ["case-001"]  # 0.25 assumed for the first case, then 0.25 + 0.25 > 0.30
    assert report.stopped_reason == "cost_cap"
    assert report.unpriced_cases == 1
    assert report.spent_usd == Decimal(0)
    assert report.assumed_usd == Decimal("0.25")
    assert report.assumed_unknown_calls == 1


def _write_cases_jsonl(run_dir: Path, records: list[dict[str, Any]]) -> None:
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "cases.jsonl").write_text(
        "".join(json.dumps(record, sort_keys=True) + "\n" for record in records), encoding="utf-8"
    )


@pytest.mark.parametrize("error_first", [True, False])
async def test_a_resume_rebuilds_the_same_assumed_money_whatever_the_record_order(
    tmp_path: Path, error_first: bool
) -> None:
    source, _ = _transport({"case-002": "0.40"}, status=_fail_first_case)
    await _run(tmp_path / "source", _make_cases(tmp_path / "cases", 2), source, concurrency=1)
    records = _records(tmp_path / "source" / "run")
    assert records[0]["status"] != "completed"
    ordered = records if error_first else list(reversed(records))
    _write_cases_jsonl(tmp_path / "run", ordered)

    again, seen = _transport()
    report = await _run(
        tmp_path,
        _make_cases(tmp_path / "cases", 2),
        again,
        concurrency=1,
        max_cost_usd=Decimal("0.50"),  # 0.40 spent + 0.40 assumed + the next 0.40 > 0.50
        reserve_usd=Decimal("0.25"),
        resume=True,
    )
    assert seen == []
    assert report.stopped_reason == "cost_cap"
    assert report.assumed_usd == Decimal("0.40")
    assert report.assumed_harness_errors == 1


async def test_a_run_json_without_the_breakdown_keys_still_resumes(
    tmp_path: Path,
) -> None:
    cases = _make_cases(tmp_path / "cases", 2)
    flaky, _ = _transport("0.01", status=_fail_first_case)
    await _run(tmp_path, cases, flaky, concurrency=1)
    run_json_path = tmp_path / "run" / "run.json"
    run_json = json.loads(run_json_path.read_text(encoding="utf-8"))
    del run_json["assumed_harness_errors"]
    del run_json["assumed_unknown_calls"]
    run_json_path.write_text(json.dumps(run_json), encoding="utf-8")

    healthy, seen = _transport("0.01")
    report = await _run(tmp_path, cases, healthy, concurrency=1, resume=True)
    assert seen == ["case-001"]
    assert report.completed == 1
    rewritten = json.loads(run_json_path.read_text(encoding="utf-8"))
    assert rewritten["assumed_harness_errors"] == 1  # the earlier 500 stays charged


# --- resume ---------------------------------------------------------------------------------


async def test_resume_reruns_only_harness_errors_and_keeps_one_completed_record(
    tmp_path: Path,
) -> None:
    cases = _make_cases(tmp_path / "cases", 3)
    flaky, first_seen = _transport(status=lambda case_id: 503 if case_id == "case-002" else 200)
    first = await _run(tmp_path, cases, flaky)
    assert (first.completed, first.harness_errors) == (2, 1)
    assert sorted(first_seen) == ["case-001", "case-002", "case-003"]

    healthy, second_seen = _transport()
    second = await _run(tmp_path, cases, healthy, resume=True)
    assert second_seen == ["case-002"]
    assert (second.completed, second.harness_errors, second.skipped) == (1, 0, 2)

    records = _records(tmp_path / "run")
    completed = [r["case_id"] for r in records if r["status"] == "completed"]
    assert sorted(completed) == ["case-001", "case-002", "case-003"]
    assert len(completed) == len(set(completed))


async def test_resume_counts_prior_spend_against_the_cap(tmp_path: Path) -> None:
    cases = _make_cases(tmp_path / "cases", 4)
    transport, _ = _transport("0.10")
    await _run(
        tmp_path,
        cases,
        transport,
        concurrency=1,
        max_cost_usd=Decimal("0.20"),
        reserve_usd=Decimal("0.05"),
    )
    again, seen = _transport("0.10")
    report = await _run(
        tmp_path,
        cases,
        again,
        concurrency=1,
        max_cost_usd=Decimal("0.20"),
        reserve_usd=Decimal("0.05"),
        resume=True,
    )
    assert seen == []
    assert report.skipped == 2
    assert report.spent_usd == Decimal("0.20")
    assert report.stopped_reason == "cost_cap"


async def test_a_second_run_into_a_used_directory_without_resume_is_refused(tmp_path: Path) -> None:
    cases = _make_cases(tmp_path / "cases", 1)
    transport, _ = _transport()
    await _run(tmp_path, cases, transport)
    again, seen = _transport()
    with pytest.raises(FileExistsError, match="--resume"):
        await _run(tmp_path, cases, again)
    assert seen == []
    assert len(_records(tmp_path / "run")) == 1


async def test_resume_repairs_a_torn_final_line(tmp_path: Path) -> None:
    cases = _make_cases(tmp_path / "cases", 2)
    transport, _ = _transport()
    await _run(tmp_path, cases[:1], transport)
    sink = tmp_path / "run" / "cases.jsonl"
    with sink.open("a", encoding="utf-8") as handle:
        handle.write('{"record_version": 1, "case_id": "case-0')  # killed mid-write
    again, seen = _transport()
    report = await _run(tmp_path, cases, again, resume=True)
    assert seen == ["case-002"]
    assert report.completed == 1
    assert {r["case_id"] for r in _records(tmp_path / "run")} == {"case-001", "case-002"}


def _good_line(case_id: str) -> str:
    record = {"record_version": 1, "case_id": case_id, "status": "completed", "response": None}
    return json.dumps(record, sort_keys=True)


def _write_corrupt_run(tmp_path: Path, bad_line: str) -> Path:
    """A run directory whose cases.jsonl has ``bad_line`` between two good records."""
    out_dir = tmp_path / "run"
    out_dir.mkdir(parents=True)
    sink = out_dir / "cases.jsonl"
    sink.write_text(
        "\n".join([_good_line("case-001"), bad_line, _good_line("case-002")]) + "\n",
        encoding="utf-8",
    )
    return sink


CORRUPT_LINES = ["{not json", '{"record_version": 1}', "[1, 2]"]


def test_new_traceparent_is_two_draws_with_no_redraw_loop(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The re-draw loops for an all-zero id defended a 2**-128 event (IN-08): one draw per id, and
    # the W3C rule lives in the docstring. The zero draws are forced here only to count the draws.
    draws: list[int] = []
    values = iter(["0" * 32, "0" * 16, "1" * 32, "1" * 16])

    def fake_token_hex(nbytes: int) -> str:
        draws.append(nbytes)
        return next(values)

    monkeypatch.setattr(runner.secrets, "token_hex", fake_token_hex)
    traceparent, trace_id = runner.new_traceparent()
    assert draws == [16, 8]
    assert traceparent == f"00-{'0' * 32}-{'0' * 16}-01"
    assert trace_id == "0" * 32


def test_new_traceparent_has_the_w3c_shape_and_the_trace_id_it_returns() -> None:
    traceparent, trace_id = runner.new_traceparent()
    assert TRACEPARENT_RE.match(traceparent)
    assert traceparent.split("-")[1] == trace_id
    assert runner.new_traceparent() != (traceparent, trace_id)


@pytest.mark.parametrize("bad_line", CORRUPT_LINES)
async def test_resume_with_a_corrupt_middle_line_raises_and_leaves_the_file_unchanged(
    tmp_path: Path, bad_line: str
) -> None:
    cases = _make_cases(tmp_path / "cases", 3)
    sink = _write_corrupt_run(tmp_path, bad_line)
    before = sink.read_bytes()
    transport, seen = _transport()
    with pytest.raises(runner.CorruptRunError, match="line 2") as excinfo:
        await _run(tmp_path, cases, transport, resume=True)
    assert str(sink) in str(excinfo.value)
    assert isinstance(excinfo.value, ValueError)
    assert seen == []
    assert sink.read_bytes() == before


async def test_a_corrupt_line_is_not_repaired_even_when_the_file_also_ends_torn(
    tmp_path: Path,
) -> None:
    cases = _make_cases(tmp_path / "cases", 3)
    sink = _write_corrupt_run(tmp_path, "{not json")
    with sink.open("a", encoding="utf-8") as handle:
        handle.write('{"record_version": 1, "case_id": "case-0')
    before = sink.read_bytes()
    transport, _ = _transport()
    with pytest.raises(runner.CorruptRunError, match="line 2"):
        await _run(tmp_path, cases, transport, resume=True)
    assert sink.read_bytes() == before


# --- interruption ---------------------------------------------------------------------------


async def test_cancelling_a_run_leaves_only_complete_json_lines(tmp_path: Path) -> None:
    cases = _make_cases(tmp_path / "cases", 8)
    transport, _ = _transport(delay=0.03)
    sink = tmp_path / "run" / "cases.jsonl"
    task = asyncio.create_task(_run(tmp_path, cases, transport, concurrency=1))
    for _ in range(400):
        if sink.exists() and len(sink.read_text(encoding="utf-8").splitlines()) >= 2:
            break
        await asyncio.sleep(0.01)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    text = sink.read_text(encoding="utf-8")
    assert text.endswith("\n")
    lines = text.splitlines()
    assert 2 <= len(lines) < 8
    for line in lines:
        assert json.loads(line)["case_id"].startswith("case-")


# --- secrets and tracing --------------------------------------------------------------------


async def test_key_never_reaches_disk_and_traceparents_are_unique(tmp_path: Path) -> None:
    cases = _make_cases(tmp_path / "cases", 4)
    keys_seen: list[str] = []
    transport, _ = _transport(on_request=lambda r: keys_seen.append(r.headers["x-api-key"]))
    await _run(tmp_path, cases, transport, concurrency=2)
    assert keys_seen == [API_KEY] * 4  # it is sent, but only as a header
    run_dir = tmp_path / "run"
    for name in ("cases.jsonl", "run.json"):
        assert API_KEY not in (run_dir / name).read_text(encoding="utf-8")
    traceparents = [r["request"]["traceparent"] for r in _records(run_dir)]
    assert all(TRACEPARENT_RE.match(t) for t in traceparents)
    assert len(set(traceparents)) == 4
    for record in _records(run_dir):
        assert record["request"]["traceparent"].split("-")[1] == record["request"]["trace_id"]


async def test_run_json_describes_the_run(tmp_path: Path) -> None:
    cases = _make_cases(tmp_path / "cases", 2)
    transport, _ = _transport("0.02")
    await _run(tmp_path, cases, transport, concurrency=1)
    run_json = json.loads((tmp_path / "run" / "run.json").read_text(encoding="utf-8"))
    assert run_json["run_id"] == "run-test"
    assert run_json["base_url"] == "http://eval.test"
    assert run_json["case_ids"] == ["case-001", "case-002"]
    assert run_json["concurrency"] == 1
    assert run_json["max_cost_usd"] == "1.00"
    assert run_json["spent_usd"] == "0.04"
    assert run_json["assumed_usd"] == "0"
    assert run_json["unpriced_cases"] == 0
    assert run_json["stopped_reason"] is None
    assert (run_json["completed"], run_json["harness_errors"], run_json["skipped"]) == (2, 0, 0)
    assert run_json["started_at"] <= run_json["finished_at"]


# --- contract 3: the reference date and the overrides -----------------------------------------


async def test_payload_is_contract_3_and_carries_the_reference_date(tmp_path: Path) -> None:
    cases = _make_cases(tmp_path / "cases", 2)
    payloads: list[dict[str, Any]] = []
    transport, _ = _transport(on_request=lambda r: payloads.append(json.loads(r.content)))
    await _run(tmp_path, cases, transport, concurrency=1, reference_date="2026-10-01")
    assert len(payloads) == 2
    for payload in payloads:
        assert payload["contract_version"] == "4"
        assert payload["reference_date"] == "2026-10-01"
        assert set(payload) == {"contract_version", "case_id", "document", "reference_date"}
    for record in _records(tmp_path / "run"):
        assert record["record_version"] == 3
        assert record["request"]["reference_date"] == "2026-10-01"
    run_json = json.loads((tmp_path / "run" / "run.json").read_text(encoding="utf-8"))
    assert run_json["reference_date"] == "2026-10-01"


async def test_payload_has_no_reference_date_member_without_one(tmp_path: Path) -> None:
    cases = _make_cases(tmp_path / "cases", 1)
    payloads: list[dict[str, Any]] = []
    transport, _ = _transport(on_request=lambda r: payloads.append(json.loads(r.content)))
    await _run(tmp_path, cases, transport)
    assert payloads[0]["contract_version"] == "4"
    assert "reference_date" not in payloads[0]
    record = _records(tmp_path / "run")[0]
    assert record["record_version"] == 3
    assert record["request"]["reference_date"] is None
    assert record["request"]["overrides"] is None
    run_json = json.loads((tmp_path / "run" / "run.json").read_text(encoding="utf-8"))
    assert run_json["overrides"] is None


async def test_overrides_are_sent_with_every_request_and_recorded(tmp_path: Path) -> None:
    cases = _make_cases(tmp_path / "cases", 2)
    payloads: list[dict[str, Any]] = []
    transport, _ = _transport(on_request=lambda r: payloads.append(json.loads(r.content)))
    await _run(tmp_path, cases, transport, concurrency=1, overrides={"cache_mode": "read_only"})
    assert len(payloads) == 2
    for payload in payloads:
        assert payload["overrides"] == {"cache_mode": "read_only"}
    records = _records(tmp_path / "run")
    assert len(records) == 2
    for record in records:
        assert record["request"]["overrides"] == {"cache_mode": "read_only"}
    run_json = json.loads((tmp_path / "run" / "run.json").read_text(encoding="utf-8"))
    assert run_json["overrides"] == {"cache_mode": "read_only"}


def test_read_as_of_date_reads_the_manifest_next_to_the_cases(tmp_path: Path) -> None:
    (tmp_path / "manifest.json").write_text(
        json.dumps({"as_of_date": "2026-10-01", "cases": []}), encoding="utf-8"
    )
    assert read_as_of_date(tmp_path) == "2026-10-01"


@pytest.mark.parametrize(
    "manifest",
    [
        None,
        "{not json",
        "[1, 2]",
        "{}",
        json.dumps({"as_of_date": 20261001}),
        json.dumps({"as_of_date": None}),
    ],
    ids=["missing", "invalid-json", "not-an-object", "no-key", "not-a-string", "null"],
)
def test_read_as_of_date_is_none_without_a_usable_manifest(
    tmp_path: Path, manifest: str | None
) -> None:
    if manifest is not None:
        (tmp_path / "manifest.json").write_text(manifest, encoding="utf-8")
    assert read_as_of_date(tmp_path) is None


def test_the_committed_skeleton_manifest_has_the_as_of_date_the_runner_sends() -> None:
    skeleton = Path(__file__).resolve().parents[2] / "data" / "skeleton"
    assert read_as_of_date(skeleton) == "2026-10-01"


# --- harness errors -------------------------------------------------------------------------


async def test_transport_errors_and_non_200_statuses_become_harness_error_records(
    tmp_path: Path,
) -> None:
    cases = _make_cases(tmp_path / "cases", 2)

    async def handler(request: httpx2.Request) -> httpx2.Response:
        case_id = json.loads(request.content)["case_id"]
        if case_id == "case-001":
            raise httpx2.ConnectError("connection refused", request=request)
        return httpx2.Response(500, json={"error": "boom"})

    report = await _run(tmp_path, cases, httpx2.MockTransport(handler))
    assert (report.completed, report.harness_errors) == (0, 2)
    by_case = {r["case_id"]: r for r in _records(tmp_path / "run")}
    for record in by_case.values():
        assert record["status"] == "harness_error"
        assert record["http"]["error"]
    assert by_case["case-001"]["http"]["status"] is None
    assert "ConnectError" in by_case["case-001"]["http"]["error"]
    assert by_case["case-002"]["http"]["status"] == 500


# --- CLI ------------------------------------------------------------------------------------


@pytest.fixture
def cli_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Callable[..., Any]:
    """Return an invoker for ``carimbo-evals run`` whose HTTP layer is a mock transport."""
    monkeypatch.setenv("CARIMBO_EVAL_API_KEY", API_KEY)
    _make_cases(tmp_path / "cases", 4)

    def invoke(
        transport: httpx2.MockTransport, *args: str, env: dict[str, str] | None = None
    ) -> Any:
        monkeypatch.setattr(cli, "run_cases", functools.partial(run_cases, transport=transport))
        return CliRunner().invoke(
            app,
            [
                "run",
                "--cases",
                str(tmp_path / "cases"),
                "--out",
                str(tmp_path / "out"),
                "--run-id",
                "run-cli",
                *args,
            ],
            env=env,
        )

    return invoke


def test_cli_lines_show_notional_and_incurred_cost_hits_and_the_run_totals(
    cli_env: Callable[..., Any],
) -> None:
    async def handler(request: httpx2.Request) -> httpx2.Response:
        body = _body(json.loads(request.content)["case_id"], "0.30")
        body["incurred_cost_usd"] = "0.00000000"
        body["attempts"] = [
            {"usage": {"input_tokens": 1}, "cache": {"status": "hit"}},
            {"usage": {"input_tokens": 1}, "cache": {"status": "hit"}},
            {"usage": None, "cache": None},
        ]
        return httpx2.Response(200, json=body)

    result = cli_env(httpx2.MockTransport(handler), "--cache-mode", "read_only")
    assert result.exit_code == 0, result.output
    assert "cost=0.30 incurred=0.00000000 hits=2/2" in result.output
    assert "spent=0.00000000 notional=1.20 assumed=0 " in result.output


def test_cli_line_for_a_record_without_the_new_fields_shows_dashes_and_its_cost(
    cli_env: Callable[..., Any],
) -> None:
    transport, _ = _transport("0.01")
    result = cli_env(transport)
    assert result.exit_code == 0, result.output
    assert "cost=0.01 incurred=0.01 hits=0/0" in result.output


def test_cli_exits_0_when_every_case_completed(cli_env: Callable[..., Any], tmp_path: Path) -> None:
    transport, _ = _transport("0.01")
    result = cli_env(transport)
    assert result.exit_code == 0, result.output
    assert "case-001" in result.output
    assert "spent" in result.output
    assert "assumed=" in result.output
    assert len(_records(tmp_path / "out")) == 4


def test_cli_exits_3_when_stopped_at_the_cost_cap(cli_env: Callable[..., Any]) -> None:
    transport, seen = _transport("0.10")
    result = cli_env(
        transport, "--concurrency", "1", "--max-cost-usd", "0.29", "--reserve-usd", "0.05"
    )
    assert result.exit_code == 3, result.output
    assert "cost_cap" in result.output
    assert seen == ["case-001", "case-002"]


def test_cli_stops_at_the_cap_when_server_errors_may_have_cost_money(
    cli_env: Callable[..., Any], tmp_path: Path
) -> None:
    transport, seen = _transport(status=lambda _case_id: 500)
    result = cli_env(
        transport, "--concurrency", "1", "--max-cost-usd", "0.10", "--reserve-usd", "0.05"
    )
    assert result.exit_code == 3, result.output
    assert "cost_cap" in result.output
    assert "assumed=0.10" in result.output
    assert seen == ["case-001", "case-002"]
    run_json = json.loads((tmp_path / "out" / "run.json").read_text(encoding="utf-8"))
    assert run_json["assumed_usd"] == "0.10"
    assert run_json["spent_usd"] == "0"


def test_cli_exits_4_when_harness_errors_remain(cli_env: Callable[..., Any]) -> None:
    transport, _ = _transport(status=lambda case_id: 502 if case_id == "case-003" else 200)
    result = cli_env(transport)
    assert result.exit_code == 4, result.output


def test_cli_exits_2_without_the_key_and_prints_a_message(
    cli_env: Callable[..., Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    transport, seen = _transport()
    monkeypatch.delenv("CARIMBO_EVAL_API_KEY")
    result = cli_env(transport)
    assert result.exit_code == 2
    assert "CARIMBO_EVAL_API_KEY" in result.output
    assert seen == []


def test_cli_case_filter_runs_only_the_named_cases(cli_env: Callable[..., Any]) -> None:
    transport, seen = _transport()
    result = cli_env(transport, "--case", "case-002", "--case", "case-004")
    assert result.exit_code == 0, result.output
    assert sorted(seen) == ["case-002", "case-004"]


def test_cli_rejects_an_unknown_case_id(cli_env: Callable[..., Any]) -> None:
    transport, seen = _transport()
    result = cli_env(transport, "--case", "case-999")
    assert result.exit_code == 2
    assert seen == []


def test_cli_rejects_a_malformed_cost_cap(cli_env: Callable[..., Any]) -> None:
    transport, seen = _transport()
    result = cli_env(transport, "--max-cost-usd", "one dollar")
    assert result.exit_code == 2
    assert seen == []


def test_cli_resume_flag_reaches_the_runner(cli_env: Callable[..., Any], tmp_path: Path) -> None:
    flaky, _ = _transport(status=lambda case_id: 500 if case_id == "case-001" else 200)
    assert cli_env(flaky).exit_code == 4
    healthy, seen = _transport()
    result = cli_env(healthy, "--resume")
    assert result.exit_code == 0, result.output
    assert seen == ["case-001"]


def test_a_fresh_run_and_its_resume_report_the_same_assumed_money(
    cli_env: Callable[..., Any], tmp_path: Path
) -> None:
    # case-001 answers 500 and the other three complete at 0.40: the 500 is recorded first, when
    # the running bound is still the 0.25 reserve, yet the reported amount is 0.40.
    flags = ("--concurrency", "1", "--max-cost-usd", "1.50", "--reserve-usd", "0.25")
    fresh_transport, _ = _transport("0.40", status=_fail_first_case)
    fresh = cli_env(fresh_transport, *flags)
    assert fresh.exit_code == 4, fresh.output
    fragment = "assumed=0.40 (assumed_harness_errors=1 assumed_unknown_calls=0)"
    assert fragment in fresh.output
    run_json_path = tmp_path / "out" / "run.json"
    keys = ("assumed_usd", "assumed_harness_errors", "assumed_unknown_calls")
    fresh_json = json.loads(run_json_path.read_text(encoding="utf-8"))
    assert [fresh_json[key] for key in keys] == ["0.40", 1, 0]

    # 1.20 spent + 0.40 assumed + the next bound 0.40 = 2.00 > 1.50: no request is sent.
    resume_transport, seen = _transport("0.40")
    resumed = cli_env(resume_transport, *flags, "--resume")
    assert resumed.exit_code == 3, resumed.output
    assert seen == []
    assert fragment in resumed.output
    resumed_json = json.loads(run_json_path.read_text(encoding="utf-8"))
    assert [resumed_json[key] for key in keys] == ["0.40", 1, 0]


def test_the_resume_help_says_how_assumed_money_is_rebuilt() -> None:
    env = {"NO_COLOR": "1", "COLUMNS": "400", "TERM": "dumb"}
    result = CliRunner().invoke(app, ["run", "--help"], env=env)
    assert result.exit_code == 0
    # Rich draws the help inside panels; when it wraps (80 columns under GitHub Actions, which
    # ignores COLUMNS) a border can fall inside a phrase, so blank U+2500-U+257F before flattening.
    flat = " ".join(re.sub(r"[\u2500-\u257f]", " ", result.output).split())
    assert "rebuilt from every earlier record in cases.jsonl" in flat
    assert "a fresh run directory starts from zero" in flat


@pytest.mark.parametrize("bad_line", CORRUPT_LINES)
def test_cli_resume_on_a_corrupt_run_exits_2_with_the_line_number(
    cli_env: Callable[..., Any], tmp_path: Path, bad_line: str
) -> None:
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    sink = out_dir / "cases.jsonl"
    sink.write_text(
        "\n".join([_good_line("case-001"), bad_line, _good_line("case-002")]) + "\n",
        encoding="utf-8",
    )
    before = sink.read_bytes()
    transport, seen = _transport()
    result = cli_env(transport, "--resume")
    assert result.exit_code == 2, result.output
    assert "line 2" in result.output
    assert "Traceback" not in result.output
    assert seen == []
    assert sink.read_bytes() == before


def test_cli_help_lists_the_documented_options() -> None:
    env = {"NO_COLOR": "1", "COLUMNS": "200", "TERM": "dumb"}
    result = CliRunner().invoke(app, ["run", "--help"], env=env)
    assert result.exit_code == 0
    for option in (
        "--max-cost-usd",
        "--resume",
        "--concurrency",
        "--case",
        "--reserve-usd",
        "--cache-mode",
        "--replicate-salt",
        "--model",
        "--prompt-version",
        "--max-repairs",
    ):
        assert option in result.output
    assert "api-key" not in result.output.lower()


def test_discover_cases_pairs_pdfs_with_xml(tmp_path: Path) -> None:
    cases = _make_cases(tmp_path, 2)
    assert discover_cases(tmp_path) == cases


def test_cli_sends_the_dataset_as_of_date_as_reference_date(
    cli_env: Callable[..., Any], tmp_path: Path
) -> None:
    (tmp_path / "cases" / "manifest.json").write_text(
        json.dumps({"as_of_date": "2026-10-01"}), encoding="utf-8"
    )
    payloads: list[dict[str, Any]] = []
    transport, _ = _transport("0.01", on_request=lambda r: payloads.append(json.loads(r.content)))
    result = cli_env(transport)
    assert result.exit_code == 0, result.output
    assert [p["reference_date"] for p in payloads] == ["2026-10-01"] * 4


def test_cli_sends_the_replicate_salt_alone_or_with_the_cache_mode(
    cli_env: Callable[..., Any], tmp_path: Path
) -> None:
    payloads: list[dict[str, Any]] = []
    transport, _ = _transport("0.01", on_request=lambda r: payloads.append(json.loads(r.content)))
    result = cli_env(transport, "--replicate-salt", "r2")
    assert result.exit_code == 0, result.output
    assert [p["overrides"] for p in payloads] == [{"replicate_salt": "r2"}] * 4
    assert all(
        r["request"]["overrides"] == {"replicate_salt": "r2"} for r in _records(tmp_path / "out")
    )

    payloads.clear()
    both, _ = _transport("0.01", on_request=lambda r: payloads.append(json.loads(r.content)))
    result = cli_env(
        both, "--cache-mode", "read_only", "--replicate-salt", "r2", "--out", str(tmp_path / "b")
    )
    assert result.exit_code == 0, result.output
    expected = {"cache_mode": "read_only", "replicate_salt": "r2"}
    assert [p["overrides"] for p in payloads] == [expected] * 4


def test_cli_sends_model_prompt_version_and_max_repairs_as_overrides(
    cli_env: Callable[..., Any], tmp_path: Path
) -> None:
    payloads: list[dict[str, Any]] = []
    transport, _ = _transport("0.01", on_request=lambda r: payloads.append(json.loads(r.content)))
    result = cli_env(
        transport,
        "--model",
        "claude-sonnet-5-5",
        "--prompt-version",
        "extract-002",
        "--max-repairs",
        "0",
    )
    assert result.exit_code == 0, result.output
    expected = {"model": "claude-sonnet-5-5", "prompt_version": "extract-002", "max_repairs": 0}
    assert [p["overrides"] for p in payloads] == [expected] * 4
    for payload in payloads:
        budget = payload["overrides"]["max_repairs"]
        assert isinstance(budget, int) and not isinstance(budget, bool)  # a JSON integer literal
    assert all(r["request"]["overrides"] == expected for r in _records(tmp_path / "out"))


@pytest.mark.parametrize(
    ("flags", "expected"),
    [
        (("--model", "claude-sonnet-5-5"), {"model": "claude-sonnet-5-5"}),
        (("--prompt-version", "extract-002"), {"prompt_version": "extract-002"}),
        (("--max-repairs", "5"), {"max_repairs": 5}),
        (
            ("--max-repairs", "0", "--cache-mode", "read_only", "--replicate-salt", "r1"),
            {"max_repairs": 0, "cache_mode": "read_only", "replicate_salt": "r1"},
        ),
    ],
)
def test_cli_sends_only_the_override_flags_that_were_given(
    cli_env: Callable[..., Any], flags: tuple[str, ...], expected: dict[str, Any]
) -> None:
    payloads: list[dict[str, Any]] = []
    transport, _ = _transport("0.01", on_request=lambda r: payloads.append(json.loads(r.content)))
    result = cli_env(transport, *flags)
    assert result.exit_code == 0, result.output
    assert [p["overrides"] for p in payloads] == [expected] * 4


def test_the_last_max_repairs_flag_wins_so_a_trailing_zero_runs_repair_budget_0(
    cli_env: Callable[..., Any], tmp_path: Path
) -> None:
    """The recipe fixes ``--max-repairs 2`` before the trailing flags; ``--max-repairs 0`` after it
    must win, so the optional repair-0 run needs no recipe change (DECISIONS D-66)."""
    payloads: list[dict[str, Any]] = []
    transport, _ = _transport("0.01", on_request=lambda r: payloads.append(json.loads(r.content)))
    result = cli_env(transport, "--max-repairs", "2", "--max-repairs", "0")
    assert result.exit_code == 0, result.output
    assert [p["overrides"] for p in payloads] == [{"max_repairs": 0}] * 4
    assert all(r["request"]["overrides"] == {"max_repairs": 0} for r in _records(tmp_path / "out"))
    run_json = json.loads((tmp_path / "out" / "run.json").read_text(encoding="utf-8"))
    assert run_json["overrides"] == {"max_repairs": 0}


def test_cli_sends_the_effort_as_an_override(cli_env: Callable[..., Any], tmp_path: Path) -> None:
    payloads: list[dict[str, Any]] = []
    transport, _ = _transport("0.01", on_request=lambda r: payloads.append(json.loads(r.content)))
    result = cli_env(transport, "--effort", "high")
    assert result.exit_code == 0, result.output
    assert [p["overrides"] for p in payloads] == [{"effort": "high"}] * 4
    assert all(r["request"]["overrides"] == {"effort": "high"} for r in _records(tmp_path / "out"))


@pytest.mark.parametrize("effort", ["turbo", "HIGH", "", "none"])
def test_cli_rejects_an_unknown_effort_before_any_request(
    cli_env: Callable[..., Any], effort: str
) -> None:
    transport, seen = _transport()
    env = {"NO_COLOR": "1", "COLUMNS": "200", "TERM": "dumb"}
    result = cli_env(transport, "--effort", effort, env=env)
    assert result.exit_code == 2, result.output
    assert "No such option" not in result.output
    assert "--effort" in result.output
    assert seen == []


def test_cli_refuses_to_resume_a_run_with_a_different_effort(
    cli_env: Callable[..., Any],
) -> None:
    first, _ = _transport("0.01")
    assert cli_env(first, "--effort", "high").exit_code == 0

    transport, seen = _transport("0.01")
    result = cli_env(transport, "--resume", "--effort", "low")

    assert result.exit_code == 2, result.output
    assert "effort" in result.output
    assert seen == []


def test_cli_sends_max_tokens_as_an_override_and_records_it_in_run_json(
    cli_env: Callable[..., Any], tmp_path: Path
) -> None:
    payloads: list[dict[str, Any]] = []
    transport, _ = _transport("0.01", on_request=lambda r: payloads.append(json.loads(r.content)))
    result = cli_env(transport, "--max-tokens", "32000")
    assert result.exit_code == 0, result.output
    assert [p["overrides"] for p in payloads] == [{"max_tokens": 32000}] * 4
    out = tmp_path / "out"
    assert all(r["request"]["overrides"] == {"max_tokens": 32000} for r in _records(out))
    assert json.loads((out / "run.json").read_text(encoding="utf-8"))["overrides"] == {
        "max_tokens": 32000
    }


@pytest.mark.parametrize("value", ["0", "128001", "-1", "abc", "2.5"])
def test_cli_rejects_max_tokens_outside_one_to_128000_before_any_request(
    cli_env: Callable[..., Any], value: str
) -> None:
    transport, seen = _transport()
    env = {"NO_COLOR": "1", "COLUMNS": "200", "TERM": "dumb"}
    result = cli_env(transport, "--max-tokens", value, env=env)
    assert result.exit_code == 2, result.output
    assert "--max-tokens" in result.output
    assert seen == []


def test_cli_refuses_to_resume_a_run_with_a_different_max_tokens(
    cli_env: Callable[..., Any],
) -> None:
    first, _ = _transport("0.01")
    assert cli_env(first, "--max-tokens", "32000").exit_code == 0

    transport, seen = _transport("0.01")
    result = cli_env(transport, "--resume", "--max-tokens", "16000")

    assert result.exit_code == 2, result.output
    assert "max_tokens" in result.output
    assert seen == []


@pytest.mark.parametrize("budget", ["6", "-1", "2.5", "two"])
def test_cli_rejects_a_repair_budget_outside_zero_to_five_before_any_request(
    cli_env: Callable[..., Any], budget: str
) -> None:
    transport, seen = _transport()
    # Plain output: on CI, Rich colours the error box and the ANSI codes split the option name.
    env = {"NO_COLOR": "1", "COLUMNS": "200", "TERM": "dumb"}
    result = cli_env(transport, "--max-repairs", budget, env=env)
    assert result.exit_code == 2, result.output
    assert "No such option" not in result.output  # the option exists and refuses the value
    assert "--max-repairs" in result.output
    assert seen == []


def test_cli_accepts_the_repair_budget_limits(cli_env: Callable[..., Any], tmp_path: Path) -> None:
    for budget in (0, 5):
        transport, _ = _transport("0.01")
        out = tmp_path / f"out-{budget}"
        result = cli_env(transport, "--max-repairs", str(budget), "--out", str(out))
        assert result.exit_code == 0, result.output
        assert _records(out)[0]["request"]["overrides"] == {"max_repairs": budget}


def test_cli_without_override_flags_sends_no_overrides_member(
    cli_env: Callable[..., Any],
) -> None:
    payloads: list[dict[str, Any]] = []
    transport, _ = _transport("0.01", on_request=lambda r: payloads.append(json.loads(r.content)))
    assert cli_env(transport).exit_code == 0
    assert all("overrides" not in p for p in payloads)


@pytest.mark.parametrize(
    "flags",
    [
        ("--cache-mode", "bogus"),
        ("--cache-mode", "READ_ONLY"),
        ("--replicate-salt", ""),
        ("--replicate-salt", "a b"),
        ("--replicate-salt", "../x"),
        ("--replicate-salt", "caf\u00e9"),
        ("--replicate-salt", "a\n"),
        ("--replicate-salt", "s" * 65),
    ],
)
def test_cli_rejects_a_bad_override_before_any_request(
    cli_env: Callable[..., Any], flags: tuple[str, str]
) -> None:
    transport, seen = _transport()
    result = cli_env(transport, *flags)
    assert result.exit_code == 2, result.output
    assert seen == []


def test_cli_accepts_the_salt_length_limits(cli_env: Callable[..., Any], tmp_path: Path) -> None:
    for salt in ("s", "s" * 64):
        transport, _ = _transport("0.01")
        out = tmp_path / f"out-{len(salt)}"
        result = cli_env(transport, "--replicate-salt", salt, "--out", str(out))
        assert result.exit_code == 0, result.output
        assert _records(out)[0]["request"]["overrides"] == {"replicate_salt": salt}


# --- a resumed run keeps the overrides it started with (T-03-11) ---------------------------------


def _line_with_overrides(
    case_id: str, overrides: dict[str, Any] | None, *, version: int = 3
) -> str:
    request: dict[str, Any] = {"pdf_sha256": "0" * 64}
    if version >= 3:
        request["overrides"] = overrides
    record = {
        "record_version": version,
        "case_id": case_id,
        "status": "harness_error",
        "request": request,
        "http": {"status": 500},
        "response": None,
    }
    return json.dumps(record, sort_keys=True)


async def test_resume_with_different_overrides_is_refused_and_leaves_the_file_unchanged(
    tmp_path: Path,
) -> None:
    cases = _make_cases(tmp_path / "cases", 2)
    first, _ = _transport()
    await _run(tmp_path, cases, first, overrides={"cache_mode": "read_only"})
    sink = tmp_path / "run" / "cases.jsonl"
    before = sink.read_bytes()

    transport, seen = _transport()
    with pytest.raises(RunConfigMismatchError) as excinfo:
        await _run(tmp_path, cases, transport, resume=True, overrides={"cache_mode": "refresh"})

    message = str(excinfo.value)
    assert "read_only" in message
    assert "refresh" in message
    assert isinstance(excinfo.value, ValueError)
    assert seen == []
    assert sink.read_bytes() == before


async def test_a_refused_resume_leaves_a_torn_final_line_in_place(tmp_path: Path) -> None:
    cases = _make_cases(tmp_path / "cases", 2)
    first, _ = _transport()
    await _run(tmp_path, cases[:1], first, overrides={"cache_mode": "read_only"})
    sink = tmp_path / "run" / "cases.jsonl"
    with sink.open("a", encoding="utf-8") as handle:
        handle.write('{"record_version": 1, "case_id": "case-0')  # killed mid-write
    before = sink.read_bytes()
    run_json_before = (tmp_path / "run" / "run.json").read_bytes()

    transport, seen = _transport()
    with pytest.raises(RunConfigMismatchError):
        await _run(tmp_path, cases, transport, resume=True, overrides={"cache_mode": "refresh"})

    assert seen == []
    assert sink.read_bytes() == before
    assert (tmp_path / "run" / "run.json").read_bytes() == run_json_before


async def test_resume_with_the_same_overrides_continues(tmp_path: Path) -> None:
    cases = _make_cases(tmp_path / "cases", 2)
    flaky, _ = _transport(status=lambda case_id: 500 if case_id == "case-001" else 200)
    await _run(tmp_path, cases, flaky, concurrency=1, overrides={"replicate_salt": "r2"})
    healthy, seen = _transport()
    report = await _run(tmp_path, cases, healthy, resume=True, overrides={"replicate_salt": "r2"})
    assert report.harness_errors == 0
    assert seen == ["case-001"]


@pytest.mark.parametrize(
    ("recorded", "current", "mismatch"),
    [
        (None, None, False),
        (None, {}, False),
        ({}, None, False),
        (None, {"cache_mode": "read_only"}, True),
        ({"cache_mode": "read_only"}, None, True),
        ({"cache_mode": "read_only"}, {"cache_mode": "read_only"}, False),
        ({"cache_mode": "read_only"}, {"cache_mode": "read_only", "replicate_salt": "r2"}, True),
    ],
)
async def test_resume_compares_recorded_and_current_overrides(
    tmp_path: Path,
    recorded: dict[str, Any] | None,
    current: dict[str, Any] | None,
    mismatch: bool,
) -> None:
    cases = _make_cases(tmp_path / "cases", 1)
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "cases.jsonl").write_text(
        _line_with_overrides("case-001", recorded) + "\n", encoding="utf-8"
    )
    transport, seen = _transport()
    if mismatch:
        with pytest.raises(RunConfigMismatchError):
            await _run(tmp_path, cases, transport, resume=True, overrides=current)
        assert seen == []
    else:
        await _run(tmp_path, cases, transport, resume=True, overrides=current)
        assert seen == ["case-001"]


async def test_records_without_request_overrides_count_as_no_overrides(tmp_path: Path) -> None:
    cases = _make_cases(tmp_path / "cases", 1)
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "cases.jsonl").write_text(
        _line_with_overrides("case-001", None, version=2) + "\n", encoding="utf-8"
    )
    transport, seen = _transport()
    await _run(tmp_path, cases, transport, resume=True)
    assert seen == ["case-001"]
    with pytest.raises(RunConfigMismatchError):
        await _run(tmp_path, cases, transport, resume=True, overrides={"cache_mode": "off"})


def test_cli_resume_with_different_overrides_exits_2(
    cli_env: Callable[..., Any], tmp_path: Path
) -> None:
    transport, _ = _transport(status=lambda case_id: 500 if case_id == "case-001" else 200)
    assert cli_env(transport, "--cache-mode", "read_only").exit_code == 4
    sink = tmp_path / "out" / "cases.jsonl"
    before = sink.read_bytes()
    healthy, seen = _transport()
    result = cli_env(healthy, "--resume", "--cache-mode", "refresh")
    assert result.exit_code == 2, result.output
    assert "read_only" in result.output
    assert "refresh" in result.output
    assert "Traceback" not in result.output
    assert seen == []
    assert sink.read_bytes() == before


def test_the_default_reserve_covers_a_three_attempt_case() -> None:
    assert Decimal("0.25") == runner.DEFAULT_RESERVE_USD


def test_the_cli_reserve_option_defaults_to_the_module_reserve() -> None:
    env = {"NO_COLOR": "1", "COLUMNS": "200", "TERM": "dumb"}
    result = CliRunner().invoke(app, ["run", "--help"], env=env)
    assert result.exit_code == 0
    assert "0.25" in result.output


async def test_the_client_read_timeout_covers_a_full_repair_chain(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    captured: list[httpx2.Timeout] = []
    real_client = httpx2.AsyncClient

    def spy(*args: Any, **kwargs: Any) -> httpx2.AsyncClient:
        captured.append(kwargs["timeout"])
        return real_client(*args, **kwargs)

    monkeypatch.setattr(runner.httpx2, "AsyncClient", spy)
    transport, _ = _transport()
    await _run(tmp_path, _make_cases(tmp_path / "cases", 1), transport)
    assert len(captured) == 1
    assert captured[0].read == 2700.0
    assert captured[0].connect == 5.0


# --- --split --------------------------------------------------------------------------------


def _write_splits(cases_dir: Path, splits: dict[str, str]) -> None:
    manifest = {"cases": [{"case_id": cid, "split": split} for cid, split in splits.items()]}
    (cases_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")


def test_read_case_splits_of_the_dataset_has_54_dev_and_100_test_cases() -> None:
    splits = runner.read_case_splits(Path("data/dataset"))
    assert len(splits) == 154
    assert sum(1 for s in splits.values() if s == "dev") == 54
    assert sum(1 for s in splits.values() if s == "test") == 100


def test_read_case_splits_is_empty_without_splits_or_a_manifest(tmp_path: Path) -> None:
    assert runner.read_case_splits(Path("data/skeleton")) == {}
    assert runner.read_case_splits(tmp_path) == {}
    (tmp_path / "manifest.json").write_text("not json", encoding="utf-8")
    assert runner.read_case_splits(tmp_path) == {}
    (tmp_path / "manifest.json").write_text(
        json.dumps({"cases": [{"case_id": 1, "split": "dev"}, {"case_id": "a", "split": 2}, 3]}),
        encoding="utf-8",
    )
    assert runner.read_case_splits(tmp_path) == {}


def test_cli_split_dev_runs_only_the_dev_cases(cli_env: Callable[..., Any], tmp_path: Path) -> None:
    _write_splits(
        tmp_path / "cases",
        {"case-001": "dev", "case-002": "test", "case-003": "dev", "case-004": "test"},
    )
    transport, seen = _transport()
    result = cli_env(transport, "--split", "dev")
    assert result.exit_code == 0, result.output
    assert sorted(seen) == ["case-001", "case-003"]
    run_json = json.loads((tmp_path / "out" / "run.json").read_text(encoding="utf-8"))
    assert run_json["case_ids"] == ["case-001", "case-003"]


def test_cli_split_combines_with_case(cli_env: Callable[..., Any], tmp_path: Path) -> None:
    _write_splits(
        tmp_path / "cases",
        {"case-001": "dev", "case-002": "test", "case-003": "dev", "case-004": "test"},
    )
    transport, seen = _transport()
    result = cli_env(transport, "--split", "dev", "--case", "case-003")
    assert result.exit_code == 0, result.output
    assert seen == ["case-003"]


def test_cli_split_over_a_directory_without_splits_exits_2_naming_the_manifest(
    cli_env: Callable[..., Any],
) -> None:
    transport, seen = _transport()
    result = cli_env(transport, "--split", "dev")
    assert result.exit_code == 2
    assert "manifest.json" in result.output
    assert seen == []


def test_cli_rejects_an_unknown_split_name(cli_env: Callable[..., Any], tmp_path: Path) -> None:
    _write_splits(tmp_path / "cases", {"case-001": "dev"})
    transport, seen = _transport()
    result = cli_env(transport, "--split", "bogus")
    assert result.exit_code == 2
    assert seen == []


def test_cli_split_dev_with_a_test_split_case_id_is_an_unknown_id(
    cli_env: Callable[..., Any], tmp_path: Path
) -> None:
    _write_splits(
        tmp_path / "cases",
        {"case-001": "dev", "case-002": "test", "case-003": "dev", "case-004": "test"},
    )
    transport, seen = _transport()
    result = cli_env(transport, "--split", "dev", "--case", "case-002")
    assert result.exit_code == 2
    assert "unknown case id" in result.output
    assert seen == []


SUBSET_SPLITS = {"case-001": "dev", "case-002": "test", "case-003": "dev", "case-004": "test"}


# --- --ci-subset (plan 06-05) ---------------------------------------------------------------


def _write_manifest(cases_dir: Path, splits: dict[str, str], ci_subset: Any) -> None:
    manifest: dict[str, Any] = {
        "cases": [{"case_id": cid, "split": split} for cid, split in splits.items()]
    }
    if ci_subset is not None:
        manifest["ci_subset"] = ci_subset
    (cases_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")


def test_read_ci_subset_of_the_dataset_is_the_manifests_20_dev_ids() -> None:
    manifest = json.loads(Path("data/dataset/manifest.json").read_text(encoding="utf-8"))
    splits = runner.read_case_splits(Path("data/dataset"))

    subset = runner.read_ci_subset(Path("data/dataset"))

    assert subset == manifest["ci_subset"]
    assert len(subset) == 20
    assert {splits[case_id] for case_id in subset} == {"dev"}


def test_read_ci_subset_is_empty_without_a_usable_list(tmp_path: Path) -> None:
    assert runner.read_ci_subset(Path("data/skeleton")) == []
    assert runner.read_ci_subset(tmp_path) == []
    manifest = tmp_path / "manifest.json"
    manifest.write_text("not json", encoding="utf-8")
    assert runner.read_ci_subset(tmp_path) == []
    for bad in ([], "nfe-0001", {"a": 1}, ["a", 2], None):
        manifest.write_text(json.dumps({"ci_subset": bad}), encoding="utf-8")
        assert runner.read_ci_subset(tmp_path) == []
    manifest.write_text(json.dumps(["a"]), encoding="utf-8")
    assert runner.read_ci_subset(tmp_path) == []


def test_cli_ci_subset_selects_exactly_the_subset_in_discovery_order(
    cli_env: Callable[..., Any], tmp_path: Path
) -> None:
    _write_manifest(tmp_path / "cases", SUBSET_SPLITS, ["case-003", "case-001"])
    transport, seen = _transport()
    result = cli_env(transport, "--split", "dev", "--ci-subset")
    assert result.exit_code == 0, result.output
    assert sorted(seen) == ["case-001", "case-003"]
    run_json = json.loads((tmp_path / "out" / "run.json").read_text(encoding="utf-8"))
    assert run_json["case_ids"] == ["case-001", "case-003"]


def test_cli_ci_subset_over_the_dataset_selects_its_20_ids(
    cli_env: Callable[..., Any], tmp_path: Path
) -> None:
    transport, seen = _transport()
    result = cli_env(transport, "--cases", "data/dataset", "--split", "dev", "--ci-subset")
    assert result.exit_code == 0, result.output
    manifest = json.loads(Path("data/dataset/manifest.json").read_text(encoding="utf-8"))
    assert sorted(seen) == sorted(manifest["ci_subset"])
    assert len(seen) == 20


def test_cli_ci_subset_with_a_case_in_the_subset_selects_only_that_case(
    cli_env: Callable[..., Any], tmp_path: Path
) -> None:
    _write_manifest(tmp_path / "cases", SUBSET_SPLITS, ["case-001", "case-003"])
    transport, seen = _transport()
    result = cli_env(transport, "--ci-subset", "--case", "case-003")
    assert result.exit_code == 0, result.output
    assert seen == ["case-003"]


def test_cli_ci_subset_with_a_case_outside_the_subset_is_an_unknown_case(
    cli_env: Callable[..., Any], tmp_path: Path
) -> None:
    _write_manifest(tmp_path / "cases", SUBSET_SPLITS, ["case-001", "case-003"])
    transport, seen = _transport()
    result = cli_env(transport, "--ci-subset", "--case", "case-004", "--allow-test-split")
    assert result.exit_code == 2
    assert "unknown case id" in result.output
    assert seen == []


@pytest.mark.parametrize("subset", [None, [], "case-001", ["case-001", 2]])
def test_cli_ci_subset_without_a_usable_subset_exits_2_naming_the_manifest(
    cli_env: Callable[..., Any], tmp_path: Path, subset: Any
) -> None:
    _write_manifest(tmp_path / "cases", SUBSET_SPLITS, subset)
    transport, seen = _transport()
    result = cli_env(transport, "--ci-subset")
    assert result.exit_code == 2
    assert "manifest.json" in result.output
    assert "ci_subset" in result.output
    assert seen == []


def test_cli_ci_subset_over_a_directory_without_a_manifest_exits_2(
    cli_env: Callable[..., Any],
) -> None:
    transport, seen = _transport()  # tmp_path/cases has no manifest, like data/skeleton
    result = cli_env(transport, "--ci-subset")
    assert result.exit_code == 2
    assert "manifest.json" in result.output
    assert seen == []


def test_cli_ci_subset_does_not_lift_the_test_split_refusal(
    cli_env: Callable[..., Any], tmp_path: Path
) -> None:
    _write_manifest(tmp_path / "cases", SUBSET_SPLITS, ["case-001", "case-002"])
    transport, seen = _transport()
    result = cli_env(transport, "--ci-subset")
    _assert_refused_before_any_work(result, seen, tmp_path)
    allowed = cli_env(transport, "--ci-subset", "--allow-test-split")
    assert allowed.exit_code == 0, allowed.output
    assert sorted(seen) == ["case-001", "case-002"]


# --- the held-out test split needs --allow-test-split (IN-03, D-49) ------------------------------

SPLIT_MAP = {"case-001": "dev", "case-002": "test", "case-003": "dev", "case-004": "test"}


def _assert_refused_before_any_work(
    result: Any, seen: list[str], tmp_path: Path, out: Path | None = None
) -> None:
    assert result.exit_code == 2, result.output
    assert "D-48" in result.output
    assert "human decision" in result.output
    assert "--allow-test-split" in result.output
    assert seen == []  # no request was dispatched
    assert not (out or tmp_path / "out").exists()  # nothing was written to --out


def test_cli_split_test_is_refused_without_the_flag(
    cli_env: Callable[..., Any], tmp_path: Path
) -> None:
    _write_splits(tmp_path / "cases", SPLIT_MAP)
    transport, seen = _transport()
    result = cli_env(transport, "--split", "test")
    _assert_refused_before_any_work(result, seen, tmp_path)


def test_cli_run_with_no_split_over_a_manifest_with_test_cases_is_refused(
    cli_env: Callable[..., Any], tmp_path: Path
) -> None:
    _write_splits(tmp_path / "cases", SPLIT_MAP)
    transport, seen = _transport()
    result = cli_env(transport)
    _assert_refused_before_any_work(result, seen, tmp_path)


def test_cli_case_naming_a_test_case_is_refused(
    cli_env: Callable[..., Any], tmp_path: Path
) -> None:
    _write_splits(tmp_path / "cases", SPLIT_MAP)
    transport, seen = _transport()
    result = cli_env(transport, "--case", "case-002")
    _assert_refused_before_any_work(result, seen, tmp_path)
    mixed = cli_env(transport, "--case", "case-001", "--case", "case-004")
    _assert_refused_before_any_work(mixed, seen, tmp_path)


def test_cli_split_test_runs_with_the_flag(cli_env: Callable[..., Any], tmp_path: Path) -> None:
    _write_splits(tmp_path / "cases", SPLIT_MAP)
    transport, seen = _transport()
    result = cli_env(transport, "--split", "test", "--allow-test-split")
    assert result.exit_code == 0, result.output
    assert sorted(seen) == ["case-002", "case-004"]


def test_cli_run_with_no_split_runs_every_case_with_the_flag(
    cli_env: Callable[..., Any], tmp_path: Path
) -> None:
    _write_splits(tmp_path / "cases", SPLIT_MAP)
    transport, seen = _transport()
    result = cli_env(transport, "--allow-test-split")
    assert result.exit_code == 0, result.output
    assert sorted(seen) == ["case-001", "case-002", "case-003", "case-004"]


def test_cli_case_naming_a_test_case_runs_with_the_flag(
    cli_env: Callable[..., Any], tmp_path: Path
) -> None:
    _write_splits(tmp_path / "cases", SPLIT_MAP)
    transport, seen = _transport()
    result = cli_env(transport, "--case", "case-002", "--allow-test-split")
    assert result.exit_code == 0, result.output
    assert seen == ["case-002"]


def test_cli_dev_runs_need_no_flag_and_a_directory_without_splits_is_unaffected(
    cli_env: Callable[..., Any], tmp_path: Path
) -> None:
    transport, seen = _transport()  # tmp_path/cases has no manifest, like data/skeleton
    result = cli_env(transport)
    assert result.exit_code == 0, result.output
    assert sorted(seen) == ["case-001", "case-002", "case-003", "case-004"]
    _write_splits(tmp_path / "cases", SPLIT_MAP)
    dev_transport, dev_seen = _transport()
    dev = cli_env(dev_transport, "--split", "dev", "--out", str(tmp_path / "out-dev"))
    assert dev.exit_code == 0, dev.output
    assert sorted(dev_seen) == ["case-001", "case-003"]


# --- a partial run never grades as complete (CR-01) -----------------------------------------------

REPO_ROOT = Path(__file__).resolve().parents[2]
SCHEMA = REPO_ROOT / "schema" / "invoice.schema.json"


def _gradable_cases(directory: Path, count: int) -> list[CaseRef]:
    """Cases whose XML is a real ground truth, so ``grade_run`` can read them."""
    cases = _make_cases(directory, count)
    for case in cases:
        case.xml_path.write_bytes((REPO_ROOT / "data" / "skeleton" / "case-001.xml").read_bytes())
    return cases


def _run_json(tmp_path: Path) -> dict[str, Any]:
    return json.loads((tmp_path / "run" / "run.json").read_text(encoding="utf-8"))


async def test_run_json_says_in_progress_from_the_first_dispatch_until_the_run_ends(
    tmp_path: Path,
) -> None:
    cases = _make_cases(tmp_path / "cases", 2)
    during: list[dict[str, Any]] = []
    transport, _ = _transport("0.01", on_request=lambda _r: during.append(_run_json(tmp_path)))
    await _run(tmp_path, cases, transport, concurrency=1)
    assert [state["stopped_reason"] for state in during] == ["in_progress", "in_progress"]
    assert during[0]["case_ids"] == ["case-001", "case-002"]
    assert during[0]["finished_at"] is None
    assert _run_json(tmp_path)["stopped_reason"] is None
    assert _run_json(tmp_path)["finished_at"] is not None


async def test_a_run_killed_before_its_end_grades_as_incomplete(tmp_path: Path) -> None:
    cases = _gradable_cases(tmp_path / "cases", 5)
    transport, _ = _transport("0.01")
    seen_records: list[str] = []

    def die_on_the_second(record: dict[str, Any]) -> None:
        seen_records.append(record["case_id"])
        if len(seen_records) == 2:
            raise RuntimeError("killed")

    with pytest.raises(RuntimeError, match="killed"):
        await _run(tmp_path, cases, transport, concurrency=1, on_record=die_on_the_second)
    assert _run_json(tmp_path)["stopped_reason"] == "in_progress"

    summary = grade_run(tmp_path / "run", tmp_path / "cases", schema_path=SCHEMA)
    assert summary["incomplete"] is True
    assert summary["incomplete_detail"]["cases_not_run"] == 3
    assert summary["incomplete_detail"]["stopped_reason"] == "in_progress"
    assert "- INCOMPLETE:" in render_markdown(summary)


async def test_resuming_a_killed_run_keeps_its_accounting_and_completes_it(
    tmp_path: Path,
) -> None:
    cases = _gradable_cases(tmp_path / "cases", 4)
    transport, _ = _transport("0.10")
    count = 0

    def die_on_the_second(_record: dict[str, Any]) -> None:
        nonlocal count
        count += 1
        if count == 2:
            raise RuntimeError("killed")

    with pytest.raises(RuntimeError):
        await _run(tmp_path, cases, transport, concurrency=1, on_record=die_on_the_second)

    again, seen = _transport("0.10")
    report = await _run(tmp_path, cases, again, concurrency=1, resume=True)
    assert seen == ["case-003", "case-004"]
    assert report.skipped == 2
    assert report.spent_usd == Decimal("0.40")
    state = _run_json(tmp_path)
    assert state["stopped_reason"] is None
    assert state["spent_usd"] == "0.40"
    summary = grade_run(tmp_path / "run", tmp_path / "cases", schema_path=SCHEMA)
    assert summary["incomplete_detail"]["cases_not_run"] == 0
    assert summary["incomplete_detail"]["stopped_reason"] is None


async def test_resuming_with_a_narrower_selection_after_a_cap_stop_stays_incomplete(
    tmp_path: Path,
) -> None:
    cases = _gradable_cases(tmp_path / "cases", 4)
    transport, _ = _transport("0.10")
    capped = {"max_cost_usd": Decimal("0.20"), "reserve_usd": Decimal("0.10"), "concurrency": 1}
    first = await _run(tmp_path, cases, transport, **capped)
    assert first.stopped_reason == "cost_cap"
    assert first.completed == 2

    again, seen = _transport("0.10")
    await _run(tmp_path, cases[3:], again, resume=True, **capped)
    assert seen == ["case-004"]
    state = _run_json(tmp_path)
    assert state["case_ids"] == ["case-001", "case-002", "case-003", "case-004"]
    assert state["stopped_reason"] is None

    summary = grade_run(tmp_path / "run", tmp_path / "cases", schema_path=SCHEMA)
    assert summary["incomplete"] is True
    assert summary["incomplete_detail"]["cases_not_run"] == 1
    assert "1 selected cases not run" in render_markdown(summary)


async def test_resuming_the_same_selection_keeps_run_json_case_ids_unchanged(
    tmp_path: Path,
) -> None:
    cases = _make_cases(tmp_path / "cases", 3)
    transport, _ = _transport("0.01")
    await _run(tmp_path, cases, transport, concurrency=1)
    again, _ = _transport("0.01")
    await _run(tmp_path, cases, again, concurrency=1, resume=True)
    assert _run_json(tmp_path)["case_ids"] == ["case-001", "case-002", "case-003"]


# --- --test-split-barcode-off (plan 07-03, DECISIONS D-64 test-split hygiene) --------------------

BARCODE_OFF = {"access_key_barcode": False}
MIXED_SPLITS = {"case-001": "dev", "case-002": "test", "case-003": "dev", "case-004": "test"}


def _payload_overrides(payloads: list[dict[str, Any]]) -> dict[str, Any]:
    """The ``overrides`` member each posted case carried (absent when the request had none)."""
    return {p["case_id"]: p.get("overrides") for p in payloads}


def test_the_flag_sends_the_barcode_off_with_test_split_cases_only_and_records_what_was_sent(
    cli_env: Callable[..., Any], tmp_path: Path
) -> None:
    _write_splits(tmp_path / "cases", MIXED_SPLITS)
    payloads: list[dict[str, Any]] = []
    transport, _ = _transport("0.01", on_request=lambda r: payloads.append(json.loads(r.content)))

    result = cli_env(transport, "--test-split-barcode-off", "--allow-test-split")

    assert result.exit_code == 0, result.output
    sent = _payload_overrides(payloads)
    assert sent == {
        "case-001": None,
        "case-002": BARCODE_OFF,
        "case-003": None,
        "case-004": BARCODE_OFF,
    }
    for payload in payloads:
        if payload["case_id"] in ("case-001", "case-003"):
            assert "overrides" not in payload
    for record in _records(tmp_path / "out"):
        assert record["request"]["overrides"] == sent[record["case_id"]]


def test_the_flag_adds_to_the_run_wide_overrides_of_a_test_split_case_only(
    cli_env: Callable[..., Any], tmp_path: Path
) -> None:
    _write_splits(tmp_path / "cases", MIXED_SPLITS)
    payloads: list[dict[str, Any]] = []
    transport, _ = _transport("0.01", on_request=lambda r: payloads.append(json.loads(r.content)))

    result = cli_env(
        transport, "--test-split-barcode-off", "--allow-test-split", "--replicate-salt", "r1"
    )

    assert result.exit_code == 0, result.output
    assert _payload_overrides(payloads) == {
        "case-001": {"replicate_salt": "r1"},
        "case-002": {"replicate_salt": "r1", "access_key_barcode": False},
        "case-003": {"replicate_salt": "r1"},
        "case-004": {"replicate_salt": "r1", "access_key_barcode": False},
    }


def test_the_flag_over_a_dev_only_selection_sends_nothing_extra(
    cli_env: Callable[..., Any], tmp_path: Path
) -> None:
    _write_splits(tmp_path / "cases", MIXED_SPLITS)
    payloads: list[dict[str, Any]] = []
    transport, _ = _transport("0.01", on_request=lambda r: payloads.append(json.loads(r.content)))

    result = cli_env(transport, "--split", "dev", "--test-split-barcode-off")

    assert result.exit_code == 0, result.output
    assert all("overrides" not in payload for payload in payloads)
    assert all(r["request"]["overrides"] is None for r in _records(tmp_path / "out"))


def test_the_flag_over_a_directory_without_splits_sends_nothing_extra(
    cli_env: Callable[..., Any], tmp_path: Path
) -> None:
    payloads: list[dict[str, Any]] = []
    transport, _ = _transport("0.01", on_request=lambda r: payloads.append(json.loads(r.content)))

    result = cli_env(transport, "--test-split-barcode-off")

    assert result.exit_code == 0, result.output
    assert len(payloads) == 4
    assert all("overrides" not in payload for payload in payloads)


def test_the_flag_does_not_lift_the_d48_refusal(
    cli_env: Callable[..., Any], tmp_path: Path
) -> None:
    _write_splits(tmp_path / "cases", MIXED_SPLITS)
    transport, seen = _transport()

    result = cli_env(transport, "--test-split-barcode-off")

    assert result.exit_code == 2, result.output
    assert "D-48" in result.output
    assert seen == []
    assert not (tmp_path / "out").exists()


def test_a_resume_with_the_flag_continues_and_one_without_it_is_refused(
    cli_env: Callable[..., Any], tmp_path: Path
) -> None:
    _write_splits(tmp_path / "cases", MIXED_SPLITS)
    first, _ = _transport("0.01")
    assert cli_env(first, "--test-split-barcode-off", "--allow-test-split").exit_code == 0

    same, seen_same = _transport("0.01")
    resumed = cli_env(same, "--resume", "--test-split-barcode-off", "--allow-test-split")
    assert resumed.exit_code == 0, resumed.output
    assert seen_same == []

    bare, seen_bare = _transport("0.01")
    refused = cli_env(bare, "--resume", "--allow-test-split")
    assert refused.exit_code == 2, refused.output
    assert "access_key_barcode" in refused.output
    assert seen_bare == []


async def test_a_resume_that_adds_the_flag_to_a_run_made_without_it_is_refused(
    tmp_path: Path,
) -> None:
    cases = _make_cases(tmp_path / "cases", 2)
    first, _ = _transport("0.01")
    await _run(tmp_path, cases, first)

    again, seen = _transport("0.01")
    with pytest.raises(RunConfigMismatchError, match="case-002"):
        await _run(tmp_path, cases, again, resume=True, case_overrides={"case-002": BARCODE_OFF})
    assert seen == []


async def test_case_overrides_win_over_the_run_wide_overrides_for_their_case_only(
    tmp_path: Path,
) -> None:
    cases = _make_cases(tmp_path / "cases", 2)
    payloads: list[dict[str, Any]] = []
    transport, _ = _transport("0.01", on_request=lambda r: payloads.append(json.loads(r.content)))

    report = await _run(
        tmp_path,
        cases,
        transport,
        concurrency=1,
        overrides={"cache_mode": "off", "access_key_barcode": True},
        case_overrides={"case-002": BARCODE_OFF},
    )

    assert report.completed == 2
    assert _payload_overrides(payloads) == {
        "case-001": {"cache_mode": "off", "access_key_barcode": True},
        "case-002": {"cache_mode": "off", "access_key_barcode": False},
    }
    assert _run_json(tmp_path)["overrides"] == {"cache_mode": "off", "access_key_barcode": True}


async def test_run_cases_without_case_overrides_sends_and_records_what_it_always_did(
    tmp_path: Path,
) -> None:
    cases = _make_cases(tmp_path / "cases", 2)
    payloads: list[dict[str, Any]] = []
    transport, _ = _transport("0.01", on_request=lambda r: payloads.append(json.loads(r.content)))

    await _run(tmp_path, cases, transport, concurrency=1)

    assert all("overrides" not in payload for payload in payloads)
    assert all(r["request"]["overrides"] is None for r in _records(tmp_path / "run"))
    assert _run_json(tmp_path)["overrides"] is None


def test_default_case_directory_is_recorded_relative_to_the_repository_root() -> None:
    cases = discover_cases(SKELETON_DIR)

    assert runner.EXTRACTION_SPEC.cases_dir(cases) == "data/skeleton"
    assert recorded_dir(SKELETON_DIR) == "data/skeleton"


def test_default_decision_directory_is_recorded_relative_to_the_repository_root() -> None:
    cases = discover_decision_cases(DECISION_DIR)

    assert runner.DECISION_SPEC.cases_dir(cases) == "data/decision"


def test_case_directory_outside_the_repository_is_recorded_as_given(tmp_path: Path) -> None:
    cases = _make_cases(tmp_path / "cases", 1)

    assert runner.EXTRACTION_SPEC.cases_dir(cases) == str(tmp_path / "cases")
