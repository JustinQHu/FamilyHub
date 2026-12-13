"""Transactional family audit events and in-app notification delivery."""
from sqlalchemy.orm import Session

from app.models import (
    FamilyApp, FamilyAppAccess, FamilyAuditLog, FamilyMembership, Notification, UserPreferences,
)


def record_family_event(
    db: Session,
    family_id: str,
    actor_id: str,
    action: str,
    resource_id: str | None = None,
    app_id: str | None = None,
    notification_kind: str | None = None,
) -> None:
    event = FamilyAuditLog(
        family_id=family_id, actor_id=actor_id, action=action,
        resource_id=resource_id, app_id=app_id,
    )
    db.add(event)
    db.flush()
    if notification_kind is None:
        return
    if notification_kind not in ("family", "planner"):
        raise ValueError("Invalid notification kind")

    app = db.query(FamilyApp).filter_by(id=app_id, family_id=family_id).first() if app_id else None
    if app_id and not app:
        raise ValueError("Notification app does not belong to family")
    grants = set()
    if app and not app.all_members:
        grants = {row[0] for row in db.query(FamilyAppAccess.membership_id).filter_by(app_id=app.id).all()}
    members = (
        db.query(FamilyMembership, UserPreferences)
        .outerjoin(UserPreferences, UserPreferences.user_id == FamilyMembership.user_id)
        .filter(FamilyMembership.family_id == family_id, FamilyMembership.user_id != actor_id)
        .all()
    )
    for membership, preferences in members:
        if membership.role not in ("owner", "member"):
            continue
        if app and membership.role != "owner" and not app.all_members and membership.id not in grants:
            continue
        if preferences and not getattr(preferences, f"{notification_kind}_notifications"):
            continue
        db.add(Notification(event_id=event.id, user_id=membership.user_id))
