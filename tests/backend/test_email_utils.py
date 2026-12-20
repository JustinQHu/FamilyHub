"""Tests for email-related utility functions in app/utils/auth.py."""
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock

import pytest
from sqlalchemy import text

from app.models import User, EmailCode, EmailToken, FamilySession


@pytest.fixture
def user(db_session):
    u = User(email="utils@example.com")
    db_session.add(u)
    db_session.commit()
    return u


class TestCreateEmailCode:
    """Tests for create_email_code and related code functions."""

    def test_creates_code_and_returns_it(self, db_session, user):
        from app.utils.auth import create_email_code

        code = create_email_code(user.email, db_session)
        assert len(code) == 6
        assert code.isdigit()

        record = db_session.query(EmailCode).filter_by(email=user.email).order_by(EmailCode.created_at.desc()).first()
        assert record is not None
        assert record.email == user.email
        assert not record.is_used
        assert record.expires_at > datetime.utcnow()

    def test_invalidates_previous_codes(self, db_session, user):
        from app.utils.auth import create_email_code

        create_email_code(user.email, db_session)
        create_email_code(user.email, db_session)

        unused = db_session.query(EmailCode).filter_by(email=user.email, is_used=False).all()
        assert len(unused) == 1

    def test_code_hash_is_deterministic_for_same_inputs(self, db_session, user):
        from app.utils.auth import _code_hash, _code_hash

        hash1 = _code_hash("a@example.com", "123456")
        hash2 = _code_hash("a@example.com", "123456")
        assert hash1 == hash2

    def test_different_codes_produce_different_hashes(self, db_session, user):
        from app.utils.auth import _code_hash

        h1 = _code_hash("a@example.com", "111111")
        h2 = _code_hash("a@example.com", "222222")
        assert h1 != h2


class TestGetActiveEmailCode:
    """Tests for get_active_email_code."""

    def test_returns_latest_unused_unexpired_code(self, db_session, user):
        from app.utils.auth import create_email_code, get_active_email_code

        create_email_code(user.email, db_session)
        active = get_active_email_code(user.email, db_session)
        assert active is not None
        assert active.email == user.email
        assert not active.is_used
        assert active.expires_at > datetime.utcnow()

    def test_exhausted_attempts_are_not_returned(self, db_session, user):
        from app.utils.auth import get_active_email_code, MAX_CODE_ATTEMPTS

        record = EmailCode(
            email=user.email,
            code_hash="fake",
            expires_at=datetime.utcnow() + timedelta(minutes=5),
            attempts=MAX_CODE_ATTEMPTS,
            is_used=False,
        )
        db_session.add(record)
        db_session.commit()

        assert get_active_email_code(user.email, db_session) is None

    def test_expired_codes_are_not_returned(self, db_session, user):
        from app.utils.auth import get_active_email_code

        record = EmailCode(
            email=user.email,
            code_hash="fake",
            expires_at=datetime.utcnow() - timedelta(minutes=1),
            is_used=False,
        )
        db_session.add(record)
        db_session.commit()

        assert get_active_email_code(user.email, db_session) is None

    def test_used_codes_are_not_returned(self, db_session, user):
        from app.utils.auth import get_active_email_code

        record = EmailCode(
            email=user.email,
            code_hash="fake",
            expires_at=datetime.utcnow() + timedelta(minutes=5),
            is_used=True,
        )
        db_session.add(record)
        db_session.commit()

        assert get_active_email_code(user.email, db_session) is None


class TestEmailCodeMatches:
    """Tests for email_code_matches."""

    def test_matches_valid_code(self, db_session, user):
        from app.utils.auth import create_email_code, get_active_email_code, email_code_matches

        code = create_email_code(user.email, db_session)
        record = get_active_email_code(user.email, db_session)
        assert email_code_matches(record, user.email, code)

    def test_rejects_wrong_code(self, db_session, user):
        from app.utils.auth import create_email_code, get_active_email_code, email_code_matches

        code = create_email_code(user.email, db_session)
        record = get_active_email_code(user.email, db_session)
        wrong = "000000" if code != "000000" else "111111"
        assert not email_code_matches(record, user.email, wrong)


class TestEmailVerificationToken:
    """Tests for email verification token functions."""

    def test_create_and_verify_token(self, db_session, user):
        from app.utils.auth import create_email_verification_token, verify_email_token

        token_obj = create_email_verification_token(user.email, db_session)
        assert token_obj.email == user.email
        assert not token_obj.is_used

        verified = verify_email_token(token_obj.token, db_session)
        assert verified == user.email

        # Token should be marked as used
        db_session.refresh(token_obj)
        assert token_obj.is_used

    def test_verify_returns_none_for_invalid_token(self, db_session, user):
        from app.utils.auth import verify_email_token

        assert verify_email_token("nonexistent_token", db_session) is None

    def test_verify_returns_none_for_expired_token(self, db_session, user):
        from app.utils.auth import _hash_token

        token = "old_token"
        token_hash = _hash_token(token)
        record = EmailToken(
            token_hash=token_hash,
            token=token,
            email=user.email,
            expires_at=datetime.utcnow() - timedelta(hours=1),
            is_used=False,
        )
        db_session.add(record)
        db_session.commit()

        from app.utils.auth import verify_email_token
        assert verify_email_token(token, db_session) is None

    def test_verify_returns_none_for_used_token(self, db_session, user):
        from app.utils.auth import _hash_token

        token = "used_token"
        token_hash = _hash_token(token)
        record = EmailToken(
            token_hash=token_hash,
            token=token,
            email=user.email,
            expires_at=datetime.utcnow() + timedelta(hours=1),
            is_used=True,
        )
        db_session.add(record)
        db_session.commit()

        from app.utils.auth import verify_email_token
        assert verify_email_token(token, db_session) is None


class TestSessionTokenFunctions:
    """Tests for session token creation and verification."""

    def test_create_session_token(self, db_session, user):
        from app.utils.auth import create_session_token

        session = create_session_token(user, "family-1", db_session)
        assert session.user_id == user.id
        assert session.active_family_id == "family-1"
        assert not session.is_revoked
        assert session.expires_at > datetime.utcnow()

    def test_create_session_without_family(self, db_session, user):
        from app.utils.auth import create_session_token

        session = create_session_token(user, None, db_session)
        assert session.user_id == user.id
        assert session.active_family_id is None

    def test_verify_valid_session(self, db_session, user):
        from app.utils.auth import create_session_token, verify_session_token

        session = create_session_token(user, "family-1", db_session)
        result = verify_session_token(session.token, db_session)
        assert result is not None
        verified_user, family_id = result
        assert verified_user.id == user.id
        assert family_id == "family-1"

    def test_verify_returns_none_for_invalid_token(self, db_session, user):
        from app.utils.auth import verify_session_token

        assert verify_session_token("invalid_token", db_session) is None

    def test_verify_returns_none_for_expired_session(self, db_session, user):
        from app.utils.auth import _hash_token

        token = "expired_session"
        token_hash = _hash_token(token)
        session = FamilySession(
            token_hash=token_hash,
            token=token,
            user_id=user.id,
            active_family_id="family-1",
            expires_at=datetime.utcnow() - timedelta(hours=1),
            is_revoked=False,
        )
        db_session.add(session)
        db_session.commit()

        from app.utils.auth import verify_session_token
        assert verify_session_token(token, db_session) is None

    def test_verify_returns_none_for_revoked_session(self, db_session, user):
        from app.utils.auth import _hash_token

        token = "revoked_session"
        token_hash = _hash_token(token)
        session = FamilySession(
            token_hash=token_hash,
            token=token,
            user_id=user.id,
            active_family_id="family-1",
            expires_at=datetime.utcnow() + timedelta(hours=1),
            is_revoked=True,
        )
        db_session.add(session)
        db_session.commit()

        from app.utils.auth import verify_session_token
        assert verify_session_token(token, db_session) is None

    def test_clear_session(self, db_session, user):
        from app.utils.auth import create_session_token, clear_session

        session = create_session_token(user, "family-1", db_session)
        clear_session(session.token, db_session)

        from app.utils.auth import verify_session_token
        assert verify_session_token(session.token, db_session) is None

    def test_clear_nonexistent_session_is_noop(self, db_session, user):
        from app.utils.auth import clear_session

        # Should not raise
        clear_session("nonexistent_token", db_session)
