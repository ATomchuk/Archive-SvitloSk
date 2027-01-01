"""Semantic validation beyond JSON Schema (invariants that schema cannot express)."""
from __future__ import annotations

import calendar
import hashlib
import re
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Mapping, Sequence

from .intervals import SUBQUEUES, IntervalError, validate_intervals
from .metrics import day_stats, period_stats, weeks_for_month

ISO_WEEK_RE = re.compile(r"^[0-9]{4}-W(0[1-9]|[1-4][0-9]|5[0-3])$")


class ArchiveValidationError(ValueError):
    """One or more contract invariants are violated."""


def _check(condition: bool, message: str, errors: list[str]) -> None:
    if not condition:
        errors.append(message)


def _date(value: Any, name: str, errors: list[str]) -> date | None:
    try:
        return date.fromisoformat(str(value))
    except (TypeError, ValueError):
        errors.append(f"{name}: invalid date {value!r}")
        return None


def validate_month_semantics(doc: Mapping[str, Any]) -> None:
    """Raise ArchiveValidationError unless all semantic invariants hold."""
    errors: list[str] = []
    try:
        month = str(doc["month"])
        year, month_number = map(int, month.split("-"))
        first = date(year, month_number, 1)
        last = date(year, month_number, calendar.monthrange(year, month_number)[1])
    except Exception as exc:  # malformed shape caught by schema in normal flow
        raise ArchiveValidationError(f"month/period cannot be parsed: {exc}") from exc

    period = doc.get("period")
    if not isinstance(period, Mapping):
        raise ArchiveValidationError("period must be an object")
    _check(period.get("from") == first.isoformat(), "period.from mismatch", errors)
    _check(period.get("to") == last.isoformat(), "period.to mismatch", errors)
    _check(period.get("expected_days") == (last - first).days + 1, "expected_days mismatch", errors)
    days = doc.get("days")
    if not isinstance(days, list) or not days:
        raise ArchiveValidationError("days must be a non-empty list")
    _check(days[0].get("date") == first.isoformat(), "days must start at the first day", errors)
    if days[-1].get("date") != period.get("data_through"):
        errors.append("data_through must equal the last day")
    data_through = _date(period.get("data_through"), "period.data_through", errors)
    if data_through is not None:
        _check(data_through <= last, "data_through after month end", errors)
        _check(data_through >= first, "data_through before month start", errors)
        expected_dates = [(first + timedelta(days=i)).isoformat() for i in range((data_through - first).days + 1)]
        actual_dates = [d.get("date") for d in days]
        _check(actual_dates == expected_dates, "days are not a contiguous from..data_through list", errors)

    covered = [d for d in days if d.get("status") in {"complete", "canceled"}]
    missing = [d.get("date") for d in days if d.get("status") == "missing"]
    _check(period.get("covered_days") == len(covered), "covered_days mismatch", errors)
    _check(period.get("missing_days") == missing, "missing_days mismatch", errors)
    _check(len(covered) + len(missing) == len(days), "unknown day status or count mismatch", errors)
    _check(len(covered) > 0, "P1-1: month with covered_days=0 must not be published", errors)
    _check(doc.get("status") in {"draft", "final"}, "status must be draft/final", errors)
    revision = doc.get("revision")
    _check(isinstance(revision, int) and not isinstance(revision, bool) and revision >= 1, "revision must be int >= 1", errors)
    if doc.get("status") == "final" and data_through is not None:
        _check(data_through == last, "final month must have data_through == to", errors)
        _check(len(covered) + len(missing) == (last - first).days + 1, "final coverage must equal expected_days", errors)

    for day in days:
        d = day.get("date")
        status = day.get("status")
        if status == "missing":
            _check(day.get("gpv") is None and day.get("stats") is None, f"{d}: missing day must have null gpv/stats", errors)
            continue
        if status not in {"complete", "canceled"}:
            errors.append(f"{d}: unknown status {status!r}")
            continue
        gpv = day.get("gpv")
        if not isinstance(gpv, Mapping) or set(gpv) != set(SUBQUEUES):
            errors.append(f"{d}: gpv must contain exactly the 12 subqueues")
            continue
        ok = True
        for q in SUBQUEUES:
            try:
                validate_intervals(gpv[q])
            except IntervalError as exc:
                errors.append(f"{d} {q}: {exc}")
                ok = False
        if not ok:
            continue
        if status == "canceled":
            _check(all(len(gpv[q]) == 0 for q in SUBQUEUES), f"{d}: canceled must have empty intervals", errors)
        computed_day = day_stats(gpv)
        _check(day.get("stats") == computed_day, f"{d}: day stats mismatch", errors)

    if len(covered) == 0:
        raise ArchiveValidationError("; ".join(errors))
    expected_weeks = weeks_for_month(days, month)
    _check(doc.get("weeks") == expected_weeks, "weeks mismatch/fragment rules violated", errors)
    expected_stats = period_stats(days)
    _check(doc.get("stats") == expected_stats, "month stats mismatch", errors)
    if isinstance(doc.get("weeks"), list):
        _check(sum(w.get("covered_days", 0) for w in doc["weeks"]) == len(covered), "sum of week covered_days != month covered_days", errors)

    if errors:
        raise ArchiveValidationError("; ".join(errors))


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_index_semantics(index: Mapping[str, Any], base_dir: Path | None = None, file_map: Mapping[str, Path] | None = None) -> None:
    """Validate ordering, uniqueness and (optionally) hashes/sizes of index entries."""
    errors: list[str] = []
    months = index.get("months")
    if not isinstance(months, list) or not months:
        raise ArchiveValidationError("index.months must be a non-empty list")
    names = [m.get("month") for m in months]
    _check(names == sorted(names, reverse=True), "index months must be sorted newest first", errors)
    _check(len(names) == len(set(names)), "index months must be unique", errors)
    for entry in months:
        month = entry.get("month")
        _check(entry.get("path") == f"months/{month}.json", f"{month}: path must be months/{month}.json", errors)
        _check(entry.get("status") in {"draft", "final"}, f"{month}: invalid status", errors)
        rev = entry.get("revision")
        _check(isinstance(rev, int) and not isinstance(rev, bool) and rev >= 1, f"{month}: invalid revision", errors)
        sha = entry.get("sha256")
        _check(isinstance(sha, str) and re.fullmatch(r"[0-9a-f]{64}", sha) is not None, f"{month}: invalid sha256", errors)
        _check(isinstance(entry.get("size_bytes"), int) and entry["size_bytes"] >= 1, f"{month}: invalid size_bytes", errors)
        target: Path | None = None
        if file_map and month in file_map:
            target = Path(file_map[month])
        elif base_dir is not None:
            target = Path(base_dir) / f"months/{month}.json"
        if target is not None:
            _check(target.is_file(), f"{month}: file does not exist at {target}", errors)
            if target.is_file():
                raw = target.read_bytes()
                _check(sha256_file(target) == sha, f"{month}: sha256 mismatch", errors)
                _check(len(raw) == entry.get("size_bytes"), f"{month}: size_bytes mismatch", errors)
                import json
                try:
                    payload = json.loads(raw.decode("utf-8"))
                except Exception as exc:
                    errors.append(f"{month}: invalid JSON: {exc}")
                else:
                    _check(payload.get("month") == month, f"{month}: payload month mismatch", errors)
                    _check(payload.get("status") == entry.get("status"), f"{month}: payload status mismatch", errors)
                    _check(payload.get("revision") == rev, f"{month}: payload revision mismatch", errors)
    if errors:
        raise ArchiveValidationError("; ".join(errors))
