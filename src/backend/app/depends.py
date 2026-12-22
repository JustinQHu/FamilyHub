"""Dependency functions for FastAPI endpoints."""

from datetime import datetime
from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import User, FamilySession, FamilyMembership, FamilyApp, FamilyAppAccess


async def get_current_session(
    request: Request,
    db: Session = Depends(get_db)
) -> FamilySession:
    """Return the valid session for the request cookie, or raise 401."""
    session_token = request.cookies.get("session_token")

    if not session_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated"
        )

    session_obj = db.query(FamilySession).filter(
        FamilySession.token == session_token,
        FamilySession.is_revoked == False,
        FamilySession.expires_at > datetime.utcnow()
    ).first()

    if not session_obj:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session"
        )
    return session_obj


async def get_current_user(
    session_obj: FamilySession = Depends(get_current_session),
    db: Session = Depends(get_db)
) -> User:
    """Return the authenticated user, or raise 401."""
    user = db.query(User).filter(User.id == session_obj.user_id).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )

    return user


def find_active_membership(db: Session, user_id: str, session_obj: FamilySession):
    """Return the chosen membership, or the latest when no family has been chosen."""
    query = db.query(FamilyMembership).filter(FamilyMembership.user_id == user_id)
    if session_obj.active_family_id:
        chosen = query.filter(FamilyMembership.family_id == session_obj.active_family_id).first()
        return chosen
    return query.order_by(FamilyMembership.created_at.desc()).first()


async def get_current_family(
    user: User = Depends(get_current_user),
    session_obj: FamilySession = Depends(get_current_session),
    db: Session = Depends(get_db)
) -> dict:
    """Get the current user's active family, or raise 404 if they have none."""
    membership = find_active_membership(db, user.id, session_obj)

    if not membership:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User has no families"
        )
    if membership.role not in ("owner", "member"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid family role")

    return {
        "family": membership.family,
        "membership": membership
    }


async def require_family_owner(
    user: User = Depends(get_current_user),
    session_obj: FamilySession = Depends(get_current_session),
    db: Session = Depends(get_db)
) -> dict:
    """Ensure the user owns their active family; raise 403 otherwise."""
    membership = find_active_membership(db, user.id, session_obj)

    if not membership or membership.role != "owner":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User is not a family owner"
        )

    return {
        "user": user,
        "family": membership.family,
        "membership": membership
    }


async def require_platform_admin(
    user: User = Depends(get_current_user),
) -> User:
    """Ensure the authenticated user is on the ADMIN_EMAILS allowlist.

    Platform-admin access is deliberately separate from family ownership:
    family owners only ever see their own family, while admin metrics
    aggregate across all families. Fail-closed when the allowlist is empty.
    """
    if not user.email or user.email.strip().lower() not in settings.get_admin_emails():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Platform admin access required"
        )
    return user


def accessible_apps(query, membership: FamilyMembership, db: Session):
    if membership.role == "owner":
        return query
    return query.filter(
        (FamilyApp.all_members == True) |
        FamilyApp.id.in_(
            db.query(FamilyAppAccess.app_id).filter(FamilyAppAccess.membership_id == membership.id)
        )
    )


async def get_planner_app(
    app_id: str | None = None,
    family_info: dict = Depends(get_current_family),
    db: Session = Depends(get_db),
) -> FamilyApp:
    """Resolve the active family's planner, requiring a choice when there are several."""
    query = db.query(FamilyApp).filter(
        FamilyApp.family_id == family_info["family"].id,
        FamilyApp.template == "activity-planner",
    )
    query = accessible_apps(query, family_info["membership"], db)
    if app_id is not None:
        app = query.filter(FamilyApp.id == app_id).first()
        if not app:
            raise HTTPException(status_code=404, detail="Planner MiniApp not found")
        return app
    apps = query.limit(2).all()
    if not apps:
        raise HTTPException(status_code=404, detail="Planner MiniApp not found")
    if len(apps) > 1:
        raise HTTPException(status_code=400, detail="Select a planner MiniApp")
    return apps[0]
