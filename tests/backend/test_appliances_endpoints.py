"""Tests for appliances endpoints."""

import pytest
from datetime import datetime, timedelta
from app.models import User, Family, FamilyMembership, FamilySession, Appliance, FamilyAppliance


@pytest.fixture
def appliance_data(db_session):
    """Create test appliances."""
    appliances = [
        Appliance(
            id="app-1",
            name="Thermometer",
            description="Temperature sensor",
            icon="🌡️",
            category="sensors",
            enabled_by_default=True
        ),
        Appliance(
            id="app-2",
            name="Humidifier",
            description="Humidity control",
            icon="💨",
            category="climate",
            enabled_by_default=False
        ),
        Appliance(
            id="app-3",
            name="Light Bulb",
            description="Smart lighting",
            icon="💡",
            category="lights",
            enabled_by_default=True
        )
    ]
    
    for app in appliances:
        db_session.add(app)
    db_session.commit()
    
    return appliances


@pytest.fixture
def family_with_appliances(db_session, appliance_data):
    """Create a family with appliances enabled."""
    # Create user
    user = User(id="app-user-1", email="appliance@example.com")
    db_session.add(user)
    db_session.flush()
    
    # Create session
    session = FamilySession(
        token_hash="hash-app",
        user_id=user.id,
        expires_at=datetime.utcnow() + timedelta(days=7),
        is_revoked=False,
        token="app-session-token",
        created_at=datetime.utcnow()
    )
    db_session.add(session)
    db_session.flush()
    
    # Create family
    family = Family(id="family-app-1", name="Appliance Test Family")
    db_session.add(family)
    db_session.flush()
    
    # Create membership
    membership = FamilyMembership(
        id="membership-app-1",
        user_id=user.id,
        family_id=family.id,
        role="owner",
        created_at=datetime.utcnow()
    )
    db_session.add(membership)
    db_session.flush()
    
    # Add family appliances
    for app in appliance_data[:2]:
        fa = FamilyAppliance(
            family_id=family.id,
            appliance_id=app.id,
            enabled=(app.id == "app-1"),
            enabled_at=datetime.utcnow()
        )
        db_session.add(fa)
    
    db_session.commit()
    
    return {
        "user": user,
        "family": family,
        "session_token": session.token,
        "cookies": {"session_token": session.token},
        "appliances": appliance_data
    }


def test_list_appliances_public(client, appliance_data):
    """Test listing all appliances (public endpoint)."""
    response = client.get("/api/appliances")
    
    assert response.status_code == 200
    data = response.json()
    
    assert len(data) == 3
    assert data[0]["name"] == "Thermometer"
    assert data[0]["icon"] == "🌡️"
    assert "enabledByDefault" in data[0]


def test_list_appliances_empty(client):
    """Test listing appliances when none exist."""
    response = client.get("/api/appliances")
    
    assert response.status_code == 200
    assert response.json() == []


def test_get_family_appliances(client, family_with_appliances):
    """Test getting family's appliances."""
    response = client.get(
        "/api/family/appliances",
        cookies=family_with_appliances["cookies"]
    )
    
    assert response.status_code == 200
    data = response.json()
    
    assert len(data) == 2
    # First appliance should be enabled
    assert data[0]["id"] == "app-1"
    assert data[0]["enabled"] is True
    # Second appliance should be disabled
    assert data[1]["id"] == "app-2"
    assert data[1]["enabled"] is False


def test_get_family_appliances_unauthenticated(client):
    """Test getting family appliances without authentication."""
    response = client.get("/api/family/appliances")
    
    assert response.status_code == 401


def test_toggle_appliance_enable(client, family_with_appliances):
    """Test enabling an appliance for family."""
    response = client.post(
        "/api/family/appliances/app-2/toggle",
        json={"enabled": True},
        cookies=family_with_appliances["cookies"]
    )
    
    assert response.status_code == 200
    data = response.json()
    
    assert data["id"] == "app-2"
    assert data["name"] == "Humidifier"
    assert data["enabled"] is True


def test_toggle_appliance_disable(client, family_with_appliances):
    """Test disabling an appliance for family."""
    response = client.post(
        "/api/family/appliances/app-1/toggle",
        json={"enabled": False},
        cookies=family_with_appliances["cookies"]
    )
    
    assert response.status_code == 200
    data = response.json()
    
    assert data["id"] == "app-1"
    assert data["enabled"] is False


def test_toggle_appliance_not_exists(client, family_with_appliances):
    """Test toggling appliance that doesn't exist."""
    response = client.post(
        "/api/family/appliances/nonexistent/toggle",
        json={"enabled": True},
        cookies=family_with_appliances["cookies"]
    )
    
    assert response.status_code == 404


def test_toggle_appliance_unauthenticated(client):
    """Test toggling appliance without authentication."""
    response = client.post(
        "/api/family/appliances/app-1/toggle",
        json={"enabled": True}
    )
    
    assert response.status_code == 401


def test_toggle_appliance_persistence(client, family_with_appliances):
    """Test that appliance toggle persists."""
    # First toggle
    response1 = client.post(
        "/api/family/appliances/app-2/toggle",
        json={"enabled": True},
        cookies=family_with_appliances["cookies"]
    )
    assert response1.status_code == 200
    
    # Get family appliances to verify
    response2 = client.get(
        "/api/family/appliances",
        cookies=family_with_appliances["cookies"]
    )
    
    assert response2.status_code == 200
    data = response2.json()
    
    # Find app-2 and verify it's enabled
    app2 = next(a for a in data if a["id"] == "app-2")
    assert app2["enabled"] is True


def test_toggle_new_appliance_for_family(client, family_with_appliances):
    """Test toggling an appliance not yet in family (creates entry)."""
    # app-3 is not in family_with_appliances
    response = client.post(
        "/api/family/appliances/app-3/toggle",
        json={"enabled": True},
        cookies=family_with_appliances["cookies"]
    )
    
    assert response.status_code == 200
    data = response.json()
    
    assert data["id"] == "app-3"
    assert data["name"] == "Light Bulb"
    assert data["enabled"] is True
    
    # Verify it appears in family appliances
    response2 = client.get(
        "/api/family/appliances",
        cookies=family_with_appliances["cookies"]
    )
    
    app_ids = [a["id"] for a in response2.json()]
    assert "app-3" in app_ids
