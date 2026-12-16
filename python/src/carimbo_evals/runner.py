"""Async eval runner: posts each case PDF to the .NET eval endpoint, one JSONL line per case.

The runner stores the verbatim endpoint response so grading never needs the network. It never
serializes request headers, so the eval key cannot reach disk.

Money is only ever handled as ``Decimal`` parsed from the endpoint's decimal strings.
"""

from __future__ import annotations

import asyncio
import base64
import contextlib
import hashlib
import json
import os
import re
import secrets
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import httpx2

from carimbo_evals.money import parse_cost
from carimbo_evals.paths import recorded_dir

RECORD_VERSION = 3
CONTRACT_VERSION = "4"
MANIFEST_NAME = "manifest.json"
EVAL_PATH = "/eval/extractions"
DECISION_PATH = "/eval/decisions"
DECISION_RECORD_VERSION = 1
DECISION_CONTRACT_VERSION = "decision-2"
DEFAULT_MAX_COST_USD = Decimal("1.00")
DEFAULT_RESERVE_USD = Decimal("0.25")
STOPPED_COST_CAP = "cost_cap"
# run.json holds this stop reason from the first dispatch until the run ends normally. A run that
# is killed or interrupted never replaces it, so grading marks that run incomplete (CR-01).
STOPPED_IN_PROGRESS = "in_progress"
# The eval endpoint answers these before any provider call (request validation, auth, route
# absent, size limit, media type), so a harness error with one of them cost nothing.
NO_PROVIDER_CALL_STATUSES = frozenset({400, 401, 404, 413, 415})
# httpx2 exceptions raised before the request left the client, so the endpoint never saw it.
UNSENT_ERROR_TYPES = frozenset({"ConnectError", "ConnectTimeout", "PoolTimeout"})


class CorruptRunError(ValueError):
    """A ``cases.jsonl`` line that is complete (newline-terminated) but is not a run record."""


class RunConfigMismatchError(ValueError):
    """A resumed run whose existing records carry other ``overrides`` than the current flags."""


@dataclass(frozen=True)
class CaseRef:
    case_id: str
    pdf_path: Path
    xml_path: Path


@dataclass(frozen=True)
class DecisionCaseRef:
    """One case of the decision dataset: ``<cases_dir>/cases/<case_id>.json`` (D-36)."""

    case_id: str
    case_path: Path


@dataclass(frozen=True)
class RunSpec:
    """What differs between an extraction run and a decision run (RESEARCH Q6, phase D-19).

    ``run_cases`` owns the cap, accounting, resume and torn-line repair for every spec. A spec only
    says where to post, how to build one request, which members describe it in the record, and
    how long one case may take. ``record_kind`` is written to the record only when it is set, so
    extraction records keep their record_version 3 shape.
    """

    path: str
    record_version: int
    record_kind: str | None
    timeout_s: float
    payload: Callable[[Any, str | None, dict[str, Any] | None], dict[str, Any]]
    # The record's ``request`` members apart from the traceparent and trace id the runner mints.
    request_info: Callable[[Any, str | None, dict[str, Any] | None], dict[str, Any]]
    cases_dir: Callable[[Sequence[Any]], str | None]


@dataclass(frozen=True)
class RunReport:
    """Outcome of one ``run_cases`` invocation.

    ``completed``, ``harness_errors`` and ``skipped`` describe this invocation (``skipped`` are
    cases a previous invocation already completed). ``spent_usd`` is the incurred spend of the
    whole run, earlier invocations included: what the provider was actually paid, zero for a cache
    replay. ``notional_usd`` is what the same calls cost when first made (a replay reports the
    original cost), so a replay shows spent 0 beside a positive notional cost. Unpriced cases are
    counted in ``unpriced_cases``, not in either total. ``assumed_usd`` is what is charged against
    the cap for the calls of unknown cost and for the harness errors that may have reached the
    provider: ``max(reserve_usd, largest)`` each, where ``largest`` is the largest known case cost
    over every record the run charges; it is never part of ``spent_usd``.
    ``assumed_harness_errors`` and ``assumed_unknown_calls`` count the records that make up
    ``assumed_usd``.

    ``assumed_usd`` and its two counts are computed once, when dispatch has ended, by
    ``tally_records`` over every record the run charges, so they do not depend on record order.
    Dispatch and the cost-cap stop read the running total instead, whose bound covers only the
    records seen so far; the reported amount can therefore exceed what dispatch counted when it
    decided.
    """

    run_id: str
    completed: int
    harness_errors: int
    spent_usd: Decimal = Decimal(0)
    assumed_usd: Decimal = Decimal(0)
    unpriced_cases: int = 0
    stopped_reason: str | None = None
    skipped: int = 0
    notional_usd: Decimal = Decimal(0)
    assumed_harness_errors: int = 0
    assumed_unknown_calls: int = 0


def discover_cases(cases_dir: Path) -> list[CaseRef]:
    """Pair every ``*.pdf`` with the same-stem ``.xml``, sorted by case id."""
    pdfs = sorted(cases_dir.glob("*.pdf"), key=lambda p: p.stem)
    missing = [p.name for p in pdfs if not p.with_suffix(".xml").is_file()]
    if missing:
        raise ValueError(f"PDF without a matching XML in {cases_dir}: {', '.join(missing)}")
    return [CaseRef(p.stem, p, p.with_suffix(".xml")) for p in pdfs]


def read_as_of_date(cases_dir: Path) -> str | None:
    """The dataset ``as_of_date`` (D-11): the reference date the validators use for these cases.

    Read from ``manifest.json`` next to the cases. ``None`` when there is no manifest or it has no
    string ``as_of_date``; the endpoint then falls back to its own UTC date.
    """
    manifest_path = cases_dir / MANIFEST_NAME
    if not manifest_path.is_file():
        return None
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(manifest, dict):
        return None
    as_of = manifest.get("as_of_date")
    return as_of if isinstance(as_of, str) else None


def read_case_splits(cases_dir: Path) -> dict[str, str]:
    """The manifest's ``{case_id: split}`` mapping, ``{}`` when the cases carry no split.

    Tolerant like ``read_as_of_date``: a missing or malformed manifest, and any case entry
    without a string ``case_id`` and a string ``split``, contribute nothing.
    """
    manifest_path = cases_dir / MANIFEST_NAME
    if not manifest_path.is_file():
        return {}
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    entries = manifest.get("cases") if isinstance(manifest, dict) else None
    if not isinstance(entries, list):
        return {}
    splits: dict[str, str] = {}
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        case_id, split = entry.get("case_id"), entry.get("split")
        if isinstance(case_id, str) and isinstance(split, str):
            splits[case_id] = split
    return splits


def read_ci_subset(cases_dir: Path) -> list[str]:
    """The manifest's ``ci_subset`` case ids, ``[]`` when there is no usable list of them.

    Tolerant like ``read_case_splits``: a missing or malformed manifest, a manifest that is not an
    object, and a ``ci_subset`` that is not a list of strings give ``[]``.
    """
    manifest_path = cases_dir / MANIFEST_NAME
    if not manifest_path.is_file():
        return []
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    subset = manifest.get("ci_subset") if isinstance(manifest, dict) else None
    if not isinstance(subset, list) or not all(isinstance(case_id, str) for case_id in subset):
        return []
    return list(subset)


def new_traceparent() -> tuple[str, str]:
    """Mint a W3C traceparent. Returns ``(traceparent, trace_id)``.

    W3C Trace Context invalidates an all-zero trace id or span id; ``secrets.token_hex`` draws them
    with probability 2**-128 and 2**-64, so there is no re-draw.
    """
    trace_id = secrets.token_hex(16)
    return f"00-{trace_id}-{secrets.token_hex(8)}-01", trace_id


def _parse_body(response: httpx2.Response) -> dict[str, Any] | None:
    try:
        body = response.json()
    except ValueError:
        return None
    return body if isinstance(body, dict) else None


def build_payload(
    case_id: str,
    pdf: bytes,
    reference_date: str | None,
    overrides: Mapping[str, Any] | None,
) -> dict[str, Any]:
    """The request body of eval contract 4 for one case.

    ``reference_date`` and ``overrides`` are omitted when ``None`` (``overrides`` also when empty),
    so the host defaults apply. ``data/contract/eval-request.json`` is checked against this builder
    (D-32).
    """
    payload: dict[str, Any] = {
        "contract_version": CONTRACT_VERSION,
        "case_id": case_id,
        "document": {
            "media_type": "application/pdf",
            "content_base64": base64.b64encode(pdf).decode("ascii"),
        },
    }
    if reference_date is not None:
        payload["reference_date"] = reference_date
    if overrides:
        payload["overrides"] = dict(overrides)
    return payload


_CASE_ID_PATTERN = re.compile(r"[a-z0-9][a-z0-9-]{0,63}")


def discover_decision_cases(cases_dir: Path) -> list[DecisionCaseRef]:
    """The cases listed in ``<cases_dir>/manifest.json``, in manifest order (D-36).

    Raises ``ValueError`` naming the file when the manifest or a listed ``cases/<id>.json`` is
    absent, or when the manifest has no usable ``cases`` list. Each ``case_id`` must match the
    D-36 pattern ``^[a-z0-9][a-z0-9-]{0,63}$``, the same rule as ``CaseIds`` on the server, before
    it is used in a path, and must be listed once; otherwise ``ValueError`` names the manifest.
    """
    manifest_path = cases_dir / MANIFEST_NAME
    if not manifest_path.is_file():
        raise ValueError(f"{manifest_path} not found")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError(f"{manifest_path} is not readable JSON: {exc}") from exc
    entries = manifest.get("cases") if isinstance(manifest, dict) else None
    if not isinstance(entries, list):
        raise ValueError(f"{manifest_path} has no cases list")
    cases: list[DecisionCaseRef] = []
    seen: set[str] = set()
    for entry in entries:
        case_id = entry.get("case_id") if isinstance(entry, dict) else None
        if not isinstance(case_id, str):
            raise ValueError(f"{manifest_path} has a case without a string case_id")
        if not _CASE_ID_PATTERN.fullmatch(case_id):
            raise ValueError(
                f"{manifest_path} has a case_id outside ^[a-z0-9][a-z0-9-]{{0,63}}$: {case_id!r}"
            )
        if case_id in seen:
            raise ValueError(f"{manifest_path} lists case_id {case_id!r} more than once")
        seen.add(case_id)
        case_path = cases_dir / "cases" / f"{case_id}.json"
        if not case_path.is_file():
            raise ValueError(f"{case_path} not found (listed in {manifest_path})")
        cases.append(DecisionCaseRef(case_id, case_path))
    return cases


def build_decision_payload(case_id: str, overrides: Mapping[str, Any] | None) -> dict[str, Any]:
    """The request body of eval contract decision-2 for one case (D-36).

    ``overrides`` is omitted when ``None`` or empty. There is no document and no reference date:
    the endpoint loads the case itself.
    """
    payload: dict[str, Any] = {"contract_version": DECISION_CONTRACT_VERSION, "case_id": case_id}
    if overrides:
        payload["overrides"] = dict(overrides)
    return payload


def _extraction_payload(
    case: CaseRef, reference_date: str | None, overrides: dict[str, Any] | None
) -> dict[str, Any]:
    return build_payload(case.case_id, case.pdf_path.read_bytes(), reference_date, overrides)


def _extraction_request_info(
    case: CaseRef, reference_date: str | None, overrides: dict[str, Any] | None
) -> dict[str, Any]:
    return {
        "pdf_sha256": hashlib.sha256(case.pdf_path.read_bytes()).hexdigest(),
        "reference_date": reference_date,
        "overrides": overrides,
    }


def _decision_payload(
    case: DecisionCaseRef, reference_date: str | None, overrides: dict[str, Any] | None
) -> dict[str, Any]:
    return build_decision_payload(case.case_id, overrides)


def _decision_request_info(
    case: DecisionCaseRef, reference_date: str | None, overrides: dict[str, Any] | None
) -> dict[str, Any]:
    return {
        "case_sha256": hashlib.sha256(case.case_path.read_bytes()).hexdigest(),
        "overrides": overrides,
    }


EXTRACTION_SPEC = RunSpec(
    path=EVAL_PATH,
    record_version=RECORD_VERSION,
    record_kind=None,
    # D-28: one case may take (max_repairs + 1) x (MaxRetries + 1) x 300 s = 3 x 3 x 300 s
    # = 2700 s at the defaults, because the endpoint answers once per case.
    timeout_s=2700.0,
    payload=_extraction_payload,
    request_info=_extraction_request_info,
    cases_dir=lambda cases: recorded_dir(cases[0].pdf_path.parent) if cases else None,
)

DECISION_SPEC = RunSpec(
    path=DECISION_PATH,
    record_version=DECISION_RECORD_VERSION,
    record_kind="decision",
    # One case may take Agent:MaxSteps x (Llm:Anthropic:MaxRetries + 1) x
    # Llm:Anthropic:TimeoutSeconds, because the endpoint answers once per case after the whole
    # agent loop. 9000 s = MaxStepsLimit 10 x (2 + 1) x 300 s, so it covers every Agent:MaxSteps
    # value only at the default retries and per-call timeout; raising MaxRetries (up to
    # MaxRetriesLimit 5) or TimeoutSeconds (no upper bound) above its default still needs a
    # larger timeout_s. A hung request therefore waits longer before it is recorded as a harness
    # error (D-05, the accepted trade-off). test_decision_runner.py pins the product to the
    # three C# constants.
    timeout_s=9000.0,
    payload=_decision_payload,
    request_info=_decision_request_info,
    cases_dir=lambda cases: recorded_dir(cases[0].case_path.parent.parent) if cases else None,
)


async def _run_one(
    client: httpx2.AsyncClient,
    case: Any,
    run_id: str,
    api_key: str,
    reference_date: str | None = None,
    overrides: dict[str, Any] | None = None,
    spec: RunSpec = EXTRACTION_SPEC,
) -> dict[str, Any]:
    traceparent, trace_id = new_traceparent()
    overrides = overrides or None
    payload = spec.payload(case, reference_date, overrides)
    request_info = spec.request_info(case, reference_date, overrides)
    status = "harness_error"
    http_status: int | None = None
    error: str | None = None
    error_type: str | None = None
    body: dict[str, Any] | None = None
    started = time.perf_counter()
    try:
        response = await client.post(
            spec.path,
            json=payload,
            headers={"X-Api-Key": api_key, "traceparent": traceparent},
        )
        http_status = response.status_code
        body = _parse_body(response)
        if http_status == 200 and body is not None:
            status = "completed"
        elif http_status == 200:
            error = "HTTP 200 without a JSON object body"
        else:
            error = f"HTTP {http_status}"
    except httpx2.HTTPError as exc:
        error_type = type(exc).__name__
        error = f"{error_type}: {exc}"
    wall_ms = round((time.perf_counter() - started) * 1000)
    record: dict[str, Any] = {
        "record_version": spec.record_version,
        "run_id": run_id,
        "case_id": case.case_id,
        "status": status,
        "request": {**request_info, "traceparent": traceparent, "trace_id": trace_id},
        "http": {
            "status": http_status,
            "wall_ms": wall_ms,
            "error": error,
            "error_type": error_type,
        },
        "response": body,
    }
    if spec.record_kind is not None:
        record["record_kind"] = spec.record_kind
    return record


def _calls(response: dict[str, Any]) -> list[dict[str, Any]]:
    """The per-call entries of a response: ``attempts`` (extraction) or ``steps`` (decision)."""
    for key in ("attempts", "steps"):
        calls = response.get(key)
        if isinstance(calls, list):
            return [call for call in calls if isinstance(call, dict)]
    return []


def may_have_reached_provider(record: dict[str, Any]) -> bool:
    """Whether a harness-error record may have cost money at the model provider.

    False when the endpoint rejected the request before any provider call (``http.status`` in
    ``NO_PROVIDER_CALL_STATUSES``) or the request never left the client (no status and an
    ``http.error_type`` in ``UNSENT_ERROR_TYPES``). True otherwise, which is the conservative
    default: 5xx, other statuses, HTTP 200 without a JSON body, read or write timeouts, protocol
    errors, and records written before ``error_type`` existed.
    """
    http = record.get("http")
    http = http if isinstance(http, dict) else {}
    status = http.get("status")
    if status in NO_PROVIDER_CALL_STATUSES:
        return False
    return not (status is None and http.get("error_type") in UNSENT_ERROR_TYPES)


@dataclass(frozen=True)
class _RecordReading:
    """What one completed record contributes, before any reserve is charged."""

    notional: Decimal
    spent: Decimal
    # The record's known cost, the figure ``largest`` is taken over; None when nothing is known.
    known: Decimal | None
    unpriced: bool
    unknown_calls: int


def _read_completed(record: dict[str, Any]) -> _RecordReading:
    """Read one completed record: notional cost, known spend, unpriced and unknown calls.

    ``incurred_cost_usd`` wins when the key is present, null included (unknown); records of
    contract 2 have no such key and are read on ``cost_usd``. A case-level incurred cost of zero
    (an unbilled outage) is a known cost: spend 0, not unpriced, nothing assumed.
    """
    response = record.get("response")
    response = response if isinstance(response, dict) else {}
    notional = parse_cost(response.get("cost_usd")) or Decimal(0)
    cost = parse_cost(
        response["incurred_cost_usd"]
        if "incurred_cost_usd" in response
        else response.get("cost_usd")
    )
    if cost is not None:
        return _RecordReading(notional, cost, cost, False, 0)
    if "incurred_cost_usd" not in response:
        return _RecordReading(notional, Decimal(0), None, True, 1)
    # WR-01: the case-level incurred cost is null as soon as one call's is, so a call the model
    # billed and answered earlier in the same case would vanish from the spend. Count every call
    # whose own incurred cost is known as spend, and charge only the calls whose cost is unknown
    # (once at least, whatever the call list shows).
    known = Decimal(0)
    unknown = 0
    for call in _calls(response):
        amount = parse_cost(call.get("incurred_cost_usd"))
        if amount is None:
            unknown += 1
        else:
            known += amount
    return _RecordReading(notional, known, known, True, max(unknown, 1))


@dataclass(frozen=True)
class RecordTally:
    """The totals over a set of run records (see ``tally_records``)."""

    spent: Decimal = Decimal(0)
    notional: Decimal = Decimal(0)
    assumed: Decimal = Decimal(0)
    largest: Decimal = Decimal(0)
    unpriced: int = 0
    assumed_harness_errors: int = 0
    assumed_unknown_calls: int = 0


def tally_records(records: Sequence[dict[str, Any]], reserve_usd: Decimal) -> RecordTally:
    """Total spend and assumed money over ``records``, whatever their order (D-04).

    Pass one accounts the completed records and finds ``largest``, the largest known case cost.
    Pass two charges ``max(reserve_usd, largest)`` for each unknown call of a completed record and
    for each harness-error record that ``may_have_reached_provider``. The result depends only on
    which records are given. The runner calls it for the reported totals when dispatch has ended
    and to seed a resume; mid-run dispatch decisions use a running total instead.
    """
    spent = Decimal(0)
    notional = Decimal(0)
    largest = Decimal(0)
    unpriced = 0
    unknown_calls = 0
    harness_errors = 0
    for record in records:
        if record.get("status") == "completed":
            reading = _read_completed(record)
            notional += reading.notional
            spent += reading.spent
            if reading.known is not None:
                largest = max(largest, reading.known)
            unpriced += reading.unpriced
            unknown_calls += reading.unknown_calls
        elif may_have_reached_provider(record):
            harness_errors += 1
    charges = unknown_calls + harness_errors
    # A run with nothing to charge reports a plain zero, not a scaled one.
    assumed = max(reserve_usd, largest) * charges if charges else Decimal(0)
    return RecordTally(
        spent=spent,
        notional=notional,
        assumed=assumed,
        largest=largest,
        unpriced=unpriced,
        assumed_harness_errors=harness_errors,
        assumed_unknown_calls=unknown_calls,
    )


def _load_existing(cases_path: Path) -> tuple[list[dict[str, Any]], int]:
    """Every record of an existing ``cases.jsonl`` in file order, and the length in bytes of its
    torn final line.

    Every newline-terminated, non-blank line must be a JSON object with a string ``case_id``,
    otherwise ``CorruptRunError`` names the line. This function never writes: a torn final line (a
    process killed mid-write, so no newline) is reported by its length and removed by
    ``_drop_torn_tail``, which the caller runs only once nothing can refuse the resume any more,
    so appends start on a clean line boundary.
    """
    records: list[dict[str, Any]] = []
    raw = cases_path.read_bytes()
    *terminated, tail = raw.split(b"\n")
    for number, line in enumerate(terminated, start=1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except ValueError as exc:
            raise _corrupt(cases_path, number, f"invalid JSON: {exc}") from exc
        if not isinstance(record, dict):
            raise _corrupt(cases_path, number, "not a JSON object")
        if not isinstance(record.get("case_id"), str):
            raise _corrupt(cases_path, number, "no string case_id")
        records.append(record)
    return records, len(tail)


def _drop_torn_tail(cases_path: Path, tail_length: int) -> None:
    """Cut the torn final line off ``cases.jsonl``; a no-op for a file that ends in a newline."""
    if tail_length:
        with cases_path.open("r+b") as handle:
            handle.truncate(cases_path.stat().st_size - tail_length)


def _corrupt(cases_path: Path, number: int, reason: str) -> CorruptRunError:
    return CorruptRunError(
        f"{cases_path}: line {number} is not a run record ({reason}); "
        "fix or remove that line, then resume"
    )


def _recorded_overrides(record: dict[str, Any]) -> dict[str, Any] | None:
    """The overrides a record was requested with; none for records without ``request.overrides``."""
    request = record.get("request")
    recorded = request.get("overrides") if isinstance(request, dict) else None
    return recorded if isinstance(recorded, dict) and recorded else None


def overrides_for_case(
    case_id: str,
    overrides: Mapping[str, Any] | None,
    case_overrides: Mapping[str, Mapping[str, Any]] | None,
) -> dict[str, Any] | None:
    """The overrides one case is sent with: the run-wide ones plus its own entry, which wins.

    ``None`` when the result is empty, so a case with nothing to send carries no ``overrides``
    member and records ``request.overrides`` as null, exactly as before ``case_overrides`` existed.
    """
    merged: dict[str, Any] = dict(overrides or {})
    if case_overrides:
        merged.update(case_overrides.get(case_id) or {})
    return merged or None


def _require_same_overrides(
    cases_path: Path,
    existing: list[dict[str, Any]],
    overrides: dict[str, Any] | None,
    case_overrides: Mapping[str, Mapping[str, Any]] | None = None,
) -> None:
    """Refuse to mix cache configurations inside one run directory (T-03-11).

    Each existing record is compared with the overrides its own case would be sent with now
    (the run-wide ones plus that case's ``case_overrides`` entry), so a resume with another
    option is refused case by case. Nothing has been written when this raises (the torn tail of
    ``cases.jsonl`` is only dropped after this check passes). A missing, null or empty
    ``request.overrides`` (record_version 2 included) and an empty current dict all mean "no
    overrides".
    """
    for record in existing:
        recorded = _recorded_overrides(record)
        expected = overrides_for_case(record["case_id"], overrides, case_overrides)
        if recorded != expected:
            raise RunConfigMismatchError(
                f"{cases_path}: its records were requested with overrides "
                f"{json.dumps(recorded, sort_keys=True)} but this run uses "
                f"{json.dumps(expected, sort_keys=True)} for case {record['case_id']}; resume "
                "with the same flags or choose another --out"
            )


def _write_json_atomic(path: Path, payload: dict[str, Any]) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(
        json.dumps(payload, sort_keys=True, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    os.replace(tmp, path)


def _prior_case_ids(run_json_path: Path) -> list[str]:
    """The ``case_ids`` an earlier invocation recorded in ``run.json``; empty when unusable."""
    try:
        state = json.loads(run_json_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    ids = state.get("case_ids") if isinstance(state, dict) else None
    if not isinstance(ids, list):
        return []
    return [case_id for case_id in ids if isinstance(case_id, str)]


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


async def run_cases(
    cases: Sequence[Any],
    *,
    base_url: str,
    api_key: str,
    out_dir: Path,
    run_id: str,
    concurrency: int = 2,
    max_cost_usd: Decimal = DEFAULT_MAX_COST_USD,
    reserve_usd: Decimal = DEFAULT_RESERVE_USD,
    resume: bool = False,
    reference_date: str | None = None,
    overrides: dict[str, Any] | None = None,
    case_overrides: Mapping[str, Mapping[str, Any]] | None = None,
    transport: httpx2.AsyncBaseTransport | None = None,
    on_record: Callable[[dict[str, Any]], None] | None = None,
    spec: RunSpec = EXTRACTION_SPEC,
) -> RunReport:
    """Run every case against the endpoint, appending one JSONL record per case.

    Dispatch is sequential in case order with at most ``concurrency`` requests in flight. Before
    each dispatch the runner computes ``bound = max(reserve_usd, largest cost seen so far)`` and
    dispatches only while ``spent + assumed + bound <= max_cost_usd``; otherwise it stops
    dispatching, lets in-flight requests finish and reports ``stopped_reason="cost_cap"``. The
    cap bounds recorded plus assumed spend, and recorded spend is the response's
    ``incurred_cost_usd`` (``cost_usd`` for a record that has none), so replaying cached cases
    never stops at the cap while their notional cost is still reported as ``notional_usd`` (D-29).
    A case whose incurred cost is ``"0.00000000"`` (an unbilled outage) is known spend of zero. A
    completed case whose incurred cost is null is counted in ``unpriced_cases``: the incurred cost
    of each of its calls that has one is recorded as spend (WR-01) and each call without one is
    assumed to have cost ``bound`` (at least one call per case). The same bound is charged for
    every harness error that ``may_have_reached_provider`` (the endpoint may have called the model
    before failing). Assumed amounts are reported as ``assumed_usd`` and never as spend. In-flight
    requests can overshoot the cap by at most ``concurrency * largest case cost``.

    Dispatch and the cost-cap stop read the running total, whose bound covers only the records
    seen so far (a live run cannot know a later completion's cost). The reported ``assumed_usd``
    and its two counts are computed when dispatch has ended by ``tally_records`` over every record
    the run charges, so they do not depend on record order and a fresh run and a resume of the same
    ``cases.jsonl`` report the same amount; the reported amount can therefore exceed what dispatch
    counted when it decided, and the close-time total never feeds a dispatch decision.

    Without ``resume`` a non-empty ``cases.jsonl`` is refused (``FileExistsError``) so a case can
    never get a second record by accident. With ``resume`` completed cases are skipped (their cost
    still counts against the cap) and harness errors are re-run; every prior record of a selected
    case is charged, the harness errors that may have reached the provider included, not only the
    last record per case.

    ``reference_date`` (YYYY-MM-DD, normally the dataset ``as_of_date``) is sent with every
    request and stored under ``request.reference_date``; ``None`` leaves the choice to the endpoint.

    ``spec`` (default ``EXTRACTION_SPEC``) selects the endpoint, the record shape and the
    per-case timeout: ``DECISION_SPEC`` runs the decision cases (``DecisionCaseRef``) through the
    same cap, accounting and resume code.

    ``run.json`` is written before the first dispatch with ``stopped_reason="in_progress"`` and
    replaced when the run ends normally, so a run killed or interrupted in between grades as
    incomplete. With ``resume`` its ``case_ids`` are the union of the earlier invocations' and this
    one's, so a later ``--case`` selection cannot hide cases an earlier stop left unrun (CR-01).
    Neither write touches the cost accounting, which comes from ``cases.jsonl`` alone.

    ``overrides`` (D-29, for example ``{"cache_mode": "read_only"}``) is sent as the request's
    ``overrides`` member, stored under ``request.overrides`` of every record and in ``run.json``;
    ``None`` or an empty dict sends no ``overrides`` member and the host defaults apply.

    ``case_overrides`` maps a case id to overrides sent with that case only, on top of the
    run-wide ones (the case's entry wins). Every other case is sent exactly as before, and each
    record's ``request.overrides`` holds what its own case was sent with. It is how the
    ``--test-split-barcode-off`` option keeps the barcode decoder away from test-split PDFs
    (DECISIONS D-64); a resume checks every existing record against its own case's overrides.
    """
    overrides = overrides or None
    out_dir.mkdir(parents=True, exist_ok=True)
    cases_path = out_dir / "cases.jsonl"
    existing: list[dict[str, Any]] = []
    torn_tail = 0
    if cases_path.exists() and cases_path.stat().st_size > 0:
        if not resume:
            raise FileExistsError(
                f"{cases_path} already has records; pass --resume to continue the run "
                "or choose another --out"
            )
        existing, torn_tail = _load_existing(cases_path)
        _require_same_overrides(cases_path, existing, overrides, case_overrides)

    started_at = _now()
    completed = 0
    harness_errors = 0
    skipped = 0
    stopped_reason: str | None = None

    last_by_case = {record["case_id"]: record for record in existing}
    selected_ids = {case.case_id for case in cases}
    to_run: list[Any] = []
    for case in cases:
        prior = last_by_case.get(case.case_id)
        if prior is not None and prior.get("status") == "completed":
            skipped += 1
        else:
            to_run.append(case)
    # Every record the run charges: the earlier records of the selected cases, then each record
    # ``one`` appends. The running totals below start from the tally of the earlier ones.
    charged = [record for record in existing if record["case_id"] in selected_ids]
    seed = tally_records(charged, reserve_usd)
    spent = seed.spent
    notional = seed.notional  # what the same calls cost when first made; not what this run paid
    assumed = seed.assumed  # charged for unknown calls and possibly-paid cases; not spend
    largest = seed.largest
    unpriced = seed.unpriced
    assumed_errors = seed.assumed_harness_errors
    assumed_calls = seed.assumed_unknown_calls

    def bound() -> Decimal:
        return max(reserve_usd, largest)

    def charge(record: dict[str, Any]) -> None:
        """Add one new record to the running totals dispatch reads."""
        nonlocal spent, notional, assumed, largest, unpriced, assumed_errors, assumed_calls
        if record.get("status") == "completed":
            reading = _read_completed(record)
            notional += reading.notional
            spent += reading.spent
            if reading.known is not None:
                largest = max(largest, reading.known)
            unpriced += reading.unpriced
            assumed += bound() * reading.unknown_calls
            assumed_calls += reading.unknown_calls
        elif may_have_reached_provider(record):
            assumed += bound()
            assumed_errors += 1

    run_json_path = out_dir / "run.json"
    case_ids = [case.case_id for case in cases]
    if resume:
        seen = set(case_ids)
        case_ids = [
            *(case_id for case_id in _prior_case_ids(run_json_path) if case_id not in seen),
            *case_ids,
        ]

    def write_run_json(stop: str | None, finished_at: str | None, totals: RecordTally) -> None:
        _write_json_atomic(
            run_json_path,
            {
                "run_id": run_id,
                "base_url": base_url,
                "cases_dir": spec.cases_dir(cases),
                "case_ids": case_ids,
                "concurrency": concurrency,
                "reference_date": reference_date,
                "overrides": overrides,
                "max_cost_usd": str(max_cost_usd),
                # "f" format: a Decimal sum of zeros with a scale would print as 0E-8.
                "spent_usd": format(totals.spent, "f"),
                "notional_usd": format(totals.notional, "f"),
                "assumed_usd": format(totals.assumed, "f"),
                "assumed_harness_errors": totals.assumed_harness_errors,
                "assumed_unknown_calls": totals.assumed_unknown_calls,
                "unpriced_cases": totals.unpriced,
                "stopped_reason": stop,
                "completed": completed,
                "harness_errors": harness_errors,
                "skipped": skipped,
                "started_at": started_at,
                "finished_at": finished_at,
            },
        )

    _drop_torn_tail(cases_path, torn_tail)
    write_run_json(
        STOPPED_IN_PROGRESS,
        None,
        RecordTally(spent, notional, assumed, largest, unpriced, assumed_errors, assumed_calls),
    )

    in_flight: set[asyncio.Task[None]] = set()

    with cases_path.open("a", encoding="utf-8") as sink:

        async def one(case: Any) -> None:
            nonlocal completed, harness_errors
            record = await _run_one(
                client,
                case,
                run_id,
                api_key,
                reference_date,
                overrides_for_case(case.case_id, overrides, case_overrides),
                spec,
            )
            # No await below: the record is written and accounted for atomically, so a
            # cancellation can never leave a partial line.
            sink.write(json.dumps(record, sort_keys=True, ensure_ascii=False) + "\n")
            sink.flush()
            charged.append(record)
            if record["status"] == "completed":
                completed += 1
            else:
                harness_errors += 1
            charge(record)
            if on_record is not None:
                on_record(record)

        async with httpx2.AsyncClient(
            base_url=base_url,
            # The per-case timeout and its derivation live on the spec (D-28 for extraction).
            timeout=httpx2.Timeout(spec.timeout_s, connect=5.0),
            transport=transport,
        ) as client:
            try:
                for case in to_run:
                    while len(in_flight) >= concurrency:
                        done, _ = await asyncio.wait(in_flight, return_when=asyncio.FIRST_COMPLETED)
                        in_flight -= done
                        for finished in done:
                            finished.result()
                    if spent + assumed + bound() > max_cost_usd:
                        stopped_reason = STOPPED_COST_CAP
                        break
                    in_flight.add(asyncio.create_task(one(case)))
                while in_flight:
                    done, _ = await asyncio.wait(in_flight, return_when=asyncio.FIRST_COMPLETED)
                    in_flight -= done
                    for finished in done:
                        finished.result()
            finally:
                for task in in_flight:
                    task.cancel()
                for task in in_flight:
                    with contextlib.suppress(asyncio.CancelledError):
                        await task

    # Dispatch has ended: the reported totals are the order-independent tally of every record.
    final = tally_records(charged, reserve_usd)
    report = RunReport(
        run_id=run_id,
        completed=completed,
        harness_errors=harness_errors,
        spent_usd=final.spent,
        assumed_usd=final.assumed,
        unpriced_cases=final.unpriced,
        stopped_reason=stopped_reason,
        skipped=skipped,
        notional_usd=final.notional,
        assumed_harness_errors=final.assumed_harness_errors,
        assumed_unknown_calls=final.assumed_unknown_calls,
    )
    write_run_json(stopped_reason, _now(), final)
    return report
