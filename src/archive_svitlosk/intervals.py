"""GPW interval primitives for the archive contract.

Pure functions; no I/O. Canonical intervals are strings ``HH:MM-HH:MM`` with
30-minute boundaries, sorted, non-overlapping and non-adjacent.
"""
from __future__ import annotations

import re
from typing import Iterable, Sequence

SUBQUEUES: tuple[str, ...] = (
    "1.1", "1.2", "2.1", "2.2", "3.1", "3.2",
    "4.1", "4.2", "5.1", "5.2", "6.1", "6.2",
)
ALL_LIGHT_GRID = "1" * 48
CLOCK_RE = re.compile(r"^(?:(?:[01][0-9]|2[0-3]):(?:00|30)|24:00)$")
INTERVAL_RE = re.compile(
    r"^(?:(?:[01][0-9]|2[0-3]):(?:00|30))-(?:(?:(?:[01][0-9]|2[0-3]):(?:00|30))|24:00)$"
)


class IntervalError(ValueError):
    """Raised when an interval list is not canonical."""


def clock_to_minutes(value: str) -> int:
    if not isinstance(value, str) or not CLOCK_RE.match(value):
        raise IntervalError(f"Invalid clock value: {value!r}")
    if value == "24:00":
        return 1440
    hour, minute = value.split(":")
    return int(hour) * 60 + int(minute)


def minutes_to_clock(minutes: int) -> str:
    if not isinstance(minutes, int) or isinstance(minutes, bool):
        raise IntervalError(f"Minutes must be an integer: {minutes!r}")
    if minutes == 1440:
        return "24:00"
    if not (0 <= minutes < 1440 and minutes % 30 == 0):
        raise IntervalError(f"Minutes must be 0..1440 and a multiple of 30: {minutes}")
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def parse_interval(text: str) -> tuple[int, int]:
    if not isinstance(text, str) or not INTERVAL_RE.match(text):
        raise IntervalError(f"Invalid interval: {text!r}")
    start_text, end_text = text.split("-", 1)
    start, end = clock_to_minutes(start_text), clock_to_minutes(end_text)
    if start >= end:
        raise IntervalError(f"Interval start must precede end: {text!r}")
    return start, end


def format_interval(start: int, end: int) -> str:
    if not (0 <= start < end <= 1440):
        raise IntervalError(f"Invalid interval bounds: {start}..{end}")
    if start % 30 or end % 30:
        raise IntervalError("Interval bounds must be multiples of 30 minutes")
    return f"{minutes_to_clock(start)}-{minutes_to_clock(end)}"


def validate_intervals(intervals: Sequence[str]) -> list[tuple[int, int]]:
    """Return parsed bounds; raise unless canonical and sorted."""
    if not isinstance(intervals, list):
        raise IntervalError("intervals must be a list")
    parsed: list[tuple[int, int]] = []
    previous_end = -1
    for text in intervals:
        start, end = parse_interval(text)
        if start < previous_end:
            raise IntervalError(f"Overlapping or unsorted intervals: {intervals!r}")
        if start == previous_end:
            raise IntervalError(f"Adjacent intervals must be merged: {intervals!r}")
        parsed.append((start, end))
        previous_end = end
    return parsed


def interval_minutes(intervals: Sequence[str]) -> int:
    return sum(end - start for start, end in validate_intervals(list(intervals)))


def grid_from_intervals(intervals: Sequence[str]) -> str:
    """Return the 48-capsule grid (1 = light, 0 = outage)."""
    parsed = validate_intervals(list(intervals))
    cells = ["1"] * 48
    for start, end in parsed:
        for slot in range(start // 30, end // 30):
            cells[slot] = "0"
    return "".join(cells)


def intervals_from_grid(grid: str) -> list[str]:
    """Return canonical intervals from a 48-character 0/1 grid."""
    if not isinstance(grid, str) or len(grid) != 48 or any(ch not in "01" for ch in grid):
        raise IntervalError("grid_48 must be a 48-character string of 0/1")
    intervals: list[str] = []
    index = 0
    while index < 48:
        if grid[index] == "1":
            index += 1
            continue
        start = index
        while index < 48 and grid[index] == "0":
            index += 1
        intervals.append(format_interval(start * 30, index * 30))
    return intervals


def merge_intervals(intervals: Iterable[str]) -> list[str]:
    """Union of arbitrary valid interval lists into canonical form."""
    cells = [False] * 48
    for item in intervals:
        start, end = parse_interval(item)
        for slot in range(start // 30, end // 30):
            cells[slot] = True
    return intervals_from_grid("".join("0" if off else "1" for off in cells))


def union_intervals(*lists: Sequence[str]) -> list[str]:
    """Union of multiple canonical interval lists (e.g. multi-subqueue address)."""
    return merge_intervals(item for group in lists for item in group)


def hour_states(intervals: Sequence[str]) -> list[str]:
    """24 hourly states: on / off / partial (one of two 30-min capsules off)."""
    grid = grid_from_intervals(list(intervals))
    states: list[str] = []
    for hour in range(24):
        off = grid[2 * hour:2 * hour + 2].count("0")
        states.append("on" if off == 0 else "off" if off == 2 else "partial")
    return states
