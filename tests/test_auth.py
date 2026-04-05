"""Tests for authentication endpoints — register, login, and /me."""


def test_register_success(client):
    """Registering a new user returns 201 with user data (no password in response)."""
    response = client.post(
        "/api/v1/auth/register",
        json={"name": "New User", "email": "new@test.com", "password": "Password@123"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "new@test.com"
    assert "hashed_password" not in data


def test_register_duplicate_email(client):
    """Registering the same email twice returns 400."""
    payload = {"name": "User A", "email": "dup@test.com", "password": "Password@123"}
    client.post("/api/v1/auth/register", json=payload)
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 400
    assert "detail" in response.json()


def test_register_invalid_email(client):
    """An invalid email format returns 422."""
    response = client.post(
        "/api/v1/auth/register",
        json={"name": "Bad Email", "email": "not-an-email", "password": "Password@123"},
    )
    assert response.status_code == 422


def test_register_short_password(client):
    """A password shorter than 8 characters returns 422."""
    response = client.post(
        "/api/v1/auth/register",
        json={"name": "Short Pass", "email": "short@test.com", "password": "abc"},
    )
    assert response.status_code == 422


def test_login_success(client):
    """Logging in with valid credentials returns a JWT token."""
    client.post(
        "/api/v1/auth/register",
        json={"name": "Login User", "email": "login@test.com", "password": "Password@123"},
    )
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "login@test.com", "password": "Password@123"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_login_wrong_password(client):
    """Logging in with the wrong password returns 401."""
    client.post(
        "/api/v1/auth/register",
        json={"name": "Wrong Pass", "email": "wrong@test.com", "password": "Password@123"},
    )
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "wrong@test.com", "password": "WrongPassword"},
    )
    assert response.status_code == 401


def test_login_nonexistent_email(client):
    """Logging in with an unregistered email returns 401."""
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "ghost@test.com", "password": "Password@123"},
    )
    assert response.status_code == 401


def test_me_endpoint(client):
    """GET /me with a valid token returns the current user's profile."""
    client.post(
        "/api/v1/auth/register",
        json={"name": "Me User", "email": "me@test.com", "password": "Password@123"},
    )
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "me@test.com", "password": "Password@123"},
    )
    token = login_resp.json()["access_token"]

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json()["email"] == "me@test.com"


def test_me_without_token(client):
    """GET /me without an Authorization header returns 401/403."""
    response = client.get("/api/v1/auth/me")
    assert response.status_code in (401, 403)


def test_me_with_invalid_token(client):
    """GET /me with a bogus token returns 401."""
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer invalid.token.here"},
    )
    assert response.status_code in (401, 403)
