"""Pydantic v2 schemas for transaction requests, responses, and filtering."""

from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class TransactionBase(BaseModel):
    """Base fields shared across transaction schemas."""

    amount: Decimal = Field(..., gt=0, description="Transaction amount, must be positive")
    txn_type: str = Field(..., alias="type", description="Transaction type: income or expense")
    category: str = Field(..., min_length=1, max_length=100, description="Transaction category")
    txn_date: date = Field(..., alias="date", description="Date of the transaction")
    description: Optional[str] = Field(None, max_length=500, description="Optional note")

    model_config = ConfigDict(populate_by_name=True)


    @field_validator("txn_type")
    @classmethod
    def type_must_be_valid(cls, v: str) -> str:
        v = v.strip().lower()
        if v not in {"income", "expense"}:
            raise ValueError("Type must be 'income' or 'expense'")
        return v


class TransactionCreate(TransactionBase):
    """Payload for creating a new transaction."""


class TransactionUpdate(BaseModel):
    """Payload for partially updating a transaction. All fields optional."""

    amount: Optional[Decimal] = Field(None, gt=0, description="Updated amount")
    txn_type: Optional[str] = Field(None, alias="type", description="Updated type: income or expense")
    category: Optional[str] = Field(None, min_length=1, max_length=100)
    txn_date: Optional[date] = Field(None, alias="date", description="Updated date")
    description: Optional[str] = Field(None, max_length=500)

    model_config = ConfigDict(populate_by_name=True)

    @field_validator("txn_type")
    @classmethod
    def type_must_be_valid(cls, v: str | None) -> str | None:
        if v is None:
            return v
        v = v.strip().lower()
        if v not in {"income", "expense"}:
            raise ValueError("Type must be 'income' or 'expense'")
        return v


class TransactionResponse(TransactionBase):
    """Public representation of a transaction returned by the API."""

    id: int
    amount: Decimal
    created_by: int
    is_deleted: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

class TransactionFilter(BaseModel):
    """Query-parameter dependency for filtering / searching transactions."""

    txn_type: Optional[str] = Field(None, alias="type", description="Filter by type: income or expense")
    category: Optional[str] = Field(None, description="Filter by category name")
    date_from: Optional[date] = Field(None, description="Start of date range")
    date_to: Optional[date] = Field(None, description="End of date range")
    min_amount: Optional[Decimal] = Field(None, gt=0, description="Minimum amount")
    max_amount: Optional[Decimal] = Field(None, gt=0, description="Maximum amount")
    search: Optional[str] = Field(
        None, max_length=100, description="Search in transaction description"
    )
    page: int = Field(1, ge=1, description="Page number")
    page_size: int = Field(20, ge=1, le=100, description="Items per page")

    @field_validator("txn_type")
    @classmethod
    def type_must_be_valid(cls, v: str | None) -> str | None:
        if v is None:
            return v
        v = v.strip().lower()
        if v not in {"income", "expense"}:
            raise ValueError("Type must be 'income' or 'expense'")
        return v

    @model_validator(mode="after")
    def validate_ranges(self) -> "TransactionFilter":
        if self.min_amount is not None and self.max_amount is not None:
            if self.max_amount < self.min_amount:
                raise ValueError("max_amount must be >= min_amount")
        if self.date_from is not None and self.date_to is not None:
            if self.date_to < self.date_from:
                raise ValueError("date_to must be >= date_from")
        return self
