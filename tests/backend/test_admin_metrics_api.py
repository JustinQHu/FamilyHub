"""Tests for the platform-admin metrics API (GET /api/admin/metrics/*)."""
from datetime import datetime, timedelta

import pytest

from app.config import settings
from app.models import (
    EmailCode,
    Family,
    FamilyApp,
    FamilyAuditLog,
    FamilyMembership,
    FamilySession,
    PlannerItem,
    PlannerItemCompletion,
    User,
)


@pytest.fixture
def admin_allowlist(monkeypatch):
    monkeypatch.setattr(settings, "ADMIN_EMAILS", ["admin@example.com"])
    yield


@pytest.fixture
def seeded(db_session):
    now = datetime.utcnow()
    admin = User(id="admin", email="admin@example.com", name="Admin")
    member = User(id="member", email="member@example.com", name="Member")
    family = Family(id="fam1", name="Smith Family")
    app = FamilyApp(id="app1", family_id="fam1", template="activity-planner", name="Planner")
    item = PlannerItem(
        id="item1", family_id="fam1", app_id="app1", description="Dinner",
        category="food", status="completed", completion_count=2,
        created_by_id="member", last_completed_at=now, last_completed_by_id="member",
    )
    db_session.add_all([admin, member, family, app, item])
    db_session.flush()
    db_session.add_all([
        FamilyMembership(family_id="fam1", user_id="admin", role="owner"),
        FamilyMembership(family_id="fam1", user_id="member", role="member"),
        FamilySession(token_hash="admin", token="admin", user_id="admin",
                      active_family_id="fam1", expires_at=now + timedelta(days=1)),
        FamilySession(token_hash="member", token="member", user_id="member",
                      active_family_id="fam1", expires_at=now + timedelta(days=1)),
        # Revoked and expired sessions must not count as active.
        FamilySession(token_hash="revoked", token="revoked", user_id="member",
                      is_revoked=True, expires_at=now + timedelta(days=1)),
        FamilySession(token_hash="expired", token="expired", user_id="member",
                      expires_at=now - timedelta(days=1)),
        # Recent activity (in window) and old activity (outside a 30-day window).
        FamilyAuditLog(family_id="fam1", actor_id="member", app_id="app1",
                       action="planner.completed", resource_id="item1", created_at=now),
        FamilyAuditLog(family_id="fam1", actor_id="member", app_id="app1",
                       action="planner.created", resource_id="item1",
                       created_at=now - timedelta(days=60)),
        PlannerItemCompletion(id="c1", item_id="item1", completed_by_id="member", completed_at=now),
        PlannerItemCompletion(id="c2", item_id="item1", completed_by_id="admin",
                              completed_at=now - timedelta(days=60)),
        # One pending, one used, one expired email code.
        EmailCode(id="e1", email="new@example.com", code_hash="h1",
                  expires_at=now + timedelta(minutes=15), is_used=False),
        EmailCode(id="e2", email="used@example.com", code_hash="h2",
                  expires_at=now + timedelta(minutes=15), is_used=True),
        EmailCode(id="e3", email="old@example.com", code_hash="h3",
                  expires_at=now - timedelta(minutes=1), is_used=False),
    ])
    db_session.commit()
    return {"admin": {"session_token": "admin"}, "member": {"session_token": "member"}}


class TestAccessControl:
    def test_unauthenticated_is_401(self, client, admin_allowlist, seeded):
        assert client.get("/api/admin/metrics/overview").status_code == 401

    def test_non_admin_is_403(self, client, admin_allowlist, seeded):
        assert client.get("/api/admin/metrics/overview", cookies=seeded["member"]).status_code == 403

    def test_empty_allowlist_is_fail_closed(self, client, monkeypatch, seeded):
        monkeypatch.setattr(settings, "ADMIN_EMAILS", [])
        assert client.get("/api/admin/metrics/overview", cookies=seeded["admin"]).status_code == 403

    def test_admin_can_access(self, client, admin_allowlist, seeded):
        assert client.get("/api/admin/metrics/overview", cookies=seeded["admin"]).status_code == 200


class TestOverview:
    def test_overview_counts(self, client, admin_allowlist, seeded):
        data = client.get("/api/admin/metrics/overview?days=30", cookies=seeded["admin"]).json()
        assert data["totalUsers"] == 2
        assert data["newUsers"] == 2
        assert data["activeUsers"] == 1  # only member acted in the window
        assert data["totalFamilies"] == 1
        assert data["newFamilies"] == 1
        assert data["activeFamilies"] == 1
        assert data["totalMemberships"] == 2
        assert data["totalPlannerItems"] == 1
        assert data["plannerCompletions"] == 1  # only the recent completion
        assert data["activeSessions"] == 2  # revoked + expired excluded
        assert data["totalSessions"] == 4
        assert data["pendingEmailCodes"] == 1  # used + expired excluded
        assert data["totalEmailCodes"] == 3
        assert data["totalFamilyApps"] == 1

    def test_invalid_days_rejected(self, client, admin_allowlist, seeded):
        assert client.get("/api/admin/metrics/overview?days=0", cookies=seeded["admin"]).status_code == 422
        assert client.get("/api/admin/metrics/overview?days=366", cookies=seeded["admin"]).status_code == 422


class TestUsers:
    def test_users_paginated_with_activity(self, client, admin_allowlist, seeded):
        data = client.get("/api/admin/metrics/users?limit=1&offset=0", cookies=seeded["admin"]).json()
        assert data["total"] == 2
        assert len(data["users"]) == 1
        assert data["limit"] == 1 and data["offset"] == 0
        member = client.get("/api/admin/metrics/users?limit=10", cookies=seeded["admin"]).json()
        by_id = {u["id"]: u for u in member["users"]}
        assert by_id["member"]["familyCount"] == 1
        assert by_id["member"]["lastActiveAt"] is not None
        assert by_id["admin"]["lastActiveAt"] is None

    def test_users_limit_capped(self, client, admin_allowlist, seeded):
        assert client.get("/api/admin/metrics/users?limit=101", cookies=seeded["admin"]).status_code == 422


class TestFamilies:
    def test_family_metrics(self, client, admin_allowlist, seeded):
        data = client.get("/api/admin/metrics/families", cookies=seeded["admin"]).json()
        assert data["total"] == 1
        family = data["families"][0]
        assert family["name"] == "Smith Family"
        assert family["memberCount"] == 2
        assert family["plannerItemCount"] == 1
        assert family["completionCount"] == 2
        assert family["lastActivityAt"] is not None


class TestPlanner:
    def test_planner_metrics(self, client, admin_allowlist, seeded):
        data = client.get("/api/admin/metrics/planner?days=30", cookies=seeded["admin"]).json()
        assert data["totalItems"] == 1
        assert data["completedItems"] == 1
        assert data["totalCompletions"] == 2
        assert data["completionsInWindow"] == 1
        assert data["completionsByDay"] == [
            {"date": datetime.utcnow().date().isoformat(), "completions": 1}
        ]
        assert data["topItems"][0]["itemId"] == "item1"
        assert data["topItems"][0]["completionCount"] == 2
        assert data["completionsByMember"] == [
            {"userId": "member", "email": "member@example.com", "name": "Member", "completions": 1}
        ]


class TestActivity:
    def test_activity_newest_first(self, client, admin_allowlist, seeded):
        data = client.get("/api/admin/metrics/activity", cookies=seeded["admin"]).json()
        assert data["total"] == 2
        assert data["entries"][0]["action"] == "planner.completed"
        assert data["entries"][0]["familyName"] == "Smith Family"
        assert data["entries"][0]["actorEmail"] == "member@example.com"

    def test_activity_action_filter(self, client, admin_allowlist, seeded):
        data = client.get("/api/admin/metrics/activity?action=planner.created",
                          cookies=seeded["admin"]).json()
        assert data["total"] == 1
        assert data["entries"][0]["action"] == "planner.created"


class TestHealth:
    def test_health(self, client, admin_allowlist, seeded):
        data = client.get("/api/admin/metrics/health", cookies=seeded["admin"]).json()
        assert data["status"] == "ok"
        assert data["database"] == "sqlite"
        assert data["tableCounts"]["users"] == 2
        assert data["tableCounts"]["family_audit_logs"] == 2
