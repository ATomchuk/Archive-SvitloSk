import unittest

from helpers import make_source_payload, validate_schema
from archive_svitlosk.build import EmptyMonthError, assemble_month, should_publish_month
from archive_svitlosk.source import map_parser_day
from archive_svitlosk.validation import validate_month_semantics


class AllMissingMonthTests(unittest.TestCase):
    def test_all_missing_month_is_not_published(self) -> None:
        days = [
            map_parser_day(make_source_payload(d, status="waiting"))
            for d in ("2026-12-01", "2026-12-02", "2026-12-03")
        ]
        self.assertFalse(should_publish_month(days))
        with self.assertRaises(EmptyMonthError):
            assemble_month("2026-12", days, status="draft", revision=1,
                           generated_at="2026-12-04T00:20:00+02:00")

    def test_first_covered_day_makes_month_publishable_with_previous_missing(self) -> None:
        days = [
            map_parser_day(make_source_payload("2026-12-01", status="waiting")),
            map_parser_day(make_source_payload("2026-12-02", intervals={"1.1": ["08:00-09:00"]})),
        ]
        self.assertTrue(should_publish_month(days))
        doc = assemble_month("2026-12", days, status="draft", revision=1,
                             generated_at="2026-12-03T00:20:00+02:00")
        validate_schema("month", doc)
        validate_month_semantics(doc)
        self.assertEqual(doc["period"]["covered_days"], 1)
        self.assertEqual(doc["period"]["missing_days"], ["2026-12-01"])
        self.assertEqual(doc["period"]["data_through"], "2026-12-02")
        self.assertEqual(doc["weeks"][0]["covered_days"], 1)
        self.assertEqual(doc["weeks"][0]["expected_days"], 6)

    def test_days_must_start_on_first_of_month(self) -> None:
        days = [map_parser_day(make_source_payload("2026-12-02", intervals={"1.1": ["08:00-09:00"]}))]
        with self.assertRaises(ValueError):
            assemble_month("2026-12", days, status="draft", revision=1,
                           generated_at="2026-12-03T00:20:00+02:00")


if __name__ == "__main__":
    unittest.main()
