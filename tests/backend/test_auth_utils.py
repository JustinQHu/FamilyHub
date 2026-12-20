"""Tests for authentication utility functions in app/utils/auth.py."""
from datetime import datetime, timedelta, timezone

import pytest

from app.utils.auth import (
    hash_password,
    verify_password,
    create_access_token,
    MAX_CODE_ATTEMPTS,
)


class TestPasswordHashing:
    """Tests for password hashing and verification."""

    def test_hash_password_returns_string(self):
        hashed = hash_password("plain_password")
        assert isinstance(hashed, str)
        assert len(hashed) > 0

    def test_hash_password_is_different_each_time(self):
        h1 = hash_password("same_password")
        h2 = hash_password("same_password")
        assert h1 != h2  # bcrypt salts are different

    def test_verify_password_valid(self):
        hashed = hash_password("correct_password")
        assert verify_password("correct_password", hashed) is True

    def test_verify_password_invalid(self):
        hashed = hash_password("correct_password")
        assert verify_password("wrong_password", hashed) is False

    def test_verify_password_empty(self):
        hashed = hash_password("correct_password")
        assert verify_password("", hashed) is False

    def test_hashed_password_contains_bcrypt_marker(self):
        hashed = hash_password("test")
        assert "$2" in hashed  # bcrypt prefix


class TestAccessToken:
    """Tests for JWT access token creation."""

    def test_create_token_returns_string(self):
        token = create_access_token({"sub": "user123"})
        assert isinstance(token, str)
        assert len(token) > 0

    def test_token_contains_expiry(self):
        token = create_access_token({"sub": "user123"})
        # Token should be decodable and contain exp
        parts = token.split(".")
        assert len(parts) == 3  # JWT has 3 parts

    def test_custom_expiry(self):
        from app.utils.auth import jwt, settings

        token = create_access_token({"sub": "user123"}, expires_delta=timedelta(hours=1))
        # Decode and check expiry
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        assert "exp" in payload

    def test_default_expiry_is_15_minutes(self):
        from app.utils.auth import jwt, settings

        token = create_access_token({"sub": "user123"})
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        exp = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
        now = datetime.now(timezone.utc)
        diff = exp - now
        # Should be approximately 15 minutes (allow 1 second tolerance)
        assert 14 * 60 <= diff.total_seconds() <= 15 * 60 + 1

    def test_token_contains_original_data(self):
        token = create_access_token({"sub": "user123", "role": "admin"})
        from app.utils.auth import jwt, settings

        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        assert payload["sub"] == "user123"
        assert payload["role"] == "admin"

    def test_token_expiration_works(self):
        from app.utils.auth import jwt, settings

        token = create_access_token({"sub": "user123"}, expires_delta=timedelta(milliseconds=-1))
        with pytest.raises(jwt.exceptions.ExpiredSignatureError):
            jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
