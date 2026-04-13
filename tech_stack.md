# FinSight — Tech Stack Reference

> This document explains every technology used in this project, why it was chosen, and how it fits into the system. Written as a learning reference.

---

## Language: Python 3.11+

**Why Python?**
Python is the dominant language in both backend development and data science. Using it here means the same codebase and skills translate directly to data analysis work (pandas, SQL queries) and software engineering (APIs, services).

**What to know:**
- Python is dynamically typed but we use type hints throughout this project
- Type hints (`def get_user(id: int) -> UserSchema`) make the code self-documenting and enable FastAPI's automatic validation

---

## Web Framework: FastAPI

**Why FastAPI?**
FastAPI is the most modern Python web framework. It's used by production companies (Netflix, Uber) for high-performance microservices.

**What makes it special for this project:**
- **Automatic Swagger UI** at `/docs` — reviewers can test every endpoint without Postman
- **Pydantic integration** — validates every request body automatically
- **Async-ready** — built on ASGI (Starlette), handles concurrent requests efficiently
- **Type-driven** — Python type hints become API contracts

**Key concepts you'll learn:**
```python
# A basic FastAPI route looks like this:
@router.get("/transactions/{id}", response_model=TransactionResponse)
async def get_transaction(id: int, db: Session = Depends(get_db)):
    ...
```
- `@router.get` — decorates the function as a GET endpoint
- `response_model` — tells FastAPI what shape the response should be
- `Depends(get_db)` — dependency injection (covered in core/dependencies.py)

---

## ORM: SQLAlchemy 2.0

**What is an ORM?**
ORM = Object-Relational Mapper. It lets you write Python classes instead of raw SQL to interact with the database.

**Example:**
```python
# Instead of: SELECT * FROM users WHERE id = 5
user = db.query(User).filter(User.id == 5).first()
```

**Why SQLAlchemy?**
- Industry standard for Python database interaction
- Works with PostgreSQL, MySQL, SQLite — just change the connection string
- Clean model definitions that map directly to database tables

**What you'll learn:**
- Defining models (tables as Python classes)
- Relationships (ForeignKey, backref)
- Query building (filter, order_by, limit, offset)
- Session management (opening/closing DB connections safely)

---

## Database: PostgreSQL

**Why PostgreSQL?**
PostgreSQL is the gold standard for production relational databases. It supports:
- ACID transactions (financial data must never be corrupted mid-write)
- Advanced aggregations (SUM, GROUP BY, window functions — needed for dashboard analytics)
- JSON fields (flexible schema if needed later)
- Full-text search

**Connection string format:**
```
postgresql://username:password@localhost:5432/finsight_db
```

**What you'll learn:**
- How relational tables map to Python models
- How foreign keys create relationships between tables
- How to run aggregation queries through SQLAlchemy (for dashboard APIs)

---

## Migrations: Alembic

**What is a migration?**
A migration is a versioned script that describes how your database schema changes over time. It's like Git for your database structure.

**Why this matters:**
Without migrations, every developer on the project would need to manually recreate the database schema. Alembic tracks every change.

**Basic workflow:**
```bash
# After changing a model:
alembic revision --autogenerate -m "add category field to transactions"
alembic upgrade head  # applies the migration
alembic downgrade -1  # rolls back one migration
```

**What you'll learn:**
- Creating and applying migrations
- Understanding database schema versioning
- Why migrations are essential in real teams

---

## Authentication: JWT (JSON Web Tokens)

**What is a JWT?**
A JWT is a self-contained token that encodes user identity. When a user logs in, the server creates a token and sends it back. The user includes this token in all future requests.

**Structure of a JWT:**
```
header.payload.signature
eyJhbGc...  .  eyJ1c2VyX2lkIjo1fQ  .  abc123signature
```

**How it works in this project:**
1. User POSTs to `/auth/login` with email + password
2. Server verifies password, creates JWT containing `user_id` and `role`
3. User includes `Authorization: Bearer <token>` in every request
4. Server decodes the token and knows who the user is without hitting the DB

**Libraries used:**
- `python-jose` — creates and verifies JWTs
- `passlib[bcrypt]` — hashes passwords (never store raw passwords)

**What you'll learn:**
- How stateless authentication works
- Why bcrypt is used for passwords (it's deliberately slow — brute-force resistant)
- How middleware/dependencies read tokens from request headers

---

## Validation: Pydantic v2

**What is Pydantic?**
Pydantic is a data validation library. You define the shape of data with a Python class, and Pydantic automatically validates inputs and raises errors if they don't match.

**Example:**
```python
class TransactionCreate(BaseModel):
    amount: float          # must be a number
    type: str              # must be a string
    category: str
    date: datetime         # must be a valid date
    description: str | None = None  # optional

    @field_validator("amount")
    def amount_must_be_positive(cls, v):
        if v <= 0:
            raise ValueError("Amount must be positive")
        return v
```

If someone sends `amount: -500`, Pydantic rejects it with a structured error before it even reaches your database code.

**What you'll learn:**
- Defining request/response schemas
- Custom validators
- How Pydantic integrates with FastAPI for automatic API documentation

---

## Rate Limiting: SlowAPI

**Why rate limiting?**
Without it, anyone could hammer your login endpoint 10,000 times per second trying to guess passwords (brute force). Rate limiting stops this.

**How it works:**
```python
@limiter.limit("5/minute")  # max 5 login attempts per minute per IP
async def login(...):
    ...
```

**What you'll learn:**
- Decorator-based middleware patterns
- Why security is a backend concern, not just a frontend concern

---

## Testing: Pytest + HTTPX

**Why test?**
Tests are proof that your code works. For an interview submission, having tests shows engineering maturity that most candidates skip.

**How it works:**
```python
def test_create_transaction_as_admin(client, admin_token):
    response = client.post(
        "/api/v1/transactions/",
        json={"amount": 1500.00, "type": "income", ...},
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 201
```

**What you'll learn:**
- Writing API-level integration tests
- Using fixtures (reusable test setup)
- Testing role-based access (assert viewer gets 403 on create)

---

## Environment Variables: python-dotenv

**Why `.env` files?**
Never hardcode secrets (passwords, API keys, JWT secret keys) in source code. Use environment variables loaded from a `.env` file that is never committed to Git.

**Example `.env`:**
```
DATABASE_URL=postgresql://postgres:yourpassword@localhost:5432/finsight_db
JWT_SECRET_KEY=your-very-long-random-secret-key-here
JWT_EXPIRE_MINUTES=1440
```

**What you'll learn:**
- The 12-factor app principle (configuration via environment)
- Why `.env` is always in `.gitignore`

---

## API Documentation: Swagger UI (Built-in)

FastAPI automatically generates interactive API documentation at:
- `/docs` — Swagger UI (try endpoints in the browser)
- `/redoc` — ReDoc (cleaner read-only documentation)

No extra work needed. Every route, schema, and example is auto-generated from your code.

---

## Summary Table

| Technology | Category | Version | Purpose |
|-----------|----------|---------|---------|
| Python | Language | 3.11+ | Core runtime |
| FastAPI | Framework | 0.111+ | REST API |
| SQLAlchemy | ORM | 2.0+ | Database access |
| PostgreSQL | Database | 15+ | Data persistence |
| Alembic | Migrations | 1.13+ | Schema versioning |
| Pydantic | Validation | 2.0+ | Request/response validation |
| python-jose | Auth | 3.3+ | JWT creation/verification |
| passlib[bcrypt] | Auth | 1.7+ | Password hashing |
| slowapi | Security | 0.1+ | Rate limiting |
| pytest | Testing | 8.0+ | Automated tests |
| httpx | Testing | 0.27+ | Async HTTP test client |
| python-dotenv | Config | 1.0+ | Environment variable loading |
| uvicorn | Server | 0.29+ | ASGI server (runs FastAPI) |
