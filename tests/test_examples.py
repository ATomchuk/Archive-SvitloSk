import unittest
from pathlib import Path

from helpers import EXAMPLES, load_json, validate_schema
from archive_svitlosk.validation import validate_index_semantics, validate_month_semantics

MONTHS = {
    "2026-11": EXAMPLES / "2026-11.synthetic.json",
    "2026-12": EXAMPLES / "2026-12.draft.synthetic.json",
}


class ExampleContractTests(unittest.TestCase):
    def test_month_examples_are_schema_valid_and_semantic(self) -> None:
        for name, path in MONTHS.items():
            with self.subTest(month=name):
                doc = load_json(path)
                validate_schema("month", doc)
                validate_month_semantics(doc)

    def test_index_example_schema_hashes_and_payload_links(self) -> None:
        index = load_json(EXAMPLES / "index.synthetic.json")
        validate_schema("index", index)
        validate_index_semantics(index, file_map=MONTHS)

    def test_known_synthetic_numbers(self) -> None:
        nov = load_json(MONTHS["2026-11"])
        self.assertEqual(nov["stats"]["avg_minutes_per_subqueue_day"], 167.3)
        self.assertEqual(nov["stats"]["affected_subqueue_days"], 311)
        self.assertEqual(nov["stats"]["affected_share_pct"], 86.4)
        self.assertEqual(nov["stats"]["by_subqueue"]["1.1"], {
            "outage_minutes": 4950,
            "avg_minutes_per_day": 165.0,
            "days_with_outage": 27,
            "longest_minutes": 270,
            "peak_day": {"date": "2026-11-27", "minutes": 390},
        })
        self.assertEqual(nov["days"][7]["status"], "canceled")
        self.assertEqual(nov["days"][21]["gpv"]["1.1"], [])

    def test_draft_has_missing_week_fragments_and_gap(self) -> None:
        dec = load_json(MONTHS["2026-12"])
        self.assertEqual(dec["status"], "draft")
        self.assertEqual(dec["period"]["data_through"], "2026-12-29")
        self.assertEqual(dec["period"]["covered_days"], 28)
        self.assertEqual(dec["period"]["missing_days"], ["2026-12-15"])
        w51 = next(w for w in dec["weeks"] if w["iso_week"] == "2026-W51")
        self.assertEqual((w51["from"], w51["to"], w51["expected_days"], w51["covered_days"], w51["status"]),
                         ("2026-12-14", "2026-12-20", 7, 6, "partial"))
        w53 = next(w for w in dec["weeks"] if w["iso_week"] == "2026-W53")
        self.assertEqual((w53["from"], w53["to"], w53["expected_days"], w53["covered_days"], w53["status"]),
                         ("2026-12-28", "2026-12-31", 4, 2, "partial"))
        self.assertEqual(dec["days"][14]["status"], "missing")


if __name__ == "__main__":
    unittest.main()
