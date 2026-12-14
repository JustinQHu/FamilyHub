"""App catalog, permissions and per-instance planner isolation."""
from datetime import datetime, timedelta

import pytest

from app.models import Family, FamilyMembership, FamilySession, User


@pytest.fixture
def space(db_session):
    family = Family(id="space", name="Space")
    other = Family(id="other", name="Other")
    owner = User(id="owner", email="owner@example.com")
    member = User(id="member", email="member@example.com")
    db_session.add_all([family, other, owner, member])
    db_session.flush()
    db_session.add_all([
        FamilyMembership(family_id="space", user_id="owner", role="owner"),
        FamilyMembership(family_id="space", user_id="member", role="member"),
        FamilyMembership(family_id="other", user_id="owner", role="owner"),
        FamilySession(token_hash="owner", token="owner", user_id="owner", active_family_id="space",
                      expires_at=datetime.utcnow() + timedelta(days=1)),
        FamilySession(token_hash="member", token="member", user_id="member", active_family_id="space",
                      expires_at=datetime.utcnow() + timedelta(days=1)),
    ])
    db_session.commit()
    return {"owner": {"session_token": "owner"}, "member": {"session_token": "member"}}


def test_catalog_empty_space_and_owner_only_creation(client, space):
    owner, member = space["owner"], space["member"]
    assert client.get("/api/app-catalog").status_code == 401
    assert {app["id"] for app in client.get("/api/app-catalog", cookies=owner).json()} == {
        "activity-planner", "sound-space", "baby-sound-space"
    }
    assert client.get("/api/family/apps", cookies=owner).json() == []
    assert client.get("/api/planner/items", cookies=owner).status_code == 404
    data = {"template": "activity-planner", "name": "Meals"}
    assert client.post("/api/family/apps", json=data, cookies=member).status_code == 403
    assert client.post("/api/family/apps", json={"template": "unknown", "name": "x"}, cookies=owner).status_code == 404
    assert client.post("/api/family/apps", json={"template": "sound-space", "name": "  "}, cookies=owner).status_code == 422
    response = client.post("/api/family/apps", json=data, cookies=owner)
    assert response.status_code == 201
    assert client.get("/api/family/apps", cookies=member).json()[0]["name"] == "Meals"


def test_baby_sound_space_creation_and_access(client, space, db_session):
    owner, member = space["owner"], space["member"]
    member_id = db_session.query(FamilyMembership).filter_by(family_id="space", user_id="member").one().id
    data = {"template": "baby-sound-space", "name": "Nursery", "accessMode": "selected", "memberIds": []}
    assert client.post("/api/family/apps", json=data, cookies=member).status_code == 403
    response = client.post("/api/family/apps", json=data, cookies=owner)
    assert response.status_code == 201
    app_id = response.json()["id"]
    assert response.json()["template"] == "baby-sound-space"
    assert client.get("/api/family/apps", cookies=member).json() == []
    assert client.put(f"/api/family/apps/{app_id}/access", cookies=owner,
                      json={"accessMode": "selected", "memberIds": [member_id]}).status_code == 200
    assert client.get("/api/family/apps", cookies=member).json()[0]["id"] == app_id


def test_planner_instances_and_families_are_isolated(client, space):
    owner, member = space["owner"], space["member"]
    def add(template, name):
        response = client.post("/api/family/apps", json={"template": template, "name": name}, cookies=owner)
        assert response.status_code == 201
        return response.json()["id"]

    meals = add("activity-planner", "Meals")
    vacation = add("activity-planner", "Vacation")
    sound = add("sound-space", "Sound")
    assert client.get("/api/planner/items", cookies=owner).status_code == 400
    assert client.get("/api/planner/items", params={"app_id": sound}, cookies=owner).status_code == 404
    created = client.post("/api/planner/items", params={"app_id": meals},
                          json={"description": "Pizza"}, cookies=member)
    assert created.status_code == 201
    item = created.json()["id"]
    assert len(client.get("/api/planner/items", params={"app_id": meals}, cookies=owner).json()) == 1
    assert client.get("/api/planner/items", params={"app_id": vacation}, cookies=owner).json() == []
    for method, suffix in [("get", ""), ("put", ""), ("delete", ""), ("post", "/complete"), ("post", "/reset")]:
        response = client.request(method, f"/api/planner/items/{item}{suffix}", params={"app_id": vacation},
                                  json={"description": "Wrong"} if method == "put" else None, cookies=owner)
        assert response.status_code == 404
    assert client.post("/api/account/switch-family", json={"familyId": "other"}, cookies=owner).status_code == 200
    assert client.get("/api/family/apps", cookies=owner).json() == []
    assert client.get("/api/planner/items", params={"app_id": meals}, cookies=owner).status_code == 404


def test_selected_access_and_planner_permissions(client, space, db_session):
    owner, member = space["owner"], space["member"]
    member_id = db_session.query(FamilyMembership).filter_by(family_id="space", user_id="member").one().id
    outsider = User(id="outsider", email="outside@example.com")
    db_session.add(outsider)
    db_session.flush()
    foreign_membership = FamilyMembership(family_id="other", user_id="outsider", role="member")
    db_session.add(foreign_membership)
    db_session.commit()

    assert client.get("/api/family/members", cookies=member).status_code == 403
    assert [m["id"] for m in client.get("/api/family/members", cookies=owner).json()] == [member_id]
    data = {"template": "activity-planner", "name": "Private", "accessMode": "selected", "memberIds": []}
    app = client.post("/api/family/apps", json=data, cookies=owner).json()
    app_id = app["id"]
    access_url = f"/api/family/apps/{app_id}/access"
    params = {"app_id": app_id}
    assert client.get("/api/family/apps", cookies=member).json() == []
    assert client.get("/api/planner/items", params=params, cookies=member).status_code == 404
    assert client.post("/api/planner/items", params=params, json={"description": "Hidden"}, cookies=member).status_code == 404
    assert client.get("/api/planner", cookies=member).status_code == 403
    assert client.put("/api/planner", json={"state": {}}, cookies=member).status_code == 403
    assert client.put(access_url, json={"accessMode": "all"}, cookies=member).status_code == 403
    assert client.put(access_url, json={"accessMode": "selected", "memberIds": [foreign_membership.id]}, cookies=owner).status_code == 422
    assert client.get("/api/family/apps", cookies=member).json() == []

    response = client.put(access_url, json={"accessMode": "selected", "memberIds": [member_id]}, cookies=owner)
    assert response.status_code == 200
    assert response.json()["memberIds"] == [member_id]
    assert client.get("/api/family/apps", cookies=member).json()[0]["id"] == app_id
    created = client.post("/api/planner/items", params=params, json={"description": "Dinner"}, cookies=member)
    assert created.status_code == 201
    item_url = f"/api/planner/items/{created.json()['id']}"
    assert client.put(item_url, params=params, json={"description": "Changed"}, cookies=member).status_code == 403
    assert client.delete(item_url, params=params, cookies=member).status_code == 403
    assert client.post(item_url + "/complete", params=params, cookies=member).status_code == 200
    assert client.post(item_url + "/reset", params=params, cookies=member).status_code == 200
    assert client.put(item_url, params=params, json={"description": "Changed"}, cookies=owner).status_code == 200

    assert client.put(access_url, json={"accessMode": "selected", "memberIds": []}, cookies=owner).status_code == 200
    assert client.get(item_url, params=params, cookies=member).status_code == 404
    assert client.get(item_url, params=params, cookies=owner).json()["description"] == "Changed"
    assert client.put(access_url, json={"accessMode": "all"}, cookies=owner).status_code == 200
    assert client.get(item_url, params=params, cookies=member).status_code == 200


def test_new_members_only_access_all_member_apps(client, space, db_session):
    owner = space["owner"]
    def create(mode):
        response = client.post("/api/family/apps", cookies=owner, json={
            "template": "sound-space", "name": mode, "accessMode": mode, "memberIds": []
        })
        assert response.status_code == 201
        return response.json()["id"]

    public_id, private_id = create("all"), create("selected")
    new_user = User(id="new", email="new@example.com")
    db_session.add(new_user)
    db_session.flush()
    db_session.add_all([
        FamilyMembership(family_id="space", user_id="new", role="member"),
        FamilySession(token_hash="new", token="new", user_id="new", active_family_id="space",
                      expires_at=datetime.utcnow() + timedelta(days=1)),
    ])
    db_session.commit()
    assert {app["id"] for app in client.get("/api/family/apps", cookies={"session_token": "new"}).json()} == {public_id}
    assert {app["id"] for app in client.get("/api/family/apps", cookies=owner).json()} == {public_id, private_id}


def test_selected_access_can_be_set_when_adding_an_app(client, space, db_session):
    member_id = db_session.query(FamilyMembership).filter_by(family_id="space", user_id="member").one().id
    data = {"template": "sound-space", "name": "Rest", "accessMode": "selected", "memberIds": [member_id]}
    response = client.post("/api/family/apps", json=data, cookies=space["owner"])
    assert response.status_code == 201
    app_id = response.json()["id"]
    assert response.json()["memberIds"] == [member_id]
    assert client.get("/api/family/apps", cookies=space["member"]).json()[0]["id"] == app_id
    data["memberIds"] = [member_id, member_id]
    assert client.post("/api/family/apps", json=data, cookies=space["owner"]).status_code == 422
    assert len(client.get("/api/family/apps", cookies=space["owner"]).json()) == 1


def test_removed_active_membership_does_not_fall_back_to_another_space(client, space, db_session):
    db_session.add(FamilyMembership(family_id="other", user_id="member", role="member"))
    db_session.query(FamilyMembership).filter_by(family_id="space", user_id="member").delete()
    db_session.commit()
    assert client.get("/api/family/apps", cookies=space["member"]).status_code == 404
    assert client.post("/api/account/switch-family", json={"familyId": "other"}, cookies=space["member"]).status_code == 200
    assert client.get("/api/family/apps", cookies=space["member"]).status_code == 200


def test_family_settings_and_user_preferences(client, space):
    owner, member = space["owner"], space["member"]
    assert client.get("/api/settings/user", cookies=member).json() == {
        "locale": None, "theme": None, "familyNotifications": True, "plannerNotifications": True,
    }
    assert client.put("/api/settings/user", cookies=member, json={"locale": "zh", "theme": "dark", "plannerNotifications": False}).status_code == 200
    assert client.get("/api/settings/user", cookies=member).json()["plannerNotifications"] is False
    assert client.get("/api/settings/user", cookies=owner).json()["locale"] is None
    assert client.put("/api/settings/user", cookies=member, json={"theme": "purple"}).status_code == 422
    assert client.put("/api/settings/user", cookies=member, json={"plannerNotifications": None}).status_code == 422
    update = {"name": "  Our family  ", "timezone": "America/New_York"}
    assert client.put("/api/family/settings", cookies=member, json=update).status_code == 403
    assert client.put("/api/family/settings", cookies=owner, json={**update, "timezone": "Not/AZone"}).status_code == 422
    assert client.put("/api/family/settings", cookies=owner, json=update).json() == {"name": "Our family", "timezone": "America/New_York"}
    assert client.get("/api/family/settings", cookies=member).json() == {"name": "Our family", "timezone": "America/New_York"}
    assert client.get("/api/family/audit", cookies=member).status_code == 403
    assert client.get("/api/family/audit", cookies=owner).json()[0]["action"] == "family.settings"


def test_notifications_follow_preferences_and_current_access(client, space, db_session):
    owner, member = space["owner"], space["member"]
    member_id = db_session.query(FamilyMembership).filter_by(family_id="space", user_id="member").one().id
    app = client.post("/api/family/apps", cookies=owner, json={
        "template": "activity-planner", "name": "Private", "accessMode": "selected", "memberIds": [member_id],
    }).json()["id"]
    params = {"app_id": app}
    item = client.post("/api/planner/items", params=params, cookies=owner, json={"description": "Hidden details"}).json()["id"]
    notifications = client.get("/api/family/notifications", cookies=member).json()
    assert {row["action"] for row in notifications} == {"app.added", "planner.created"}
    assert all("Hidden details" not in str(row) for row in notifications)
    assert client.get("/api/family/notifications/unread-count", cookies=member).json()["count"] == 2
    notification_id = notifications[0]["id"]
    assert client.post(f"/api/family/notifications/{notification_id}/read", cookies=member).json()["read"] is True
    assert client.get("/api/family/notifications/unread-count", cookies=member).json()["count"] == 1
    assert client.put("/api/settings/user", cookies=member, json={"plannerNotifications": False}).status_code == 200
    client.post(f"/api/planner/items/{item}/complete", params=params, cookies=owner)
    assert len(client.get("/api/family/notifications", cookies=member).json()) == 2
    assert client.put(f"/api/family/apps/{app}/access", cookies=owner, json={"accessMode": "selected", "memberIds": []}).status_code == 200
    assert client.get("/api/family/notifications", cookies=member).json() == []
    assert client.get("/api/family/notifications/unread-count", cookies=member).json()["count"] == 0
    assert client.post(f"/api/family/notifications/{notification_id}/read", cookies=member).status_code == 404
    assert client.get("/api/planner/stats/summary", params=params, cookies=member).status_code == 404
    assert client.post("/api/account/switch-family", json={"familyId": "other"}, cookies=owner).status_code == 200
    assert client.get("/api/family/audit", cookies=owner).json() == []


def test_planner_statistics_and_history_are_per_app_and_follow_deletion(client, space):
    owner, member = space["owner"], space["member"]
    def app(name):
        return client.post("/api/family/apps", cookies=owner, json={"template": "activity-planner", "name": name}).json()["id"]
    first, second = app("First"), app("Second")
    params = {"app_id": first}
    item = client.post("/api/planner/items", params=params, cookies=owner, json={"description": "Dinner"}).json()["id"]
    for who in [owner, member, member]:
        assert client.post(f"/api/planner/items/{item}/complete", params=params, cookies=who).status_code == 200
    summary = client.get("/api/planner/stats/summary", params=params, cookies=member).json()
    assert (summary["totalItems"], summary["completedItems"], summary["totalCompletions"]) == (1, 1, 3)
    assert summary["popularItems"][0]["count"] == 3
    assert {row["id"]: row["count"] for row in summary["members"]} == {"owner": 1, "member": 2}
    assert len(client.get("/api/planner/history", params={**params, "limit": 2}, cookies=member).json()) == 2
    assert len(client.get("/api/planner/history", params={**params, "limit": 2, "offset": 2}, cookies=member).json()) == 1
    assert client.get("/api/planner/history", params={"app_id": second}, cookies=member).json() == []
    assert client.delete(f"/api/planner/items/{item}", params=params, cookies=owner).status_code == 204
    assert client.get("/api/planner/history", params=params, cookies=member).json() == []
    assert client.get("/api/planner/stats/summary", params=params, cookies=member).json()["totalCompletions"] == 0


def test_event_failure_rolls_back_planner_mutation(client, space, db_session, monkeypatch):
    from app.api import planner_items
    from app.models import FamilyAuditLog, PlannerItem

    owner = space["owner"]
    app = client.post("/api/family/apps", cookies=owner, json={"template": "activity-planner", "name": "Planner"}).json()["id"]
    original = planner_items.record_family_event
    def fail_after_event(*args, **kwargs):
        original(*args, **kwargs)
        raise RuntimeError("event persistence failed")
    monkeypatch.setattr(planner_items, "record_family_event", fail_after_event)
    with pytest.raises(RuntimeError, match="event persistence failed"):
        client.post("/api/planner/items", params={"app_id": app}, cookies=owner, json={"description": "Not saved"})
    db_session.rollback()
    assert db_session.query(PlannerItem).count() == 0
    assert db_session.query(FamilyAuditLog).filter_by(action="planner.created").count() == 0
