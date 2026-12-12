"""Tests for settings validation (JWT secret, DEBUG default)."""

import pytest
from pydantic import ValidationError

from app.core.config import Settings

VALID_SECRET = "a" * 64


def _settings(**kwargs) -> Settings:
    # _env_file=None: don't let a developer's local .env influence the test
    return Settings(_env_file=None, **kwargs)


class TestJwtSecretValidation:

    @pytest.mark.parametrize("secret", ["", "   "])
    def test_empty_secret_rejected(self, secret):
        with pytest.raises(ValidationError, match="JWT_SECRET_KEY is not set"):
            _settings(JWT_SECRET_KEY=secret)

    def test_placeholder_secret_rejected(self):
        with pytest.raises(ValidationError, match="placeholder"):
            _settings(JWT_SECRET_KEY="your_jwt_secret_key_here")

    def test_short_secret_rejected(self):
        with pytest.raises(ValidationError, match="at least 32"):
            _settings(JWT_SECRET_KEY="x" * 31)

    def test_missing_secret_rejected(self, monkeypatch):
        monkeypatch.delenv("JWT_SECRET_KEY", raising=False)
        with pytest.raises(ValidationError, match="JWT_SECRET_KEY is not set"):
            _settings()

    def test_32_char_secret_accepted(self):
        assert _settings(JWT_SECRET_KEY="x" * 32).JWT_SECRET_KEY == "x" * 32

    def test_openssl_hex_secret_accepted(self):
        assert _settings(JWT_SECRET_KEY=VALID_SECRET).JWT_SECRET_KEY == VALID_SECRET


class TestDefaults:

    def test_debug_defaults_to_false(self, monkeypatch):
        monkeypatch.delenv("DEBUG", raising=False)
        assert _settings(JWT_SECRET_KEY=VALID_SECRET).DEBUG is False

    def test_rate_limit_enabled_by_default(self, monkeypatch):
        monkeypatch.delenv("RATE_LIMIT_ENABLED", raising=False)
        assert _settings(JWT_SECRET_KEY=VALID_SECRET).RATE_LIMIT_ENABLED is True
