"""Tests for activity API endpoints (notifications and audit logs)."""
from datetime import datetime, timedelta

import pytest

from app.models import User, Family, FamilyMembership, FamilySession, FamilyApp, FamilyAuditLog, Notification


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


class TestListAuditLogs:
    """Tests for GET /family/audit endpoint."""

    def test_owner_can_view_audit_logs(self, client, family_and_user, db_session):
        from app.models import FamilyAuditLog

        log = FamilyAuditLog(
            family_id="myfamily",
            actor_id="owner",
            action="family.settings",
            resource_id="myfamily",
        )
        db_session.add(log)
        db_session.commit()

        result = client.get("/api/family/audit", cookies=family_and_user["owner"])
        assert result.status_code == 200
        logs = result.json()
        assert len(logs) >= 1
        assert logs[-1]["action"] == "family.settings"
        assert logs[-1]["actor"] == "owner@example.com"

    def test_non_owner_cannot_view_audit_logs(self, client, family_and_user):
        result = client.get("/api/family/audit", cookies=family_and_user["member"])
        assert result.status_code == 403

    def test_audit_logs_are_ordered_descending(self, client, family_and_user, db_session):
        from app.models import FamilyAuditLog

        for i in range(3):
            log = FamilyAuditLog(
                family_id="myfamily",
                actor_id="owner",
                action=f"action.{i}",
                resource_id="myfamily",
            )
            db_session.add(log)
        db_session.commit()

        result = client.get("/api/family/audit", cookies=family_and_user["owner"])
        logs = result.json()
        actions = [log["action"] for log in logs]
        # Should be in descending order (newest first)
        assert actions == sorted(actions, reverse=True)

    def test_audit_logs_respect_limit(self, client, family_and_user, db_session):
        from app.models import FamilyAuditLog

        for i in range(5):
            log = FamilyAuditLog(
                family_id="myfamily",
                actor_id="owner",
                action=f"action.{i}",
                resource_id="myfamily",
            )
            db_session.add(log)
        db_session.commit()

        result = client.get("/api/family/audit?limit=2", cookies=family_and_user["owner"])
        assert result.status_code == 200
        assert len(result.json()) == 2

    def test_audit_logs_respect_offset(self, client, family_and_user, db_session):
        from app.models import FamilyAuditLog

        for i in range(5):
            log = FamilyAuditLog(
                family_id="myfamily",
                actor_id="owner",
                action=f"action.{i}",
                resource_id="myfamily",
            )
            db_session.add(log)
        db_session.commit()

        result = client.get("/api/family/audit?limit=10&offset=3", cookies=family_and_user["owner"])
        logs = result.json()
        assert len(logs) == 2  # 5 - 3 = 2

    def test_audit_log_includes_actor_name_or_email(self, client, family_and_user, db_session):
        from app.models import FamilyAuditLog

        owner = db_session.query(User).filter_by(id="owner").first()
        owner.name = "Test Owner"

        log = FamilyAuditLog(
            family_id="myfamily",
            actor_id="owner",
            action="test.action",
            resource_id="myfamily",
        )
        db_session.add(log)
        db_session.commit()

        result = client.get("/api/family/audit", cookies=family_and_user["owner"])
        logs = result.json()
        assert any(log["actor"] == "Test Owner" for log in logs)


class TestListNotifications:
    """Tests for GET /family/notifications endpoint."""

    def test_member_sees_notifications(self, client, family_and_user, db_session):
        from app.models import FamilyAuditLog, Notification

        log = FamilyAuditLog(
            family_id="myfamily",
            actor_id="owner",
            action="test.notification",
            resource_id="myfamily",
        )
        db_session.add(log)
        db_session.flush()

        notif = Notification(
            event_id=log.id,
            user_id="member",
        )
        db_session.add(notif)
        db_session.commit()

        result = client.get("/api/family/notifications", cookies=family_and_user["member"])
        assert result.status_code == 200
        notifications = result.json()
        assert len(notifications) >= 1
        assert any(n["action"] == "test.notification" for n in notifications)

    def test_notifications_are_filtered_by_user(self, client, family_and_user, db_session):
        from app.models import FamilyAuditLog, Notification

        log = FamilyAuditLog(
            family_id="myfamily",
            actor_id="owner",
            action="owner.notification",
            resource_id="myfamily",
        )
        db_session.add(log)
        db_session.flush()

        # Notification for owner, not member
        notif = Notification(
            event_id=log.id,
            user_id="owner",
        )
        db_session.add(notif)
        db_session.commit()

        member_result = client.get("/api/family/notifications", cookies=family_and_user["member"])
        assert member_result.status_code == 200
        member_notifs = member_result.json()
        assert all(n["action"] != "owner.notification" for n in member_notifs)

    def test_unread_count_endpoint(self, client, family_and_user, db_session):
        from app.models import FamilyAuditLog, Notification

        log = FamilyAuditLog(
            family_id="myfamily",
            actor_id="owner",
            action="test.unread",
            resource_id="myfamily",
        )
        db_session.add(log)
        db_session.flush()

        notif = Notification(
            event_id=log.id,
            user_id="member",
        )
        db_session.add(notif)
        db_session.commit()

        result = client.get("/api/family/notifications/unread-count", cookies=family_and_user["member"])
        assert result.status_code == 200
        assert result.json() == {"count": 1}

    def test_mark_notification_read(self, client, family_and_user, db_session):
        from app.models import FamilyAuditLog, Notification

        log = FamilyAuditLog(
            family_id="myfamily",
            actor_id="owner",
            action="test.mark",
            resource_id="myfamily",
        )
        db_session.add(log)
        db_session.flush()

        notif = Notification(
            event_id=log.id,
            user_id="member",
        )
        db_session.add(notif)
        db_session.commit()

        notif_id = notif.id
        result = client.post(f"/api/family/notifications/{notif_id}/read", cookies=family_and_user["member"])
        assert result.status_code == 200
        data = result.json()
        assert data["read"] is True
        assert data["id"] == notif_id
        db_session.refresh(notif)
        assert notif.read_at is not None

    def test_mark_nonexistent_notification_returns_404(self, client, family_and_user):
        result = client.post("/api/family/notifications/nonexistent/read", cookies=family_and_user["member"])
        assert result.status_code == 404

    def test_already_read_notification_is_noop(self, client, family_and_user, db_session):
        from app.models import FamilyAuditLog, Notification

        log = FamilyAuditLog(
            family_id="myfamily",
            actor_id="owner",
            action="test.alreadyread",
            resource_id="myfamily",
        )
        db_session.add(log)
        db_session.flush()

        notif = Notification(
            event_id=log.id,
            user_id="member",
            read_at=datetime.utcnow(),
        )
        db_session.add(notif)
        db_session.commit()
        original_read_at = notif.read_at

        result = client.post(f"/api/family/notifications/{notif.id}/read", cookies=family_and_user["member"])
        assert result.status_code == 200
        db_session.refresh(notif)
        assert notif.read_at == original_read_at

    def test_notifications_include_read_status(self, client, family_and_user, db_session):
        from app.models import FamilyAuditLog, Notification

        log = FamilyAuditLog(
            family_id="myfamily",
            actor_id="owner",
            action="test.status",
            resource_id="myfamily",
        )
        db_session.add(log)
        db_session.flush()

        notif = Notification(
            event_id=log.id,
            user_id="member",
        )
        db_session.add(notif)
        db_session.commit()

        result = client.get("/api/family/notifications", cookies=family_and_user["member"])
        notifications = result.json()
        assert any(n.get("read") is False for n in notifications)

    def test_notifications_respect_app_access(self, client, family_and_user, db_session):
        from app.models import FamilyAuditLog, Notification, FamilyApp

        app = FamilyApp(
            family_id="myfamily",
            template="activity-planner",
            name="Test App",
        )
        db_session.add(app)
        db_session.flush()

        log = FamilyAuditLog(
            family_id="myfamily",
            actor_id="owner",
            action="planner.created",
            app_id=app.id,
            resource_id=app.id,
        )
        db_session.add(log)
        db_session.flush()

        notif = Notification(
            event_id=log.id,
            user_id="member",
        )
        db_session.add(notif)
        db_session.commit()

        result = client.get("/api/family/notifications", cookies=family_and_user["member"])
        assert result.status_code == 200
        notifications = result.json()
        # Member should see notifications for accessible apps
        assert any(n["action"] == "planner.created" for n in notifications)

    def test_notifications_respect_limit_and_offset(self, client, family_and_user, db_session):
        from app.models import FamilyAuditLog, Notification

        for i in range(5):
            log = FamilyAuditLog(
                family_id="myfamily",
                actor_id="owner",
                action=f"notif.{i}",
                resource_id="myfamily",
            )
            db_session.add(log)
            db_session.flush()

            notif = Notification(
                event_id=log.id,
                user_id="member",
            )
            db_session.add(notif)
        db_session.commit()

        result = client.get("/api/family/notifications?limit=2", cookies=family_and_user["member"])
        assert result.status_code == 200
        assert len(result.json()) == 2

        result = client.get("/api/family/notifications?limit=10&offset=3", cookies=family_and_user["member"])
        assert len(result.json()) == 2  # 5 - 3 = 2
