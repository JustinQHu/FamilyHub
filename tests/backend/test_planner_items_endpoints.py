"""Tests for planner items endpoints."""

import pytest
from datetime import datetime, timedelta
from app.models import User, Family, FamilyMembership, FamilySession, FamilyApp, PlannerItem, PlannerItemCompletion


@pytest.fixture
def authenticated_user(db_session):
    """Create an authenticated user and session."""
    user = User(id="test-user-1", email="user@example.com")
    db_session.add(user)
    db_session.flush()
    
    session = FamilySession(
        token_hash="hash123",
        user_id=user.id,
        expires_at=datetime.utcnow() + timedelta(days=7),
        is_revoked=False,
        token="test-session-token",
        created_at=datetime.utcnow()
    )
    db_session.add(session)
    db_session.commit()
    
    return {
        "user": user,
        "session_token": session.token,
        "cookies": {"session_token": session.token}
    }


@pytest.fixture
def authenticated_user_2(db_session):
    """Create a second authenticated user."""
    user = User(id="test-user-2", email="user2@example.com")
    db_session.add(user)
    db_session.flush()
    
    session = FamilySession(
        token_hash="hash456",
        user_id=user.id,
        expires_at=datetime.utcnow() + timedelta(days=7),
        is_revoked=False,
        token="test-session-token-2",
        created_at=datetime.utcnow()
    )
    db_session.add(session)
    db_session.commit()
    
    return {
        "user": user,
        "session_token": session.token,
        "cookies": {"session_token": session.token}
    }


@pytest.fixture
def family_with_owner(db_session, authenticated_user):
    """Create a family with an owner."""
    family = Family(id="family-1", name="Test Family")
    db_session.add(family)
    db_session.flush()
    
    membership = FamilyMembership(
        id="membership-1",
        user_id=authenticated_user["user"].id,
        family_id=family.id,
        role="owner",
        created_at=datetime.utcnow()
    )
    db_session.add(membership)
    db_session.add(FamilyApp(id="planner-1", family_id=family.id, template="activity-planner", name="Activity Planner"))
    db_session.commit()
    
    return {
        "family": family,
        "owner": authenticated_user["user"]
    }


@pytest.fixture
def family_with_members(db_session, family_with_owner, authenticated_user_2):
    """Create a family with multiple members."""
    membership = FamilyMembership(
        id="membership-2",
        user_id=authenticated_user_2["user"].id,
        family_id=family_with_owner["family"].id,
        role="member",
        created_at=datetime.utcnow()
    )
    db_session.add(membership)
    db_session.commit()
    
    return family_with_owner


@pytest.fixture
def planner_items(db_session, family_with_members, authenticated_user, authenticated_user_2):
    """Create sample planner items."""
    items = []
    
    # Pending item
    item1 = PlannerItem(
        id="item-1",
        family_id=family_with_members["family"].id,
        app_id="planner-1",
        description="Buy groceries",
        category="shopping",
        status="pending",
        created_by_id=authenticated_user["user"].id,
        created_at=datetime.utcnow()
    )
    db_session.add(item1)
    items.append(item1)
    
    # Completed item
    item2 = PlannerItem(
        id="item-2",
        family_id=family_with_members["family"].id,
        app_id="planner-1",
        description="Clean kitchen",
        category="chores",
        status="completed",
        completion_count=2,
        created_by_id=authenticated_user["user"].id,
        last_completed_by_id=authenticated_user_2["user"].id,
        last_completed_at=datetime.utcnow() - timedelta(hours=2),
        created_at=datetime.utcnow() - timedelta(days=1)
    )
    db_session.add(item2)
    items.append(item2)
    
    # Add completion history for item2
    comp1 = PlannerItemCompletion(
        id="comp-1",
        item_id=item2.id,
        completed_by_id=authenticated_user["user"].id,
        completed_at=datetime.utcnow() - timedelta(days=1)
    )
    db_session.add(comp1)
    
    comp2 = PlannerItemCompletion(
        id="comp-2",
        item_id=item2.id,
        completed_by_id=authenticated_user_2["user"].id,
        completed_at=datetime.utcnow() - timedelta(hours=2)
    )
    db_session.add(comp2)
    
    # Another pending item without category
    item3 = PlannerItem(
        id="item-3",
        family_id=family_with_members["family"].id,
        app_id="planner-1",
        description="Fix bathroom sink",
        category=None,
        status="pending",
        created_by_id=authenticated_user_2["user"].id,
        created_at=datetime.utcnow() - timedelta(hours=12)
    )
    db_session.add(item3)
    items.append(item3)
    
    db_session.commit()
    return items


class TestCreatePlannerItem:
    """Tests for creating planner items."""
    
    def test_create_item_as_family_member(self, client, authenticated_user, family_with_owner):
        """Test creating a planner item as a family member."""
        response = client.post(
            "/api/planner/items",
            json={
                "description": "Take out trash",
                "category": "chores"
            },
            cookies=authenticated_user["cookies"]
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["description"] == "Take out trash"
        assert data["category"] == "chores"
        assert data["status"] == "pending"
        assert data["completionCount"] == 0
        assert data["createdByEmail"] == authenticated_user["user"].email
        assert "id" in data
    
    def test_create_item_without_category(self, client, authenticated_user, family_with_owner):
        """Test creating a planner item without a category."""
        response = client.post(
            "/api/planner/items",
            json={"description": "Call dentist"},
            cookies=authenticated_user["cookies"]
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["description"] == "Call dentist"
        assert data["category"] is None
        assert data["status"] == "pending"
    
    def test_create_item_without_authentication(self, client):
        """Test creating a planner item without authentication."""
        response = client.post(
            "/api/planner/items",
            json={"description": "Test item", "category": "test"}
        )
        
        assert response.status_code == 401
    
    def test_create_item_without_family(self, client, db_session):
        """Test creating a planner item when user has no family."""
        user = User(id="orphan-user", email="orphan@example.com")
        db_session.add(user)
        db_session.flush()
        
        session = FamilySession(
            token_hash="orphan-hash",
            user_id=user.id,
            expires_at=datetime.utcnow() + timedelta(days=7),
            is_revoked=False,
            token="orphan-token",
            created_at=datetime.utcnow()
        )
        db_session.add(session)
        db_session.commit()
        
        response = client.post(
            "/api/planner/items",
            json={"description": "Test item"},
            cookies={"session_token": "orphan-token"}
        )
        
        assert response.status_code == 404  # No family


class TestListPlannerItems:
    """Tests for listing planner items."""
    
    def test_list_all_items(self, client, authenticated_user, planner_items):
        """Test listing all planner items."""
        response = client.get(
            "/api/planner/items",
            cookies=authenticated_user["cookies"]
        )
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 3
        # Verify items are ordered by creation time (newest first)
        assert data[0]["description"] == "Buy groceries"
        assert data[1]["description"] == "Fix bathroom sink"
        assert data[2]["description"] == "Clean kitchen"
    
    def test_list_pending_items(self, client, authenticated_user, planner_items):
        """Test listing only pending items."""
        response = client.get(
            "/api/planner/items?status=pending",
            cookies=authenticated_user["cookies"]
        )
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        for item in data:
            assert item["status"] == "pending"
    
    def test_list_completed_items(self, client, authenticated_user, planner_items):
        """Test listing only completed items."""
        response = client.get(
            "/api/planner/items?status=completed",
            cookies=authenticated_user["cookies"]
        )
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["description"] == "Clean kitchen"
        assert data[0]["status"] == "completed"
        assert data[0]["completionCount"] == 2
    
    def test_list_items_without_authentication(self, client):
        """Test listing items without authentication."""
        response = client.get("/api/planner/items")
        assert response.status_code == 401


class TestGetPlannerItem:
    """Tests for getting a specific planner item."""
    
    def test_get_item_detail(self, client, authenticated_user, planner_items):
        """Test getting a specific item with its completion history."""
        response = client.get(
            "/api/planner/items/item-2",
            cookies=authenticated_user["cookies"]
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == "item-2"
        assert data["description"] == "Clean kitchen"
        assert data["status"] == "completed"
        assert data["completionCount"] == 2
        assert len(data["completions"]) == 2
        assert data["completions"][0]["completedByEmail"] == "user2@example.com"  # Most recent first
        assert data["completions"][1]["completedByEmail"] == "user@example.com"
    
    def test_get_nonexistent_item(self, client, authenticated_user, family_with_owner):
        """Test getting a nonexistent item."""
        response = client.get(
            "/api/planner/items/nonexistent-id",
            cookies=authenticated_user["cookies"]
        )
        
        assert response.status_code == 404
    
    def test_get_item_from_different_family(self, client, db_session, authenticated_user_2, authenticated_user):
        """Test that users can't access items from other families."""
        # User2 is not a member of family-1, so shouldn't see items
        response = client.get(
            "/api/planner/items/item-1",
            cookies=authenticated_user_2["cookies"]
        )
        
        assert response.status_code == 404


class TestUpdatePlannerItem:
    """Tests for updating planner items."""
    
    def test_update_description(self, client, authenticated_user, planner_items):
        """Test updating an item's description."""
        response = client.put(
            "/api/planner/items/item-1",
            json={"description": "Buy groceries and cook dinner"},
            cookies=authenticated_user["cookies"]
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["description"] == "Buy groceries and cook dinner"
        assert data["category"] == "shopping"  # Unchanged
        assert data["status"] == "pending"  # Unchanged
    
    def test_update_category(self, client, authenticated_user, planner_items):
        """Test updating an item's category."""
        response = client.put(
            "/api/planner/items/item-3",
            json={"category": "maintenance"},
            cookies=authenticated_user["cookies"]
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["category"] == "maintenance"
        assert data["description"] == "Fix bathroom sink"  # Unchanged
    
    def test_update_both_fields(self, client, authenticated_user, planner_items):
        """Test updating both description and category."""
        response = client.put(
            "/api/planner/items/item-1",
            json={
                "description": "Buy organic groceries",
                "category": "food"
            },
            cookies=authenticated_user["cookies"]
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["description"] == "Buy organic groceries"
        assert data["category"] == "food"
    
    def test_update_nonexistent_item(self, client, authenticated_user, family_with_owner):
        """Test updating a nonexistent item."""
        response = client.put(
            "/api/planner/items/nonexistent",
            json={"description": "Updated"},
            cookies=authenticated_user["cookies"]
        )
        
        assert response.status_code == 404


class TestCompletePlannerItem:
    """Tests for completing planner items."""
    
    def test_complete_pending_item(self, client, authenticated_user, planner_items):
        """Test marking a pending item as complete."""
        response = client.post(
            "/api/planner/items/item-1/complete",
            cookies=authenticated_user["cookies"]
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "completed"
        assert data["completionCount"] == 1
        assert data["lastCompletedByEmail"] == authenticated_user["user"].email
        assert data["lastCompletedAt"] is not None
    
    def test_complete_already_completed_item(self, client, authenticated_user_2, planner_items):
        """Test completing an already completed item (adds another completion)."""
        response = client.post(
            "/api/planner/items/item-2/complete",
            cookies=authenticated_user_2["cookies"]
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "completed"
        assert data["completionCount"] == 3  # Was 2, now 3
        assert data["lastCompletedByEmail"] == authenticated_user_2["user"].email
    
    def test_complete_nonexistent_item(self, client, authenticated_user, family_with_owner):
        """Test completing a nonexistent item."""
        response = client.post(
            "/api/planner/items/nonexistent/complete",
            cookies=authenticated_user["cookies"]
        )
        
        assert response.status_code == 404


class TestResetPlannerItem:
    """Tests for resetting planner items."""
    
    def test_reset_completed_item(self, client, authenticated_user, planner_items):
        """Test resetting a completed item back to pending."""
        response = client.post(
            "/api/planner/items/item-2/reset",
            cookies=authenticated_user["cookies"]
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "pending"
        # Completion count and history remain
        assert data["completionCount"] == 2
    
    def test_reset_already_pending_item(self, client, authenticated_user, planner_items):
        """Test resetting an already pending item (should remain pending)."""
        response = client.post(
            "/api/planner/items/item-1/reset",
            cookies=authenticated_user["cookies"]
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "pending"
        assert data["completionCount"] == 0


class TestDeletePlannerItem:
    """Tests for deleting planner items."""
    
    def test_delete_item(self, client, authenticated_user, planner_items):
        """Test deleting a planner item."""
        response = client.delete(
            "/api/planner/items/item-1",
            cookies=authenticated_user["cookies"]
        )
        
        assert response.status_code == 204
        
        # Verify item is deleted
        get_response = client.get(
            "/api/planner/items/item-1",
            cookies=authenticated_user["cookies"]
        )
        assert get_response.status_code == 404
    
    def test_delete_nonexistent_item(self, client, authenticated_user, family_with_owner):
        """Test deleting a nonexistent item."""
        response = client.delete(
            "/api/planner/items/nonexistent",
            cookies=authenticated_user["cookies"]
        )
        
        assert response.status_code == 404
    
    def test_delete_item_from_different_family(self, client, db_session):
        """Test that users can't delete items from other families."""
        # Create separate user with their own family
        user1 = User(id="user-family1", email="family1@example.com")
        db_session.add(user1)
        db_session.flush()
        
        session1 = FamilySession(
            token_hash="hash-family1",
            user_id=user1.id,
            expires_at=datetime.utcnow() + timedelta(days=7),
            is_revoked=False,
            token="token-family1",
            created_at=datetime.utcnow()
        )
        db_session.add(session1)
        
        family1 = Family(id="fam-1", name="Family 1")
        db_session.add(family1)
        db_session.flush()
        db_session.add(FamilyApp(id="fam-1-planner", family_id=family1.id, template="activity-planner", name="Planner"))
        
        mem1 = FamilyMembership(
            id="mem-1",
            user_id=user1.id,
            family_id=family1.id,
            role="owner",
            created_at=datetime.utcnow()
        )
        db_session.add(mem1)
        
        # Create separate user with different family
        user2 = User(id="user-family2", email="family2@example.com")
        db_session.add(user2)
        db_session.flush()
        
        session2 = FamilySession(
            token_hash="hash-family2",
            user_id=user2.id,
            expires_at=datetime.utcnow() + timedelta(days=7),
            is_revoked=False,
            token="token-family2",
            created_at=datetime.utcnow()
        )
        db_session.add(session2)
        
        family2 = Family(id="fam-2", name="Family 2")
        db_session.add(family2)
        db_session.flush()
        
        mem2 = FamilyMembership(
            id="mem-2",
            user_id=user2.id,
            family_id=family2.id,
            role="owner",
            created_at=datetime.utcnow()
        )
        db_session.add(mem2)
        
        # Create item in family1
        item = PlannerItem(
            id="cross-family-item",
            family_id=family1.id,
            app_id="fam-1-planner",
            description="Item in family 1",
            created_by_id=user1.id,
            status="pending",
            created_at=datetime.utcnow()
        )
        db_session.add(item)
        db_session.commit()
        
        # Try to delete family1's item as user2 (from family2)
        response = client.delete(
            "/api/planner/items/cross-family-item",
            cookies={"session_token": "token-family2"}
        )
        
        assert response.status_code == 404


class TestPlannerItemIntegration:
    """Integration tests for planner items workflow."""
    
    def test_full_item_lifecycle(self, client, authenticated_user, family_with_owner):
        """Test the complete lifecycle: create → update → complete → list."""
        # Create item
        create_response = client.post(
            "/api/planner/items",
            json={"description": "Learn FastAPI", "category": "learning"},
            cookies=authenticated_user["cookies"]
        )
        assert create_response.status_code == 201
        item_id = create_response.json()["id"]
        
        # Update item
        update_response = client.put(
            f"/api/planner/items/{item_id}",
            json={"description": "Learn FastAPI and SQLAlchemy"},
            cookies=authenticated_user["cookies"]
        )
        assert update_response.status_code == 200
        assert update_response.json()["description"] == "Learn FastAPI and SQLAlchemy"
        
        # Complete item
        complete_response = client.post(
            f"/api/planner/items/{item_id}/complete",
            cookies=authenticated_user["cookies"]
        )
        assert complete_response.status_code == 200
        assert complete_response.json()["status"] == "completed"
        
        # List should show completed item
        list_response = client.get(
            "/api/planner/items?status=completed",
            cookies=authenticated_user["cookies"]
        )
        assert list_response.status_code == 200
        completed_items = list_response.json()
        assert any(item["id"] == item_id for item in completed_items)
    
    def test_multiple_users_completing_same_item(self, client, authenticated_user, authenticated_user_2, 
                                                   family_with_members, planner_items):
        """Test that multiple users can contribute to completing the same item."""
        # First user completes
        resp1 = client.post(
            "/api/planner/items/item-1/complete",
            cookies=authenticated_user["cookies"]
        )
        assert resp1.status_code == 200
        assert resp1.json()["completionCount"] == 1
        
        # Second user also completes same item
        resp2 = client.post(
            "/api/planner/items/item-1/complete",
            cookies=authenticated_user_2["cookies"]
        )
        assert resp2.status_code == 200
        assert resp2.json()["completionCount"] == 2
        assert resp2.json()["lastCompletedByEmail"] == authenticated_user_2["user"].email
        
        # Get detail should show both completions
        detail_response = client.get(
            "/api/planner/items/item-1",
            cookies=authenticated_user["cookies"]
        )
        assert len(detail_response.json()["completions"]) == 2
