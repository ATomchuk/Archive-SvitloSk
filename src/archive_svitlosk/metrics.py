"""Deterministic metrics for the archive contract (minutes, CEIL HALF UP)."""
from __future__ import annotations

import calendar
from datetime import date, timedelta
from typing import Any, Iterable, Mapping, Sequence

from .intervals import SUBQUEUES, interval_minutes


def round_ratio(numerator: int, denominator: int) -> float:
    """Round a non-negative rational to one decimal, half up (not banker's)."""
    if denominator <= 0:
        raise ValueError("denominator must be positive")
    if numerator < 0:
        raise ValueError("numerator must be non-negative")
    tenths = (20 * numerator + denominator) // (2 * denominator)
    return tenths / 10.0


def day_stats(gpv: Mapping[str, Sequence[str]]) -> dict[str, Any]:
    total = sum(interval_minutes(gpv[q]) for q in SUBQUEUES)
    affected = sum(1 for q in SUBQUEUES if interval_minutes(gpv[q]) > 0)
    return {
        "avg_minutes_per_subqueue_day": round_ratio(total, 12),
        "affected_subqueues": affected,
    }


def _covered(days: Iterable[Mapping[str, Any]]) -> list[Mapping[str, Any]]:
    return [d for d in days if d.get("status") in {"complete", "canceled"}]


def period_stats(days: Sequence[Mapping[str, Any]]) -> dict[str, Any] | None:
    """Compute periodStats for a week/month from archive day records.

    Returns None when there are zero covered days (allowed for a week only).
    """
    covered = _covered(days)
    covered_days = len(covered)
    if covered_days == 0:
        return None

    by_subqueue: dict[str, Any] = {}
    for q in SUBQUEUES:
        per_day = [(d["date"], interval_minutes(d["gpv"][q])) for d in covered]
        total = sum(minutes for _, minutes in per_day)
        longest = 0
        for d in covered:
            for text in d["gpv"][q]:
                left, right = text.split("-", 1)
                def clock(v: str) -> int:
                    return 1440 if v == "24:00" else int(v[:2]) * 60 + int(v[3:5])
                longest = max(longest, clock(right) - clock(left))
        peak_day = None
        if total > 0:
            peak_minutes = max(minutes for _, minutes in per_day)
            peak_date = min(d for d, minutes in per_day if minutes == peak_minutes)
            peak_day = {"date": peak_date, "minutes": peak_minutes}
        by_subqueue[q] = {
            "outage_minutes": total,
            "avg_minutes_per_day": round_ratio(total, covered_days),
            "days_with_outage": sum(1 for _, minutes in per_day if minutes > 0),
            "longest_minutes": longest,
            "peak_day": peak_day,
        }

    total_all = sum(entry["outage_minutes"] for entry in by_subqueue.values())
    affected_subqueue_days = sum(entry["days_with_outage"] for entry in by_subqueue.values())
    return {
        "avg_minutes_per_subqueue_day": round_ratio(total_all, 12 * covered_days),
        "affected_subqueue_days": affected_subqueue_days,
        "affected_share_pct": round_ratio(100 * affected_subqueue_days, 12 * covered_days),
        "by_subqueue": by_subqueue,
    }


def weeks_for_month(days: Sequence[Mapping[str, Any]], month: str) -> list[dict[str, Any]]:
    """Build ISO-week fragments (Mon–Sun, clipped to the month) from month days."""
    year_text, month_text = month.split("-")
    year, month_number = int(year_text), int(month_text)
    first = date(year, month_number, 1)
    last = date(year, month_number, calendar.monthrange(year, month_number)[1])
    if not days:
        return []
    data_through = max(date.fromisoformat(d["date"]) for d in days)

    weeks: list[dict[str, Any]] = []
    monday = first - timedelta(days=first.weekday())
    while monday <= data_through:
        w_from = max(monday, first)
        w_to = min(monday + timedelta(days=6), last)
        w_days = [
            d for d in days
            if w_from <= date.fromisoformat(d["date"]) <= w_to
        ]
        covered = _covered(w_days)
        expected = (w_to - w_from).days + 1
        if covered:
            status = "complete" if len(covered) == expected else "partial"
            stats = period_stats(w_days)
        else:
            status = "missing"
            stats = None
        iso = w_from.isocalendar()
        weeks.append({
            "iso_week": f"{iso.year}-W{iso.week:02d}",
            "from": w_from.isoformat(),
            "to": w_to.isoformat(),
            "expected_days": expected,
            "covered_days": len(covered),
            "status": status,
            "stats": stats,
        })
        monday += timedelta(days=7)
    return weeks
