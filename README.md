# FinSight Backend

> A role-based financial management and analytics REST API built with FastAPI.

## What This Is

FinSight is a backend I built to learn how production FastAPI projects are 
actually structured — JWT auth, layered architecture, role-based access, 
soft deletes, rate limiting, the full stack. The use case is a finance 
dashboard where different users get different access: admins manage records, 
analysts run reports, viewers just browse.

## Features

- **JWT authentication** with HTTPBearer and per-endpoint rate limiting
- **Role-Based Access Control** — Admin, Analyst, Viewer with granular permissions
- **Transaction management** — full CRUD with filtering (type, category, date/amount ranges), search, and pagination
- **Dashboard analytics** — income/expense summaries, category breakdowns, monthly and weekly trends, recent activity feed
- **Soft delete** — financial records are never hard-deleted; marked as deleted for audit compliance
- **Global error handling** — consistent JSON error format (`detail`, `status`, `code`) across all endpoints
- **Full test suite** — 33 integration tests covering auth, transactions, dashboard, and RBAC
- **Auto-generated docs** — interactive Swagger UI at `/docs`

## Tech Stack

| Layer       | Technology                           |
|-------------|--------------------------------------|
| Language    | Python 3.11+                         |
| Framework   | FastAPI                              |
| Database    | PostgreSQL                           |
| ORM         | SQLAlchemy 2.0                       |
| Migrations  | Alembic                              |
| Auth        | JWT (python-jose + passlib/bcrypt)   |
| Validation  | Pydantic v2                          |
| Rate Limit  | SlowAPI                              |
| Testing     | pytest + TestClient                  |

## Quick Start

### Prerequisites

- Python 3.11+
- PostgreSQL 15+

### Setup

```bash
# 1. Clone the repo
git clone https://github.com/aatif-shaikh19/finsight-backend.git
cd finsight-backend

# 2. Create and activate virtual environment
python -m venv venv
source venv/bin/activate      # Mac/Linux
venv\Scripts\activate         # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create .env from template
cp .env.example .env
# Edit .env with your PostgreSQL credentials and a JWT secret

# 5. Run database migrations
alembic upgrade head

# 6. Seed demo data (optional)
python scripts/seed.py

# 7. Start the dev server
uvicorn app.main:app --reload
```

The API will be live at `http://localhost:8000`. Visit `/docs` for the interactive Swagger UI.

## Demo Credentials

After running the seed script, you can log in with:

| Role    | Email                 | Password    |
|---------|-----------------------|-------------|
| Admin   | admin@finsight.io     | Admin@123   |
| Analyst | analyst@finsight.io   | Analyst@123 |
| Viewer  | viewer@finsight.io    | Viewer@123  |

## API Endpoints

### Auth
| Method | Endpoint               | Access  | Description          |
|--------|------------------------|---------|----------------------|
| POST   | `/api/v1/auth/register`| Public  | Create account       |
| POST   | `/api/v1/auth/login`   | Public  | Get JWT token        |
| GET    | `/api/v1/auth/me`      | Any     | Current user profile |

### Transactions
| Method | Endpoint                       | Access | Description              |
|--------|--------------------------------|--------|--------------------------|
| POST   | `/api/v1/transactions/`        | Admin  | Create transaction       |
| GET    | `/api/v1/transactions/`        | Any    | List with filters        |
| GET    | `/api/v1/transactions/{id}`    | Any    | Get by ID                |
| PUT    | `/api/v1/transactions/{id}`    | Admin  | Update transaction       |
| DELETE | `/api/v1/transactions/{id}`    | Admin  | Soft delete              |

### Dashboard
| Method | Endpoint                        | Access         | Description              |
|--------|---------------------------------|----------------|--------------------------|
| GET    | `/api/v1/dashboard/summary`     | Admin, Analyst | Income/expense totals    |
| GET    | `/api/v1/dashboard/by-category` | Admin, Analyst | Category breakdown       |
| GET    | `/api/v1/dashboard/trends`      | Admin, Analyst | Monthly trends           |
| GET    | `/api/v1/dashboard/weekly`      | Admin, Analyst | Weekly trends            |
| GET    | `/api/v1/dashboard/recent`      | Admin, Analyst | Recent transactions      |

### Users (Admin only)
| Method | Endpoint                          | Description          |
|--------|-----------------------------------|----------------------|
| GET    | `/api/v1/users/`                  | List all users       |
| GET    | `/api/v1/users/{id}`              | Get user by ID       |
| PUT    | `/api/v1/users/{id}`              | Update user          |
| PATCH  | `/api/v1/users/{id}/role`         | Change role          |
| PATCH  | `/api/v1/users/{id}/status`       | Toggle active status |
| DELETE | `/api/v1/users/{id}`              | Delete user          |

## Running Tests

```bash
pytest tests/ -v
```

Tests use an in-memory SQLite database — no PostgreSQL setup needed. The full suite covers authentication flows, RBAC enforcement, transaction CRUD, filtering, pagination, soft delete, and dashboard analytics.

## Project Structure

```
finsight-backend/
├── app/
│   ├── core/
│   │   ├── dependencies.py    # get_db, get_current_user, require_role
│   │   ├── exceptions.py      # Custom exceptions + global handlers
│   │   ├── limiter.py         # SlowAPI rate limiter instance
│   │   └── security.py        # JWT + password hashing
│   ├── models/
│   │   ├── user.py            # User SQLAlchemy model
│   │   └── transaction.py     # Transaction model (soft delete)
│   ├── routers/
│   │   ├── auth.py            # Register, login, /me
│   │   ├── users.py           # Admin user management
│   │   ├── transactions.py    # Transaction CRUD
│   │   └── dashboard.py       # Analytics endpoints
│   ├── schemas/
│   │   ├── user.py            # User Pydantic schemas
│   │   ├── transaction.py     # Transaction schemas + filters
│   │   ├── dashboard.py       # Dashboard response schemas
│   │   └── common.py          # Shared schemas (pagination, messages)
│   ├── services/
│   │   ├── user_service.py    # User business logic
│   │   ├── transaction_service.py
│   │   └── dashboard_service.py
│   ├── config.py              # pydantic-settings config
│   ├── database.py            # Engine + session factory
│   └── main.py                # App entry point
├── tests/
│   ├── conftest.py            # Shared fixtures
│   ├── test_auth.py           # Auth endpoint tests
│   ├── test_transactions.py   # Transaction CRUD tests
│   └── test_dashboard.py      # Dashboard analytics tests
├── scripts/
│   └── seed.py                # Demo data seeder
├── alembic/                   # Migration files
├── alembic.ini
├── requirements.txt
├── pytest.ini
├── .env.example
└── README.md
```

## Design Decisions

**Soft delete over hard delete.** Financial records should never be permanently removed. Soft delete sets `is_deleted=True` and records `deleted_at` — the data stays in the database for audit purposes but is excluded from all API responses.

**Service layer separation.** Business logic lives in `app/services/`, never in route handlers. Routers handle HTTP concerns only (request parsing, response formatting). This makes the service functions independently testable and keeps the codebase organized as it grows.

**HTTPBearer over OAuth2PasswordBearer.** The standard `OAuth2PasswordBearer` in Swagger UI forces a username/password form that doesn't match how the `/login` endpoint actually works. `HTTPBearer` lets you paste a JWT token directly, which is cleaner.

**Custom exception classes.** Rather than scattering `HTTPException` calls throughout the codebase, domain exceptions (`NotFoundException`, `ForbiddenException`, etc.) are raised in the service layer and caught by global handlers registered in `main.py`. This keeps the service layer HTTP-agnostic and makes error handling consistent.

**In-memory SQLite for tests.** Tests use `sqlite://` with `StaticPool` instead of a real PostgreSQL instance. Every test gets a completely fresh database — no cleanup scripts, no test data bleeding between runs, no external dependencies.


## If I Were to Continue

A few things I'd add with more time: refresh tokens so sessions don't expire 
mid-work, an audit log table tracking who changed what and when (important in 
real finance systems), and a CI pipeline running the test suite on every push.