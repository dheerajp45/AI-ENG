# Tests for prices.py, which sits in the same folder.
# Run with: python -m pytest -q
import pytest

import prices


@pytest.fixture
def fake_prices(monkeypatch):
    # Add a test model with a known price to the table.
    # monkeypatch undoes this change after the test ends.
    monkeypatch.setitem(prices.PRICES, "test-model", 2.0)
    return "test-model"


@pytest.mark.parametrize(
    "tokens, expected",
    [
        (0, 0.0),
        (1_000_000, 2.0),
        (500_000, 1.0),
    ],
)
def test_cost_scales_with_tokens(fake_prices, tokens, expected):
    assert prices.cost_in_dollars(fake_prices, tokens) == expected


def test_monthly_bill_adds_up_days(fake_prices):
    # 1,000 tokens a day for 30 days is 30,000 tokens.
    cost = prices.monthly_bill(fake_prices, 1_000, days=30)
    assert cost == pytest.approx(0.06)


def test_unknown_model_raises_error():
    with pytest.raises(ValueError):
        prices.cost_in_dollars("no-such-model", 100)
