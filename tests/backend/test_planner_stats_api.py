"""Tests for planner statistics and history endpoints."""
from datetime import datetime, timedelta

import pytest

from app.models import User, Family, FamilyMembership, FamilySession, FamilyApp, PlannerItem, PlannerItemCompletion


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


class TestPlannerSummary:
    """Tests for GET /planner/stats/summary endpoint."""

    def test_empty_summary(self, client, family_and_user):
        owner = family_and_user["owner"]
        app = client.post("/api/family/apps", json={"template": "activity-planner", "name": "Test"}, cookies=owner).json()
        app_id = app["id"]

        result = client.get(f"/api/planner/stats/summary?app_id={app_id}", cookies=owner)
        assert result.status_code == 200
        data = result.json()
        assert data["totalItems"] == 0
        assert data["completedItems"] == 0
        assert data["totalCompletions"] == 0
        assert data["popularItems"] == []
        assert data["members"] == []

    def test_summary_with_items_and_completions(self, client, family_and_user):
        owner = family_and_user["owner"]
        app = client.post("/api/family/apps", json={"template": "activity-planner", "name": "Test"}, cookies=owner).json()
        app_id = app["id"]

        # Create an item
        item = client.post(f"/api/planner/items?app_id={app_id}", cookies=owner,
                           json={"description": "Dinner"}).json()
        item_id = item["id"]

        # Complete it twice - once by owner, once by member
        client.post(f"/api/planner/items/{item_id}/complete?app_id={app_id}", cookies=owner)
        client.post(f"/api/planner/items/{item_id}/complete?app_id={app_id}", cookies=family_and_user["member"])

        result = client.get(f"/api/planner/stats/summary?app_id={app_id}", cookies=owner)
        assert result.status_code == 200
        data = result.json()
        assert data["totalItems"] == 1
        assert data["completedItems"] == 1
        assert data["totalCompletions"] == 2  # 2 completions from 2 users

        assert len(data["popularItems"]) == 1
        assert data["popularItems"][0]["id"] == item_id
        assert data["popularItems"][0]["count"] == 2

        assert len(data["members"]) == 2  # owner + member

    def test_popular_items_ordered_by_count(self, client, family_and_user):
        owner = family_and_user["owner"]
        app = client.post("/api/family/apps", json={"template": "activity-planner", "name": "Test"}, cookies=owner).json()
        app_id = app["id"]

        # Create items with different completion counts
        item1 = client.post(f"/api/planner/items?app_id={app_id}", cookies=owner,
                            json={"description": "Popular"}).json()
        item2 = client.post(f"/api/planner/items?app_id={app_id}", cookies=owner,
                            json={"description": "Rare"}).json()

        # Complete popular item 3 times
        for _ in range(3):
            client.post(f"/api/planner/items/{item1['id']}/complete?app_id={app_id}",
                        cookies=owner)

        # Complete rare item once
        client.post(f"/api/planner/items/{item2['id']}/complete?app_id={app_id}",
                    cookies=family_and_user["member"])

        result = client.get(f"/api/planner/stats/summary?app_id={app_id}", cookies=owner)
        data = result.json()
        assert data["popularItems"][0]["id"] == item1["id"]
        assert data["popularItems"][0]["count"] == 3
        assert data["popularItems"][1]["count"] == 1

    def test_members_stats(self, client, family_and_user):
        owner = family_and_user["owner"]
        app = client.post("/api/family/apps", json={"template": "activity-planner", "name": "Test"}, cookies=owner).json()
        app_id = app["id"]

        item = client.post(f"/api/planner/items?app_id={app_id}", cookies=owner,
                           json={"description": "Task"}).json()

        # Owner completes twice, member completes once
        client.post(f"/api/planner/items/{item['id']}/complete?app_id={app_id}",
                    cookies=owner)
        client.post(f"/api/planner/items/{item['id']}/complete?app_id={app_id}",
                    cookies=owner)
        client.post(f"/api/planner/items/{item['id']}/complete?app_id={app_id}",
                    cookies=family_and_user["member"])

        result = client.get(f"/api/planner/stats/summary?app_id={app_id}", cookies=owner)
        data = result.json()

        member_counts = {m["id"]: m["count"] for m in data["members"]}
        assert member_counts["owner"] == 2
        assert member_counts["member"] == 1

    def test_includes_user_name_or_email(self, client, family_and_user, db_session):
        owner = db_session.query(User).filter_by(id="owner").first()
        owner.name = "Test Owner"

        owner_user = family_and_user["owner"]
        app = client.post("/api/family/apps", json={"template": "activity-planner", "name": "Test"}, cookies=owner_user).json()
        app_id = app["id"]

        item = client.post(f"/api/planner/items?app_id={app_id}", cookies=owner_user,
                           json={"description": "Task"}).json()
        client.post(f"/api/planner/items/{item['id']}/complete?app_id={app_id}",
                    cookies=owner_user)

        result = client.get(f"/api/planner/stats/summary?app_id={app_id}", cookies=owner_user)
        data = result.json()
        assert any(m["name"] == "Test Owner" for m in data["members"])


class TestPlannerHistory:
    """Tests for GET /planner/history endpoint."""

    def test_empty_history(self, client, family_and_user):
        owner = family_and_user["owner"]
        app = client.post("/api/family/apps", json={"template": "activity-planner", "name": "Test"}, cookies=owner).json()
        app_id = app["id"]

        result = client.get(f"/api/planner/history?app_id={app_id}", cookies=owner)
        assert result.status_code == 200
        assert result.json() == []

    def test_history_with_completions(self, client, family_and_user):
        owner = family_and_user["owner"]
        app = client.post("/api/family/apps", json={"template": "activity-planner", "name": "Test"}, cookies=owner).json()
        app_id = app["id"]

        item = client.post(f"/api/planner/items?app_id={app_id}", cookies=owner,
                           json={"description": "Dinner"}).json()

        client.post(f"/api/planner/items/{item['id']}/complete?app_id={app_id}",
                    cookies=owner)

        result = client.get(f"/api/planner/history?app_id={app_id}", cookies=owner)
        assert result.status_code == 200
        history = result.json()
        assert len(history) == 1
        assert history[0]["itemId"] == item["id"]
        assert history[0]["description"] == "Dinner"
        assert history[0]["member"] == "owner@example.com"
        assert "completedAt" in history[0]

    def test_history_respects_limit(self, client, family_and_user):
        owner = family_and_user["owner"]
        app = client.post("/api/family/apps", json={"template": "activity-planner", "name": "Test"}, cookies=owner).json()
        app_id = app["id"]

        item = client.post(f"/api/planner/items?app_id={app_id}", cookies=owner,
                           json={"description": "Task"}).json()

        # Create 5 completions
        for _ in range(5):
            client.post(f"/api/planner/items/{item['id']}/complete?app_id={app_id}",
                        cookies=owner)

        result = client.get(f"/api/planner/history?app_id={app_id}&limit=2", cookies=owner)
        assert result.status_code == 200
        assert len(result.json()) == 2

    def test_history_respects_offset(self, client, family_and_user):
        owner = family_and_user["owner"]
        app = client.post("/api/family/apps", json={"template": "activity-planner", "name": "Test"}, cookies=owner).json()
        app_id = app["id"]

        item = client.post(f"/api/planner/items?app_id={app_id}", cookies=owner,
                           json={"description": "Task"}).json()

        # Create 5 completions
        for _ in range(5):
            client.post(f"/api/planner/items/{item['id']}/complete?app_id={app_id}",
                        cookies=owner)

        result = client.get(f"/api/planner/history?app_id={app_id}&limit=10&offset=3",
                            cookies=owner)
        assert len(result.json()) == 2  # 5 - 3 = 2

    def test_history_ordered_by_completed_at_descending(self, client, family_and_user, db_session):
        owner = family_and_user["owner"]
        app = client.post("/api/family/apps", json={"template": "activity-planner", "name": "Test"}, cookies=owner).json()
        app_id = app["id"]

        item = client.post(f"/api/planner/items?app_id={app_id}", cookies=owner,
                           json={"description": "Task"}).json()

        for _ in range(3):
            client.post(f"/api/planner/items/{item['id']}/complete?app_id={app_id}",
                        cookies=owner)

        base = datetime(2026, 1, 1, 12, 0, 0)
        completions = (
            db_session.query(PlannerItemCompletion)
            .filter_by(item_id=item["id"])
            .order_by(PlannerItemCompletion.id)
            .all()
        )
        for index, completion in enumerate(completions):
            completion.completed_at = base + timedelta(seconds=index)
        db_session.commit()

        result = client.get(f"/api/planner/history?app_id={app_id}", cookies=owner)
        history = result.json()
        # Should be ordered by completed_at descending (newest first)
        timestamps = [h["completedAt"] for h in history]
        assert timestamps == sorted(timestamps, reverse=True)

    def test_history_includes_user_name(self, client, family_and_user, db_session):
        owner = db_session.query(User).filter_by(id="owner").first()
        owner.name = "Test Owner"

        owner_user = family_and_user["owner"]
        app = client.post("/api/family/apps", json={"template": "activity-planner", "name": "Test"}, cookies=owner_user).json()
        app_id = app["id"]

        item = client.post(f"/api/planner/items?app_id={app_id}", cookies=owner_user,
                           json={"description": "Task"}).json()

        client.post(f"/api/planner/items/{item['id']}/complete?app_id={app_id}",
                    cookies=owner_user)

        result = client.get(f"/api/planner/history?app_id={app_id}", cookies=owner_user)
        history = result.json()
        assert history[0]["member"] == "Test Owner"

    def test_history_unauthorized_for_inaccessible_app(self, client, family_and_user, db_session):
        from app.models import FamilyMembership
        owner = family_and_user["owner"]
        # Create a private app that excludes the member
        member_id = db_session.query(FamilyMembership).filter_by(family_id="myfamily", user_id="member").one().id
        app = client.post("/api/family/apps", json={"template": "activity-planner", "name": "Test", "accessMode": "selected", "memberIds": []}, cookies=owner).json()
        app_id = app["id"]

        item = client.post(f"/api/planner/items?app_id={app_id}", cookies=owner,
                           json={"description": "Task"}).json()

        client.post(f"/api/planner/items/{item['id']}/complete?app_id={app_id}", cookies=owner)

        # Member with no access should get 404
        result = client.get(f"/api/planner/history?app_id={app_id}", cookies=family_and_user["member"])
        assert result.status_code == 404
