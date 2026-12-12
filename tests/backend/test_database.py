"""
Tests for database utilities.
"""
import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../src/backend'))

from app.database import init_db, get_session


def test_database_initialization(db):
    """Test that database initializes with required tables."""
    # Check if tables exist by querying
    from app.models import User, Family
    
    # Try to query - if tables don't exist, this would fail
    users = db.query(User).all()
    families = db.query(Family).all()
    
    # Should be empty but successful
    assert users == []
    assert families == []


def test_session_lifecycle(db):
    """Test that database sessions work correctly."""
    from app.models import User
    
    # Create a user
    user = User(
        email="lifecycle@example.com",
        username="lifecycleuser",
        password_hash="hashed_password"
    )
    db.add(user)
    db.commit()
    
    # Verify we can query it
    retrieved_user = db.query(User).filter(
        User.email == "lifecycle@example.com"
    ).first()
    
    assert retrieved_user is not None
    assert retrieved_user.email == "lifecycle@example.com"
