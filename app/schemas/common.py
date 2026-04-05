"""Shared / generic Pydantic v2 schemas used across the API."""

from __future__ import annotations

import math
from typing import Generic, TypeVar

from pydantic import BaseModel, Field, computed_field

T = TypeVar("T")


class PaginatedResponse(BaseModel, Generic[T]):
    """Generic wrapper for paginated list endpoints."""

    items: list[T] = Field(..., description="Page of results")
    total: int = Field(..., description="Total number of matching records")
    page: int = Field(..., description="Current page number (1-based)")
    page_size: int = Field(..., description="Number of items per page")

    @computed_field(description="Total number of pages")
    @property
    def total_pages(self) -> int:
        return math.ceil(self.total / self.page_size) if self.page_size else 0


class MessageResponse(BaseModel):
    """Simple status message returned by mutation endpoints."""

    message: str = Field(..., description="Human-readable status message")
    status: str = "success"
