"""
Shared pytest fixtures for the FinSight test suite.

Uses an in-memory SQLite database so every test starts with a clean slate
and no external database is needed.
"""

from datetime import date
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.limiter import limiter
from app.core.security import create_access_token, hash_password
from app.core.dependencies import get_db
from app.database import Base
from app.main import app
from app.models.transaction import Transaction
from app.models.user import User

# Disable rate limiting during tests
limiter.enabled = False


# ---------------------------------------------------------------------------
# Test database setup — in-memory SQLite with StaticPool
# ---------------------------------------------------------------------------
engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


# ---------------------------------------------------------------------------
# Core fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(scope="function")
def db():
    """Yield a fresh database session; tables are created before and dropped after each test."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db):
    """Yield a TestClient wired to the test database session."""

    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# User fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def admin_user(db):
    """Create and return an admin user directly in the test DB."""
    user = User(
        name="Admin User",
        email="admin@test.com",
        hashed_password=hash_password("Admin@123"),
        role="admin",
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def analyst_user(db):
    """Create and return an analyst user directly in the test DB."""
    user = User(
        name="Analyst User",
        email="analyst@test.com",
        hashed_password=hash_password("Analyst@123"),
        role="analyst",
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def viewer_user(db):
    """Create and return a viewer user directly in the test DB."""
    user = User(
        name="Viewer User",
        email="viewer@test.com",
        hashed_password=hash_password("Viewer@123"),
        role="viewer",
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


# ---------------------------------------------------------------------------
# Token fixtures — generate directly (no API call, no rate-limit risk)
# ---------------------------------------------------------------------------

@pytest.fixture
def admin_token(admin_user):
    """Return a JWT for the admin user."""
    return create_access_token({"sub": str(admin_user.id), "role": admin_user.role})


@pytest.fixture
def analyst_token(analyst_user):
    """Return a JWT for the analyst user."""
    return create_access_token({"sub": str(analyst_user.id), "role": analyst_user.role})


@pytest.fixture
def viewer_token(viewer_user):
    """Return a JWT for the viewer user."""
    return create_access_token({"sub": str(viewer_user.id), "role": viewer_user.role})


# ---------------------------------------------------------------------------
# Transaction fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def sample_transaction(db, admin_user):
    """Create and return a sample income transaction in the test DB."""
    txn = Transaction(
        amount=Decimal("1500.00"),
        type="income",
        category="Salary",
        date=date(2026, 4, 1),
        description="Test transaction",
        created_by=admin_user.id,
    )
    db.add(txn)
    db.commit()
    db.refresh(txn)
    return txn
