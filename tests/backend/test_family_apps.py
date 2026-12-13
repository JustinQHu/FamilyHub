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
