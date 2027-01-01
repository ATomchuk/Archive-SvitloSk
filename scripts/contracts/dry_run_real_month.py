#!/usr/bin/env python3
"""Read-only dry run: fetch one real parser month, build and validate a draft.

This script is an acceptance tool (T-24), not the nightly publisher.  It never
writes into the data branch.  Use --out to save the generated document locally.
"""
from __future__ import annotations

import argparse
import calendar
import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

import fastjsonschema  # noqa: E402

from archive_svitlosk.build import assemble_month  # noqa: E402
from archive_svitlosk.source import ensure_supported_contract, map_parser_day  # noqa: E402
from archive_svitlosk.validation import validate_month_semantics  # noqa: E402

PARSER = "ATomchuk/Parser-SvitloSk-2"
API = "https://api.github.com"


def get_json(url: str, timeout: int = 45, attempts: int = 4):
    request = urllib.request.Request(url, headers={"User-Agent": "Archive-SvitloSk-dry-run"})
    last_exc: Exception | None = None
    for attempt in range(attempts):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_exc = exc
            if attempt + 1 < attempts:
                time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"GET failed after {attempts} attempts: {url}: {last_exc}")


def get_bytes(url: str, timeout: int = 45, attempts: int = 4) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "Archive-SvitloSk-dry-run"})
    last_exc: Exception | None = None
    for attempt in range(attempts):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return response.read()
        except urllib.error.HTTPError:
            raise
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_exc = exc
            if attempt + 1 < attempts:
                time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"GET failed after {attempts} attempts: {url}: {last_exc}")


def parser_data_commit() -> str:
    payload = get_json(f"{API}/repos/{PARSER}/commits/data")
    return payload["sha"]


def date_range(month: str) -> list[str]:
    year, month_number = map(int, month.split("-"))
    last = calendar.monthrange(year, month_number)[1]
    return [date(year, month_number, day).isoformat() for day in range(1, last + 1)]


def build_dry_run(month: str, commit: str, *, status: str = "draft", revision: int = 1) -> dict:
    manifest = get_json(f"https://raw.githubusercontent.com/{PARSER}/{commit}/data/manifest.json")
    contract = manifest.get("data_contract", {})
    contract_text = f"{contract.get('major')}.{contract.get('minor')}"
    ensure_supported_contract(contract_text)

    days = []
    source_status_counts: dict[str, int] = {}
    for day_text in date_range(month):
        url = f"https://raw.githubusercontent.com/{PARSER}/{commit}/data/archive/gpv/{day_text}.json"
        try:
            raw = json.loads(get_bytes(url).decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if exc.code != 404:
                raise
            days.append({"date": day_text, "status": "missing", "gpv": None, "stats": None})
            source_status_counts["missing_file"] = source_status_counts.get("missing_file", 0) + 1
            continue
        source_status_counts[str(raw.get("status"))] = source_status_counts.get(str(raw.get("status")), 0) + 1
        days.append(map_parser_day(raw))

    now = datetime.now(timezone.utc).astimezone(ZoneInfo("Europe/Kyiv"))
    doc = assemble_month(
        month, days, status=status, revision=revision,
        generated_at=now.isoformat(timespec="seconds"), parser_contract=contract_text,
    )
    schema = json.loads((ROOT / "schemas" / "archive-month-1.0.schema.json").read_text(encoding="utf-8"))
    fastjsonschema.compile(schema, formats={
        "date-time": r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|[+-]\d{2}:\d{2})$"
    })(doc)
    validate_month_semantics(doc)
    raw = json.dumps(doc, ensure_ascii=False, indent=2).encode("utf-8") + b"\n"
    summary = {
        "month": month,
        "status": doc["status"],
        "revision": doc["revision"],
        "parser_commit": commit,
        "parser_contract": contract_text,
        "source_status_counts": source_status_counts,
        "expected_days": doc["period"]["expected_days"],
        "covered_days": doc["period"]["covered_days"],
        "missing_days": doc["period"]["missing_days"],
        "weeks": len(doc["weeks"]),
        "avg_minutes_per_subqueue_day": doc["stats"]["avg_minutes_per_subqueue_day"],
        "affected_share_pct": doc["stats"]["affected_share_pct"],
        "sha256": hashlib.sha256(raw).hexdigest(),
        "size_bytes": len(raw),
    }
    return {"summary": summary, "document": doc}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--month", required=True, help="YYYY-MM")
    parser.add_argument("--parser-commit", default=None, help="Pin parser data commit SHA")
    parser.add_argument("--status", choices=["draft", "final"], default="draft")
    parser.add_argument("--revision", type=int, default=1)
    parser.add_argument("--out", type=Path, default=None, help="Save generated document locally")
    args = parser.parse_args()

    commit = args.parser_commit or parser_data_commit()
    result = build_dry_run(args.month, commit, status=args.status, revision=args.revision)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(result["document"], ensure_ascii=False, indent=2) + "\n",
                            encoding="utf-8", newline="\n")
    print(json.dumps(result["summary"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
