"""Map Parser-SvitloSk-2 archived GPV days to archive day records.

Only the public parser archive contract 1.4 is accepted.  The rules here are
deliberately pure: the caller supplies one parsed day payload; no network or
file-system access.
"""
from __future__ import annotations

from datetime import date
from typing import Any, Mapping

from .intervals import (
    SUBQUEUES,
    IntervalError,
    grid_from_intervals,
    intervals_from_grid,
    validate_intervals,
)

PARSER_STATUSES = {"waiting", "initial", "updated", "canceled", "expired"}
SUPPORTED_PARSER_CONTRACTS = frozenset({"1.4", "1.5"})


class SourceContractError(ValueError):
    """Raised when a parser day cannot be accepted without guessing."""


def ensure_supported_contract(contract: str) -> None:
    """Allowlist gate for parser data_contract versions (AR-30)."""
    if contract not in SUPPORTED_PARSER_CONTRACTS:
        raise SourceContractError(
            f"unsupported_source_contract: {contract!r}; supported: {sorted(SUPPORTED_PARSER_CONTRACTS)}"
        )


def _require_date(value: Any, expected_date: date | None) -> date:
    if not isinstance(value, str):
        raise SourceContractError("source date is missing or not a string")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as exc:
        raise SourceContractError(f"invalid source date: {value!r}") from exc
    if expected_date is not None and parsed != expected_date:
        raise SourceContractError(f"source date {parsed} != expected {expected_date}")
    return parsed


def _validate_grid_entry(q: str, entry: Any) -> list[str]:
    if not isinstance(entry, Mapping):
        raise SourceContractError(f"subqueue {q}: entry is not an object")
    grid = entry.get("grid_48")
    if not isinstance(grid, str) or len(grid) != 48 or any(ch not in "01" for ch in grid):
        raise SourceContractError(f"subqueue {q}: grid_48 must be 48 chars of 0/1")
    raw_intervals = entry.get("intervals")
    if not isinstance(raw_intervals, list):
        raise SourceContractError(f"subqueue {q}: intervals must be a list")
    # Parser-SvitloSk-2 stores intervals as objects: {"from": "HH:MM", "to": "HH:MM"}.
    # The archive contract stores canonical "HH:MM-HH:MM" strings.
    intervals: list[str] = []
    for item in raw_intervals:
        if not isinstance(item, Mapping) or set(item) != {"from", "to"}:
            raise SourceContractError(f"subqueue {q}: invalid parser interval {item!r}")
        if not isinstance(item["from"], str) or not isinstance(item["to"], str):
            raise SourceContractError(f"subqueue {q}: parser interval bounds must be strings")
        intervals.append(f"{item['from']}-{item['to']}")
    try:
        validate_intervals(intervals)
        derived = grid_from_intervals(intervals)
    except IntervalError as exc:
        raise SourceContractError(f"subqueue {q}: {exc}") from exc
    if derived != grid:
        raise SourceContractError(f"subqueue {q}: intervals do not match grid_48")
    # Round-trip grid -> canonical intervals must be identical to the source list.
    if intervals_from_grid(grid) != intervals:
        raise SourceContractError(f"subqueue {q}: intervals are not canonical for grid_48")
    return intervals


def map_parser_day(payload: Mapping[str, Any], expected_date: date | None = None) -> dict[str, Any]:
    """Map one raw parser GPV day to an archive day record.

    - ``initial``/``updated`` → complete
    - ``canceled`` with all-light grids → canceled (full-day cancellation)
    - ``canceled`` with intervals before the cancellation time → complete
      (the parser keeps pre-cancellation history; do not zero it)
    - ``waiting``/``expired`` → missing
    - malformed / partial / mismatching grid → SourceContractError
    """
    if not isinstance(payload, Mapping):
        raise SourceContractError("source day must be an object")
    parsed_date = _require_date(payload.get("date"), expected_date)
    status = payload.get("status")
    if status not in PARSER_STATUSES:
        raise SourceContractError(f"unknown parser status: {status!r}")

    if status in {"waiting", "expired"}:
        return {"date": parsed_date.isoformat(), "status": "missing", "gpv": None, "stats": None}

    subqueues = payload.get("subqueues")
    if not isinstance(subqueues, Mapping) or set(subqueues) != set(SUBQUEUES):
        raise SourceContractError("subqueues must contain exactly the 12 GPV subqueues")

    intervals_by_q: dict[str, list[str]] = {}
    for q in SUBQUEUES:
        intervals_by_q[q] = _validate_grid_entry(q, subqueues[q])

    all_light = all(not intervals for intervals in intervals_by_q.values())
    if status == "canceled" and all_light:
        return {
            "date": parsed_date.isoformat(),
            "status": "canceled",
            "gpv": {q: [] for q in SUBQUEUES},
            "stats": {"avg_minutes_per_subqueue_day": 0.0, "affected_subqueues": 0},
        }

    # initial / updated, or a partial-day cancellation: publish the exact schedule.
    from .metrics import day_stats  # local import to avoid a module cycle

    return {
        "date": parsed_date.isoformat(),
        "status": "complete",
        "gpv": intervals_by_q,
        "stats": day_stats(intervals_by_q),
    }
