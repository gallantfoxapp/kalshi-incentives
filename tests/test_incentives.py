from kalshi_incentives.incentives import IncentiveProgram


SAMPLE = {
    "id": "prog_123",
    "market_ticker": "KXNBA-25DEC25LALBOS-LAL",
    "incentive_type": "liquidity",
    "incentive_description": "Rest size near the touch.",
    "start_date": "2025-12-01T00:00:00Z",
    "end_date": "2025-12-31T23:59:59Z",
    "period_reward": 1000000,
    "paid_out": False,
    "discount_factor_bps": None,
    "target_size_fp": "10.00",
}


def test_from_api_parses_fields():
    p = IncentiveProgram.from_api(SAMPLE)
    assert p.id == "prog_123"
    assert p.market_ticker == "KXNBA-25DEC25LALBOS-LAL"
    assert p.incentive_type == "liquidity"
    assert p.description == "Rest size near the touch."
    assert p.period_reward == 1000000
    assert p.paid_out is False
    assert p.target_size == 10.0


def test_series_property():
    assert IncentiveProgram.from_api(SAMPLE).series == "KXNBA"


def test_missing_target_size_is_none():
    data = {**SAMPLE}
    del data["target_size_fp"]
    assert IncentiveProgram.from_api(data).target_size is None


def test_empty_target_size_is_none():
    p = IncentiveProgram.from_api({**SAMPLE, "target_size_fp": ""})
    assert p.target_size is None


def test_raw_is_preserved():
    p = IncentiveProgram.from_api(SAMPLE)
    assert p.raw["discount_factor_bps"] is None
