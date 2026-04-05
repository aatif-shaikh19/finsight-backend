# Submission Notes — FinSight vs Assignment Requirements

## How FinSight Matches This Assignment

| Assignment Requirement | FinSight Implementation |
|------------------------|------------------------|
| User & Role Management | `app/routers/users.py` + `app/services/user_service.py` — full CRUD with viewer/analyst/admin roles and activate/deactivate |
| Financial Records | `app/routers/transactions.py` — create, read, update, soft delete with 7 filter params |
| Dashboard Summary APIs | `app/routers/dashboard.py` — 5 endpoints: summary, by-category, monthly trends, weekly trends, recent activity |
| Access Control | `app/core/dependencies.py` — `require_role()` factory enforces RBAC as FastAPI dependencies |
| Validation & Error Handling | Pydantic v2 schemas + global exception handlers in `app/core/exceptions.py` — all errors return consistent JSON |
| Data Persistence | PostgreSQL + SQLAlchemy 2.0 + Alembic migrations |

## Assumptions Made

- Soft delete is used for transactions instead of hard delete — financial records
  should never be permanently removed for audit compliance reasons.
- JWT tokens expire after 24 hours (configurable via .env).
- The "viewer" role can list transactions but cannot access dashboard analytics —
  analytics access is restricted to analyst and admin as these represent sensitive
  aggregated financial data.

## Tradeoffs

- HTTPBearer used over OAuth2PasswordBearer — better Swagger UI experience for
  token-based auth without requiring a separate OAuth flow.
- SQLite used for tests, PostgreSQL for production — keeps the test suite fast
  with no external dependencies.