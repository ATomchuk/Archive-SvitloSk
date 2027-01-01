"""Production pipeline for Archive-SvitloSk.

Reads a pinned Parser-SvitloSk-2 data snapshot, updates draft/final monthly
files, rebuilds the index and writes operational status.  All writes happen
only after every changed document has been assembled and validated in memory.

CLI:
  python -m archive_svitlosk.pipeline --parser-dir DIR --data-dir DIR \
      --parser-commit SHA [--scheduled] [--month YYYY-MM]
  python -m archive_svitlosk.pipeline ... --errata --month YYYY-MM \
      --dates YYYY-MM-DD,... --reason "..." --parser-commit SHA
"""
from __future__ import annotations

import argparse
import calendar
import hashlib
import json
import sys
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import Any, Mapping
from zoneinfo import ZoneInfo

import fastjsonschema

from .build import EmptyMonthError, assemble_month
from .source import SourceContractError, ensure_supported_contract, map_parser_day
from .validation import ArchiveValidationError, validate_index_semantics, validate_month_semantics

KYIV = ZoneInfo("Europe/Kyiv")
PACKAGE_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_DIR = PACKAGE_ROOT / "schemas"
FAST_FORMATS = {"date-time": r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|[+-]\d{2}:\d{2})$"}


class PipelineError(RuntimeError):
    """Blocking pipeline error; no invalid data is published."""


def _schema(name: str) -> dict[str, Any]:
    return json.loads((SCHEMA_DIR / name).read_text(encoding="utf-8"))


def validate_month_document(doc: Mapping[str, Any]) -> None:
    fastjsonschema.compile(_schema("archive-month-1.0.schema.json"), formats=FAST_FORMATS)(doc)
    validate_month_semantics(doc)


def validate_index_document(doc: Mapping[str, Any], months_dir: Path | None = None) -> None:
    fastjsonschema.compile(_schema("index-1.0.schema.json"), formats=FAST_FORMATS)(doc)
    validate_index_semantics(doc, base_dir=months_dir.parent if months_dir is not None else None)


def _json_bytes(doc: Mapping[str, Any]) -> bytes:
    return (json.dumps(doc, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def _atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(data)
    tmp.replace(path)


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def month_bounds(month: str) -> tuple[date, date]:
    year, month_number = map(int, month.split("-"))
    last = calendar.monthrange(year, month_number)[1]
    return date(year, month_number, 1), date(year, month_number, last)


def next_month(month: str) -> str:
    year, month_number = map(int, month.split("-"))
    return f"{year + 1}-01" if month_number == 12 else f"{year}-{month_number + 1:02d}"


def deadline_for(month: str) -> datetime:
    """Month becomes final at next-month day 1 + 7 days, 00:00 Europe/Kyiv."""
    first_next, _ = month_bounds(next_month(month))
    return datetime.combine(first_next, time(0, 0), tzinfo=KYIV) + timedelta(days=7)


def now_kyiv(value: str | None = None) -> datetime:
    if value:
        parsed = datetime.fromisoformat(value)
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=KYIV)
        return parsed.astimezone(KYIV)
    return datetime.now(KYIV)


def source_context(parser_dir: Path) -> dict[str, Any]:
    manifest_path = parser_dir / "data" / "manifest.json"
    if not manifest_path.is_file():
        raise PipelineError(f"parser manifest not found: {manifest_path}")
    manifest = _read_json(manifest_path)
    contract = manifest.get("data_contract")
    if not isinstance(contract, Mapping) or "major" not in contract or "minor" not in contract:
        raise PipelineError("parser manifest has no data_contract")
    contract_text = f"{contract['major']}.{contract['minor']}"
    ensure_supported_contract(contract_text)
    return {
        "parser_dir": parser_dir,
        "contract": contract_text,
        "archive_dir": parser_dir / "data" / "archive" / "gpv",
    }


def read_source_day(ctx: Mapping[str, Any], day_text: str) -> dict[str, Any] | None:
    path = Path(ctx["archive_dir"]) / f"{day_text}.json"
    if not path.is_file():
        return None
    return _read_json(path)


def _existing_months(data_dir: Path) -> list[str]:
    months_dir = data_dir / "months"
    if not months_dir.is_dir():
        return []
    return sorted(p.stem for p in months_dir.glob("*.json"))


def _load_existing(data_dir: Path, month: str) -> dict[str, Any] | None:
    path = data_dir / "months" / f"{month}.json"
    if not path.is_file():
        return None
    doc = _read_json(path)
    validate_month_document(doc)
    return doc


def _eligible_months(data_dir: Path, now: datetime, explicit_month: str | None) -> list[str]:
    months = set(_existing_months(data_dir))
    current = now.strftime("%Y-%m")
    months.add(current)
    year, month_number = map(int, current.split("-"))
    previous = f"{year - 1}-12" if month_number == 1 else f"{year}-{month_number - 1:02d}"
    months.add(previous)
    if explicit_month:
        months.add(explicit_month)
    return sorted(m for m in months if m <= current)


def _cutoff(month: str, now: datetime) -> date | None:
    first, last = month_bounds(month)
    current = now.strftime("%Y-%m")
    if month > current:
        return None
    if month == current:
        cutoff = min(last, now.date() - timedelta(days=1))
        return cutoff if cutoff >= first else None
    return last


def _write_status(data_dir: Path, *, now: datetime, started_at: str, outcome: str,
                  parser_commit: str | None, contract: str | None,
                  updated_months: list[dict[str, Any]], mode: str,
                  warnings: list[dict[str, Any]] | None = None,
                  errors: list[dict[str, Any]] | None = None,
                  reason: str | None = None, dates: list[str] | None = None) -> None:
    last_run: dict[str, Any] = {
        "started_at": started_at,
        "finished_at": now.isoformat(timespec="seconds"),
        "outcome": outcome,
        "mode": mode,
        "source_commit": parser_commit,
        "source_contract": contract,
        "updated_months": updated_months,
        "warnings": warnings or [],
        "errors": errors or [],
    }
    if reason is not None:
        last_run["reason"] = reason
    if dates is not None:
        last_run["dates"] = dates
    status = {
        "schema_version": "1.0",
        "dataset": "archive-status",
        "generated_at": now.isoformat(timespec="seconds"),
        "last_run": last_run,
    }
    _atomic_write(data_dir / "status" / "nightly.json", _json_bytes(status))


def _make_index(data_dir: Path, now: datetime) -> dict[str, Any] | None:
    entries = []
    for month in sorted(_existing_months(data_dir), reverse=True):
        path = data_dir / "months" / f"{month}.json"
        raw = path.read_bytes()
        doc = json.loads(raw.decode("utf-8"))
        entries.append({
            "month": month,
            "status": doc["status"],
            "revision": doc["revision"],
            "path": f"months/{month}.json",
            "sha256": hashlib.sha256(raw).hexdigest(),
            "size_bytes": len(raw),
        })
    if not entries:
        return None
    index = {
        "schema_version": "1.0",
        "dataset": "archive-index",
        "generated_at": now.isoformat(timespec="seconds"),
        "months": entries,
    }
    validate_index_document(index, data_dir / "months")
    return index


def _existing_index(data_dir: Path) -> dict[str, Any] | None:
    path = data_dir / "index.json"
    if not path.is_file():
        return None
    try:
        doc = _read_json(path)
        validate_index_document(doc, data_dir / "months")
        return doc
    except Exception:
        return None


def _index_entries(index: Mapping[str, Any] | None) -> list[dict[str, Any]]:
    return list(index.get("months", [])) if index else []


def _build_month(month: str, existing: dict[str, Any] | None, now: datetime,
                 ctx: Mapping[str, Any]) -> tuple[dict[str, Any] | None, bool]:
    """Return (candidate or None to skip, changed)."""
    cutoff = _cutoff(month, now)
    if cutoff is None:
        return None, False
    first, _last = month_bounds(month)
    existing_days = {d["date"]: d for d in existing["days"]} if existing else {}
    days: list[dict[str, Any]] = []
    cursor = first
    while cursor <= cutoff:
        day_text = cursor.isoformat()
        old = existing_days.get(day_text)
        if old is not None and old.get("status") in {"complete", "canceled"}:
            days.append(old)  # first-capture-wins
        else:
            raw = read_source_day(ctx, day_text)
            if raw is None:
                days.append({"date": day_text, "status": "missing", "gpv": None, "stats": None})
            else:
                days.append(map_parser_day(raw, expected_date=cursor))
        cursor += timedelta(days=1)

    if not any(d["status"] in {"complete", "canceled"} for d in days):
        return None, False

    target_status = "final" if now >= deadline_for(month) else "draft"
    if existing is not None:
        candidate = assemble_month(month, days, status=target_status,
                                   revision=existing["revision"],
                                   generated_at=existing["generated_at"],
                                   parser_contract=ctx["contract"])
        if candidate == existing:
            return existing, False
        revision = existing["revision"] + 1
    else:
        revision = 1
    candidate = assemble_month(month, days, status=target_status, revision=revision,
                               generated_at=now.isoformat(timespec="seconds"),
                               parser_contract=ctx["contract"])
    validate_month_document(candidate)
    return candidate, True


def run_nightly(parser_dir: Path, data_dir: Path, at: datetime, parser_commit: str | None,
                *, scheduled: bool = False, explicit_month: str | None = None) -> dict[str, Any]:
    started_at = at.isoformat(timespec="seconds")
    # GitHub's two fallback UTC slots are 21:20 and 22:20.  In winter 21:20
    # UTC is 23:20 of the previous Kyiv day (too early); in summer it is
    # 00:20, and 22:20 UTC is 01:20 (idempotent no-op).  Accept a generous
    # local window around midnight; skip the premature winter run.
    local_time = at.timetz().replace(tzinfo=None)
    if scheduled and not (time(0, 10) <= local_time < time(6, 0)):
        return {"outcome": "skipped", "reason": "scheduled_before_0010_kyiv", "updated_months": []}
    mode = "nightly"
    contract: str | None = None
    try:
        ctx = source_context(parser_dir)
        contract = ctx["contract"]
        months = _eligible_months(data_dir, at, explicit_month)
        changes: dict[str, dict[str, Any]] = {}
        updated: list[dict[str, Any]] = []
        for month in months:
            existing = _load_existing(data_dir, month)
            if existing is not None and existing["status"] == "final":
                continue
            candidate, changed = _build_month(month, existing, at, ctx)
            if candidate is None:
                continue
            if changed:
                changes[month] = candidate
                updated.append({"month": month, "revision": candidate["revision"], "status": candidate["status"]})
        old_index = _existing_index(data_dir)
        all_months = sorted(set(_existing_months(data_dir)) | set(changes), reverse=True)
        new_index = None
        index_changed = False
        if all_months:
            entries = []
            for month in all_months:
                if month in changes:
                    raw = _json_bytes(changes[month])
                    doc = changes[month]
                else:
                    raw = (data_dir / "months" / f"{month}.json").read_bytes()
                    doc = json.loads(raw.decode("utf-8"))
                entries.append({
                    "month": month, "status": doc["status"], "revision": doc["revision"],
                    "path": f"months/{month}.json",
                    "sha256": hashlib.sha256(raw).hexdigest(), "size_bytes": len(raw),
                })
            desired_index = {"schema_version": "1.0", "dataset": "archive-index",
                             "generated_at": at.isoformat(timespec="seconds"), "months": entries}
            fastjsonschema.compile(_schema("index-1.0.schema.json"), formats=FAST_FORMATS)(desired_index)
            if old_index is None or _index_entries(old_index) != entries:
                new_index = desired_index
                index_changed = True
        # Commit phase: write months, then index, then status.
        for month, doc in changes.items():
            _atomic_write(data_dir / "months" / f"{month}.json", _json_bytes(doc))
        if new_index is not None:
            validate_index_semantics(new_index, base_dir=data_dir)
            _atomic_write(data_dir / "index.json", _json_bytes(new_index))
        outcome = "ok" if (changes or index_changed) else "noop"
        _write_status(data_dir, now=at, started_at=started_at, outcome=outcome,
                      parser_commit=parser_commit, contract=contract,
                      updated_months=updated, mode=mode)
        return {"outcome": outcome, "updated_months": updated,
                "months_changed": sorted(changes), "index_changed": index_changed,
                "parser_contract": contract}
    except Exception as exc:
        _write_status(data_dir, now=at, started_at=started_at, outcome="error",
                      parser_commit=parser_commit, contract=contract, updated_months=[],
                      mode=mode, errors=[{"code": type(exc).__name__, "message": str(exc)}])
        raise


def run_errata(parser_dir: Path, data_dir: Path, at: datetime, month: str,
               dates: list[str], reason: str, parser_commit: str | None) -> dict[str, Any]:
    started_at = at.isoformat(timespec="seconds")
    if not reason.strip():
        raise PipelineError("errata requires a non-empty --reason")
    if not parser_commit:
        raise PipelineError("errata requires a pinned --parser-commit")
    contract: str | None = None
    try:
        ctx = source_context(parser_dir)
        contract = ctx["contract"]
        existing = _load_existing(data_dir, month)
        if existing is None:
            raise PipelineError(f"month file not found for errata: {month}")
        day_map = {d["date"]: d for d in existing["days"]}
        bad = [d for d in dates if d not in day_map]
        if bad:
            raise PipelineError(f"errata dates are not present in {month}: {bad}")
        if not dates:
            raise PipelineError("errata requires at least one date")
        for day_text in dates:
            raw = read_source_day(ctx, day_text)
            if raw is None:
                raise PipelineError(f"no source archive for errata date {day_text}")
            day_map[day_text] = map_parser_day(raw, expected_date=date.fromisoformat(day_text))
        ordered = [day_map[d["date"]] for d in existing["days"]]
        probe = assemble_month(month, ordered, status=existing["status"],
                               revision=existing["revision"],
                               generated_at=existing["generated_at"],
                               parser_contract=existing["source"]["contract"])
        if probe == existing:
            _write_status(data_dir, now=at, started_at=started_at, outcome="noop",
                          parser_commit=parser_commit, contract=contract, updated_months=[],
                          mode="errata", reason=reason, dates=dates)
            return {"outcome": "noop", "updated_months": [], "reason": "no_semantic_change"}
        candidate = assemble_month(month, ordered, status=existing["status"],
                                   revision=existing["revision"] + 1,
                                   generated_at=at.isoformat(timespec="seconds"),
                                   parser_contract=contract)
        validate_month_document(candidate)
        _atomic_write(data_dir / "months" / f"{month}.json", _json_bytes(candidate))
        index = _make_index(data_dir, at)
        if index is not None:
            _atomic_write(data_dir / "index.json", _json_bytes(index))
        updated = [{"month": month, "revision": candidate["revision"], "status": candidate["status"]}]
        _write_status(data_dir, now=at, started_at=started_at, outcome="ok",
                      parser_commit=parser_commit, contract=contract, updated_months=updated,
                      mode="errata", reason=reason, dates=dates)
        return {"outcome": "ok", "updated_months": updated, "reason": reason, "dates": dates}
    except Exception as exc:
        _write_status(data_dir, now=at, started_at=started_at, outcome="error",
                      parser_commit=parser_commit, contract=contract, updated_months=[],
                      mode="errata", errors=[{"code": type(exc).__name__, "message": str(exc)}],
                      reason=reason, dates=dates)
        raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parser-dir", type=Path, required=True)
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--parser-commit", default=None)
    parser.add_argument("--now", default=None, help="ISO datetime (tests/replay); default Kyiv now")
    parser.add_argument("--scheduled", action="store_true")
    parser.add_argument("--month", default=None)
    parser.add_argument("--errata", action="store_true")
    parser.add_argument("--dates", default="")
    parser.add_argument("--reason", default="")
    args = parser.parse_args(argv)
    at = now_kyiv(args.now)
    args.data_dir.mkdir(parents=True, exist_ok=True)
    try:
        if args.errata:
            if not args.month:
                raise PipelineError("--errata requires --month")
            dates = [d.strip() for d in args.dates.split(",") if d.strip()]
            result = run_errata(args.parser_dir, args.data_dir, at, args.month, dates,
                                args.reason, args.parser_commit)
        else:
            result = run_nightly(args.parser_dir, args.data_dir, at, args.parser_commit,
                                 scheduled=args.scheduled, explicit_month=args.month)
    except Exception as exc:
        print(json.dumps({"outcome": "error", "error": str(exc)}, ensure_ascii=False, indent=2))
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
