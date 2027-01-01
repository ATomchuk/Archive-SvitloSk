"""Reference core for the Archive-SvitloSk monthly contract.

The package is intentionally pure: no network, no clock, no file-system writes.
It is the executable form of SPECIFICATION.md and documents the decisions
recorded in docs/adr/0010-close-p1-contract-decisions.md.
"""
from .build import EmptyMonthError, assemble_month, build_month_from_parser, should_publish_month
from .intervals import (
    SUBQUEUES,
    IntervalError,
    grid_from_intervals,
    hour_states,
    interval_minutes,
    intervals_from_grid,
    merge_intervals,
    union_intervals,
    validate_intervals,
)
from .metrics import day_stats, period_stats, round_ratio, weeks_for_month
from .source import SUPPORTED_PARSER_CONTRACTS, SourceContractError, ensure_supported_contract, map_parser_day
from .validation import (
    ArchiveValidationError,
    validate_index_semantics,
    validate_month_semantics,
)

__all__ = [
    "SUBQUEUES",
    "IntervalError",
    "SourceContractError",
    "SUPPORTED_PARSER_CONTRACTS",
    "ensure_supported_contract",
    "ArchiveValidationError",
    "EmptyMonthError",
    "round_ratio",
    "validate_intervals",
    "interval_minutes",
    "grid_from_intervals",
    "intervals_from_grid",
    "merge_intervals",
    "union_intervals",
    "hour_states",
    "day_stats",
    "period_stats",
    "weeks_for_month",
    "map_parser_day",
    "should_publish_month",
    "assemble_month",
    "build_month_from_parser",
    "validate_month_semantics",
    "validate_index_semantics",
]
