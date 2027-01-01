import unittest

from archive_svitlosk.intervals import (
    IntervalError,
    grid_from_intervals,
    hour_states,
    interval_minutes,
    intervals_from_grid,
    merge_intervals,
    union_intervals,
    validate_intervals,
)


class IntervalTests(unittest.TestCase):
    def test_grid_roundtrip_and_durations(self) -> None:
        intervals = ["06:00-08:00", "14:00-18:00"]
        grid = grid_from_intervals(intervals)
        self.assertEqual(len(grid), 48)
        self.assertEqual(intervals_from_grid(grid), intervals)
        self.assertEqual(interval_minutes(intervals), 360)
        self.assertEqual(grid.count("0"), 12)

    def test_edge_intervals(self) -> None:
        self.assertEqual(intervals_from_grid("0" * 48), ["00:00-24:00"])
        self.assertEqual(grid_from_intervals(["00:00-24:00"]), "0" * 48)
        self.assertEqual(grid_from_intervals([]), "1" * 48)
        self.assertEqual(grid_from_intervals(["23:30-24:00"])[-1], "0")
        self.assertEqual(validate_intervals(["00:00-00:30"]), [(0, 30)])

    def test_noncanonical_inputs_rejected(self) -> None:
        for bad in (
            ["06:00-07:00", "07:00-08:00"],  # adjacent
            ["06:00-08:00", "07:00-09:00"],  # overlap
            ["08:00-06:00"],
            ["06:15-08:00"],
            ["24:00-24:00"],
            ["06:00-24:00", "23:00-24:00"],
        ):
            with self.subTest(bad=bad), self.assertRaises(IntervalError):
                validate_intervals(bad)

    def test_bad_grid(self) -> None:
        for bad in ("1" * 47, "1" * 49, "1" * 47 + "x"):
            with self.assertRaises(IntervalError):
                intervals_from_grid(bad)

    def test_union_for_multi_subqueue_address(self) -> None:
        a = ["08:00-11:00"]
        b = ["10:00-12:00"]
        self.assertEqual(union_intervals(a, b), ["08:00-12:00"])
        self.assertEqual(interval_minutes(union_intervals(a, b)), 240)
        self.assertEqual(union_intervals(a, a), ["08:00-11:00"])
        self.assertEqual(union_intervals(["23:00-24:00"], ["00:00-01:00"]),
                         ["00:00-01:00", "23:00-24:00"])

    def test_hour_states(self) -> None:
        states = hour_states(["09:30-11:30"])
        self.assertEqual(states[9], "partial")
        self.assertEqual(states[10], "off")
        self.assertEqual(states[11], "partial")
        self.assertEqual(states[8], "on")
        self.assertEqual(states[23], "on")
        self.assertEqual(len(states), 24)
        self.assertTrue(all(s == "off" for s in hour_states(["00:00-24:00"])))
        self.assertTrue(all(s == "on" for s in hour_states([])))
        self.assertEqual(hour_states(["23:30-24:00"])[23], "partial")


if __name__ == "__main__":
    unittest.main()
