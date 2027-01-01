"""Pure assembly of a monthly archive document from mapped day records."""
from __future__ import annotations

import calendar
from datetime import date, timedelta
from typing import Any, Mapping, Sequence

from .intervals import SUBQUEUES
from .metrics import period_stats, weeks_for_month
from .source import ensure_supported_contract, map_parser_day

COMMUNITY_ID = "UA68040390000011141"


class EmptyMonthError(ValueError):
    """No covered day exists; the month must not be published (P1-1)."""


def should_publish_month(days: Sequence[Mapping[str, Any]]) -> bool:
    return any(d.get("status") in {"complete", "canceled"} for d in days)


def assemble_month(
    month: str,
    days: Sequence[Mapping[str, Any]],
    *,
    status: str,
    revision: int,
    generated_at: str,
    parser_contract: str = "1.4",
) -> dict[str, Any]:
    """Assemble and semantically validate an archive-month document.

    The caller provides already mapped day records (see ``source.map_parser_day``)
    and lifecycle fields.  This function is pure and performs no I/O.
    """
    if status not in {"draft", "final"}:
        raise ValueError("status must be draft or final")
    if not isinstance(revision, int) or isinstance(revision, bool) or revision < 1:
        raise ValueError("revision must be an integer >= 1")
    year_text, month_text = month.split("-")
    year, month_number = int(year_text), int(month_text)
    first = date(year, month_number, 1)
    last = date(year, month_number, calendar.monthrange(year, month_number)[1])
    if not days:
        raise EmptyMonthError("no days: an archive month cannot be created")
    ordered = sorted((dict(d) for d in days), key=lambda d: d["date"])
    if ordered[0]["date"] != first.isoformat():
        raise ValueError("days must start at the first day of the month")
    for index, day in enumerate(ordered):
        expected = (first + timedelta(days=index)).isoformat()
        if day["date"] != expected:
            raise ValueError(f"days are not contiguous: expected {expected}, got {day['date']}")
        if date.fromisoformat(day["date"]) > last:
            raise ValueError("day lies outside the month")
    data_through = ordered[-1]["date"]
    if data_through > last.isoformat():
        raise ValueError("data_through lies outside the month")
    covered = [d for d in ordered if d["status"] in {"complete", "canceled"}]
    missing = [d["date"] for d in ordered if d["status"] == "missing"]
    if not covered:
        raise EmptyMonthError(
            "all elapsed days are missing; P1-1 forbids publishing such a month"
        )
    stats = period_stats(ordered)
    assert stats is not None  # covered is non-empty
    return {
        "schema_version": "1.0",
        "dataset": "archive-month",
        "community_id": COMMUNITY_ID,
        "month": month,
        "timezone": "Europe/Kyiv",
        "granularity_minutes": 30,
        "duration_basis": "wall_clock_nominal",
        "status": status,
        "revision": revision,
        "generated_at": generated_at,
        "period": {
            "from": first.isoformat(),
            "to": last.isoformat(),
            "data_through": data_through,
            "expected_days": (last - first).days + 1,
            "covered_days": len(covered),
            "missing_days": missing,
        },
        "source": {
            "parser": "ATomchuk/Parser-SvitloSk-2",
            "dataset": "archive/gpv",
            "contract": parser_contract,
        },
        "days": ordered,
        "weeks": weeks_for_month(ordered, month),
        "stats": stats,
    }


def build_month_from_parser(
    month: str,
    source_payloads: Sequence[Mapping[str, Any]],
    *,
    status: str,
    revision: int,
    generated_at: str,
    parser_contract: str = "1.4",
) -> dict[str, Any]:
    """Map real/synthetic parser day payloads and assemble a month (dry-run helper)."""
    ensure_supported_contract(parser_contract)
    mapped = []
    for payload in source_payloads:
        day = map_parser_day(payload)
        if day["date"][:7] != month:
            raise ValueError(f"source day {day['date']} is outside month {month}")
        mapped.append(day)
    return assemble_month(
        month,
        mapped,
        status=status,
        revision=revision,
        generated_at=generated_at,
        parser_contract=parser_contract,
    )
