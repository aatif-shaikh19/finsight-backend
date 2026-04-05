"""Tests for dashboard analytics endpoints — access control, summary math, trends."""


def auth_headers(token: str) -> dict:
    """Return an Authorization header dict for the given token."""
    return {"Authorization": f"Bearer {token}"}


def create_test_transactions(client, admin_token):
    """Create a known set of transactions for predictable assertions."""
    transactions = [
        {"amount": 5000.00, "type": "income", "category": "Salary", "date": "2026-04-01"},
        {"amount": 1000.00, "type": "income", "category": "Freelance", "date": "2026-04-05"},
        {"amount": 800.00, "type": "expense", "category": "Rent", "date": "2026-04-02"},
        {"amount": 200.00, "type": "expense", "category": "Groceries", "date": "2026-04-03"},
    ]
    for txn in transactions:
        client.post("/api/v1/transactions/", json=txn, headers=auth_headers(admin_token))


DASHBOARD_URL = "/api/v1/dashboard"


# ---------------------------------------------------------------------------
# Access control
# ---------------------------------------------------------------------------

def test_summary_admin_can_access(client, admin_token):
    """Admin can access the summary endpoint."""
    response = client.get(f"{DASHBOARD_URL}/summary", headers=auth_headers(admin_token))
    assert response.status_code == 200
    data = response.json()
    assert "total_income" in data
    assert "total_expenses" in data
    assert "net_balance" in data


def test_summary_analyst_can_access(client, analyst_token):
    """Analyst can access the summary endpoint."""
    response = client.get(f"{DASHBOARD_URL}/summary", headers=auth_headers(analyst_token))
    assert response.status_code == 200


def test_summary_viewer_cannot_access(client, viewer_token):
    """Viewer is forbidden from accessing the dashboard (403)."""
    response = client.get(f"{DASHBOARD_URL}/summary", headers=auth_headers(viewer_token))
    assert response.status_code == 403
    assert response.json()["status"] == "error"


# ---------------------------------------------------------------------------
# Summary correctness
# ---------------------------------------------------------------------------

def test_summary_correct_math(client, admin_token):
    """Summary totals and net balance are mathematically correct."""
    create_test_transactions(client, admin_token)
    response = client.get(f"{DASHBOARD_URL}/summary", headers=auth_headers(admin_token))
    assert response.status_code == 200
    data = response.json()

    total_income = float(data["total_income"])
    total_expenses = float(data["total_expenses"])
    net_balance = float(data["net_balance"])

    assert total_income >= 6000.0
    assert total_expenses >= 1000.0
    assert abs(net_balance - (total_income - total_expenses)) < 0.01


# ---------------------------------------------------------------------------
# Category breakdown
# ---------------------------------------------------------------------------

def test_category_breakdown(client, admin_token):
    """Category breakdown includes expected categories with correct totals."""
    create_test_transactions(client, admin_token)
    response = client.get(f"{DASHBOARD_URL}/by-category", headers=auth_headers(admin_token))
    assert response.status_code == 200
    data = response.json()

    # Find Salary in the income list
    salary_entries = [c for c in data["income"] if c["category"] == "Salary"]
    assert len(salary_entries) >= 1
    assert float(salary_entries[0]["total"]) >= 5000.0


# ---------------------------------------------------------------------------
# Trends
# ---------------------------------------------------------------------------

def test_monthly_trends(client, admin_token):
    """Monthly trends endpoint returns a list."""
    response = client.get(f"{DASHBOARD_URL}/trends", headers=auth_headers(admin_token))
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_weekly_trends(client, admin_token):
    """Weekly trends endpoint returns a list."""
    response = client.get(f"{DASHBOARD_URL}/weekly", headers=auth_headers(admin_token))
    assert response.status_code == 200
    assert isinstance(response.json(), list)


# ---------------------------------------------------------------------------
# Recent transactions
# ---------------------------------------------------------------------------

def test_recent_transactions_default(client, admin_token):
    """Recent transactions returns at most 10 items by default."""
    create_test_transactions(client, admin_token)
    response = client.get(f"{DASHBOARD_URL}/recent", headers=auth_headers(admin_token))
    assert response.status_code == 200
    assert len(response.json()) <= 10


def test_recent_transactions_limit_param(client, admin_token):
    """The limit query param controls how many recent transactions are returned."""
    create_test_transactions(client, admin_token)
    response = client.get(f"{DASHBOARD_URL}/recent?limit=2", headers=auth_headers(admin_token))
    assert response.status_code == 200
    assert len(response.json()) == 2


# ---------------------------------------------------------------------------
# Unauthenticated
# ---------------------------------------------------------------------------

def test_dashboard_without_token(client):
    """Accessing the dashboard without a token returns 401/403."""
    response = client.get(f"{DASHBOARD_URL}/summary")
    assert response.status_code in (401, 403)
