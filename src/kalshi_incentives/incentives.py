"""Client for Kalshi's public incentive-programs endpoint.

Kalshi runs Volume and Liquidity Incentive Programs that pay traders for routing
volume to, and resting liquidity on, specific markets. The list of programs is
served from an *unauthenticated* endpoint:

    GET /trade-api/v2/incentive_programs

so this module needs no API key. It uses only the standard library.

Reference: https://docs.kalshi.com/api-reference/incentive-programs/get-incentives
"""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any, Literal

DEFAULT_BASE_URL = "https://api.elections.kalshi.com/trade-api/v2"
_USER_AGENT = "kalshi-incentives/0.1 (+https://github.com/gallantfoxapp/kalshi-incentives)"

Status = Literal["all", "active", "upcoming", "closed", "paid_out"]
IncentiveType = Literal["all", "liquidity", "volume"]


@dataclass(frozen=True)
class IncentiveProgram:
    """One incentive program, parsed from the API response."""

    id: str
    market_ticker: str
    incentive_type: str  # "liquidity" | "volume"
    description: str
    start_date: str
    end_date: str
    period_reward: int | None
    paid_out: bool
    target_size: float | None
    raw: dict[str, Any]

    @property
    def series(self) -> str:
        """Leading ticker segment, e.g. 'KXNBA' from 'KXNBA-25DEC25-LAL'."""
        return self.market_ticker.split("-", 1)[0] if self.market_ticker else ""

    @classmethod
    def from_api(cls, d: dict[str, Any]) -> "IncentiveProgram":
        target = d.get("target_size_fp")
        return cls(
            id=str(d.get("id", "")),
            market_ticker=str(d.get("market_ticker", "")),
            incentive_type=str(d.get("incentive_type", "")),
            description=str(d.get("incentive_description", "")),
            start_date=str(d.get("start_date", "")),
            end_date=str(d.get("end_date", "")),
            period_reward=d.get("period_reward"),
            paid_out=bool(d.get("paid_out", False)),
            target_size=float(target) if target not in (None, "") else None,
            raw=d,
        )


def _get_json(url: str, *, timeout: float) -> dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 (https only)
        return json.load(resp)


def fetch_incentives(
    *,
    status: Status = "active",
    type: IncentiveType = "all",
    description_contains: str | None = None,
    base_url: str = DEFAULT_BASE_URL,
    page_size: int = 1000,
    timeout: float = 15.0,
) -> list[IncentiveProgram]:
    """Fetch all matching incentive programs, following pagination cursors.

    Defaults to currently ``active`` programs of every ``type``. Returns a flat
    list; the endpoint is unauthenticated so no credentials are required.
    """
    programs: list[IncentiveProgram] = []
    cursor: str | None = None

    while True:
        params: dict[str, str] = {"limit": str(page_size)}
        if status != "all":
            params["status"] = status
        if type != "all":
            params["type"] = type
        if description_contains:
            params["incentive_description"] = description_contains
        if cursor:
            params["cursor"] = cursor

        url = f"{base_url}/incentive_programs?{urllib.parse.urlencode(params)}"
        payload = _get_json(url, timeout=timeout)

        for item in payload.get("incentive_programs", []):
            programs.append(IncentiveProgram.from_api(item))

        cursor = payload.get("next_cursor") or None
        if not cursor:
            break

    return programs
