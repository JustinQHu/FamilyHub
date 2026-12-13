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


def create_user(db: Session, email: str, password_hash: str | None = None, name: str | None = None) -> User:
    """Create a new user with email."""
    user = User(email=email, password_hash=password_hash, name=name)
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


def create_family(db: Session, name: str, owner_id: str, *, commit: bool = True) -> Family:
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
    db.commit() if commit else db.flush()
    db.refresh(family)
    return family


def invite_family_member(
    db: Session,
    family_id: str,
    email: str,
    invited_by_id: str,
    *,
    commit: bool = True,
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
    db.commit() if commit else db.flush()
    db.refresh(invitation)
    return invitation


def accept_family_invitation(
    db: Session,
    invitation_id: str,
    user_id: str,
    *,
    commit: bool = True,
) -> FamilyMembership:
    """Accept a family invitation addressed to this user's email and add them as member."""
    user = db.query(User).filter(User.id == user_id).first()
    invitation = db.query(FamilyInvitation).filter(
        FamilyInvitation.id == invitation_id,
        FamilyInvitation.status == "pending",
        FamilyInvitation.expires_at > datetime.utcnow()
    ).first()

    if not user or not invitation or invitation.email.lower() != user.email.lower():
        return None

    existing = db.query(FamilyMembership).filter(
        FamilyMembership.user_id == user_id,
        FamilyMembership.family_id == invitation.family_id
    ).first()
    if existing:
        invitation.status = "accepted"
        invitation.accepted_at = datetime.utcnow()
        db.commit() if commit else db.flush()
        return existing

    membership = FamilyMembership(
        id=str(uuid.uuid4()),
        user_id=user_id,
        family_id=invitation.family_id,
        role="member"
    )
    db.add(membership)
    
    invitation.status = "accepted"
    invitation.accepted_at = datetime.utcnow()
    
    db.commit() if commit else db.flush()
    db.refresh(membership)
    return membership


def create_planner_item(db: Session, family_id: str, app_id: str, description: str, created_by_id: str, category: str | None = None, *, commit: bool = True) -> "PlannerItem":
    """Create a new planner item for a family."""
    from app.models import PlannerItem
    
    item = PlannerItem(
        family_id=family_id,
        app_id=app_id,
        description=description,
        category=category,
        created_by_id=created_by_id,
        status="pending"
    )
    db.add(item)
    db.commit() if commit else db.flush()
    db.refresh(item)
    return item


def get_planner_item(db: Session, item_id: str) -> "PlannerItem":
    """Get a planner item by ID."""
    from app.models import PlannerItem
    return db.query(PlannerItem).filter(PlannerItem.id == item_id).first()


def get_family_planner_items(db: Session, family_id: str, app_id: str, status: str = None) -> list:
    """Get all planner items for a family, optionally filtered by status."""
    from app.models import PlannerItem
    
    query = db.query(PlannerItem).filter(PlannerItem.family_id == family_id, PlannerItem.app_id == app_id)
    
    if status:
        query = query.filter(PlannerItem.status == status)
    
    return query.order_by(PlannerItem.created_at.desc()).all()


def update_planner_item(db: Session, item_id: str, description: str | None = None, category: str | None = None, status: str | None = None, *, commit: bool = True) -> "PlannerItem":
    """Update a planner item."""
    from app.models import PlannerItem
    
    item = db.query(PlannerItem).filter(PlannerItem.id == item_id).first()
    if not item:
        return None
    
    if description is not None:
        item.description = description
    if category is not None:
        item.category = category
    if status is not None:
        item.status = status
    
    item.updated_at = datetime.utcnow()
    db.commit() if commit else db.flush()
    db.refresh(item)
    return item


def delete_planner_item(db: Session, item_id: str, *, commit: bool = True) -> bool:
    """Delete a planner item."""
    from app.models import PlannerItem
    
    item = db.query(PlannerItem).filter(PlannerItem.id == item_id).first()
    if not item:
        return False
    
    db.delete(item)
    db.commit() if commit else db.flush()
    return True


def mark_planner_item_complete(db: Session, item_id: str, completed_by_id: str, *, commit: bool = True) -> "PlannerItem":
    """Mark a planner item as complete."""
    from app.models import PlannerItem, PlannerItemCompletion
    
    item = db.query(PlannerItem).filter(PlannerItem.id == item_id).first()
    if not item:
        return None
    
    # Record completion
    completion = PlannerItemCompletion(
        item_id=item_id,
        completed_by_id=completed_by_id
    )
    db.add(completion)
    
    # Update item
    item.status = "completed"
    item.last_completed_at = datetime.utcnow()
    item.last_completed_by_id = completed_by_id
    item.completion_count += 1
    item.updated_at = datetime.utcnow()
    
    db.commit() if commit else db.flush()
    db.refresh(item)
    return item


def reset_planner_item(db: Session, item_id: str, *, commit: bool = True) -> "PlannerItem":
    """Reset a planner item back to pending."""
    from app.models import PlannerItem
    
    item = db.query(PlannerItem).filter(PlannerItem.id == item_id).first()
    if not item:
        return None
    
    item.status = "pending"
    item.updated_at = datetime.utcnow()
    db.commit() if commit else db.flush()
    db.refresh(item)
    return item


def get_planner_item_completions(db: Session, item_id: str, limit: int = 10) -> list:
    """Get completion history for a planner item."""
    from app.models import PlannerItemCompletion
    
    return (
        db.query(PlannerItemCompletion)
        .filter(PlannerItemCompletion.item_id == item_id)
        .order_by(PlannerItemCompletion.completed_at.desc())
        .limit(limit)
        .all()
    )
