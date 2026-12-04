"""Pure room-line staleness check.

This module is pure: it reads no clock and performs no I/O. The caller
supplies ``now`` explicitly.
"""
from datetime import timedelta

STALE_AFTER_DAYS = 30


def room_line_is_stale(room_unit_price, catalog_price, last_verified_at, now):
    """Return True if the room line is stale.

    Stale when the room line's unit price differs from the catalog price
    (exact inequality, no tolerance), or when ``now`` is more than
    STALE_AFTER_DAYS days after ``last_verified_at``.
    """
    if room_unit_price != catalog_price:
        return True
    return (now - last_verified_at) > timedelta(days=STALE_AFTER_DAYS)
