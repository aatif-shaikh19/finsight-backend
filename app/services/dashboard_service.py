"""
Dashboard service layer — analytics and aggregation queries.

All queries automatically exclude soft-deleted transactions.
Monetary values default to ``Decimal("0")`` when no data is found.
"""

import calendar
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import case, extract, func
from sqlalchemy.orm import Session

from app.models.transaction import Transaction


# --------------------------------------------------------------------------- #
# Helper
# --------------------------------------------------------------------------- #

def _apply_date_filters(query, date_from=None, date_to=None):
    """Conditionally narrow a query to a date range."""
    if date_from:
        query = query.filter(Transaction.date >= date_from)
    if date_to:
        query = query.filter(Transaction.date <= date_to)
    return query


# --------------------------------------------------------------------------- #
# Summary
# --------------------------------------------------------------------------- #

def get_summary(db: Session, date_from=None, date_to=None) -> dict:
    """Return an overall financial summary (single-row aggregation)."""
    query = db.query(Transaction).filter(Transaction.is_deleted == False)
    query = _apply_date_filters(query, date_from, date_to)

    result = query.with_entities(
        func.sum(case((Transaction.type == "income", Transaction.amount), else_=0)).label("total_income"),
        func.sum(case((Transaction.type == "expense", Transaction.amount), else_=0)).label("total_expenses"),
        func.count(Transaction.id).label("transaction_count"),
        func.sum(case((Transaction.type == "income", 1), else_=0)).label("income_count"),
        func.sum(case((Transaction.type == "expense", 1), else_=0)).label("expense_count"),
        func.max(case((Transaction.type == "income", Transaction.amount), else_=None)).label("largest_income"),
        func.max(case((Transaction.type == "expense", Transaction.amount), else_=None)).label("largest_expense"),
        func.avg(Transaction.amount).label("avg_transaction"),
    ).first()

    return {
        "total_income": Decimal(str(result.total_income or 0)),
        "total_expenses": Decimal(str(result.total_expenses or 0)),
        "net_balance": Decimal(str((result.total_income or 0) - (result.total_expenses or 0))),
        "transaction_count": result.transaction_count or 0,
        "income_count": result.income_count or 0,
        "expense_count": result.expense_count or 0,
        "largest_income": Decimal(str(result.largest_income or 0)),
        "largest_expense": Decimal(str(result.largest_expense or 0)),
        "avg_transaction": Decimal(str(round(result.avg_transaction or 0, 2))),
    }


# --------------------------------------------------------------------------- #
# Category breakdown
# --------------------------------------------------------------------------- #

def get_category_breakdown(db: Session, date_from=None, date_to=None) -> dict:
    """Return income and expense totals grouped by category."""

    def _category_query(txn_type: str):
        q = (
            db.query(
                Transaction.category,
                func.sum(Transaction.amount).label("total"),
                func.count(Transaction.id).label("count"),
            )
            .filter(Transaction.is_deleted == False, Transaction.type == txn_type)
        )
        q = _apply_date_filters(q, date_from, date_to)
        return q.group_by(Transaction.category).order_by(func.sum(Transaction.amount).desc()).all()

    income_rows = _category_query("income")
    expense_rows = _category_query("expense")

    income_total = sum(row.total for row in income_rows) or Decimal("1")
    expense_total = sum(row.total for row in expense_rows) or Decimal("1")

    income_list = [
        {
            "category": row.category,
            "total": Decimal(str(row.total)),
            "count": row.count,
            "percentage": round(Decimal(str(row.total)) / income_total * 100, 2),
        }
        for row in income_rows
    ]

    expenses_list = [
        {
            "category": row.category,
            "total": Decimal(str(row.total)),
            "count": row.count,
            "percentage": round(Decimal(str(row.total)) / expense_total * 100, 2),
        }
        for row in expense_rows
    ]

    return {
        "income": income_list,
        "expenses": expenses_list,
        "total_income": income_total if income_total != Decimal("1") else Decimal("0"),
        "total_expenses": expense_total if expense_total != Decimal("1") else Decimal("0"),
    }


# --------------------------------------------------------------------------- #
# Monthly trends
# --------------------------------------------------------------------------- #

def get_monthly_trends(db: Session, months: int = 12) -> list[dict]:
    """Return monthly income/expense aggregations for the last *months* months."""
    today = date.today()
    cutoff_year = today.year
    cutoff_month = today.month - months
    while cutoff_month <= 0:
        cutoff_month += 12
        cutoff_year -= 1
    cutoff = date(cutoff_year, cutoff_month, 1)

    rows = (
        db.query(
            extract("year", Transaction.date).label("year"),
            extract("month", Transaction.date).label("month"),
            func.sum(case((Transaction.type == "income", Transaction.amount), else_=0)).label("total_income"),
            func.sum(case((Transaction.type == "expense", Transaction.amount), else_=0)).label("total_expenses"),
            func.count(Transaction.id).label("transaction_count"),
        )
        .filter(Transaction.is_deleted == False, Transaction.date >= cutoff)
        .group_by(extract("year", Transaction.date), extract("month", Transaction.date))
        .order_by(extract("year", Transaction.date), extract("month", Transaction.date))
        .all()
    )

    return [
        {
            "year": int(row.year),
            "month": int(row.month),
            "month_name": calendar.month_name[int(row.month)],
            "total_income": Decimal(str(row.total_income or 0)),
            "total_expenses": Decimal(str(row.total_expenses or 0)),
            "net": Decimal(str((row.total_income or 0) - (row.total_expenses or 0))),
            "transaction_count": row.transaction_count,
        }
        for row in rows
    ]


# --------------------------------------------------------------------------- #
# Weekly trends
# --------------------------------------------------------------------------- #

def get_weekly_trends(db: Session, weeks: int = 8) -> list[dict]:
    """Return weekly income/expense aggregations for the last *weeks* weeks."""
    cutoff = date.today() - timedelta(weeks=weeks)

    transactions = (
        db.query(Transaction)
        .filter(Transaction.is_deleted == False, Transaction.date >= cutoff)
        .order_by(Transaction.date)
        .all()
    )

    weekly: dict[date, dict] = {}
    for txn in transactions:
        week_start = txn.date - timedelta(days=txn.date.weekday())
        week_end = week_start + timedelta(days=6)
        if week_start not in weekly:
            weekly[week_start] = {
                "week_start": week_start,
                "week_end": week_end,
                "total_income": Decimal("0"),
                "total_expenses": Decimal("0"),
                "transaction_count": 0,
            }
        if txn.type == "income":
            weekly[week_start]["total_income"] += txn.amount
        else:
            weekly[week_start]["total_expenses"] += txn.amount
        weekly[week_start]["transaction_count"] += 1

    result = []
    for ws in sorted(weekly):
        entry = weekly[ws]
        entry["net"] = entry["total_income"] - entry["total_expenses"]
        result.append(entry)

    return result


# --------------------------------------------------------------------------- #
# Recent transactions
# --------------------------------------------------------------------------- #

def get_recent_transactions(
    db: Session, limit: int = 10, date_from=None, date_to=None
) -> list:
    """Return the most recent transactions (ordered by created_at DESC)."""
    query = db.query(Transaction).filter(Transaction.is_deleted == False)
    query = _apply_date_filters(query, date_from, date_to)
    return query.order_by(Transaction.created_at.desc()).limit(limit).all()
