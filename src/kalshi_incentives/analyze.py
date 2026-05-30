"""Analyze a Kalshi fill history: what you paid in fees, and where.

Reads a CSV export of your fills and computes total trading fees (using the
formula in :mod:`kalshi_incentives.fees`), a maker/taker split, and a per-series
breakdown. It can also cross-reference your traded series against the markets
that currently run incentive programs, so you can see where structural yield is
on the table.

Nothing here is Kalshi-account-specific beyond the CSV you point it at: it
encodes only Kalshi's *published* fee schedule.
"""

from __future__ import annotations

import csv
from collections import defaultdict
from dataclasses import dataclass, field

from .fees import FeeSchedule, trade_fee
from .incentives import IncentiveProgram


def series_of(ticker: str) -> str:
    """Leading ticker segment, e.g. 'KXNBA' from 'KXNBA-25DEC25-LAL'."""
    return ticker.split("-", 1)[0] if ticker else ""


# Accepted header aliases, so most Kalshi CSV/API exports map without edits.
_ALIASES = {
    "ticker": {"ticker", "market_ticker", "market"},
    "count": {"count", "count_fp", "contracts", "quantity", "qty"},
    "price": {"price", "yes_price_dollars", "price_dollars", "fill_price"},
    "is_taker": {"is_taker", "taker", "maker_or_taker", "role"},
}


def _truthy_taker(value: str) -> bool:
    v = value.strip().lower()
    if v in {"maker", "m", "false", "no", "0", ""}:
        return False
    return True  # "taker", "t", "true", "yes", "1", anything else


@dataclass(frozen=True)
class Fill:
    ticker: str
    count: float
    price: float
    is_taker: bool

    @property
    def series(self) -> str:
        return series_of(self.ticker)


def _resolve_columns(fieldnames: list[str]) -> dict[str, str]:
    lower = {name.lower().strip(): name for name in fieldnames}
    resolved: dict[str, str] = {}
    for canonical, aliases in _ALIASES.items():
        match = next((lower[a] for a in aliases if a in lower), None)
        if match is None and canonical != "is_taker":
            raise ValueError(
                f"CSV is missing a column for '{canonical}'. "
                f"Accepted headers: {sorted(_ALIASES[canonical])}"
            )
        if match is not None:
            resolved[canonical] = match
    return resolved


def load_fills(path: str) -> list[Fill]:
    """Load fills from a CSV. Column headers are matched flexibly (see _ALIASES)."""
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None:
            return []
        cols = _resolve_columns(reader.fieldnames)
        fills: list[Fill] = []
        for row in reader:
            taker_col = cols.get("is_taker")
            fills.append(
                Fill(
                    ticker=row[cols["ticker"]].strip(),
                    count=float(row[cols["count"]]),
                    price=float(row[cols["price"]]),
                    is_taker=_truthy_taker(row[taker_col]) if taker_col else True,
                )
            )
        return fills


@dataclass
class SeriesStat:
    fills: int = 0
    contracts: float = 0.0
    fees: float = 0.0


@dataclass
class FeeSummary:
    fill_count: int = 0
    contracts: float = 0.0
    total_fees: float = 0.0
    taker_fees: float = 0.0
    maker_fees: float = 0.0
    by_series: dict[str, SeriesStat] = field(default_factory=dict)

    @property
    def effective_rate(self) -> float:
        """Fees as a fraction of notional contracts traded (fees / contracts)."""
        return self.total_fees / self.contracts if self.contracts else 0.0


def summarize(fills: list[Fill], schedule: FeeSchedule | None = None) -> FeeSummary:
    """Compute total/maker/taker fees and a per-series breakdown for ``fills``."""
    schedule = schedule or FeeSchedule()
    summary = FeeSummary()
    by_series: dict[str, SeriesStat] = defaultdict(SeriesStat)

    for fill in fills:
        fee = trade_fee(
            fill.count,
            fill.price,
            is_taker=fill.is_taker,
            schedule=schedule,
            series=fill.series,
        )
        summary.fill_count += 1
        summary.contracts += fill.count
        summary.total_fees += fee
        if fill.is_taker:
            summary.taker_fees += fee
        else:
            summary.maker_fees += fee

        stat = by_series[fill.series]
        stat.fills += 1
        stat.contracts += fill.count
        stat.fees += fee

    summary.by_series = dict(sorted(by_series.items(), key=lambda kv: -kv[1].fees))
    return summary


def match_active_incentives(
    fills: list[Fill], programs: list[IncentiveProgram]
) -> dict[str, list[IncentiveProgram]]:
    """Map each traded series to the incentive programs that cover it.

    Pure function (no network): pass programs fetched via
    :func:`kalshi_incentives.incentives.fetch_incentives`.
    """
    traded = {f.series for f in fills if f.series}
    by_series: dict[str, list[IncentiveProgram]] = defaultdict(list)
    for program in programs:
        if program.series in traded:
            by_series[program.series].append(program)
    return dict(by_series)
