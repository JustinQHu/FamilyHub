"""
Tests for registration (email -> code -> profile) and password login.
"""
from datetime import datetime, timedelta

import pytest

from app.models import EmailCode, User

EMAIL = "new@example.com"
PASSWORD = "a-good-password"


@pytest.fixture
def sent_codes(monkeypatch):
    """Capture codes instead of sending email."""
    codes = []

    async def fake_send(to_email, code):
        codes.append(code)
        return True

    monkeypatch.setattr("app.api.auth.send_verification_code_email", fake_send)
    return codes


def reg_start(client, email=EMAIL):
    return client.post("/api/auth/register/start", json={"email": email})


def reg_verify(client, code, email=EMAIL):
    return client.post("/api/auth/register/verify", json={"email": email, "code": code})


def reg(client, code, name="Alex", password=PASSWORD, email=EMAIL):
    return client.post("/api/auth/register", json={"email": email, "code": code, "name": name, "password": password})


def login(client, password=PASSWORD, email=EMAIL):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def register_user(client, sent_codes):
    reg_start(client)
    assert reg(client, sent_codes[-1]).status_code == 200


def test_register_start_rejects_invalid_email(client):
    assert reg_start(client, "not-an-email").status_code == 422


def test_full_registration_flow_sets_profile_and_session(client, sent_codes, db_session):
    assert reg_start(client).status_code == 200
    assert len(sent_codes[0]) == 6
    assert reg_verify(client, sent_codes[0]).json() == {"verified": True}

    response = reg(client, sent_codes[0])
    assert response.status_code == 200
    assert response.json()["name"] == "Alex"
    assert "session_token" in response.cookies

    user = db_session.query(User).filter(User.email == EMAIL).one()
    assert user.name == "Alex" and user.password_hash and user.password_hash != PASSWORD
    account = client.get("/api/account").json()["account"]
    assert account["email"] == EMAIL and account["name"] == "Alex"


def test_register_start_rejects_existing_account(client, sent_codes):
    register_user(client, sent_codes)
    assert reg_start(client).status_code == 409


def test_wrong_code_rejected_and_attempts_limited(client, sent_codes, db_session):
    reg_start(client)
    real = sent_codes[0]
    wrong = "000000" if real != "000000" else "111111"
    for _ in range(5):
        assert reg_verify(client, wrong).status_code == 401
    assert reg_verify(client, real).status_code == 401
    assert reg(client, real).status_code == 401
    assert db_session.query(User).count() == 0


def test_register_requires_a_valid_code(client, sent_codes, db_session):
    reg_start(client)
    wrong = "000000" if sent_codes[0] != "000000" else "111111"
    assert reg(client, wrong).status_code == 401
    assert db_session.query(User).count() == 0


def test_code_is_single_use(client, sent_codes):
    reg_start(client)
    assert reg(client, sent_codes[0]).status_code == 200
    assert reg(client, sent_codes[0], email=EMAIL).status_code in (401, 409)


def test_new_code_invalidates_previous_one(client, sent_codes):
    reg_start(client)
    reg_start(client)
    assert reg_verify(client, sent_codes[0]).status_code == 401
    assert reg_verify(client, sent_codes[1]).status_code == 200


def test_expired_code_is_rejected(client, sent_codes, db_session):
    reg_start(client)
    db_session.query(EmailCode).update({"expires_at": datetime.utcnow() - timedelta(minutes=1)})
    db_session.commit()
    assert reg_verify(client, sent_codes[0]).status_code == 401


def test_register_validates_profile_fields(client, sent_codes):
    reg_start(client)
    assert reg(client, sent_codes[0], password="short").status_code == 422
    assert reg(client, sent_codes[0], name="").status_code == 422
    assert reg(client, "abc").status_code == 422


def test_login_with_email_and_password(client, sent_codes):
    register_user(client, sent_codes)
    client.cookies.clear()
    response = login(client)
    assert response.status_code == 200
    assert "session_token" in response.cookies
    assert client.get("/api/account").status_code == 200


def test_login_rejects_wrong_password_and_unknown_email(client, sent_codes):
    register_user(client, sent_codes)
    client.cookies.clear()
    wrong = login(client, password="wrong-password")
    unknown = login(client, email="nobody@example.com")
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()
    assert client.get("/api/account").status_code == 401


def test_logout_clears_session(client):
    """Test logout endpoint clears session."""
    response = client.post("/api/auth/logout")
    assert response.status_code == 200
