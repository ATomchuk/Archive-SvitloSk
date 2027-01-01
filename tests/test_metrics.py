import unittest
from datetime import date, timedelta

from helpers import make_source_payload
from archive_svitlosk.build import assemble_month
from archive_svitlosk.metrics import day_stats, period_stats, round_ratio, weeks_for_month
from archive_svitlosk.source import map_parser_day


def all_days(month: str, intervals_by_date: dict[str, dict[str, list[str]]] | None = None) -> list[dict]:
    year, month_number = map(int, month.split("-"))
    start = date(year, month_number, 1)
    end = date(year, month_number + 1, 1) if month_number < 12 else date(year + 1, 1, 1)
    days = []
    cursor = start
    while cursor < end:
        payload = make_source_payload(cursor.isoformat(), intervals=(intervals_by_date or {}).get(cursor.isoformat(), {}))
        days.append(map_parser_day(payload))
        cursor += timedelta(days=1)
    return days


class MetricsTests(unittest.TestCase):
    def test_round_half_up(self) -> None:
        self.assertEqual(round_ratio(60210, 360), 167.3)   # 167.25 -> 167.3
        self.assertEqual(round_ratio(31100, 360), 86.4)    # 86.388.. -> 86.4
        self.assertEqual(round_ratio(1, 20), 0.1)           # 0.05 -> 0.1
        self.assertEqual(round_ratio(1, 4), 0.3)            # 0.25 -> 0.3
        self.assertEqual(round_ratio(0, 7), 0.0)

    def test_peak_tie_earliest_and_zero(self) -> None:
        d1 = map_parser_day(make_source_payload("2026-12-01", intervals={"1.1": ["08:00-10:00"]}))
        d2 = map_parser_day(make_source_payload("2026-12-02", intervals={"1.1": ["08:00-10:00"]}))
        stats = period_stats([d1, d2])
        self.assertEqual(stats["by_subqueue"]["1.1"]["peak_day"], {"date": "2026-12-01", "minutes": 120})
        self.assertEqual(stats["by_subqueue"]["1.1"]["outage_minutes"], 240)
        self.assertEqual(stats["by_subqueue"]["1.1"]["longest_minutes"], 120)
        zero_days = all_days("2026-02")
        z = period_stats(zero_days)
        self.assertEqual(z["avg_minutes_per_subqueue_day"], 0.0)
        self.assertEqual(z["affected_subqueue_days"], 0)
        self.assertEqual(z["affected_share_pct"], 0.0)
        self.assertTrue(all(e["peak_day"] is None for e in z["by_subqueue"].values()))

    def test_missing_excluded_from_denominator(self) -> None:
        good = map_parser_day(make_source_payload("2026-12-01", intervals={"1.1": ["08:00-11:00"]}))
        missing = {"date": "2026-12-02", "status": "missing", "gpv": None, "stats": None}
        stats = period_stats([good, missing])
        self.assertEqual(stats["by_subqueue"]["1.1"]["outage_minutes"], 180)
        self.assertEqual(stats["by_subqueue"]["1.1"]["avg_minutes_per_day"], 180.0)
        self.assertEqual(stats["by_subqueue"]["1.1"]["days_with_outage"], 1)
        self.assertEqual(stats["avg_minutes_per_subqueue_day"], 15.0)
        self.assertEqual(stats["affected_subqueue_days"], 1)
        self.assertEqual(stats["affected_share_pct"], 8.3)
        self.assertIsNone(period_stats([missing]))

    def test_day_stats(self) -> None:
        gpv = {q: [] for q in [
            "1.1", "1.2", "2.1", "2.2", "3.1", "3.2", "4.1", "4.2", "5.1", "5.2", "6.1", "6.2"
        ]}
        gpv["1.1"] = ["09:30-11:30"]
        gpv["2.1"] = ["02:00-02:30"]
        self.assertEqual(day_stats(gpv), {"avg_minutes_per_subqueue_day": 12.5, "affected_subqueues": 2})

    def test_dst_and_year_boundary_weeks(self) -> None:
        march = assemble_month("2026-03", all_days("2026-03", {"2026-03-29": {"1.1": ["08:00-09:00"]}}),
                               status="draft", revision=1, generated_at="2026-04-01T00:20:00+03:00")
        self.assertEqual(len(march["days"]), 31)
        self.assertEqual(march["days"][28]["date"], "2026-03-29")
        self.assertEqual(march["days"][28]["gpv"]["1.1"], ["08:00-09:00"])
        self.assertEqual(march["stats"]["by_subqueue"]["1.1"]["outage_minutes"], 60)
        october = assemble_month("2026-10", all_days("2026-10", {"2026-10-25": {"1.1": ["08:00-09:00"]}}),
                                 status="draft", revision=1, generated_at="2026-11-01T00:20:00+02:00")
        self.assertEqual(len(october["days"]), 31)
        self.assertEqual(october["days"][24]["date"], "2026-10-25")
        jan = assemble_month("2027-01", all_days("2027-01"), status="draft", revision=1,
                             generated_at="2027-02-01T00:20:00+02:00")
        self.assertEqual(jan["weeks"][0]["iso_week"], "2026-W53")
        self.assertEqual(jan["weeks"][0]["from"], "2027-01-01")
        self.assertEqual(jan["weeks"][0]["to"], "2027-01-03")
        self.assertEqual(jan["weeks"][0]["expected_days"], 3)
        self.assertEqual(len(weeks_for_month(jan["days"], "2027-01")), 5)


if __name__ == "__main__":
    unittest.main()
