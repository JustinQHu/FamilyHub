"""Owner audit history and per-user in-app notifications."""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.depends import accessible_apps, get_current_family, require_family_owner
from app.models import FamilyApp, FamilyAuditLog, Notification, User

router = APIRouter(tags=["activity"])


def event_response(event: FamilyAuditLog, actor: User) -> dict:
    return {
        "id": event.id,
        "action": event.action,
        "actor": actor.name or actor.email,
        "appId": event.app_id,
        "resourceId": event.resource_id,
        "createdAt": event.created_at.isoformat() + "Z",
    }


@router.get("/family/audit")
def list_audit(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    auth: dict = Depends(require_family_owner),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(FamilyAuditLog, User)
        .join(User, FamilyAuditLog.actor_id == User.id)
        .filter(FamilyAuditLog.family_id == auth["family"].id)
        .order_by(FamilyAuditLog.created_at.desc(), FamilyAuditLog.id.desc())
        .offset(offset).limit(limit).all()
    )
    return [event_response(event, actor) for event, actor in rows]


def visible_notifications(db: Session, family_info: dict):
    membership = family_info["membership"]
    apps = accessible_apps(
        db.query(FamilyApp.id).filter(FamilyApp.family_id == membership.family_id),
        membership, db,
    )
    return (
        db.query(Notification, FamilyAuditLog, User)
        .join(FamilyAuditLog, Notification.event_id == FamilyAuditLog.id)
        .join(User, FamilyAuditLog.actor_id == User.id)
        .filter(
            Notification.user_id == membership.user_id,
            FamilyAuditLog.family_id == membership.family_id,
            or_(FamilyAuditLog.app_id.is_(None), FamilyAuditLog.app_id.in_(apps)),
        )
    )


@router.get("/family/notifications")
def list_notifications(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    family_info: dict = Depends(get_current_family),
    db: Session = Depends(get_db),
):
    rows = (
        visible_notifications(db, family_info)
        .order_by(FamilyAuditLog.created_at.desc(), FamilyAuditLog.id.desc())
        .offset(offset).limit(limit).all()
    )
    return [
        {**event_response(event, actor), "id": notification.id, "read": notification.read_at is not None}
        for notification, event, actor in rows
    ]


@router.get("/family/notifications/unread-count")
def unread_count(family_info: dict = Depends(get_current_family), db: Session = Depends(get_db)):
    return {"count": visible_notifications(db, family_info).filter(Notification.read_at.is_(None)).count()}


@router.post("/family/notifications/{notification_id}/read")
def mark_notification_read(
    notification_id: str,
    family_info: dict = Depends(get_current_family),
    db: Session = Depends(get_db),
):
    row = visible_notifications(db, family_info).filter(Notification.id == notification_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Notification not found")
    notification, event, actor = row
    if not notification.read_at:
        notification.read_at = datetime.utcnow()
        db.commit()
    return {**event_response(event, actor), "id": notification.id, "read": True}
