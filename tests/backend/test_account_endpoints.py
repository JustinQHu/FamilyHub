"""Tests for account management endpoints."""

import pytest
from datetime import datetime, timedelta
from app.models import User, Family, FamilyMembership, EmailToken, FamilySession
from app.utils.auth import hash_password


@pytest.fixture
def authenticated_user(db_session):
    """Create an authenticated user and session."""
    user = User(id="test-user-1", email="user@example.com")
    db_session.add(user)
    db_session.flush()
    
    session = FamilySession(
        token_hash="hash123",
        user_id=user.id,
        expires_at=datetime.utcnow() + timedelta(days=7),
        is_revoked=False,
        token="test-session-token",
        created_at=datetime.utcnow()
    )
    db_session.add(session)
    db_session.commit()
    
    return {
        "user": user,
        "session_token": session.token,
        "cookies": {"session_token": session.token}
    }


@pytest.fixture
def family_with_owner(db_session, authenticated_user):
    """Create a family with an owner."""
    family = Family(id="family-1", name="Test Family")
    db_session.add(family)
    db_session.flush()
    
    membership = FamilyMembership(
        id="membership-1",
        user_id=authenticated_user["user"].id,
        family_id=family.id,
        role="owner",
        created_at=datetime.utcnow()
    )
    db_session.add(membership)
    db_session.commit()
    
    return {
        "family": family,
        "owner": authenticated_user["user"],
        "membership": membership
    }


def test_get_account_info_authenticated(client, authenticated_user):
    """Test getting account info when authenticated."""
    response = client.get(
        "/api/account",
        cookies=authenticated_user["cookies"]
    )
    
    assert response.status_code == 200
    data = response.json()
    
    assert data["mode"] == "accounts"
    assert data["account"] is not None
    assert data["account"]["email"] == "user@example.com"
    assert data["account"]["userId"] == "test-user-1"


def test_get_account_info_unauthenticated(client):
    """Test getting account info without authentication."""
    response = client.get("/api/account")
    
    assert response.status_code == 401


def test_create_family(client, authenticated_user):
    """Test creating a new family."""
    response = client.post(
        "/api/account/create-family",
        json={"name": "My New Family"},
        cookies=authenticated_user["cookies"]
    )
    
    assert response.status_code == 200
    data = response.json()
    
    assert data["name"] == "My New Family"
    assert data["role"] == "owner"
    assert "id" in data
    assert "createdAt" in data


def test_create_family_invalid_name(client, authenticated_user):
    """Test creating a family with invalid name."""
    response = client.post(
        "/api/account/create-family",
        json={"name": ""},
        cookies=authenticated_user["cookies"]
    )
    
    assert response.status_code == 400


def test_create_family_unauthenticated(client):
    """Test creating a family without authentication."""
    response = client.post(
        "/api/account/create-family",
        json={"name": "My Family"}
    )
    
    assert response.status_code == 401


def test_invite_member_success(client, family_with_owner):
    """Test successfully inviting a member to family."""
    response = client.post(
        "/api/account/invite-member",
        json={"email": "newmember@example.com"},
        cookies={"session_token": family_with_owner["owner"].sessions[0].token}
    )
    
    assert response.status_code == 200
    data = response.json()
    
    assert data["email"] == "newmember@example.com"
    assert data["status"] == "pending"
    assert "invitationId" in data
    assert "expiresAt" in data


def test_invite_member_not_owner(client, authenticated_user, db_session):
    """Test inviting member when user is not owner."""
    # Create a family and add user as member (not owner)
    family = Family(id="family-2", name="Other Family")
    db_session.add(family)
    db_session.flush()
    
    membership = FamilyMembership(
        id="membership-2",
        user_id=authenticated_user["user"].id,
        family_id=family.id,
        role="member",
        created_at=datetime.utcnow()
    )
    db_session.add(membership)
    db_session.commit()
    
    response = client.post(
        "/api/account/invite-member",
        json={"email": "newmember@example.com"},
        cookies=authenticated_user["cookies"]
    )
    
    assert response.status_code == 403


def test_invite_member_invalid_email(client, family_with_owner):
    """Test inviting with invalid email."""
    response = client.post(
        "/api/account/invite-member",
        json={"email": "not-an-email"},
        cookies={"session_token": family_with_owner["owner"].sessions[0].token}
    )
    
    assert response.status_code == 400


def test_get_account_with_families(client, authenticated_user, db_session):
    """Test account endpoint shows user's families."""
    # Create a family for the user
    family = Family(id="family-3", name="User's Family")
    db_session.add(family)
    db_session.flush()
    
    membership = FamilyMembership(
        id="membership-3",
        user_id=authenticated_user["user"].id,
        family_id=family.id,
        role="owner",
        created_at=datetime.utcnow()
    )
    db_session.add(membership)
    db_session.commit()
    
    response = client.get(
        "/api/account",
        cookies=authenticated_user["cookies"]
    )
    
    assert response.status_code == 200
    data = response.json()
    
    assert len(data["account"]["families"]) == 1
    assert data["account"]["families"][0]["name"] == "User's Family"
    assert data["account"]["families"][0]["role"] == "owner"


def test_switch_family_changes_active_family(client, family_with_owner, authenticated_user, db_session):
    """Switching families updates the active family reported by the account."""
    other = Family(id="family-2", name="Other Family")
    db_session.add(other)
    db_session.flush()
    db_session.add(FamilyMembership(
        id="membership-2", user_id=authenticated_user["user"].id, family_id=other.id,
        role="member", created_at=datetime.utcnow() + timedelta(minutes=1)
    ))
    db_session.commit()

    cookies = authenticated_user["cookies"]
    assert client.get("/api/account", cookies=cookies).json()["account"]["activeFamily"]["id"] == "family-2"

    response = client.post("/api/account/switch-family", json={"familyId": "family-1"}, cookies=cookies)
    assert response.status_code == 200
    assert client.get("/api/account", cookies=cookies).json()["account"]["activeFamily"]["id"] == "family-1"


def test_switch_family_rejects_non_member(client, family_with_owner, authenticated_user, db_session):
    """A user cannot activate a family they do not belong to."""
    db_session.add(Family(id="family-3", name="Stranger Family"))
    db_session.commit()
    response = client.post(
        "/api/account/switch-family", json={"familyId": "family-3"}, cookies=authenticated_user["cookies"]
    )
    assert response.status_code == 404


def _invitation(db_session, email, family_id="family-inv"):
    from app.models import FamilyInvitation
    db_session.add(Family(id=family_id, name="Invite Family"))
    db_session.flush()
    inviter = User(id="inviter-1", email="inviter@example.com", name="Inviter")
    db_session.add(inviter)
    db_session.flush()
    invitation = FamilyInvitation(
        id="inv-1", family_id=family_id, email=email, invited_by_id=inviter.id,
        expires_at=datetime.utcnow() + timedelta(days=7)
    )
    db_session.add(invitation)
    db_session.commit()
    return invitation


def test_account_lists_pending_invitations_and_join(client, authenticated_user, db_session):
    """A user sees invitations for their email and can join directly."""
    _invitation(db_session, "USER@example.com")
    cookies = authenticated_user["cookies"]

    account = client.get("/api/account", cookies=cookies).json()["account"]
    assert [i["familyName"] for i in account["invitations"]] == ["Invite Family"]

    assert client.post("/api/account/join-family", json={"invitationId": "inv-1"}, cookies=cookies).status_code == 200
    account = client.get("/api/account", cookies=cookies).json()["account"]
    assert account["invitations"] == []
    assert account["activeFamily"]["id"] == "family-inv"


def test_join_family_rejects_invitation_for_other_email(client, authenticated_user, db_session):
    """An invitation addressed to someone else cannot be accepted."""
    _invitation(db_session, "someone-else@example.com")
    response = client.post(
        "/api/account/join-family", json={"invitationId": "inv-1"}, cookies=authenticated_user["cookies"]
    )
    assert response.status_code == 404
