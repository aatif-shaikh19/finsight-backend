# FinSight — Backend Architecture & Structure

> This document explains the folder structure, what lives where, why the architecture is designed this way, and how data flows through the system.

---

## Project Structure

```
finsight-backend/
│
├── app/
│   ├── main.py                  ← FastAPI app entry point
│   ├── config.py                ← All settings loaded from .env
│   ├── database.py              ← PostgreSQL engine + session factory
│   │
│   ├── models/                  ← SQLAlchemy ORM models (DB tables)
│   │   ├── __init__.py
│   │   ├── user.py              ← users table
│   │   └── transaction.py       ← transactions table
│   │
│   ├── schemas/                 ← Pydantic schemas (API contract)
│   │   ├── __init__.py
│   │   ├── user.py              ← UserCreate, UserResponse, UserUpdate
│   │   ├── transaction.py       ← TransactionCreate, TransactionResponse
│   │   ├── dashboard.py         ← SummaryResponse, TrendResponse
│   │   └── common.py            ← PaginatedResponse, ErrorResponse
│   │
│   ├── routers/                 ← Route handlers (thin, just HTTP logic)
│   │   ├── __init__.py
│   │   ├── auth.py              ← /auth/register, /auth/login, /auth/me
│   │   ├── users.py             ← /users/ CRUD + role/status management
│   │   ├── transactions.py      ← /transactions/ CRUD + filtering
│   │   └── dashboard.py        ← /dashboard/ analytics endpoints
│   │
│   ├── services/                ← Business logic (pure Python, no HTTP)
│   │   ├── __init__.py
│   │   ├── user_service.py      ← create_user, get_user, update_role...
│   │   ├── transaction_service.py ← create_txn, filter_txns, soft_delete...
│   │   └── dashboard_service.py ← compute_summary, get_trends...
│   │
│   └── core/                    ← Shared infrastructure
│       ├── __init__.py
│       ├── security.py          ← hash_password, verify_password, create_token, decode_token
│       ├── dependencies.py      ← get_db, get_current_user, require_role(...)
│       └── exceptions.py        ← Custom exception classes + handlers
│
├── tests/
│   ├── conftest.py              ← Fixtures: test DB, test client, user tokens
│   ├── test_auth.py
│   ├── test_users.py
│   ├── test_transactions.py
│   └── test_dashboard.py
│
├── alembic/
│   ├── versions/                ← Auto-generated migration files
│   └── env.py                   ← Alembic config (connects to SQLAlchemy models)
│
├── alembic.ini                  ← Alembic settings
├── .env                         ← Secrets (NEVER commit this)
├── .env.example                 ← Template showing what variables are needed
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Architecture Pattern: Layered Architecture

This project uses a 3-layer architecture, which is the standard in production backend systems.

```
Request → Router → Service → Database
          (HTTP)   (Logic)   (Data)
```

### Layer 1: Routers (`app/routers/`)
**What it does:** Handles HTTP concerns only.
- Receives the request
- Validates it (via Pydantic schema)
- Calls the appropriate service function
- Returns the HTTP response

**What it does NOT do:** No business logic, no direct DB queries.

```python
# ✅ Good router — thin, delegates to service
@router.post("/", response_model=TransactionResponse, status_code=201)
async def create_transaction(
    data: TransactionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin"))
):
    return transaction_service.create(db, data, current_user.id)
```

### Layer 2: Services (`app/services/`)
**What it does:** Contains all business logic.
- Database queries live here
- Business rules are enforced here (e.g., can't delete if balance is negative)
- No knowledge of HTTP — just Python functions

```python
# Service function — no FastAPI, no HTTP, pure Python
def create_transaction(db: Session, data: TransactionCreate, created_by: int) -> Transaction:
    txn = Transaction(**data.model_dump(), created_by=created_by)
    db.add(txn)
    db.commit()
    db.refresh(txn)
    return txn
```

### Layer 3: Models (`app/models/`)
**What it does:** Defines the database table structure.
- Each class = one database table
- Each attribute = one column

```python
class Transaction(Base):
    __tablename__ = "transactions"
    id = Column(Integer, primary_key=True)
    amount = Column(Numeric(10, 2), nullable=False)
    type = Column(Enum("income", "expense"), nullable=False)
    ...
```

---

## Why This Separation Matters

**Testability:** You can test service functions without starting a web server.

**Reusability:** The same `dashboard_service.get_summary()` can be called from an API route, a scheduled job, or a CLI script.

**Maintainability:** When a business rule changes, you know exactly which file to edit (the service). You don't hunt through route handlers.

---

## Data Flow Example: Creating a Transaction

```
POST /api/v1/transactions/
  {
    "amount": 5000,
    "type": "income",
    "category": "Salary",
    "date": "2026-04-01",
    "description": "April salary"
  }

1. FastAPI receives the request
2. Pydantic validates: is amount > 0? is type valid? is date parseable?
3. dependencies.py: get_current_user() decodes JWT → User object
4. dependencies.py: require_role("admin") checks user.role → pass or 403
5. Router: calls transaction_service.create(db, data, current_user.id)
6. Service: creates Transaction ORM object, adds to DB session, commits
7. Router: returns TransactionResponse (Pydantic serializes the ORM object)
8. Client receives: HTTP 201 + JSON response
```

---

## Authentication Flow

```
POST /api/v1/auth/login
  { "email": "admin@finsight.io", "password": "secret123" }

1. Router receives request
2. Service: fetch user by email from DB
3. security.py: verify_password("secret123", user.hashed_password)
4. If match: security.py: create_jwt({"sub": str(user.id), "role": user.role})
5. Return: { "access_token": "eyJ...", "token_type": "bearer" }

-- On subsequent requests --
Authorization: Bearer eyJ...

1. dependencies.py: get_current_user() reads the Authorization header
2. security.py: decode_token() → { "sub": "5", "role": "analyst" }
3. User object fetched from DB by ID
4. Route handler proceeds with current_user available
```

---

## Role Dependency System

All access control is handled through FastAPI dependencies. This keeps route handlers clean.

```python
# core/dependencies.py
def require_role(*allowed_roles: str):
    def dependency(current_user: User = Depends(get_current_user)):
        if current_user.role not in allowed_roles:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return current_user
    return dependency

# Usage in routes:
Depends(require_role("admin"))              # admin only
Depends(require_role("analyst", "admin"))   # analyst or admin
Depends(get_current_user)                   # any logged-in user
```

---

## Schemas vs Models

This is a common source of confusion. Here's the distinction:

| | Models (`app/models/`) | Schemas (`app/schemas/`) |
|--|----------------------|------------------------|
| Purpose | Define DB table | Define API shape |
| Library | SQLAlchemy | Pydantic |
| Used for | DB read/write | Request validation + response serialization |
| Example | `class User(Base)` | `class UserResponse(BaseModel)` |

**Why both?** The DB model often has fields you never want to expose in the API (e.g., `hashed_password`). Schemas let you control exactly what the API receives and returns.

---

## Soft Delete Pattern

Transactions are never hard-deleted. Instead:

```python
class Transaction(Base):
    is_deleted = Column(Boolean, default=False)
    deleted_at = Column(DateTime, nullable=True)

# "Deleting" a record:
txn.is_deleted = True
txn.deleted_at = datetime.utcnow()

# All queries automatically exclude deleted records:
db.query(Transaction).filter(Transaction.is_deleted == False)
```

**Why?** Financial data has audit requirements. In real systems, you never permanently delete financial records.

---

## Dashboard Analytics Architecture

The dashboard service computes aggregations using SQLAlchemy's `func` module which translates to efficient SQL:

```python
from sqlalchemy import func

# Translates to: SELECT SUM(amount) FROM transactions WHERE type='income'
total_income = db.query(func.sum(Transaction.amount)).filter(
    Transaction.type == "income",
    Transaction.is_deleted == False
).scalar()

# Category breakdown: SELECT category, SUM(amount) FROM transactions GROUP BY category
category_totals = db.query(
    Transaction.category,
    func.sum(Transaction.amount)
).group_by(Transaction.category).all()
```

This is directly valuable for Data Analyst roles — these are the same aggregation patterns used in pandas and SQL analytics.

---

## Error Response Standard

All errors in this API follow one consistent format:

```json
{
  "detail": "Transaction with id 99 not found",
  "status": "error",
  "code": 404
}
```

This is enforced via custom exception handlers in `core/exceptions.py`.

---

## Environment Configuration

All config lives in `.env`. Never in code.

```
# .env (never commit)
DATABASE_URL=postgresql://postgres:password@localhost:5432/finsight_db
JWT_SECRET_KEY=<generate with: openssl rand -hex 32>
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=1440
APP_ENV=development
```

```python
# config.py reads these:
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: str
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 1440

    class Config:
        env_file = ".env"

settings = Settings()
```

---

## API Versioning

All routes are prefixed with `/api/v1/`. This means if you ever need to make breaking changes, you create `/api/v2/` endpoints while keeping v1 working for existing clients.

```python
# main.py
app.include_router(auth_router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(users_router, prefix="/api/v1/users", tags=["Users"])
app.include_router(transactions_router, prefix="/api/v1/transactions", tags=["Transactions"])
app.include_router(dashboard_router, prefix="/api/v1/dashboard", tags=["Dashboard"])
```

---

## Complete Endpoint Reference

### Authentication
```
POST   /api/v1/auth/register          Create new user account
POST   /api/v1/auth/login             Login, receive JWT token
GET    /api/v1/auth/me                Get current user's profile
```

### Users (Admin only for write operations)
```
GET    /api/v1/users/                 List all users [Admin]
GET    /api/v1/users/{id}             Get user by ID [Admin]
PUT    /api/v1/users/{id}             Update user details [Admin]
PATCH  /api/v1/users/{id}/role        Change user's role [Admin]
PATCH  /api/v1/users/{id}/status      Activate or deactivate user [Admin]
DELETE /api/v1/users/{id}             Delete user [Admin]
```

### Transactions
```
POST   /api/v1/transactions/          Create transaction [Admin]
GET    /api/v1/transactions/          List transactions with filters [All]
GET    /api/v1/transactions/{id}      Get single transaction [All]
PUT    /api/v1/transactions/{id}      Update transaction [Admin]
DELETE /api/v1/transactions/{id}      Soft delete transaction [Admin]
```

Query params for GET /transactions/:
- `type` — income | expense
- `category` — string
- `date_from` — ISO date
- `date_to` — ISO date
- `min_amount` — float
- `max_amount` — float
- `page` — integer (default: 1)
- `page_size` — integer (default: 20, max: 100)
- `search` — text search in description

### Dashboard (Analyst + Admin)
```
GET    /api/v1/dashboard/summary      Total income, expenses, net balance
GET    /api/v1/dashboard/by-category  Category-wise totals
GET    /api/v1/dashboard/trends       Monthly income vs expense trends
GET    /api/v1/dashboard/weekly       Last N weeks breakdown
GET    /api/v1/dashboard/recent       Most recent N transactions
```

Query params for dashboard endpoints:
- `date_from` / `date_to` — filter by date range
- `limit` — for recent activity (default: 10)
