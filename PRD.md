# FinSight — Product Requirements Document (PRD)

> **Version:** 1.0  
> **Author:** Aatif Shaikh  
> **Last Updated:** April 2026  
> **Status:** Active Development

---

## 1. Overview

### 1.1 Product Summary

FinSight is a backend system for a multi-role financial dashboard. It enables organizations to manage financial records, enforce role-based access control, and serve analytics data to frontend dashboards. The system is designed to be consumed by any frontend client (React, Vue, mobile apps) or data analysis tools.

### 1.2 Problem Statement

Teams managing financial data across multiple stakeholders face three core problems:

- **Fragmented access** — no unified system to manage who can see or modify what
- **Manual reporting** — summary data (totals, trends, category breakdowns) has to be computed separately
- **No audit trail** — deletions and changes leave no trace

FinSight solves all three with a structured REST API backend.

### 1.3 Target Users

| Role | Who They Are | What They Need |
|------|-------------|----------------|
| Admin | Finance manager / team lead | Full control — create, edit, delete records and users |
| Analyst | Financial analyst / data team | Read access + analytics dashboards |
| Viewer | Stakeholder / executive | Read-only access to records |

---

## 2. Goals and Non-Goals

### Goals

- Build a secure, authenticated REST API for financial record management
- Implement role-based access control (RBAC) enforced at the API layer
- Provide aggregated dashboard summary endpoints for analytics use cases
- Ensure all inputs are validated and all errors return structured responses
- Produce clean, documented code suitable for a GitHub portfolio

### Non-Goals (for this version)

- Building a frontend UI
- Multi-tenancy (multiple organizations in one instance)
- Real payment processing or bank integrations
- Mobile SDK

---

## 3. Functional Requirements

### 3.1 Authentication

| ID | Requirement |
|----|-------------|
| AUTH-01 | Users can register with name, email, and password |
| AUTH-02 | Passwords are hashed using bcrypt before storage |
| AUTH-03 | Users receive a JWT access token upon successful login |
| AUTH-04 | All protected routes require a valid Bearer token |
| AUTH-05 | Tokens expire after a configurable duration (default: 24 hours) |
| AUTH-06 | The `/me` endpoint returns the currently authenticated user's details |

### 3.2 User Management

| ID | Requirement |
|----|-------------|
| USER-01 | Admins can list all registered users |
| USER-02 | Admins can retrieve any user by ID |
| USER-03 | Admins can update user details (name, email) |
| USER-04 | Admins can assign or change a user's role (viewer / analyst / admin) |
| USER-05 | Admins can activate or deactivate a user account |
| USER-06 | Deactivated users cannot log in or access any endpoints |
| USER-07 | Non-admin users can only view their own profile |

### 3.3 Financial Record Management

| ID | Requirement |
|----|-------------|
| TXN-01 | Admins can create financial records (transactions) |
| TXN-02 | Each record includes: amount, type (income/expense), category, date, description, created_by |
| TXN-03 | All roles can view the list of transactions |
| TXN-04 | Records can be filtered by: type, category, date range, and amount range |
| TXN-05 | Record listing supports pagination (page + page_size) |
| TXN-06 | Admins can update any transaction record |
| TXN-07 | Admins can soft-delete records (flagged as deleted, not removed from DB) |
| TXN-08 | Soft-deleted records are excluded from all listing and analytics queries by default |

### 3.4 Dashboard & Analytics

| ID | Requirement |
|----|-------------|
| DASH-01 | Returns total income, total expenses, and net balance |
| DASH-02 | Returns category-wise totals (income and expense per category) |
| DASH-03 | Returns monthly trend data (total income and expense by month) |
| DASH-04 | Returns weekly trend data (totals for the last N weeks) |
| DASH-05 | Returns a list of the most recent N transactions |
| DASH-06 | All dashboard endpoints are accessible only to Analyst and Admin roles |
| DASH-07 | Optional date range filter on summary endpoints |

### 3.5 Access Control

| ID | Requirement |
|----|-------------|
| RBAC-01 | Role enforcement is implemented as FastAPI dependencies, not inline checks |
| RBAC-02 | Viewer role can: read transactions, read own profile |
| RBAC-03 | Analyst role can: everything Viewer can + access all dashboard endpoints |
| RBAC-04 | Admin role can: everything Analyst can + create/update/delete transactions + manage users |
| RBAC-05 | Inactive users are rejected at the authentication layer before role checks |

### 3.6 Validation & Error Handling

| ID | Requirement |
|----|-------------|
| VAL-01 | All request bodies are validated using Pydantic schemas |
| VAL-02 | Invalid input returns HTTP 422 with a structured error message |
| VAL-03 | Unauthorized access returns HTTP 401 |
| VAL-04 | Forbidden actions (wrong role) return HTTP 403 |
| VAL-05 | Resource not found returns HTTP 404 |
| VAL-06 | All error responses follow a consistent JSON structure |
| VAL-07 | Amount fields must be positive numbers |
| VAL-08 | Date fields must be valid ISO 8601 dates |

---

## 4. Non-Functional Requirements

| Category | Requirement |
|----------|-------------|
| Performance | API responses should complete within 300ms for single-record queries |
| Security | Passwords never stored in plaintext; JWTs use strong signing keys |
| Maintainability | Business logic lives in service layer, not in route handlers |
| Documentation | All endpoints documented via Swagger UI (auto-generated by FastAPI) |
| Portability | Configurable via `.env` — no hardcoded credentials |

---

## 5. Optional Features (Enhancements)

| Feature | Priority | Notes |
|---------|----------|-------|
| Rate limiting | Medium | Prevent abuse on auth endpoints |
| Search | Medium | Full-text search on transaction description |
| Refresh tokens | Low | Extend session without re-login |
| Unit tests | High | Pytest for service layer and route handlers |
| Audit log | Low | Track who modified what and when |

---

## 6. API Design Principles

- All routes are prefixed with `/api/v1/`
- Responses follow a consistent envelope: `{ "data": ..., "message": "...", "status": "success" }`
- Errors follow: `{ "detail": "...", "status": "error" }`
- HTTP verbs used correctly: GET (read), POST (create), PUT (update), DELETE (delete/deactivate)
- Pagination always returns: `{ "items": [...], "total": n, "page": n, "page_size": n }`

---

## 7. Data Models (High Level)

### User
```
id, name, email, hashed_password, role, is_active, created_at, updated_at
```

### Transaction
```
id, amount, type, category, date, description, created_by (FK→User), 
is_deleted, created_at, updated_at
```

---

## 8. Success Criteria

This product is complete when:

1. All AUTH, USER, TXN, DASH, RBAC, VAL requirements are implemented and tested
2. The Swagger UI at `/docs` shows all endpoints with working examples
3. A `README.md` explains setup, running the server, and example API calls
4. The project runs cleanly from a fresh clone with minimal setup steps
