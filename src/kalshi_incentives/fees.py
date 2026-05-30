"""Kalshi trading-fee math.

Kalshi charges a trading fee on the *taker* side of every trade, and on the
*maker* side for some series and during special events (most standard markets
have a 0% maker fee). The general schedule uses a 7% coefficient:

    fee = roundup_to_cent( rate * contracts * price * (1 - price) )

where ``price`` is the contract price in dollars (0 < price < 1) and the result
is rounded *up* to the next whole cent. Per-series rates vary — see Kalshi's
published schedule at https://kalshi.com/fee-schedule. Every rate here is
overridable via :class:`FeeSchedule` so the math stays correct as the schedule
changes.

References:
- https://docs.kalshi.com/getting_started/fee_rounding
- https://kalshi.com/fee-schedule
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

# Kalshi's general fee coefficients. Taker fee uses 7%; maker fee is zero on
# most standard markets (special-event series override this). Both are
# configurable per series below.
DEFAULT_TAKER_RATE = 0.07
DEFAULT_MAKER_RATE = 0.0


@dataclass(frozen=True)
class FeeSchedule:
    """A fee schedule: a base taker/maker rate plus optional per-series overrides.

    Series are keyed by the leading segment of a market ticker (the part before
    the first ``-``), e.g. ``"KXNBA"`` for ``"KXNBA-25DEC25LALBOS-LAL"``.
    """

    taker_rate: float = DEFAULT_TAKER_RATE
    maker_rate: float = DEFAULT_MAKER_RATE
    taker_overrides: dict[str, float] = field(default_factory=dict)
    maker_overrides: dict[str, float] = field(default_factory=dict)

    def taker_rate_for(self, series: str | None) -> float:
        return self.taker_overrides.get(series or "", self.taker_rate)

    def maker_rate_for(self, series: str | None) -> float:
        return self.maker_overrides.get(series or "", self.maker_rate)


def roundup_to_cent(amount: float) -> float:
    """Round ``amount`` (dollars) up to the next whole cent.

    The intermediate value is rounded to 10 decimal places first to absorb
    binary-float error — without it, an exact figure like ``1.75`` can present
    as ``1.7500000000000002`` and spuriously round up to ``1.76``.
    """
    return math.ceil(round(amount, 10) * 100) / 100


def trade_fee(
    count: float,
    price: float,
    *,
    is_taker: bool = True,
    schedule: FeeSchedule | None = None,
    series: str | None = None,
) -> float:
    """Fee in dollars for a single fill of ``count`` contracts at ``price``.

    ``price`` is the dollar price of the contract and must be strictly between
    0 and 1. Set ``is_taker=False`` for resting (maker) liquidity. Pass
    ``series`` to apply a per-series override from ``schedule``.
    """
    if not 0 < price < 1:
        raise ValueError(f"price must be between 0 and 1 exclusive (got {price})")
    if count < 0:
        raise ValueError(f"count must be non-negative (got {count})")

    sched = schedule or FeeSchedule()
    rate = sched.taker_rate_for(series) if is_taker else sched.maker_rate_for(series)
    if rate == 0:
        return 0.0
    return roundup_to_cent(rate * count * price * (1 - price))
