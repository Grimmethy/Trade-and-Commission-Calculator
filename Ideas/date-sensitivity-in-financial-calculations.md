# Date sensitivity in financial calculations

## Raw text (verbatim from brain dump)

If the trade-calculator uses any date-based logic for position sizing, P&L calculation, or regime detection, ensure date parsing accounts for timezone and market close conventions. A mismatch between exchange timezone and local timezone could cause off-by-one-day errors in regime classification or signal timing.

## Status

Conditional; not applicable to trade-calculator as of 2026-12-25.

The entry applies only if the trade-calculator contains date-based logic for position sizing, P&L calculation, or regime detection. The read-only review found no such logic.

## Grep results (read-only pass)

- `timezone` in repo: no matches.
- `regime` in repo: no matches.
- `new Date` in `app/static`: no matches.
- `datetime` in repo: 20 hits, all SQLite `datetime('now')` timestamps at `app/db.py:27-28`, `app/catalog.py:83,87`, `app/commissions.py:104`. These store UTC timestamps and feed no calculation.
- `app/rooms.py:131` (`set_cash`, `touch_updated_at=True`): a timestamp write, not a calculation.
- `market` in repo: one hit, a docstring at `app/pricing.py:26` for an asking-price floor, not date logic.

## Reopen trigger

Revisit this entry if any module adds date-based position sizing, P&L, or regime logic.

## Open question

Keep this note as a backlog item in `Ideas/`, or close the entry. This is a human decision.
