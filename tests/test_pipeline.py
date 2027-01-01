import json
import shutil
import unittest
import uuid
from datetime import date, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from helpers import ROOT, make_source_payload
from archive_svitlosk.pipeline import (
    PipelineError,
    deadline_for,
    now_kyiv,
    run_errata,
    run_nightly,
)

KYIV = ZoneInfo("Europe/Kyiv")
COMMIT = "test-commit"


def write_parser(root: Path, days: dict[str, dict]) -> None:
    (root / "data" / "archive" / "gpv").mkdir(parents=True, exist_ok=True)
    (root / "data" / "manifest.json").write_text(
        json.dumps({"data_contract": {"major": 1, "minor": 5}}), encoding="utf-8"
    )
    for day_text, payload in days.items():
        (root / "data" / "archive" / "gpv" / f"{day_text}.json").write_text(
            json.dumps(payload, ensure_ascii=False), encoding="utf-8"
        )


def all_days(month: str, intervals: dict[str, dict] | None = None) -> dict[str, dict]:
    year, month_number = map(int, month.split("-"))
    cursor = date(year, month_number, 1)
    end = date(year + (month_number == 12), 1 if month_number == 12 else month_number + 1, 1)
    out = {}
    while cursor < end:
        out[cursor.isoformat()] = make_source_payload(
            cursor.isoformat(), intervals=(intervals or {}).get(cursor.isoformat(), {})
        )
        cursor += timedelta(days=1)
    return out


class PipelineTests(unittest.TestCase):
    def setUp(self) -> None:
        # Keep test temps inside the workspace (ignored test-tmp/) and create
        # them with Path.mkdir (normal inherited ACLs); tempfile.mkdtemp uses
        # restricted ACLs on Windows that can block nested writes.
        temp_parent = ROOT / "test-tmp"
        temp_parent.mkdir(exist_ok=True)
        self.root = temp_parent / f"run-{uuid.uuid4().hex}"
        self.root.mkdir(parents=True)
        self.parser = self.root / "parser"
        self.data = self.root / "data"

    def tearDown(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)

    def month(self, month: str) -> dict:
        return json.loads((self.data / "months" / f"{month}.json").read_text(encoding="utf-8"))

    def test_initial_draft_index_and_noop(self) -> None:
        write_parser(self.parser, {
            "2026-12-01": make_source_payload("2026-12-01", intervals={"1.1": ["08:00-10:00"]}),
            "2026-12-02": make_source_payload("2026-12-02"),
        })
        now = now_kyiv("2026-12-03T00:20:00+02:00")
        result = run_nightly(self.parser, self.data, now, COMMIT)
        self.assertEqual(result["outcome"], "ok")
        doc = self.month("2026-12")
        self.assertEqual((doc["status"], doc["revision"], doc["period"]["covered_days"]), ("draft", 1, 2))
        self.assertEqual(doc["stats"]["by_subqueue"]["1.1"]["outage_minutes"], 120)
        index = json.loads((self.data / "index.json").read_text(encoding="utf-8"))
        self.assertEqual(index["months"][0]["month"], "2026-12")
        self.assertEqual(index["months"][0]["revision"], 1)
        self.assertEqual(run_nightly(self.parser, self.data, now, COMMIT)["outcome"], "noop")
        self.assertEqual(self.month("2026-12")["revision"], 1)

    def test_first_capture_wins_and_missing_replacement(self) -> None:
        write_parser(self.parser, {
            "2026-12-01": make_source_payload("2026-12-01", intervals={"1.1": ["08:00-10:00"]}),
        })
        run_nightly(self.parser, self.data, now_kyiv("2026-12-02T00:20:00+02:00"), COMMIT)
        self.assertEqual(self.month("2026-12")["revision"], 1)

        # Dec 2 is missing; Dec 1 source changed but must stay first-captured.
        write_parser(self.parser, {
            "2026-12-01": make_source_payload("2026-12-01", intervals={"1.1": ["10:00-12:00"]}),
        })
        run_nightly(self.parser, self.data, now_kyiv("2026-12-03T00:20:00+02:00"), COMMIT)
        doc = self.month("2026-12")
        self.assertEqual(doc["revision"], 2)
        self.assertEqual(doc["days"][0]["gpv"]["1.1"], ["08:00-10:00"])
        self.assertEqual(doc["days"][1]["status"], "missing")

        # Dec 2 source appears and replaces missing; Dec 3 missing.
        write_parser(self.parser, {
            "2026-12-01": make_source_payload("2026-12-01", intervals={"1.1": ["10:00-12:00"]}),
            "2026-12-02": make_source_payload("2026-12-02", intervals={"1.1": ["06:00-07:00"]}),
        })
        run_nightly(self.parser, self.data, now_kyiv("2026-12-04T00:20:00+02:00"), COMMIT)
        doc = self.month("2026-12")
        self.assertEqual(doc["revision"], 3)
        self.assertEqual(doc["days"][1]["status"], "complete")
        self.assertEqual(doc["days"][1]["gpv"]["1.1"], ["06:00-07:00"])
        self.assertEqual(doc["period"]["missing_days"], ["2026-12-03"])

    def test_all_missing_month_is_not_published(self) -> None:
        write_parser(self.parser, {
            "2026-12-01": make_source_payload("2026-12-01", status="waiting"),
            "2026-12-02": make_source_payload("2026-12-02", status="waiting"),
        })
        result = run_nightly(self.parser, self.data, now_kyiv("2026-12-03T00:20:00+02:00"), COMMIT)
        self.assertEqual(result["outcome"], "noop")
        self.assertFalse((self.data / "months" / "2026-12.json").exists())
        self.assertFalse((self.data / "index.json").exists())
        status = json.loads((self.data / "status" / "nightly.json").read_text(encoding="utf-8"))
        self.assertEqual(status["last_run"]["outcome"], "noop")

    def test_draft_final_final_immutable_and_errata(self) -> None:
        write_parser(self.parser, all_days("2026-12"))
        # Jan 1: December is complete but not final until Jan 8.
        r1 = run_nightly(self.parser, self.data, now_kyiv("2027-01-01T00:20:00+02:00"), COMMIT)
        self.assertEqual(r1["outcome"], "ok")
        self.assertEqual(self.month("2026-12")["status"], "draft")
        self.assertEqual(self.month("2026-12")["revision"], 1)
        self.assertEqual(deadline_for("2026-12"), now_kyiv("2027-01-08T00:00:00+02:00"))

        # Jan 8: becomes final, revision +1.
        r2 = run_nightly(self.parser, self.data, now_kyiv("2027-01-08T00:20:00+02:00"), COMMIT)
        self.assertEqual(r2["outcome"], "ok")
        self.assertEqual(self.month("2026-12")["status"], "final")
        self.assertEqual(self.month("2026-12")["revision"], 2)

        # Automatic next run is a no-op and never rewrites final.
        r3 = run_nightly(self.parser, self.data, now_kyiv("2027-01-09T00:20:00+02:00"), COMMIT)
        self.assertEqual(r3["outcome"], "noop")
        self.assertEqual(self.month("2026-12")["revision"], 2)

        # Owner-only errata: new source for Dec 1, reason + source; final stays final.
        changed = all_days("2026-12", {"2026-12-01": {"1.1": ["08:00-09:00"]}})
        write_parser(self.parser, changed)
        err = run_errata(self.parser, self.data, now_kyiv("2027-01-10T12:00:00+02:00"),
                         "2026-12", ["2026-12-01"], "test correction", COMMIT)
        self.assertEqual(err["outcome"], "ok")
        doc = self.month("2026-12")
        self.assertEqual((doc["status"], doc["revision"]), ("final", 3))
        self.assertEqual(doc["days"][0]["gpv"]["1.1"], ["08:00-09:00"])
        index = json.loads((self.data / "index.json").read_text(encoding="utf-8"))
        self.assertEqual(index["months"][0]["revision"], 3)
        # automatic run after errata must not read changed parser again
        r5 = run_nightly(self.parser, self.data, now_kyiv("2027-01-11T00:20:00+02:00"), COMMIT)
        self.assertEqual(r5["outcome"], "noop")
        self.assertEqual(self.month("2026-12")["revision"], 3)

    def test_errata_requires_reason_and_known_date(self) -> None:
        write_parser(self.parser, {"2026-12-01": make_source_payload("2026-12-01")})
        run_nightly(self.parser, self.data, now_kyiv("2026-12-02T00:20:00+02:00"), COMMIT)
        with self.assertRaises(PipelineError):
            run_errata(self.parser, self.data, now_kyiv("2026-12-03T00:20:00+02:00"),
                       "2026-12", ["2026-12-01"], "", COMMIT)
        with self.assertRaises(PipelineError):
            run_errata(self.parser, self.data, now_kyiv("2026-12-03T00:20:00+02:00"),
                       "2026-12", ["2026-12-05"], "bad date", COMMIT)

    def test_invalid_source_fails_closed_without_rewriting(self) -> None:
        write_parser(self.parser, {
            "2026-12-01": make_source_payload("2026-12-01", intervals={"1.1": ["08:00-09:00"]}),
        })
        run_nightly(self.parser, self.data, now_kyiv("2026-12-02T00:20:00+02:00"), COMMIT)
        before = (self.data / "months" / "2026-12.json").read_bytes()
        bad = make_source_payload("2026-12-02")
        bad["subqueues"]["1.1"]["intervals"] = [{"from": "08:00", "to": "09:00"}]
        bad["subqueues"]["1.1"]["grid_48"] = "1" * 48
        write_parser(self.parser, {"2026-12-02": bad})
        with self.assertRaises(Exception):
            run_nightly(self.parser, self.data, now_kyiv("2026-12-03T00:20:00+02:00"), COMMIT)
        self.assertEqual((self.data / "months" / "2026-12.json").read_bytes(), before)
        status = json.loads((self.data / "status" / "nightly.json").read_text(encoding="utf-8"))
        self.assertEqual(status["last_run"]["outcome"], "error")

    def test_scheduled_early_run_is_noop_and_writes_nothing(self) -> None:
        write_parser(self.parser, {"2026-12-01": make_source_payload("2026-12-01")})
        result = run_nightly(self.parser, self.data, now_kyiv("2026-12-02T23:20:00+02:00"), COMMIT, scheduled=True)
        self.assertEqual(result["outcome"], "skipped")
        self.assertFalse((self.data / "months").exists())
        self.assertFalse((self.data / "status").exists())
        result = run_nightly(self.parser, self.data, now_kyiv("2026-12-03T00:20:00+02:00"), COMMIT, scheduled=True)
        self.assertEqual(result["outcome"], "ok")


if __name__ == "__main__":
    unittest.main()
