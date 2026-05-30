"""kalshi-incentives — fee math and incentive-program tooling for Kalshi.

A small, dependency-free toolkit for understanding the *structural* side of
trading on Kalshi: what you pay in fees, and which markets pay you back through
Kalshi's Volume and Liquidity Incentive Programs.
"""

from .analyze import (
    Fill,
    FeeSummary,
    SeriesStat,
    load_fills,
    match_active_incentives,
    series_of,
    summarize,
)
from .fees import FeeSchedule, roundup_to_cent, trade_fee
from .incentives import IncentiveProgram, fetch_incentives

__version__ = "0.1.0"

__all__ = [
    "FeeSchedule",
    "trade_fee",
    "roundup_to_cent",
    "IncentiveProgram",
    "fetch_incentives",
    "Fill",
    "FeeSummary",
    "SeriesStat",
    "load_fills",
    "summarize",
    "match_active_incentives",
    "series_of",
    "__version__",
]
