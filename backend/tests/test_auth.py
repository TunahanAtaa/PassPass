"""Integration tests for authentication endpoints: register, login, and /auth/me."""

import uuid
from datetime import timedelta

from fastapi.testclient import TestClient
from jose import jwt

from app.core.config import settings
from app.core.security import create_access_token


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _unique_email() -> str:
    """Generate a unique email address for test isolation."""
    return f"test_{uuid.uuid4().hex[:8]}@passpass.dev"


def _register_user(client: TestClient, email: str | None = None, password: str = "StrongPass1") -> dict:
    """Register a user and return the response dict."""
    email = email or _unique_email()
    response = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password},
    )
    return {"response": response, "email": email, "password": password}


def _login_user(client: TestClient, email: str, password: str) -> dict:
    """Login and return the response."""
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    return response


# ===========================================================================
# Register Tests
# ===========================================================================

class TestRegister:
    """Tests for POST /api/v1/auth/register."""

    def test_register_success(self, client: TestClient):
        """Valid registration returns 201 with user data, no password_hash."""
        result = _register_user(client)
        resp = result["response"]

        assert resp.status_code == 201
        data = resp.json()
        assert data["email"] == result["email"]
        assert "id" in data
        assert "password_hash" not in data
        assert "password" not in data
        assert data["is_active"] is True
        assert data["is_email_verified"] is False

    def test_register_duplicate_email(self, client: TestClient):
        """Registering the same email twice returns 409 Conflict."""
        email = _unique_email()
        first = _register_user(client, email=email)
        assert first["response"].status_code == 201

        second = _register_user(client, email=email)
        assert second["response"].status_code == 409

    def test_register_invalid_email(self, client: TestClient):
        """Invalid email format returns 422 Validation Error."""
        resp = client.post(
            "/api/v1/auth/register",
            json={"email": "not-an-email", "password": "ValidPass1"},
        )
        assert resp.status_code == 422

    def test_register_weak_password_too_short(self, client: TestClient):
        """Password shorter than 8 characters returns 422."""
        resp = client.post(
            "/api/v1/auth/register",
            json={"email": _unique_email(), "password": "Sh0rt"},
        )
        assert resp.status_code == 422

    def test_register_weak_password_no_digit(self, client: TestClient):
        """Password without digits returns 422."""
        resp = client.post(
            "/api/v1/auth/register",
            json={"email": _unique_email(), "password": "NoDigitsHere"},
        )
        assert resp.status_code == 422

    def test_register_weak_password_no_letter(self, client: TestClient):
        """Password without letters returns 422."""
        resp = client.post(
            "/api/v1/auth/register",
            json={"email": _unique_email(), "password": "12345678"},
        )
        assert resp.status_code == 422

    def test_register_password_not_stored_plaintext(self, client: TestClient):
        """The password_hash in the DB must not equal the plaintext password."""
        from sqlalchemy import create_engine, text

        password = "MySecretPass1"
        result = _register_user(client, password=password)
        assert result["response"].status_code == 201
        user_id = result["response"].json()["id"]

        engine = create_engine(settings.DATABASE_URL)
        with engine.connect() as conn:
            row = conn.execute(
                text("SELECT password_hash FROM users WHERE id = :uid"),
                {"uid": user_id},
            ).fetchone()
        engine.dispose()

        assert row is not None
        assert row[0] != password
        assert row[0].startswith("$argon2id$")


# ===========================================================================
# Login Tests
# ===========================================================================

class TestLogin:
    """Tests for POST /api/v1/auth/login."""

    def test_login_success(self, client: TestClient):
        """Correct credentials return 200 with access_token and vault_token."""
        reg = _register_user(client)
        assert reg["response"].status_code == 201

        resp = _login_user(client, reg["email"], reg["password"])
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert "vault_token" in data
        assert len(data["vault_token"]) > 0

    def test_login_wrong_password(self, client: TestClient):
        """Wrong password returns 401."""
        reg = _register_user(client)
        assert reg["response"].status_code == 201

        resp = _login_user(client, reg["email"], "WrongPassword1")
        assert resp.status_code == 401

    def test_login_nonexistent_email(self, client: TestClient):
        """Email that doesn't exist returns 401 (same error as wrong password)."""
        resp = _login_user(client, "nobody@passpass.dev", "Whatever1")
        assert resp.status_code == 401

    def test_login_returns_valid_jwt(self, client: TestClient):
        """The access_token from login is a decodable JWT with expected claims."""
        reg = _register_user(client)
        resp = _login_user(client, reg["email"], reg["password"])
        token = resp.json()["access_token"]

        payload = jwt.decode(
            token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM]
        )
        assert "sub" in payload
        assert "exp" in payload
        # sub should be a valid UUID string
        uuid.UUID(payload["sub"])


# ===========================================================================
# Protected Endpoint (/auth/me) Tests
# ===========================================================================

class TestAuthMe:
    """Tests for GET /api/v1/auth/me."""

    def test_me_with_valid_token(self, client: TestClient):
        """Valid Bearer token returns 200 with current user data."""
        reg = _register_user(client)
        login_resp = _login_user(client, reg["email"], reg["password"])
        token = login_resp.json()["access_token"]

        resp = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["email"] == reg["email"]
        assert "password_hash" not in data
        assert "id" in data

    def test_me_without_token(self, client: TestClient):
        """Request without Authorization header returns 401."""
        resp = client.get("/api/v1/auth/me")
        assert resp.status_code == 401

    def test_me_with_invalid_token(self, client: TestClient):
        """Garbage token returns 401."""
        resp = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": "Bearer invalid.token.here"},
        )
        assert resp.status_code == 401

    def test_me_with_expired_token(self, client: TestClient):
        """Expired JWT returns 401."""
        reg = _register_user(client)
        user_id = reg["response"].json()["id"]

        # Create a token that expired 1 hour ago
        expired_token = create_access_token(
            data={"sub": user_id},
            expires_delta=timedelta(hours=-1),
        )

        resp = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {expired_token}"},
        )
        assert resp.status_code == 401


# ===========================================================================
# User Identity Test
# ===========================================================================

class TestUserIdentity:
    """Test that JWT resolves to the correct user."""

    def test_jwt_resolves_correct_user(self, client: TestClient):
        """The /auth/me endpoint returns the user who logged in."""
        # Register two users
        reg1 = _register_user(client)
        reg2 = _register_user(client)

        # Login as user 1
        login_resp = _login_user(client, reg1["email"], reg1["password"])
        token = login_resp.json()["access_token"]

        # /me should return user 1, not user 2
        resp = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["email"] == reg1["email"]
        assert data["id"] == reg1["response"].json()["id"]
        assert data["email"] != reg2["email"]


# ===========================================================================
# Logout Tests
# ===========================================================================

def _login_session(client: TestClient) -> dict:
    """Register + login a fresh user; return auth headers and tokens."""
    reg = _register_user(client)
    assert reg["response"].status_code == 201
    data = _login_user(client, reg["email"], reg["password"]).json()
    return {
        "email": reg["email"],
        "password": reg["password"],
        "auth": {"Authorization": f"Bearer {data['access_token']}"},
        "vault_token": data["vault_token"],
        "headers": {
            "Authorization": f"Bearer {data['access_token']}",
            "X-Vault-Token": data["vault_token"],
        },
    }


def _create_entry(client: TestClient, headers: dict) -> str:
    """Create a vault entry (requires a live vault session); return its id."""
    resp = client.post(
        "/api/v1/passwords",
        json={"title": "GitHub", "password": "Secret123!"},
        headers=headers,
    )
    assert resp.status_code == 201
    return resp.json()["id"]


class TestLogout:
    """Tests for POST /api/v1/auth/logout."""

    def test_logout_revokes_vault_session(self, client: TestClient):
        """After logout the vault token no longer grants vault access."""
        s = _login_session(client)
        entry_id = _create_entry(client, s["headers"])
        url = f"/api/v1/passwords/{entry_id}"
        assert client.get(url, headers=s["headers"]).status_code == 200

        resp = client.post("/api/v1/auth/logout", headers=s["headers"])
        assert resp.status_code == 204
        assert resp.content == b""

        # Decryption now fails: the vault key is gone from server memory
        assert client.get(url, headers=s["headers"]).status_code == 401

    def test_list_after_logout_returns_401(self, client: TestClient):
        """Same JWT + revoked vault token cannot list the vault."""
        s = _login_session(client)
        _create_entry(client, s["headers"])
        assert client.get("/api/v1/passwords", headers=s["headers"]).status_code == 200

        assert client.post("/api/v1/auth/logout", headers=s["headers"]).status_code == 204

        assert client.get("/api/v1/passwords", headers=s["headers"]).status_code == 401

    def test_delete_after_logout_returns_401(self, client: TestClient):
        """Same JWT + revoked vault token cannot delete entries; entry survives."""
        s = _login_session(client)
        entry_id = _create_entry(client, s["headers"])

        assert client.post("/api/v1/auth/logout", headers=s["headers"]).status_code == 204

        resp = client.delete(f"/api/v1/passwords/{entry_id}", headers=s["headers"])
        assert resp.status_code == 401

        # Log in again: the entry must still be there
        data = _login_user(client, s["email"], s["password"]).json()
        fresh = {
            "Authorization": f"Bearer {data['access_token']}",
            "X-Vault-Token": data["vault_token"],
        }
        assert client.get(f"/api/v1/passwords/{entry_id}", headers=fresh).status_code == 200

    def test_list_and_delete_require_vault_token_header(self, client: TestClient):
        """A JWT alone (no X-Vault-Token) is rejected for list and delete."""
        s = _login_session(client)
        entry_id = _create_entry(client, s["headers"])

        assert client.get("/api/v1/passwords", headers=s["auth"]).status_code == 422
        resp = client.delete(f"/api/v1/passwords/{entry_id}", headers=s["auth"])
        assert resp.status_code == 422
        # Entry was not deleted
        assert client.get(f"/api/v1/passwords/{entry_id}", headers=s["headers"]).status_code == 200

    def test_me_still_works_after_logout(self, client: TestClient):
        """Non-vault endpoints keep working with the JWT until it expires."""
        s = _login_session(client)
        assert client.post("/api/v1/auth/logout", headers=s["headers"]).status_code == 204
        assert client.get("/api/v1/auth/me", headers=s["auth"]).status_code == 200

    def test_logout_without_vault_token(self, client: TestClient):
        """X-Vault-Token is optional; logout still succeeds."""
        s = _login_session(client)
        resp = client.post("/api/v1/auth/logout", headers=s["auth"])
        assert resp.status_code == 204

    def test_logout_requires_authentication(self, client: TestClient):
        """Logout without a JWT returns 401."""
        resp = client.post("/api/v1/auth/logout", headers={"X-Vault-Token": "abc"})
        assert resp.status_code == 401

    def test_logout_is_idempotent(self, client: TestClient):
        """Logging out twice with the same vault token is fine."""
        s = _login_session(client)
        assert client.post("/api/v1/auth/logout", headers=s["headers"]).status_code == 204
        assert client.post("/api/v1/auth/logout", headers=s["headers"]).status_code == 204

    def test_cannot_revoke_other_users_vault_session(self, client: TestClient):
        """User B sending user A's vault token to /logout does not kill A's session."""
        victim = _login_session(client)
        attacker = _login_session(client)
        entry_id = _create_entry(client, victim["headers"])

        resp = client.post(
            "/api/v1/auth/logout",
            headers={**attacker["auth"], "X-Vault-Token": victim["vault_token"]},
        )
        assert resp.status_code == 204

        # Victim's vault session is still alive
        resp = client.get(f"/api/v1/passwords/{entry_id}", headers=victim["headers"])
        assert resp.status_code == 200


# ===========================================================================
# Login Timing (user enumeration) Tests
# ===========================================================================

class TestLoginTimingEqualization:
    """Unknown email must still run an Argon2 verification."""

    def test_unknown_email_runs_dummy_verification(self, client: TestClient, monkeypatch):
        from app.services import auth_service

        calls = []
        real_verify = auth_service.verify_password

        def spy(password, password_hash):
            calls.append(password_hash)
            return real_verify(password, password_hash)

        monkeypatch.setattr(auth_service, "verify_password", spy)

        resp = _login_user(client, f"ghost_{uuid.uuid4().hex[:8]}@passpass.dev", "Whatever1")

        assert resp.status_code == 401
        assert calls == [auth_service._DUMMY_PASSWORD_HASH]

    def test_dummy_hash_is_argon2id(self):
        from app.services import auth_service
        assert auth_service._DUMMY_PASSWORD_HASH.startswith("$argon2id$")

    def test_unknown_email_and_wrong_password_same_response(self, client: TestClient):
        reg = _register_user(client)
        wrong_pw = _login_user(client, reg["email"], "WrongPassword1")
        unknown = _login_user(client, f"ghost_{uuid.uuid4().hex[:8]}@passpass.dev", "WrongPassword1")

        assert wrong_pw.status_code == unknown.status_code == 401
        assert wrong_pw.json() == unknown.json()


# ===========================================================================
# Rate Limit Tests
# ===========================================================================

import pytest  # noqa: E402

from app.core.rate_limit import limiter  # noqa: E402


@pytest.fixture
def rate_limited():
    """Temporarily enable the (globally disabled in tests) limiter."""
    previous = limiter.enabled
    limiter.reset()
    limiter.enabled = True
    yield
    limiter.enabled = previous
    limiter.reset()


class TestRateLimit:

    def _limit(self) -> int:
        return int(settings.AUTH_RATE_LIMIT.split("/")[0])

    def test_login_rate_limited(self, client: TestClient, rate_limited):
        for _ in range(self._limit()):
            resp = _login_user(client, "nobody@passpass.dev", "Whatever1")
            assert resp.status_code == 401

        resp = _login_user(client, "nobody@passpass.dev", "Whatever1")
        assert resp.status_code == 429

    def test_register_rate_limited(self, client: TestClient, rate_limited):
        for _ in range(self._limit()):
            assert _register_user(client)["response"].status_code == 201

        assert _register_user(client)["response"].status_code == 429

    def test_limiter_can_be_disabled(self, client: TestClient):
        """With the limiter disabled (test default) there is no throttling."""
        assert limiter.enabled is False
        for _ in range(self._limit() + 2):
            assert _login_user(client, "nobody@passpass.dev", "Whatever1").status_code == 401
