"""
Seed the FinSight database with demo users and transactions.

This script is fully idempotent — running it twice will not create duplicates.
"""

import logging
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import date
from decimal import Decimal

from app.core.security import hash_password
from app.database import Base, SessionLocal, engine
from app.models.transaction import Transaction
from app.models.user import User

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------

USERS = [
    {
        "name": "Alex Johnson",
        "email": "admin@finsight.io",
        "password": "Admin@123",
        "role": "admin",
    },
    {
        "name": "Sam Patel",
        "email": "analyst@finsight.io",
        "password": "Analyst@123",
        "role": "analyst",
    },
    {
        "name": "Chris Lee",
        "email": "viewer@finsight.io",
        "password": "Viewer@123",
        "role": "viewer",
    },
]

TRANSACTIONS = [
    # April 2026
    {"amount": Decimal("85000.00"), "type": "income", "category": "Salary", "date": date(2026, 4, 1), "description": "April salary credit"},
    {"amount": Decimal("12000.00"), "type": "income", "category": "Freelance", "date": date(2026, 4, 5), "description": "UI design project payment"},
    {"amount": Decimal("18500.00"), "type": "expense", "category": "Rent", "date": date(2026, 4, 2), "description": "Monthly office rent"},
    {"amount": Decimal("3200.00"), "type": "expense", "category": "Utilities", "date": date(2026, 4, 3), "description": "Electricity and internet"},
    {"amount": Decimal("6800.00"), "type": "expense", "category": "Groceries", "date": date(2026, 4, 7), "description": "Weekly grocery run"},
    # March 2026
    {"amount": Decimal("85000.00"), "type": "income", "category": "Salary", "date": date(2026, 3, 1), "description": "March salary credit"},
    {"amount": Decimal("5000.00"), "type": "income", "category": "Investments", "date": date(2026, 3, 15), "description": "Mutual fund dividend"},
    {"amount": Decimal("18500.00"), "type": "expense", "category": "Rent", "date": date(2026, 3, 2), "description": "Monthly office rent"},
    {"amount": Decimal("4500.00"), "type": "expense", "category": "Transport", "date": date(2026, 3, 10), "description": "Cab and fuel expenses"},
    {"amount": Decimal("2800.00"), "type": "expense", "category": "Entertainment", "date": date(2026, 3, 20), "description": "Team dinner"},
    # February 2026
    {"amount": Decimal("85000.00"), "type": "income", "category": "Salary", "date": date(2026, 2, 1), "description": "February salary credit"},
    {"amount": Decimal("9500.00"), "type": "income", "category": "Freelance", "date": date(2026, 2, 12), "description": "Data dashboard project"},
    {"amount": Decimal("18500.00"), "type": "expense", "category": "Rent", "date": date(2026, 2, 2), "description": "Monthly office rent"},
    {"amount": Decimal("7200.00"), "type": "expense", "category": "Groceries", "date": date(2026, 2, 8), "description": "Grocery and household supplies"},
    {"amount": Decimal("1500.00"), "type": "expense", "category": "Utilities", "date": date(2026, 2, 5), "description": "Water and electricity"},
    # January 2026
    {"amount": Decimal("85000.00"), "type": "income", "category": "Salary", "date": date(2026, 1, 1), "description": "January salary credit"},
    {"amount": Decimal("15000.00"), "type": "income", "category": "Investments", "date": date(2026, 1, 20), "description": "Stock portfolio return"},
    {"amount": Decimal("18500.00"), "type": "expense", "category": "Rent", "date": date(2026, 1, 2), "description": "Monthly office rent"},
    {"amount": Decimal("5500.00"), "type": "expense", "category": "Transport", "date": date(2026, 1, 15), "description": "Monthly commute pass + cab"},
    {"amount": Decimal("3100.00"), "type": "expense", "category": "Entertainment", "date": date(2026, 1, 25), "description": "Streaming subscriptions and events"},
]


# ---------------------------------------------------------------------------
# Seed logic
# ---------------------------------------------------------------------------

def seed():
    db = SessionLocal()
    try:
        # --- Users ---
        created_users = 0
        admin_user = None
        for u in USERS:
            existing = db.query(User).filter(User.email == u["email"]).first()
            if existing:
                logger.info(f"User already exists: {u['email']} — skipped")
                if u["role"] == "admin":
                    admin_user = existing
                continue

            user = User(
                name=u["name"],
                email=u["email"],
                hashed_password=hash_password(u["password"]),
                role=u["role"],
                is_active=True,
            )
            db.add(user)
            db.flush()
            logger.info(f"Created user: {u['name']} ({u['email']}) — role: {u['role']}")
            if u["role"] == "admin":
                admin_user = user
            created_users += 1

        # --- Transactions ---
        txn_count = db.query(Transaction).count()
        created_txns = 0
        if txn_count > 0:
            logger.info(f"Transactions table already has {txn_count} records — skipping seed")
        else:
            if admin_user is None:
                logger.error("Admin user not found — cannot create transactions")
                return

            for t in TRANSACTIONS:
                txn = Transaction(
                    amount=t["amount"],
                    type=t["type"],
                    category=t["category"],
                    date=t["date"],
                    description=t["description"],
                    created_by=admin_user.id,
                )
                db.add(txn)
                created_txns += 1

        db.commit()
        logger.info(
            f"✅ Seed complete. "
            f"{created_users} user(s) created, {created_txns} transaction(s) created."
        )

    except Exception as e:
        db.rollback()
        logger.error(f"Seed failed: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    seed()
