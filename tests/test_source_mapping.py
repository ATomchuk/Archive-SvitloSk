import unittest
from datetime import date

from helpers import FIXTURES, load_json, make_source_payload
from archive_svitlosk.source import SourceContractError, ensure_supported_contract, map_parser_day
from archive_svitlosk.metrics import day_stats


class SourceMappingTests(unittest.TestCase):
    def test_parser_contract_allowlist(self) -> None:
        ensure_supported_contract("1.4")
        ensure_supported_contract("1.5")
        with self.assertRaises(SourceContractError):
            ensure_supported_contract("1.6")

    def test_real_parser_days(self) -> None:
        real = FIXTURES / "parser"
        expected = {
            "2026-12-01": "complete",
            "2026-12-25": "missing",
            "2026-12-29": "complete",
            "2026-12-30": "complete",
            "2026-12-31": "missing",
        }
        for date_text, status in expected.items():
            with self.subTest(date=date_text):
                payload = load_json(real / f"{date_text}.json")
                day = map_parser_day(payload, expected_date=date.fromisoformat(date_text))
                self.assertEqual(day["date"], date_text)
                self.assertEqual(day["status"], status)
                if status == "missing":
                    self.assertIsNone(day["gpv"])
                    self.assertIsNone(day["stats"])

    def test_real_updated_day_keeps_exact_intervals(self) -> None:
        payload = load_json(FIXTURES / "parser" / "2026-12-01.json")
        day = map_parser_day(payload)
        self.assertEqual(day["gpv"]["2.2"], ["00:00-02:00", "08:00-10:00", "13:00-17:00", "21:00-24:00"])
        self.assertEqual(day["stats"], day_stats(day["gpv"]))
        self.assertEqual(day["gpv"]["1.1"][0], "06:00-08:00")

    def test_canceled_partial_day_is_complete_not_zero(self) -> None:
        payload = load_json(FIXTURES / "synthetic" / "canceled_partial.json")
        day = map_parser_day(payload)
        self.assertEqual(day["status"], "complete")
        self.assertEqual(day["gpv"]["2.1"], ["08:00-11:00"])
        self.assertEqual(day["stats"], {"avg_minutes_per_subqueue_day": 15.0, "affected_subqueues": 1})
        self.assertEqual(day["gpv"]["1.1"], [])

    def test_canceled_full_day_is_zero(self) -> None:
        day = map_parser_day(load_json(FIXTURES / "synthetic" / "canceled_full_day.json"))
        self.assertEqual(day["status"], "canceled")
        self.assertTrue(all(v == [] for v in day["gpv"].values()))
        self.assertEqual(day["stats"], {"avg_minutes_per_subqueue_day": 0.0, "affected_subqueues": 0})

    def test_invalid_source_fails_closed(self) -> None:
        base = load_json(FIXTURES / "parser" / "2026-12-01.json")
        cases = []
        bad = load_json(FIXTURES / "parser" / "2026-12-01.json")
        bad["subqueues"]["1.1"]["grid_48"] = "1" * 48
        cases.append(("intervals/grid mismatch", bad))
        bad = load_json(FIXTURES / "parser" / "2026-12-01.json")
        del bad["subqueues"]["6.2"]
        cases.append(("partial subqueue set", bad))
        bad = load_json(FIXTURES / "parser" / "2026-12-01.json")
        bad["status"] = "mystery"
        cases.append(("unknown status", bad))
        bad = load_json(FIXTURES / "parser" / "2026-12-01.json")
        bad["date"] = "2026-12-02"
        cases.append(("date mismatch", bad))
        for name, payload in cases:
            with self.subTest(case=name), self.assertRaises(SourceContractError):
                map_parser_day(payload, expected_date=date(2026, 12, 1))

    def test_noncanonical_intervals_fail(self) -> None:
        payload = make_source_payload("2026-12-01")
        payload["subqueues"]["1.1"] = {
            "intervals": [{"from": "06:00", "to": "07:00"}, {"from": "07:00", "to": "08:00"}],
            "grid_48": "1" * 48,
        }
        with self.assertRaises(SourceContractError):
            map_parser_day(payload)


if __name__ == "__main__":
    unittest.main()
