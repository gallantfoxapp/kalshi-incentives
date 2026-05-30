import textwrap

import pytest

from kalshi_incentives.analyze import (
    Fill,
    load_fills,
    match_active_incentives,
    series_of,
    summarize,
)
from kalshi_incentives.incentives import IncentiveProgram


def test_series_of():
    assert series_of("KXNBA-25DEC25LALBOS-LAL") == "KXNBA"
    assert series_of("KXBTC") == "KXBTC"
    assert series_of("") == ""


def test_load_fills_with_canonical_headers(tmp_path):
    csv = tmp_path / "fills.csv"
    csv.write_text(
        textwrap.dedent(
            """\
            ticker,count,price,is_taker
            KXNBA-A-LAL,100,0.50,taker
            KXNBA-A-LAL,50,0.40,maker
            KXNFL-B-KC,10,0.60,taker
            """
        )
    )
    fills = load_fills(str(csv))
    assert len(fills) == 3
    assert fills[0] == Fill("KXNBA-A-LAL", 100.0, 0.50, True)
    assert fills[1].is_taker is False


def test_load_fills_with_aliased_headers(tmp_path):
    # Mirrors a Kalshi API-style export: count_fp, yes_price_dollars, market_ticker.
    csv = tmp_path / "fills.csv"
    csv.write_text(
        "market_ticker,count_fp,yes_price_dollars,role\n"
        "KXETH-X-Y,3,0.25,taker\n"
    )
    fills = load_fills(str(csv))
    assert fills[0].ticker == "KXETH-X-Y"
    assert fills[0].count == 3.0
    assert fills[0].price == 0.25


def test_load_fills_missing_required_column(tmp_path):
    csv = tmp_path / "bad.csv"
    csv.write_text("ticker,price\nKXNBA-A,0.5\n")
    with pytest.raises(ValueError, match="count"):
        load_fills(str(csv))


def test_load_fills_defaults_to_taker_when_no_role_column(tmp_path):
    csv = tmp_path / "fills.csv"
    csv.write_text("ticker,count,price\nKXNBA-A,10,0.5\n")
    assert load_fills(str(csv))[0].is_taker is True


def test_summarize_totals_and_split():
    fills = [
        Fill("KXNBA-A", 100, 0.50, True),   # taker: $1.75
        Fill("KXNBA-B", 50, 0.40, False),   # maker: $0.00 (default schedule)
        Fill("KXNFL-C", 100, 0.50, True),   # taker: $1.75
    ]
    s = summarize(fills)
    assert s.fill_count == 3
    assert s.contracts == 250
    assert s.taker_fees == 3.50
    assert s.maker_fees == 0.0
    assert s.total_fees == 3.50


def test_summarize_by_series_sorted_by_fees():
    fills = [
        Fill("KXNBA-A", 100, 0.50, True),
        Fill("KXNFL-C", 200, 0.50, True),
    ]
    s = summarize(fills)
    # KXNFL pays more fees, so it sorts first.
    assert list(s.by_series.keys()) == ["KXNFL", "KXNBA"]
    assert s.by_series["KXNFL"].contracts == 200


def test_effective_rate_handles_empty():
    assert summarize([]).effective_rate == 0.0


def test_match_active_incentives():
    fills = [Fill("KXNBA-A", 10, 0.5, True), Fill("KXNFL-B", 10, 0.5, True)]
    programs = [
        IncentiveProgram.from_api(
            {"market_ticker": "KXNBA-A-LAL", "incentive_type": "liquidity"}
        ),
        IncentiveProgram.from_api(
            {"market_ticker": "KXETH-Z", "incentive_type": "volume"}
        ),
    ]
    matches = match_active_incentives(fills, programs)
    assert set(matches) == {"KXNBA"}  # KXNFL has no program; KXETH wasn't traded
    assert matches["KXNBA"][0].incentive_type == "liquidity"
