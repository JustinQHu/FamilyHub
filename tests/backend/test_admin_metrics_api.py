"""Tests for the platform-admin metrics API (GET /api/admin/metrics/*)."""
from datetime import datetime, timedelta

import pytest

from app.config import settings
from app.models import (
    Appliance,
    EmailCode,
    Family,
    FamilyApp,
    FamilyAppliance,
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
    appliance_on = Appliance(id="appliance1", name="Lamp", description="Desk lamp",
                             icon="💡", category="light")
    appliance_off = Appliance(id="appliance2", name="Fan", description="Ceiling fan",
                              icon="🌀", category="climate")
    db_session.add_all([admin, member, family, app, item, appliance_on, appliance_off])
    db_session.flush()
    db_session.add_all([
        FamilyAppliance(family_id="fam1", appliance_id="appliance1", enabled=True),
        FamilyAppliance(family_id="fam1", appliance_id="appliance2", enabled=False),
    ])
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

    @pytest.mark.parametrize("path", [
        "/api/admin/metrics/users",
        "/api/admin/metrics/families",
        "/api/admin/metrics/planner",
        "/api/admin/metrics/activity",
        "/api/admin/metrics/health",
        "/api/admin/metrics/trends",
    ])
    def test_non_admin_is_403_on_all_endpoints(self, client, admin_allowlist, seeded, path):
        assert client.get(path, cookies=seeded["member"]).status_code == 403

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
        assert data["enabledAppliances"] == 1  # disabled appliance excluded

    def test_invalid_days_rejected(self, client, admin_allowlist, seeded):
        assert client.get("/api/admin/metrics/overview?days=0", cookies=seeded["admin"]).status_code == 422
        assert client.get("/api/admin/metrics/overview?days=366", cookies=seeded["admin"]).status_code == 422

    def test_active_counts_distinct_actors(self, client, admin_allowlist, seeded, db_session):
        # A second distinct actor in-window (plus a duplicate member event)
        # must count once per actor, not once per audit-log row.
        now = datetime.utcnow()
        db_session.add_all([
            FamilyAuditLog(family_id="fam1", actor_id="admin", app_id="app1",
                           action="planner.created", resource_id="item1", created_at=now),
            FamilyAuditLog(family_id="fam1", actor_id="member", app_id="app1",
                           action="planner.created", resource_id="item1", created_at=now),
        ])
        db_session.commit()
        data = client.get("/api/admin/metrics/overview?days=30", cookies=seeded["admin"]).json()
        assert data["activeUsers"] == 2
        assert data["activeFamilies"] == 1


class TestTrends:
    def test_daily_counts_are_distinct_zero_filled_and_bounded(
        self, client, admin_allowlist, seeded, db_session, monkeypatch
    ):
        from app.api import metrics

        now = datetime(2050, 1, 3, 12)
        monkeypatch.setattr(metrics, "_now", lambda: now)
        db_session.add_all([
            User(id="trend-user-1", email="trend1@example.com", created_at=datetime(2050, 1, 1)),
            User(id="trend-user-2", email="trend2@example.com", created_at=datetime(2050, 1, 3, 10)),
            User(id="trend-future", email="future@example.com", created_at=datetime(2050, 1, 3, 13)),
            Family(id="trend-family-1", name="One", created_at=datetime(2050, 1, 1, 9)),
            Family(id="trend-family-2", name="Two", created_at=datetime(2050, 1, 3, 11)),
        ])
        db_session.flush()
        db_session.add_all([
            FamilyAuditLog(family_id="trend-family-1", actor_id="trend-user-1",
                           action="planner.created", created_at=datetime(2050, 1, 2, 1)),
            FamilyAuditLog(family_id="trend-family-1", actor_id="trend-user-1",
                           action="planner.created", created_at=datetime(2050, 1, 2, 2)),
            FamilyAuditLog(family_id="trend-family-1", actor_id="trend-user-2",
                           action="planner.created", created_at=datetime(2050, 1, 2, 3)),
            FamilyAuditLog(family_id="trend-family-2", actor_id="trend-user-2",
                           action="planner.created", created_at=datetime(2050, 1, 2, 4)),
            FamilyAuditLog(family_id="trend-family-1", actor_id="trend-user-1",
                           action="planner.created", created_at=datetime(2050, 1, 3, 13)),
        ])
        db_session.commit()

        response = client.get("/api/admin/metrics/trends?days=3", cookies=seeded["admin"])
        assert response.status_code == 200
        assert response.json() == {
            "windowDays": 3,
            "generatedAt": "2050-01-03T12:00:00Z",
            "points": [
                {"date": "2050-01-01", "newUsers": 1, "newFamilies": 1,
                 "totalUsers": 3, "totalFamilies": 2,
                 "activeUsers": 0, "activeFamilies": 0},
                {"date": "2050-01-02", "newUsers": 0, "newFamilies": 0,
                 "totalUsers": 3, "totalFamilies": 2,
                 "activeUsers": 2, "activeFamilies": 2},
                {"date": "2050-01-03", "newUsers": 1, "newFamilies": 1,
                 "totalUsers": 4, "totalFamilies": 3,
                 "activeUsers": 0, "activeFamilies": 0},
            ],
        }

    def test_trend_access_and_days_bounds(self, client, admin_allowlist, seeded):
        assert client.get("/api/admin/metrics/trends").status_code == 401
        for days in (0, 366):
            assert client.get(
                f"/api/admin/metrics/trends?days={days}", cookies=seeded["admin"]
            ).status_code == 422
        for days in (1, 365):
            response = client.get(
                f"/api/admin/metrics/trends?days={days}", cookies=seeded["admin"]
            )
            assert response.status_code == 200
            assert len(response.json()["points"]) == days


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
        # Window-consistent: only 1 of the item's 2 all-time completions is in-window.
        assert data["topItems"][0]["completionCount"] == 1
        assert data["completionsByMember"] == [
            {"userId": "member", "email": "member@example.com", "name": "Member", "completions": 1}
        ]


    def test_planner_days_bounds(self, client, admin_allowlist, seeded):
        assert client.get("/api/admin/metrics/planner?days=0", cookies=seeded["admin"]).status_code == 422
        assert client.get("/api/admin/metrics/planner?days=366", cookies=seeded["admin"]).status_code == 422
        assert client.get("/api/admin/metrics/planner?days=1", cookies=seeded["admin"]).status_code == 200
        assert client.get("/api/admin/metrics/planner?days=365", cookies=seeded["admin"]).status_code == 200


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
