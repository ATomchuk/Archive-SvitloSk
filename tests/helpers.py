"""Shared helpers for the contract test suite."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import fastjsonschema

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = ROOT / "schemas"
EXAMPLES = ROOT / "examples"
FIXTURES = ROOT / "tests" / "fixtures"

FAST_FORMATS = {"date-time": r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|[+-]\d{2}:\d{2})$"}


def load_json(path: Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def schema(name: str) -> dict[str, Any]:
    return load_json(SCHEMAS / name)


def validate_schema(kind: str, payload: dict[str, Any]) -> None:
    file_name = "archive-month-1.0.schema.json" if kind == "month" else "index-1.0.schema.json"
    validator = fastjsonschema.compile(schema(file_name), formats=FAST_FORMATS)
    validator(payload)


def make_source_payload(
    date_text: str,
    *,
    status: str = "updated",
    intervals: dict[str, list[str]] | None = None,
) -> dict[str, Any]:
    """Minimal parser-shaped payload for synthetic tests."""
    from archive_svitlosk.intervals import SUBQUEUES, grid_from_intervals

    intervals = intervals or {}
    subqueues = {}
    for q in SUBQUEUES:
        texts = intervals.get(q, [])
        iv = [{"from": text.split("-", 1)[0], "to": text.split("-", 1)[1]} for text in texts]
        subqueues[q] = {"intervals": iv, "grid_48": grid_from_intervals(texts)}
    return {
        "schema_version": "1.0",
        "dataset": "gpv",
        "slice": "today",
        "date": date_text,
        "status": status,
        "subqueues": subqueues,
    }
