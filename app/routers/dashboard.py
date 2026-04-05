"""Dashboard routes — analytics endpoints for analysts and admins."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.dependencies import get_db, require_role
from app.models.user import User
from app.schemas.dashboard import (
    CategoryBreakdownResponse,
    DashboardFilters,
    MonthlyTrend,
    RecentTransaction,
    SummaryResponse,
    WeeklyTrend,
)
from app.services import dashboard_service

router = APIRouter(tags=["Dashboard"])


@router.get("/summary", response_model=SummaryResponse)
async def summary(
    filters: DashboardFilters = Depends(),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("analyst", "admin")),
):
    """Financial summary — total income, expenses, net balance, and key metrics. Analyst and Admin only."""
    result = dashboard_service.get_summary(db, filters.date_from, filters.date_to)
    return SummaryResponse(**result)


@router.get("/by-category", response_model=CategoryBreakdownResponse)
async def category_breakdown(
    filters: DashboardFilters = Depends(),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("analyst", "admin")),
):
    """Income and expense breakdown by category with percentages. Analyst and Admin only."""
    result = dashboard_service.get_category_breakdown(db, filters.date_from, filters.date_to)
    return CategoryBreakdownResponse(**result)


@router.get("/trends", response_model=list[MonthlyTrend])
async def monthly_trends(
    months: int = Query(12, ge=1, le=24, description="Number of months to look back"),
    filters: DashboardFilters = Depends(),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("analyst", "admin")),
):
    """Monthly income vs expense trends. Analyst and Admin only."""
    return dashboard_service.get_monthly_trends(db, months)


@router.get("/weekly", response_model=list[WeeklyTrend])
async def weekly_trends(
    weeks: int = Query(8, ge=1, le=52, description="Number of weeks to look back"),
    filters: DashboardFilters = Depends(),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("analyst", "admin")),
):
    """Weekly income vs expense breakdown. Analyst and Admin only."""
    return dashboard_service.get_weekly_trends(db, weeks)


@router.get("/recent", response_model=list[RecentTransaction])
async def recent_transactions(
    limit: int = Query(10, ge=1, le=50, description="Number of recent transactions"),
    filters: DashboardFilters = Depends(),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("analyst", "admin")),
):
    """Most recent transactions. Analyst and Admin only."""
    return dashboard_service.get_recent_transactions(db, limit, filters.date_from, filters.date_to)
