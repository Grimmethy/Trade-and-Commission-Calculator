from datetime import datetime, timedelta
from decimal import Decimal

from app.room_staleness import room_line_is_stale

NOW = datetime(2026, 12, 4, 12, 0, 0)
PRICE = Decimal("100.00")


def test_price_differs_is_stale():
    assert room_line_is_stale(
        room_unit_price=Decimal("100.00"),
        catalog_price=Decimal("101.00"),
        last_verified_at=NOW,
        now=NOW,
    ) is True


def test_half_percent_price_difference_is_stale():
    # No percent threshold: a 0.5% difference is still stale.
    assert room_line_is_stale(
        room_unit_price=Decimal("100.00"),
        catalog_price=Decimal("100.50"),
        last_verified_at=NOW,
        now=NOW,
    ) is True


def test_verified_31_days_ago_with_equal_price_is_stale():
    assert room_line_is_stale(
        room_unit_price=PRICE,
        catalog_price=PRICE,
        last_verified_at=NOW - timedelta(days=31),
        now=NOW,
    ) is True


def test_verified_29_days_ago_with_equal_price_is_not_stale():
    assert room_line_is_stale(
        room_unit_price=PRICE,
        catalog_price=PRICE,
        last_verified_at=NOW - timedelta(days=29),
        now=NOW,
    ) is False


def test_everything_equal_is_not_stale():
    assert room_line_is_stale(
        room_unit_price=PRICE,
        catalog_price=PRICE,
        last_verified_at=NOW,
        now=NOW,
    ) is False
