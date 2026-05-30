import math

import pytest

from kalshi_incentives.fees import FeeSchedule, roundup_to_cent, trade_fee


def test_roundup_absorbs_float_error():
    # 0.07 * 100 * 0.5 * 0.5 == 1.7500000000000002 in binary float; must stay 1.75.
    assert roundup_to_cent(0.07 * 100 * 0.5 * 0.5) == 1.75


def test_roundup_rounds_up():
    assert roundup_to_cent(0.0001) == 0.01
    assert roundup_to_cent(1.001) == 1.01
    assert roundup_to_cent(0.0) == 0.0


def test_taker_fee_at_max_is_quarter_point_seventy_five():
    # The fee curve peaks at price 0.50. 100 contracts -> $1.75.
    assert trade_fee(100, 0.50) == 1.75


def test_single_contract_rounds_up_to_two_cents():
    # 0.07 * 1 * 0.5 * 0.5 = 0.0175 -> rounds up to $0.02.
    assert trade_fee(1, 0.50) == 0.02


def test_fee_is_symmetric_around_half():
    assert trade_fee(100, 0.30) == trade_fee(100, 0.70)


def test_maker_fee_is_zero_by_default():
    assert trade_fee(100, 0.50, is_taker=False) == 0.0


def test_maker_fee_with_series_override():
    sched = FeeSchedule(maker_overrides={"KXNFL": 0.0175})
    # 0.0175 * 100 * 0.5 * 0.5 = 0.4375 -> $0.44.
    assert trade_fee(100, 0.50, is_taker=False, schedule=sched, series="KXNFL") == 0.44
    # A series without an override still pays no maker fee.
    assert trade_fee(100, 0.50, is_taker=False, schedule=sched, series="KXNBA") == 0.0


def test_taker_series_override():
    sched = FeeSchedule(taker_overrides={"KXLOW": 0.035})
    assert trade_fee(100, 0.50, schedule=sched, series="KXLOW") == 0.88  # 0.875 -> 0.88


@pytest.mark.parametrize("price", [0.0, 1.0, -0.1, 1.5])
def test_invalid_price_raises(price):
    with pytest.raises(ValueError):
        trade_fee(10, price)


def test_negative_count_raises():
    with pytest.raises(ValueError):
        trade_fee(-1, 0.5)


def test_fee_never_below_raw_value():
    # Rounding is always up, so the charged fee is >= the unceiled amount.
    for price in (0.05, 0.23, 0.5, 0.91):
        raw = 0.07 * 7 * price * (1 - price)
        assert trade_fee(7, price) >= math.floor(raw * 100) / 100
