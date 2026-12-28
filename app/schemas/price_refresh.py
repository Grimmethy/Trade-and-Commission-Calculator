"""Schema for one price-read result posted by the Chrome-driving agent."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator


class PriceReadResult(BaseModel):
    item: str = Field(min_length=1)
    price: float = Field(ge=0)
    status: Literal["ok", "dead", "renamed", "challenge"]
    new_name: str | None = None
    new_link: str | None = None

    @model_validator(mode="after")
    def renamed_needs_a_new_name_or_link(self):
        if self.status == "renamed" and not (self.new_name or self.new_link):
            raise ValueError("renamed needs new_name or new_link")
        return self
