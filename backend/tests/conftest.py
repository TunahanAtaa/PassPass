import os

# Must be set before any app module is imported: Settings() is created at
# import time and validates JWT_SECRET_KEY. Environment variables take
# precedence over .env files, so the suite never depends on a local .env secret.
os.environ["JWT_SECRET_KEY"] = "test-only-jwt-secret-" + "x" * 32
# Most tests log in many times from the same client IP; disable throttling.
# Rate limiting itself is tested by re-enabling the limiter explicitly.
os.environ["RATE_LIMIT_ENABLED"] = "false"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client() -> TestClient:
    """Fixture providing a FastAPI TestClient."""
    with TestClient(app) as test_client:
        yield test_client
