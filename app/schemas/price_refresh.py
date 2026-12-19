"""Pydantic schemas for the private price-refresh API.

The Chrome-driving agent posts price-read results here; we validate strictly so
a malformed payload never reaches storage. Unknown fields are rejected (P-8):
the agent sends exactly what the schema describes and nothing else.
"""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


class PriceReadResult(BaseModel):
    """One item from a price-read pass.

    `status` is one of the four values the agent can produce. `new_name` and
    `new_link` are only set when status is "renamed" (the catalog entry has
    moved) or "challenge" (the price needs human review).
    """

    item: str = Field(..., min_length=1, description="Catalog item name as read from the page")
    price: float = Field(..., gt=0, description="Price read from the page, in GBP")
    status: Literal["ok", "dead", "renamed", "challenge"]
    new_name: Optional[str] = Field(None, min_length=1, description="New name if status == 'renamed'")
    new_link: Optional[str] = Field(None, description="New catalog URL if status == 'renamed'")

    model_config = {"extra": "forbid"}


class PriceReadBatch(BaseModel):
    """Envelope the agent posts: a list of results, one per catalog row."""

    results: list[PriceReadResult] = Field(..., min_length=1)
