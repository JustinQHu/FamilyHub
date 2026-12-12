from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models import User, FamilyMembership, Family, FamilyInvitation
import uuid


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


def create_family(db: Session, name: str, owner_id: str) -> Family:
    """Create a new family and add owner as member."""
    family = Family(id=str(uuid.uuid4()), name=name)
    db.add(family)
    db.flush()
    
    membership = FamilyMembership(
        id=str(uuid.uuid4()),
        user_id=owner_id,
        family_id=family.id,
        role="owner"
    )
    db.add(membership)
    db.commit()
    db.refresh(family)
    return family


def invite_family_member(
    db: Session,
    family_id: str,
    email: str,
    invited_by_id: str
) -> FamilyInvitation:
    """Create a family invitation for a user."""
    invitation = FamilyInvitation(
        id=str(uuid.uuid4()),
        family_id=family_id,
        email=email,
        invited_by_id=invited_by_id,
        status="pending",
        expires_at=datetime.utcnow() + timedelta(days=7)
    )
    db.add(invitation)
    db.commit()
    db.refresh(invitation)
    return invitation


def accept_family_invitation(
    db: Session,
    invitation_id: str,
    user_id: str
) -> FamilyMembership:
    """Accept a family invitation and add user as member."""
    invitation = db.query(FamilyInvitation).filter(
        FamilyInvitation.id == invitation_id,
        FamilyInvitation.status == "pending",
        FamilyInvitation.expires_at > datetime.utcnow()
    ).first()
    
    if not invitation:
        return None
    
    membership = FamilyMembership(
        id=str(uuid.uuid4()),
        user_id=user_id,
        family_id=invitation.family_id,
        role="member"
    )
    db.add(membership)
    
    invitation.status = "accepted"
    invitation.accepted_at = datetime.utcnow()
    
    db.commit()
    db.refresh(membership)
    return membership
