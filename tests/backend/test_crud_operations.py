"""Tests for CRUD operations on backend models."""
from datetime import datetime, timedelta

import pytest

from app.crud import (
    get_user_by_email,
    get_user_by_id,
    create_user,
    get_or_create_user,
    get_user_families,
    get_user_family_role,
    create_family,
    invite_family_member,
    accept_family_invitation,
    create_planner_item,
    get_planner_item,
    get_family_planner_items,
    update_planner_item,
    delete_planner_item,
    mark_planner_item_complete,
    reset_planner_item,
    get_planner_item_completions,
)


class TestUserCRUD:
    """Tests for User CRUD operations."""

    def test_get_user_by_email(self, db_session):
        user = create_user(db_session, "test@example.com")
        found = get_user_by_email(db_session, "test@example.com")
        assert found is not None
        assert found.email == "test@example.com"

    def test_get_user_by_email_not_found(self, db_session):
        assert get_user_by_email(db_session, "nonexistent@example.com") is None

    def test_get_user_by_id(self, db_session):
        user = create_user(db_session, "test@example.com")
        found = get_user_by_id(db_session, user.id)
        assert found is not None
        assert found.id == user.id

    def test_get_user_by_id_not_found(self, db_session):
        assert get_user_by_id(db_session, "nonexistent-id") is None

    def test_create_user_with_password_hash(self, db_session):
        user = create_user(db_session, "test@example.com", password_hash="hashed")
        assert user.password_hash == "hashed"

    def test_create_user_with_name(self, db_session):
        user = create_user(db_session, "test@example.com", name="Test User")
        assert user.name == "Test User"

    def test_get_or_create_user_existing(self, db_session):
        create_user(db_session, "test@example.com")
        user = get_or_create_user(db_session, "test@example.com")
        assert user.email == "test@example.com"

    def test_get_or_create_user_new(self, db_session):
        user = get_or_create_user(db_session, "new@example.com")
        assert user.email == "new@example.com"


class TestFamilyCRUD:
    """Tests for Family CRUD operations."""

    def test_create_family(self, db_session):
        owner = create_user(db_session, "owner@example.com")
        family = create_family(db_session, "Test Family", owner.id)
        assert family.name == "Test Family"

        # Check owner membership was created
        role = get_user_family_role(db_session, owner.id, family.id)
        assert role == "owner"

    def test_get_user_families(self, db_session):
        owner = create_user(db_session, "owner@example.com")
        family = create_family(db_session, "Test Family", owner.id)
        families = get_user_families(db_session, owner.id)
        assert len(families) == 1
        assert families[0].id == family.id

    def test_get_user_families_empty(self, db_session):
        create_user(db_session, "test@example.com")
        assert get_user_families(db_session, "nonexistent") == []

    def test_get_user_family_role(self, db_session):
        owner = create_user(db_session, "owner@example.com")
        family = create_family(db_session, "Test Family", owner.id)
        assert get_user_family_role(db_session, owner.id, family.id) == "owner"

    def test_get_user_family_role_not_member(self, db_session):
        owner = create_user(db_session, "owner@example.com")
        assert get_user_family_role(db_session, owner.id, "nonexistent") is None


class TestFamilyInvitationCRUD:
    """Tests for FamilyInvitation CRUD operations."""

    def test_invite_family_member(self, db_session):
        owner = create_user(db_session, "owner@example.com")
        family = create_family(db_session, "Test Family", owner.id)
        invitee = create_user(db_session, "invitee@example.com")

        invitation = invite_family_member(
            db_session, family.id, invitee.email, owner.id
        )
        assert invitation.family_id == family.id
        assert invitation.email == invitee.email
        assert invitation.status == "pending"

    def test_accept_family_invitation(self, db_session):
        owner = create_user(db_session, "owner@example.com")
        family = create_family(db_session, "Test Family", owner.id)
        invitee = create_user(db_session, "invitee@example.com")

        invitation = invite_family_member(
            db_session, family.id, invitee.email, owner.id
        )

        membership = accept_family_invitation(
            db_session, invitation.id, invitee.id
        )
        assert membership is not None
        assert membership.family_id == family.id
        assert membership.role == "member"

        # Invitation should be marked as accepted
        db_session.refresh(invitation)
        assert invitation.status == "accepted"

    def test_accept_expired_invitation_fails(self, db_session):
        from app.models import FamilyInvitation

        owner = create_user(db_session, "owner@example.com")
        family = create_family(db_session, "Test Family", owner.id)
        invitee = create_user(db_session, "invitee@example.com")

        invitation = FamilyInvitation(
            family_id=family.id,
            email=invitee.email,
            invited_by_id=owner.id,
            status="pending",
            expires_at=datetime.utcnow() - timedelta(days=1),
        )
        db_session.add(invitation)
        db_session.commit()

        assert accept_family_invitation(db_session, invitation.id, invitee.id) is None

    def test_accept_wrong_email_fails(self, db_session):
        owner = create_user(db_session, "owner@example.com")
        family = create_family(db_session, "Test Family", owner.id)
        invitee = create_user(db_session, "invitee@example.com")
        other = create_user(db_session, "other@example.com")

        invitation = invite_family_member(
            db_session, family.id, invitee.email, owner.id
        )

        # Try to accept with different user
        assert accept_family_invitation(db_session, invitation.id, other.id) is None

    def test_accept_already_member(self, db_session):
        owner = create_user(db_session, "owner@example.com")
        family = create_family(db_session, "Test Family", owner.id)
        invitee = create_user(db_session, "invitee@example.com")

        # Add as member directly
        from app.crud import FamilyMembership
        membership = FamilyMembership(
            family_id=family.id,
            user_id=invitee.id,
            role="member",
        )
        db_session.add(membership)
        db_session.flush()

        # Create invitation
        invitation = invite_family_member(
            db_session, family.id, invitee.email, owner.id
        )

        # Accept should return existing membership
        result = accept_family_invitation(db_session, invitation.id, invitee.id)
        assert result is not None
        assert result.id == membership.id


class TestPlannerItemCRUD:
    """Tests for PlannerItem CRUD operations."""

    def test_create_planner_item(self, db_session):
        family = create_family(db_session, "Test Family", "owner")
        item = create_planner_item(
            db_session, family.id, "app-id", "Task description", "owner"
        )
        assert item.description == "Task description"
        assert item.status == "pending"

    def test_create_planner_item_with_category(self, db_session):
        family = create_family(db_session, "Test Family", "owner")
        item = create_planner_item(
            db_session, family.id, "app-id", "Task", "owner", category="chores"
        )
        assert item.category == "chores"

    def test_get_planner_item(self, db_session):
        family = create_family(db_session, "Test Family", "owner")
        item = create_planner_item(
            db_session, family.id, "app-id", "Task", "owner"
        )
        found = get_planner_item(db_session, item.id)
        assert found is not None
        assert found.id == item.id

    def test_get_planner_item_not_found(self, db_session):
        assert get_planner_item(db_session, "nonexistent") is None

    def test_get_family_planner_items(self, db_session):
        family = create_family(db_session, "Test Family", "owner")
        create_planner_item(db_session, family.id, "app-id", "Task 1", "owner")
        create_planner_item(db_session, family.id, "app-id", "Task 2", "owner")

        items = get_family_planner_items(db_session, family.id, "app-id")
        assert len(items) == 2

    def test_get_family_planner_items_filtered_by_status(self, db_session):
        family = create_family(db_session, "Test Family", "owner")
        item1 = create_planner_item(db_session, family.id, "app-id", "Task 1", "owner")
        item2 = create_planner_item(db_session, family.id, "app-id", "Task 2", "owner")
        mark_planner_item_complete(db_session, item1.id, "owner")

        pending = get_family_planner_items(db_session, family.id, "app-id", status="pending")
        assert len(pending) == 1
        assert pending[0].id == item2.id

    def test_update_planner_item(self, db_session):
        family = create_family(db_session, "Test Family", "owner")
        item = create_planner_item(db_session, family.id, "app-id", "Original", "owner")

        updated = update_planner_item(db_session, item.id, description="Updated")
        assert updated.description == "Updated"

    def test_update_planner_item_with_category(self, db_session):
        family = create_family(db_session, "Test Family", "owner")
        item = create_planner_item(db_session, family.id, "app-id", "Task", "owner")

        updated = update_planner_item(db_session, item.id, category="new-category")
        assert updated.category == "new-category"

    def test_update_planner_item_not_found(self, db_session):
        assert update_planner_item(db_session, "nonexistent", description="X") is None

    def test_delete_planner_item(self, db_session):
        family = create_family(db_session, "Test Family", "owner")
        item = create_planner_item(db_session, family.id, "app-id", "Task", "owner")

        assert delete_planner_item(db_session, item.id) is True
        assert get_planner_item(db_session, item.id) is None

    def test_delete_planner_item_not_found(self, db_session):
        assert delete_planner_item(db_session, "nonexistent") is False

    def test_mark_planner_item_complete(self, db_session):
        family = create_family(db_session, "Test Family", "owner")
        item = create_planner_item(db_session, family.id, "app-id", "Task", "owner")

        updated = mark_planner_item_complete(db_session, item.id, "owner")
        assert updated.status == "completed"
        assert updated.completion_count == 1

    def test_mark_planner_item_complete_multiple_times(self, db_session):
        family = create_family(db_session, "Test Family", "owner")
        item = create_planner_item(db_session, family.id, "app-id", "Task", "owner")

        mark_planner_item_complete(db_session, item.id, "owner")
        updated = mark_planner_item_complete(db_session, item.id, "owner")
        assert updated.completion_count == 2

    def test_reset_planner_item(self, db_session):
        family = create_family(db_session, "Test Family", "owner")
        item = create_planner_item(db_session, family.id, "app-id", "Task", "owner")

        mark_planner_item_complete(db_session, item.id, "owner")
        reset = reset_planner_item(db_session, item.id)
        assert reset.status == "pending"

    def test_reset_nonexistent_item(self, db_session):
        assert reset_planner_item(db_session, "nonexistent") is None

    def test_get_planner_item_completions(self, db_session):
        family = create_family(db_session, "Test Family", "owner")
        item = create_planner_item(db_session, family.id, "app-id", "Task", "owner")

        for _ in range(3):
            mark_planner_item_complete(db_session, item.id, "owner")

        completions = get_planner_item_completions(db_session, item.id)
        assert len(completions) == 3

    def test_get_planner_item_completions_with_limit(self, db_session):
        family = create_family(db_session, "Test Family", "owner")
        item = create_planner_item(db_session, family.id, "app-id", "Task", "owner")

        for _ in range(5):
            mark_planner_item_complete(db_session, item.id, "owner")

        completions = get_planner_item_completions(db_session, item.id, limit=2)
        assert len(completions) == 2
