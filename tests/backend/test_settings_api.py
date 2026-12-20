"""Tests for settings API endpoints."""
from datetime import datetime, timedelta

import pytest

from app.models import User, Family, FamilyMembership, FamilySession, UserPreferences, FamilySettings


@pytest.fixture
def family_and_user(db_session):
    family = Family(id="myfamily", name="Test Family")
    owner = User(id="owner", email="owner@example.com")
    member = User(id="member", email="member@example.com")
    db_session.add_all([family, owner, member])
    db_session.flush()
    db_session.add_all([
        FamilyMembership(family_id="myfamily", user_id="owner", role="owner"),
        FamilyMembership(family_id="myfamily", user_id="member", role="member"),
        FamilySession(token_hash="owner", token="owner", user_id="owner", active_family_id="myfamily",
                      expires_at=datetime.utcnow() + timedelta(days=1)),
        FamilySession(token_hash="member", token="member", user_id="member", active_family_id="myfamily",
                      expires_at=datetime.utcnow() + timedelta(days=1)),
    ])
    db_session.commit()
    return {"owner": {"session_token": "owner"}, "member": {"session_token": "member"}}


class TestGetUserPreferences:
    """Tests for GET /settings/user endpoint."""

    def test_returns_none_values_when_no_preferences(self, client, family_and_user):
        result = client.get("/api/settings/user", cookies=family_and_user["owner"])
        assert result.status_code == 200
        data = result.json()
        assert data == {"locale": None, "theme": None, "familyNotifications": True, "plannerNotifications": True}

    def test_returns_stored_preferences(self, client, family_and_user, db_session):
        from app.models import UserPreferences

        prefs = UserPreferences(
            user_id="owner",
            locale="zh",
            theme="dark",
            family_notifications=False,
            planner_notifications=False,
        )
        db_session.add(prefs)
        db_session.commit()

        result = client.get("/api/settings/user", cookies=family_and_user["owner"])
        assert result.status_code == 200
        data = result.json()
        assert data["locale"] == "zh"
        assert data["theme"] == "dark"
        assert data["familyNotifications"] is False
        assert data["plannerNotifications"] is False


class TestUpdateUserPreferences:
    """Tests for PUT /settings/user endpoint."""

    def test_updates_all_preferences(self, client, family_and_user):
        result = client.put(
            "/api/settings/user",
            cookies=family_and_user["owner"],
            json={"locale": "en", "theme": "light", "familyNotifications": False, "plannerNotifications": False},
        )
        assert result.status_code == 200
        data = result.json()
        assert data["locale"] == "en"
        assert data["theme"] == "light"
        assert data["familyNotifications"] is False
        assert data["plannerNotifications"] is False

    def test_creates_preferences_when_missing(self, client, family_and_user, db_session):
        from app.models import UserPreferences

        result = client.put(
            "/api/settings/user",
            cookies=family_and_user["member"],
            json={"locale": "zh", "theme": "dark", "familyNotifications": True, "plannerNotifications": True},
        )
        assert result.status_code == 200

        prefs = db_session.query(UserPreferences).filter_by(user_id="member").first()
        assert prefs is not None
        assert prefs.locale == "zh"
        assert prefs.theme == "dark"

    def test_partial_update_requires_non_null(self, client, family_and_user):
        # Providing a field with None should raise 422
        result = client.put(
            "/api/settings/user",
            cookies=family_and_user["owner"],
            json={"locale": None},
        )
        assert result.status_code == 422

    def test_partial_update_with_valid_values(self, client, family_and_user):
        result = client.put(
            "/api/settings/user",
            cookies=family_and_user["owner"],
            json={"locale": "en", "theme": "dark", "familyNotifications": True, "plannerNotifications": True},
        )
        assert result.status_code == 200

    def test_invalid_theme_rejected(self, client, family_and_user):
        result = client.put(
            "/api/settings/user",
            cookies=family_and_user["owner"],
            json={"locale": "en", "theme": "purple", "familyNotifications": True, "plannerNotifications": True},
        )
        assert result.status_code == 422

    def test_invalid_locale_rejected(self, client, family_and_user):
        result = client.put(
            "/api/settings/user",
            cookies=family_and_user["owner"],
            json={"locale": "ja", "theme": "light", "familyNotifications": True, "plannerNotifications": True},
        )
        assert result.status_code == 422

    def test_extra_fields_rejected(self, client, family_and_user):
        result = client.put(
            "/api/settings/user",
            cookies=family_and_user["owner"],
            json={"locale": "en", "theme": "light", "familyNotifications": True, "plannerNotifications": True, "extra": "field"},
        )
        assert result.status_code == 422

    def test_no_fields_provided_rejected(self, client, family_and_user):
        result = client.put(
            "/api/settings/user",
            cookies=family_and_user["owner"],
            json={},
        )
        assert result.status_code == 422

    def test_unset_field_rejected(self, client, family_and_user):
        result = client.put(
            "/api/settings/user",
            cookies=family_and_user["owner"],
            json={"locale": "en", "theme": "light", "familyNotifications": None, "plannerNotifications": True},
        )
        assert result.status_code == 422


class TestFamilySettings:
    """Tests for family settings endpoints."""

    def test_get_family_settings_default_timezone(self, client, family_and_user):
        result = client.get("/api/family/settings", cookies=family_and_user["owner"])
        assert result.status_code == 200
        data = result.json()
        assert data["name"] == "Test Family"
        assert data["timezone"] == "UTC"

    def test_get_family_settings_with_settings(self, client, family_and_user, db_session):
        from app.models import FamilySettings

        settings = FamilySettings(family_id="myfamily", timezone="America/New_York")
        db_session.add(settings)
        db_session.commit()

        result = client.get("/api/family/settings", cookies=family_and_user["owner"])
        assert result.status_code == 200
        data = result.json()
        assert data["timezone"] == "America/New_York"

    def test_update_family_settings_creates_settings(self, client, family_and_user):
        result = client.put(
            "/api/family/settings",
            cookies=family_and_user["owner"],
            json={"name": "Updated Family", "timezone": "Europe/London"},
        )
        assert result.status_code == 200
        data = result.json()
        assert data["name"] == "Updated Family"
        assert data["timezone"] == "Europe/London"

    def test_update_family_settings_updates_existing(self, client, family_and_user, db_session):
        from app.models import FamilySettings

        settings = FamilySettings(family_id="myfamily", timezone="Asia/Tokyo")
        db_session.add(settings)
        db_session.commit()

        result = client.put(
            "/api/family/settings",
            cookies=family_and_user["owner"],
            json={"name": "Tokyo Family", "timezone": "America/Los_Angeles"},
        )
        assert result.status_code == 200
        data = result.json()
        assert data["name"] == "Tokyo Family"
        assert data["timezone"] == "America/Los_Angeles"

    def test_non_owner_cannot_update_family_settings(self, client, family_and_user):
        result = client.put(
            "/api/family/settings",
            cookies=family_and_user["member"],
            json={"name": "Hacked Family", "timezone": "UTC"},
        )
        assert result.status_code == 403

    def test_invalid_timezone_rejected(self, client, family_and_user):
        result = client.put(
            "/api/family/settings",
            cookies=family_and_user["owner"],
            json={"name": "Family", "timezone": "Not/AValidZone"},
        )
        assert result.status_code == 422

    def test_blank_name_rejected(self, client, family_and_user):
        result = client.put(
            "/api/family/settings",
            cookies=family_and_user["owner"],
            json={"name": "   ", "timezone": "UTC"},
        )
        assert result.status_code == 422

    def test_name_is_trimmed(self, client, family_and_user):
        result = client.put(
            "/api/family/settings",
            cookies=family_and_user["owner"],
            json={"name": "  Trimmed Family  ", "timezone": "UTC"},
        )
        assert result.status_code == 200
        assert result.json()["name"] == "Trimmed Family"

    def test_get_family_settings_non_owner(self, client, family_and_user):
        result = client.get("/api/family/settings", cookies=family_and_user["member"])
        assert result.status_code == 200

    def test_audit_log_created_on_family_update(self, client, family_and_user, db_session):
        from app.models import FamilyAuditLog

        client.put(
            "/api/family/settings",
            cookies=family_and_user["owner"],
            json={"name": "Audited Family", "timezone": "UTC"},
        )
        logs = db_session.query(FamilyAuditLog).filter_by(action="family.settings").all()
        assert len(logs) >= 1
        assert logs[-1].family_id == "myfamily"
