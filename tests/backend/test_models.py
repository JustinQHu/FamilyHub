"""
Tests for database models.
"""
import pytest
from datetime import datetime
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../src/backend'))

from app.models import User, Family, FamilyMembership, FamilySession


def test_user_model_creation(db):
    """Test creating a User model instance."""
    user = User(
        email="test@example.com"
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    
    assert user.id is not None
    assert user.email == "test@example.com"
    assert user.created_at is not None


def test_family_model_creation(db):
    """Test creating a Family model instance."""
    family = Family(
        name="Test Family"
    )
    db.add(family)
    db.commit()
    db.refresh(family)
    
    assert family.id is not None
    assert family.name == "Test Family"
    assert family.created_at is not None


def test_family_membership_model(db):
    """Test creating a FamilyMembership model instance."""
    # Create user and family
    user = User(
        email="member@example.com"
    )
    db.add(user)
    db.commit()
    
    family = Family(name="Test Family")
    db.add(family)
    db.commit()
    
    # Create membership
    membership = FamilyMembership(
        family_id=family.id,
        user_id=user.id,
        role="owner"
    )
    db.add(membership)
    db.commit()
    db.refresh(membership)
    
    assert membership.id is not None
    assert membership.family_id == family.id
    assert membership.user_id == user.id
    assert membership.role == "owner"


def test_user_email_uniqueness(db):
    """Test that user email must be unique."""
    user1 = User(
        email="duplicate@example.com"
    )
    db.add(user1)
    db.commit()
    
    # Try to create another user with same email
    user2 = User(
        email="duplicate@example.com"
    )
    db.add(user2)
    
    with pytest.raises(Exception):  # Should raise IntegrityError
        db.commit()


def test_family_session_model(db):
    """Test creating a FamilySession model instance."""
    from datetime import datetime, timedelta
    
    user = User(
        email="session@example.com"
    )
    db.add(user)
    db.commit()
    
    family = Family(name="Test Family")
    db.add(family)
    db.commit()
    
    session = FamilySession(
        token_hash="test_token_hash_123",
        token="test_unhashed_token_123",
        user_id=user.id,
        active_family_id=family.id,
        expires_at=datetime.utcnow() + timedelta(days=7),
        is_revoked=False
    )
    db.add(session)
    db.commit()
    
    assert session.token_hash == "test_token_hash_123"
    assert session.token == "test_unhashed_token_123"
    assert session.user_id == user.id
    assert session.active_family_id == family.id
    assert session.is_revoked == False
