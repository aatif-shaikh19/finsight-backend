"""Tests for transaction CRUD endpoints — access control, filtering, pagination, soft delete."""


def auth_headers(token: str) -> dict:
    """Return an Authorization header dict for the given token."""
    return {"Authorization": f"Bearer {token}"}


TRANSACTION_URL = "/api/v1/transactions/"


# ---------------------------------------------------------------------------
# Create
# ---------------------------------------------------------------------------

def test_admin_can_create_transaction(client, admin_token):
    """Admin can create a transaction (201)."""
    response = client.post(
        TRANSACTION_URL,
        json={
            "amount": 2000.00,
            "type": "income",
            "category": "Salary",
            "date": "2026-04-01",
            "description": "Monthly salary",
        },
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 201
    data = response.json()
    assert float(data["amount"]) == 2000.0
    assert data["type"] == "income"


def test_viewer_cannot_create_transaction(client, viewer_token):
    """Viewer is forbidden from creating transactions (403)."""
    response = client.post(
        TRANSACTION_URL,
        json={
            "amount": 500.00,
            "type": "expense",
            "category": "Food",
            "date": "2026-04-01",
        },
        headers=auth_headers(viewer_token),
    )
    assert response.status_code == 403


def test_analyst_cannot_create_transaction(client, analyst_token):
    """Analyst is forbidden from creating transactions (403)."""
    response = client.post(
        TRANSACTION_URL,
        json={
            "amount": 500.00,
            "type": "expense",
            "category": "Food",
            "date": "2026-04-01",
        },
        headers=auth_headers(analyst_token),
    )
    assert response.status_code == 403


# ---------------------------------------------------------------------------
# List / Read
# ---------------------------------------------------------------------------

def test_list_transactions_all_roles_can_access(
    client, admin_token, analyst_token, viewer_token, sample_transaction
):
    """All authenticated roles can list transactions (200)."""
    for token in (admin_token, analyst_token, viewer_token):
        response = client.get(TRANSACTION_URL, headers=auth_headers(token))
        assert response.status_code == 200
        assert "items" in response.json()


def test_filter_by_type(client, admin_token):
    """Filtering by type returns only matching transactions."""
    # Create one income and one expense
    client.post(
        TRANSACTION_URL,
        json={"amount": 1000, "type": "income", "category": "Salary", "date": "2026-04-01"},
        headers=auth_headers(admin_token),
    )
    client.post(
        TRANSACTION_URL,
        json={"amount": 200, "type": "expense", "category": "Food", "date": "2026-04-01"},
        headers=auth_headers(admin_token),
    )

    # Filter income
    resp = client.get(f"{TRANSACTION_URL}?type=income", headers=auth_headers(admin_token))
    assert resp.status_code == 200
    for item in resp.json()["items"]:
        assert item["type"] == "income"

    # Filter expense
    resp = client.get(f"{TRANSACTION_URL}?type=expense", headers=auth_headers(admin_token))
    assert resp.status_code == 200
    for item in resp.json()["items"]:
        assert item["type"] == "expense"


def test_filter_by_date_range(client, admin_token):
    """Date range filter correctly includes/excludes transactions."""
    client.post(
        TRANSACTION_URL,
        json={"amount": 300, "type": "income", "category": "Freelance", "date": "2026-03-01"},
        headers=auth_headers(admin_token),
    )

    # March range — should find it
    resp = client.get(
        f"{TRANSACTION_URL}?date_from=2026-03-01&date_to=2026-03-31",
        headers=auth_headers(admin_token),
    )
    assert resp.status_code == 200
    assert resp.json()["total"] >= 1

    # April range — should NOT find the March transaction
    resp = client.get(
        f"{TRANSACTION_URL}?date_from=2026-04-01&date_to=2026-04-30",
        headers=auth_headers(admin_token),
    )
    assert resp.status_code == 200
    march_ids = [
        item["id"] for item in resp.json()["items"] if item["category"] == "Freelance"
    ]
    assert len(march_ids) == 0


def test_pagination(client, admin_token):
    """Pagination returns the correct page size and metadata."""
    for i in range(5):
        client.post(
            TRANSACTION_URL,
            json={
                "amount": 100 + i,
                "type": "income",
                "category": "Test",
                "date": "2026-04-01",
            },
            headers=auth_headers(admin_token),
        )

    resp = client.get(
        f"{TRANSACTION_URL}?page=1&page_size=2",
        headers=auth_headers(admin_token),
    )
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["items"]) == 2
    assert data["page"] == 1
    assert data["page_size"] == 2
    assert data["total"] >= 5


def test_get_single_transaction(client, admin_token, sample_transaction):
    """Fetching a transaction by ID returns the correct record."""
    response = client.get(
        f"{TRANSACTION_URL}{sample_transaction.id}",
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 200
    assert response.json()["id"] == sample_transaction.id


def test_get_nonexistent_transaction(client, admin_token):
    """Fetching a non-existent transaction returns 404 with custom error format."""
    response = client.get(
        f"{TRANSACTION_URL}99999",
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 404
    assert response.json()["status"] == "error"


# ---------------------------------------------------------------------------
# Update
# ---------------------------------------------------------------------------

def test_update_transaction(client, admin_token, sample_transaction):
    """Admin can update a transaction's fields."""
    response = client.put(
        f"{TRANSACTION_URL}{sample_transaction.id}",
        json={"description": "Updated description"},
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 200
    assert response.json()["description"] == "Updated description"


# ---------------------------------------------------------------------------
# Delete (soft)
# ---------------------------------------------------------------------------

def test_soft_delete(client, admin_token):
    """Soft-deleting a transaction makes it disappear from the API."""
    # Create
    create_resp = client.post(
        TRANSACTION_URL,
        json={"amount": 999, "type": "expense", "category": "Temp", "date": "2026-04-01"},
        headers=auth_headers(admin_token),
    )
    txn_id = create_resp.json()["id"]

    # Delete
    del_resp = client.delete(
        f"{TRANSACTION_URL}{txn_id}",
        headers=auth_headers(admin_token),
    )
    assert del_resp.status_code == 200

    # Verify it's gone
    get_resp = client.get(
        f"{TRANSACTION_URL}{txn_id}",
        headers=auth_headers(admin_token),
    )
    assert get_resp.status_code == 404


def test_viewer_cannot_delete(client, viewer_token, sample_transaction):
    """Viewer is forbidden from deleting transactions (403)."""
    response = client.delete(
        f"{TRANSACTION_URL}{sample_transaction.id}",
        headers=auth_headers(viewer_token),
    )
    assert response.status_code == 403


# ---------------------------------------------------------------------------
# Unauthenticated
# ---------------------------------------------------------------------------

def test_unauthenticated_cannot_list(client):
    """Listing transactions without a token returns 401/403."""
    response = client.get(TRANSACTION_URL)
    assert response.status_code in (401, 403)
