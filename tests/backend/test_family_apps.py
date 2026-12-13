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
        "activity-planner", "sound-space"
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
