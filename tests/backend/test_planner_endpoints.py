"""Tests for planner endpoints."""

import json
import pytest
from datetime import datetime, timedelta
from app.models import User, Family, FamilyMembership, FamilySession, FamilyPlanner


@pytest.fixture
def family_with_authenticated_member(db_session):
    """Create a family with an authenticated member."""
    # Create user
    user = User(id="planner-user-1", email="planner@example.com")
    db_session.add(user)
    db_session.flush()
    
    # Create session
    session = FamilySession(
        token_hash="hash-planner",
        user_id=user.id,
        expires_at=datetime.utcnow() + timedelta(days=7),
        is_revoked=False,
        token="planner-session-token",
        created_at=datetime.utcnow()
    )
    db_session.add(session)
    db_session.flush()
    
    # Create family
    family = Family(id="family-planner-1", name="Planner Test Family")
    db_session.add(family)
    db_session.flush()
    
    # Create membership
    membership = FamilyMembership(
        id="membership-planner-1",
        user_id=user.id,
        family_id=family.id,
        role="owner",
        created_at=datetime.utcnow()
    )
    db_session.add(membership)
    db_session.commit()
    
    return {
        "user": user,
        "family": family,
        "session_token": session.token,
        "cookies": {"session_token": session.token}
    }


def test_get_planner_creates_default(client, family_with_authenticated_member):
    """Test getting planner creates a default planner if none exists."""
    response = client.get(
        "/api/planner",
        cookies=family_with_authenticated_member["cookies"]
    )
    
    assert response.status_code == 200
    data = response.json()
    
    assert data["state"]["pendingItems"] == []
    assert data["state"]["completedItems"] == []
    assert data["revision"] == 0
    assert "updatedAt" in data


def test_get_planner_unauthenticated(client):
    """Test getting planner without authentication."""
    response = client.get("/api/planner")
    
    assert response.status_code == 401


def test_update_planner_success(client, family_with_authenticated_member):
    """Test updating planner successfully."""
    update_data = {
        "state": {
            "pendingItems": [{"id": "1", "task": "Buy groceries"}],
            "completedItems": []
        }
    }
    
    response = client.put(
        "/api/planner",
        json=update_data,
        cookies=family_with_authenticated_member["cookies"]
    )
    
    assert response.status_code == 200
    data = response.json()
    
    assert len(data["state"]["pendingItems"]) == 1
    assert data["state"]["pendingItems"][0]["task"] == "Buy groceries"
    assert data["revision"] == 1
    assert "updatedAt" in data


def test_update_planner_keeps_selected_item(client, family_with_authenticated_member):
    """The spinner's selected activity round-trips through the planner state."""
    cookies = family_with_authenticated_member["cookies"]
    state = {
        "pendingItems": [{"name": "Hike", "count": 0}],
        "completedItems": [],
        "selectedItem": "Hike",
    }
    client.put("/api/planner", json={"state": state}, cookies=cookies)

    data = client.get("/api/planner", cookies=cookies).json()

    assert data["state"]["selectedItem"] == "Hike"


def test_update_planner_revision_conflict(client, family_with_authenticated_member, db_session):
    """Test updating planner with wrong revision number."""
    # First, create a planner with revision 2
    family = family_with_authenticated_member["family"]
    
    planner = FamilyPlanner(
        family_id=family.id,
        state_json=json.dumps({"pendingItems": [], "completedItems": []}),
        revision=2,
        updated_at=datetime.utcnow()
    )
    db_session.add(planner)
    db_session.commit()
    
    # Try to update with expected_revision=1 (conflict)
    update_data = {
        "state": {
            "pendingItems": [{"id": "1", "task": "New task"}],
            "completedItems": []
        }
    }
    
    response = client.put(
        "/api/planner?expected_revision=1",
        json=update_data,
        cookies=family_with_authenticated_member["cookies"]
    )
    
    assert response.status_code == 409


def test_update_planner_increments_revision(client, family_with_authenticated_member):
    """Test that revision increments on each update."""
    update_data = {
        "state": {
            "pendingItems": [{"id": "1", "task": "Task 1"}],
            "completedItems": []
        }
    }
    
    # First update
    response1 = client.put(
        "/api/planner",
        json=update_data,
        cookies=family_with_authenticated_member["cookies"]
    )
    assert response1.status_code == 200
    assert response1.json()["revision"] == 1
    
    # Second update
    update_data["state"]["pendingItems"].append({"id": "2", "task": "Task 2"})
    
    response2 = client.put(
        "/api/planner",
        json=update_data,
        cookies=family_with_authenticated_member["cookies"]
    )
    assert response2.status_code == 200
    assert response2.json()["revision"] == 2


def test_update_planner_unauthenticated(client):
    """Test updating planner without authentication."""
    update_data = {
        "state": {
            "pendingItems": [],
            "completedItems": []
        }
    }
    
    response = client.put(
        "/api/planner",
        json=update_data
    )
    
    assert response.status_code == 401


def test_get_planner_persistence(client, family_with_authenticated_member):
    """Test that planner state persists across requests."""
    # Update planner
    update_data = {
        "state": {
            "pendingItems": [{"id": "1", "task": "Persistent task"}],
            "completedItems": [{"id": "2", "task": "Completed task"}]
        }
    }
    
    response1 = client.put(
        "/api/planner",
        json=update_data,
        cookies=family_with_authenticated_member["cookies"]
    )
    assert response1.status_code == 200
    revision1 = response1.json()["revision"]
    
    # Get planner
    response2 = client.get(
        "/api/planner",
        cookies=family_with_authenticated_member["cookies"]
    )
    
    assert response2.status_code == 200
    data = response2.json()
    
    assert len(data["state"]["pendingItems"]) == 1
    assert data["state"]["pendingItems"][0]["task"] == "Persistent task"
    assert len(data["state"]["completedItems"]) == 1
    assert data["revision"] == revision1
