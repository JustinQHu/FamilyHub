from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models import User, FamilyMembership, Family


def get_user_by_email(db: Session, email: str) -> User:
    """Get a user by email address."""
    return db.query(User).filter(User.email == email).first()


def get_user_by_id(db: Session, user_id: str) -> User:
    """Get a user by ID."""
    return db.query(User).filter(User.id == user_id).first()


def create_user(db: Session, email: str) -> User:
    """Create a new user with email."""
    user = User(email=email)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def get_or_create_user(db: Session, email: str) -> User:
    """Get existing user or create new one."""
    user = get_user_by_email(db, email)
    if not user:
        user = create_user(db, email)
    return user


def get_user_families(db: Session, user_id: str) -> list[Family]:
    """Get all families a user is a member of."""
    memberships = db.query(FamilyMembership).filter(
        FamilyMembership.user_id == user_id
    ).all()
    return [m.family for m in memberships]


def get_user_family_role(db: Session, user_id: str, family_id: str) -> str:
    """Get user's role in a specific family."""
    membership = db.query(FamilyMembership).filter(
        FamilyMembership.user_id == user_id,
        FamilyMembership.family_id == family_id
    ).first()
    return membership.role if membership else None
