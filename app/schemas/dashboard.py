"""Pydantic v2 schemas for dashboard analytics responses."""

from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class SummaryResponse(BaseModel):
    """Overall financial summary for the dashboard."""

    total_income: Decimal
    total_expenses: Decimal
    net_balance: Decimal
    transaction_count: int
    income_count: int
    expense_count: int
    largest_income: Decimal
    largest_expense: Decimal
    avg_transaction: Decimal


class CategoryTotal(BaseModel):
    """Breakdown for a single category within income or expenses."""

    category: str
    total: Decimal
    count: int
    percentage: Decimal


class CategoryBreakdownResponse(BaseModel):
    """Income and expense totals grouped by category."""

    income: list[CategoryTotal]
    expenses: list[CategoryTotal]
    total_income: Decimal
    total_expenses: Decimal


class MonthlyTrend(BaseModel):
    """Aggregated income/expense data for a single calendar month."""

    year: int
    month: int
    month_name: str
    total_income: Decimal
    total_expenses: Decimal
    net: Decimal
    transaction_count: int


class WeeklyTrend(BaseModel):
    """Aggregated income/expense data for a single calendar week."""

    week_start: date
    week_end: date
    total_income: Decimal
    total_expenses: Decimal
    net: Decimal
    transaction_count: int


class RecentTransaction(BaseModel):
    """Lightweight transaction representation for the dashboard feed."""

    id: int
    amount: Decimal
    txn_type: str = Field(..., alias="type")
    category: str
    txn_date: date = Field(..., alias="date")
    description: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class DashboardFilters(BaseModel):
    """Query-parameter dependency for dashboard date-range filtering."""

    date_from: Optional[date] = Field(None, description="Start of date range")
    date_to: Optional[date] = Field(None, description="End of date range")
