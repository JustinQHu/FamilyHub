"""Platform-admin metrics API.

Every endpoint requires a valid session whose user is on the
``ADMIN_EMAILS`` allowlist (see ``require_platform_admin``). Family
ownership is intentionally *not* sufficient: these endpoints aggregate
across all families, so they are gated by platform-admin status only.

All endpoints are synchronous (matching ``planner_stats.py``) and use
ORM queries compatible with SQLite and PostgreSQL.
"""

from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.depends import require_platform_admin
from app.models import (
    EmailCode,
    Family,
    FamilyApp,
    FamilyAppliance,
    FamilyAuditLog,
    FamilyMembership,
    FamilySession,
    PlannerItem,
    PlannerItemCompletion,
    User,
)

router = APIRouter(prefix="/admin/metrics", tags=["admin-metrics"])

MAX_LIMIT = 100
MAX_DAYS = 365


def _now() -> datetime:
    """Naive UTC now, matching the ``datetime.utcnow()`` columns in the models."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _iso(value: Optional[datetime]) -> Optional[str]:
    return value.isoformat() + "Z" if value else None


def _window(days: int) -> tuple[datetime, datetime]:
    now = _now()
    return now - timedelta(days=days), now


# ---------------------------------------------------------------------------
# Response schemas (camelCase, matching the rest of the API)
# ---------------------------------------------------------------------------


class OverviewResponse(BaseModel):
    windowDays: int
    generatedAt: str
    totalUsers: int
    newUsers: int
    activeUsers: int
    totalFamilies: int
    newFamilies: int
    activeFamilies: int
    totalMemberships: int
    totalPlannerItems: int
    plannerCompletions: int
    activeSessions: int
    totalSessions: int
    pendingEmailCodes: int
    totalEmailCodes: int
    totalFamilyApps: int
    enabledAppliances: int


class TrendDay(BaseModel):
    date: str
    newUsers: int
    newFamilies: int
    totalUsers: int
    totalFamilies: int
    activeUsers: int
    activeFamilies: int


class TrendResponse(BaseModel):
    windowDays: int
    generatedAt: str
    points: list[TrendDay]


class UserMetric(BaseModel):
    id: str
    email: str
    name: Optional[str]
    createdAt: str
    familyCount: int
    lastActiveAt: Optional[str]


class UserListResponse(BaseModel):
    users: list[UserMetric]
    total: int
    limit: int
    offset: int


class FamilyMetric(BaseModel):
    id: str
    name: str
    createdAt: str
    memberCount: int
    plannerItemCount: int
    completionCount: int
    lastActivityAt: Optional[str]


class FamilyListResponse(BaseModel):
    families: list[FamilyMetric]
    total: int
    limit: int
    offset: int


class PlannerDayCount(BaseModel):
    date: str
    completions: int


class TopItem(BaseModel):
    itemId: str
    description: str
    category: Optional[str]
    completionCount: int


class MemberCompletion(BaseModel):
    userId: str
    email: str
    name: Optional[str]
    completions: int


class PlannerMetricsResponse(BaseModel):
    windowDays: int
    totalItems: int
    completedItems: int
    totalCompletions: int
    completionsInWindow: int
    completionsByDay: list[PlannerDayCount]
    topItems: list[TopItem]
    completionsByMember: list[MemberCompletion]


class ActivityEntry(BaseModel):
    id: str
    familyId: str
    familyName: Optional[str]
    actorId: str
    actorEmail: Optional[str]
    actorName: Optional[str]
    appId: Optional[str]
    action: str
    resourceId: Optional[str]
    createdAt: str


class ActivityListResponse(BaseModel):
    entries: list[ActivityEntry]
    total: int
    limit: int
    offset: int


class HealthResponse(BaseModel):
    status: str
    database: str
    checkedAt: str
    tableCounts: dict[str, int]


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.get("/overview", response_model=OverviewResponse)
def get_overview(
    days: int = Query(default=30, ge=1, le=MAX_DAYS),
    _admin: User = Depends(require_platform_admin),
    db: Session = Depends(get_db),
):
    """Platform totals plus activity in the last ``days`` days.

    "Active" means real activity: distinct audit-log actors / families
    with an event in the window — not rows merely created recently.
    """
    start, now = _window(days)

    active_user_ids = (
        db.query(FamilyAuditLog.actor_id)
        .filter(FamilyAuditLog.created_at >= start)
        .distinct()
        .count()
    )
    active_family_ids = (
        db.query(FamilyAuditLog.family_id)
        .filter(FamilyAuditLog.created_at >= start)
        .distinct()
        .count()
    )

    return OverviewResponse(
        windowDays=days,
        generatedAt=_iso(now),
        totalUsers=db.query(func.count(User.id)).scalar(),
        newUsers=db.query(func.count(User.id)).filter(User.created_at >= start).scalar(),
        activeUsers=active_user_ids,
        totalFamilies=db.query(func.count(Family.id)).scalar(),
        newFamilies=db.query(func.count(Family.id)).filter(Family.created_at >= start).scalar(),
        activeFamilies=active_family_ids,
        totalMemberships=db.query(func.count(FamilyMembership.id)).scalar(),
        totalPlannerItems=db.query(func.count(PlannerItem.id)).scalar(),
        plannerCompletions=db.query(func.count(PlannerItemCompletion.id))
        .filter(PlannerItemCompletion.completed_at >= start)
        .scalar(),
        activeSessions=db.query(func.count(FamilySession.token_hash))
        .filter(FamilySession.is_revoked == False, FamilySession.expires_at > now)  # noqa: E712
        .scalar(),
        totalSessions=db.query(func.count(FamilySession.token_hash)).scalar(),
        pendingEmailCodes=db.query(func.count(EmailCode.id))
        .filter(EmailCode.is_used == False, EmailCode.expires_at > now)  # noqa: E712
        .scalar(),
        totalEmailCodes=db.query(func.count(EmailCode.id)).scalar(),
        totalFamilyApps=db.query(func.count(FamilyApp.id)).scalar(),
        enabledAppliances=db.query(func.count(FamilyAppliance.id))
        .filter(FamilyAppliance.enabled == True)  # noqa: E712
        .scalar(),
    )


@router.get("/trends", response_model=TrendResponse)
def get_trends(
    days: int = Query(default=30, ge=1, le=MAX_DAYS),
    _admin: User = Depends(require_platform_admin),
    db: Session = Depends(get_db),
):
    """Daily UTC growth, retained-record totals, and distinct audit activity."""
    now = _now()
    start = datetime.combine(now.date() - timedelta(days=days - 1), datetime.min.time())

    def creation_counts(model):
        day = func.date(model.created_at)
        return {
            str(date): count
            for date, count in db.query(day, func.count(model.id))
            .filter(model.created_at >= start, model.created_at <= now)
            .group_by(day)
            .all()
        }

    new_users = creation_counts(User)
    new_families = creation_counts(Family)
    total_users = db.query(func.count(User.id)).filter(User.created_at < start).scalar()
    total_families = db.query(func.count(Family.id)).filter(Family.created_at < start).scalar()
    activity_day = func.date(FamilyAuditLog.created_at)
    activity = {
        str(date): (users, families)
        for date, users, families in db.query(
            activity_day,
            func.count(func.distinct(FamilyAuditLog.actor_id)),
            func.count(func.distinct(FamilyAuditLog.family_id)),
        )
        .filter(FamilyAuditLog.created_at >= start, FamilyAuditLog.created_at <= now)
        .group_by(activity_day)
        .all()
    }

    points = []
    for offset in range(days):
        date = (start.date() + timedelta(days=offset)).isoformat()
        active_users, active_families = activity.get(date, (0, 0))
        total_users += new_users.get(date, 0)
        total_families += new_families.get(date, 0)
        points.append(TrendDay(
            date=date,
            newUsers=new_users.get(date, 0),
            newFamilies=new_families.get(date, 0),
            totalUsers=total_users,
            totalFamilies=total_families,
            activeUsers=active_users,
            activeFamilies=active_families,
        ))
    return TrendResponse(windowDays=days, generatedAt=_iso(now), points=points)


@router.get("/users", response_model=UserListResponse)
def list_user_metrics(
    limit: int = Query(default=50, ge=1, le=MAX_LIMIT),
    offset: int = Query(default=0, ge=0),
    _admin: User = Depends(require_platform_admin),
    db: Session = Depends(get_db),
):
    """Paginated users, newest first, with family counts and last activity."""
    total = db.query(func.count(User.id)).scalar()
    users = (
        db.query(User)
        .order_by(User.created_at.desc(), User.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    # Aggregates restricted to the returned page, instead of all rows.
    user_ids = [user.id for user in users]
    last_active = dict(
        db.query(FamilyAuditLog.actor_id, func.max(FamilyAuditLog.created_at))
        .filter(FamilyAuditLog.actor_id.in_(user_ids))
        .group_by(FamilyAuditLog.actor_id)
        .all()
    ) if user_ids else {}
    family_counts = dict(
        db.query(FamilyMembership.user_id, func.count(FamilyMembership.id))
        .filter(FamilyMembership.user_id.in_(user_ids))
        .group_by(FamilyMembership.user_id)
        .all()
    ) if user_ids else {}

    return UserListResponse(
        users=[
            UserMetric(
                id=user.id,
                email=user.email,
                name=user.name,
                createdAt=_iso(user.created_at),
                familyCount=family_counts.get(user.id, 0),
                lastActiveAt=_iso(last_active.get(user.id)),
            )
            for user in users
        ],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/families", response_model=FamilyListResponse)
def list_family_metrics(
    limit: int = Query(default=50, ge=1, le=MAX_LIMIT),
    offset: int = Query(default=0, ge=0),
    _admin: User = Depends(require_platform_admin),
    db: Session = Depends(get_db),
):
    """Paginated families, newest first, with member/planner activity."""
    total = db.query(func.count(Family.id)).scalar()
    families = (
        db.query(Family)
        .order_by(Family.created_at.desc(), Family.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    # Aggregates restricted to the returned page, instead of all rows.
    family_ids = [family.id for family in families]
    member_counts = dict(
        db.query(FamilyMembership.family_id, func.count(FamilyMembership.id))
        .filter(FamilyMembership.family_id.in_(family_ids))
        .group_by(FamilyMembership.family_id)
        .all()
    ) if family_ids else {}
    item_counts = dict(
        db.query(PlannerItem.family_id, func.count(PlannerItem.id))
        .filter(PlannerItem.family_id.in_(family_ids))
        .group_by(PlannerItem.family_id)
        .all()
    ) if family_ids else {}
    # Completions are recorded per item, so join through PlannerItem.
    completion_counts = dict(
        db.query(PlannerItem.family_id, func.count(PlannerItemCompletion.id))
        .join(PlannerItemCompletion, PlannerItemCompletion.item_id == PlannerItem.id)
        .filter(PlannerItem.family_id.in_(family_ids))
        .group_by(PlannerItem.family_id)
        .all()
    ) if family_ids else {}
    last_activity = dict(
        db.query(FamilyAuditLog.family_id, func.max(FamilyAuditLog.created_at))
        .filter(FamilyAuditLog.family_id.in_(family_ids))
        .group_by(FamilyAuditLog.family_id)
        .all()
    ) if family_ids else {}

    return FamilyListResponse(
        families=[
            FamilyMetric(
                id=family.id,
                name=family.name,
                createdAt=_iso(family.created_at),
                memberCount=member_counts.get(family.id, 0),
                plannerItemCount=item_counts.get(family.id, 0),
                completionCount=completion_counts.get(family.id, 0),
                lastActivityAt=_iso(last_activity.get(family.id)),
            )
            for family in families
        ],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/planner", response_model=PlannerMetricsResponse)
def get_planner_metrics(
    days: int = Query(default=30, ge=1, le=MAX_DAYS),
    _admin: User = Depends(require_platform_admin),
    db: Session = Depends(get_db),
):
    """Planner totals, completions in the window, and breakdowns."""
    start, _now_value = _window(days)

    # Aggregate in SQL over the window instead of loading every completion.
    # Date bucketing stays in Python (no func.date(), for SQLite/PostgreSQL parity).
    completed_ats = (
        db.query(PlannerItemCompletion.completed_at)
        .filter(PlannerItemCompletion.completed_at >= start)
        .all()
    )
    by_day = Counter(row[0].date().isoformat() for row in completed_ats)

    top_counts = (
        db.query(PlannerItemCompletion.item_id, func.count(PlannerItemCompletion.id))
        .filter(PlannerItemCompletion.completed_at >= start)
        .group_by(PlannerItemCompletion.item_id)
        .order_by(func.count(PlannerItemCompletion.id).desc(), PlannerItemCompletion.item_id)
        .limit(10)
        .all()
    )
    top_items_by_id = {
        item.id: item
        for item in db.query(PlannerItem)
        .filter(PlannerItem.id.in_([item_id for item_id, _ in top_counts]))
        .all()
    } if top_counts else {}

    member_counts = dict(
        db.query(PlannerItemCompletion.completed_by_id, func.count(PlannerItemCompletion.id))
        .filter(PlannerItemCompletion.completed_at >= start)
        .group_by(PlannerItemCompletion.completed_by_id)
        .order_by(func.count(PlannerItemCompletion.id).desc(), PlannerItemCompletion.completed_by_id)
        .all()
    )
    members = (
        db.query(User).filter(User.id.in_(list(member_counts))).all() if member_counts else []
    )
    member_by_id = {user.id: user for user in members}

    return PlannerMetricsResponse(
        windowDays=days,
        totalItems=db.query(func.count(PlannerItem.id)).scalar(),
        completedItems=db.query(func.count(PlannerItem.id))
        .filter(PlannerItem.status == "completed")
        .scalar(),
        totalCompletions=db.query(func.count(PlannerItemCompletion.id)).scalar(),
        completionsInWindow=len(completed_ats),
        completionsByDay=[
            PlannerDayCount(date=date, completions=count)
            for date, count in sorted(by_day.items())
        ],
        topItems=[
            TopItem(
                itemId=item_id,
                description=top_items_by_id[item_id].description,
                category=top_items_by_id[item_id].category,
                completionCount=count,
            )
            for item_id, count in top_counts
            if item_id in top_items_by_id
        ],
        completionsByMember=[
            MemberCompletion(
                userId=user_id,
                email=member_by_id[user_id].email,
                name=member_by_id[user_id].name,
                completions=count,
            )
            for user_id, count in sorted(
                member_counts.items(), key=lambda pair: (-pair[1], pair[0])
            )
            if user_id in member_by_id
        ],
    )


@router.get("/activity", response_model=ActivityListResponse)
def list_activity(
    limit: int = Query(default=50, ge=1, le=MAX_LIMIT),
    offset: int = Query(default=0, ge=0),
    action: Optional[str] = Query(default=None, max_length=40),
    _admin: User = Depends(require_platform_admin),
    db: Session = Depends(get_db),
):
    """Paginated global audit log, newest first, optionally filtered by action."""
    query = db.query(FamilyAuditLog)
    if action:
        query = query.filter(FamilyAuditLog.action == action)
    total = query.count()
    entries = (
        query.order_by(FamilyAuditLog.created_at.desc(), FamilyAuditLog.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    family_names = {
        family.id: family.name
        for family in db.query(Family).filter(Family.id.in_({e.family_id for e in entries})).all()
    } if entries else {}
    actors = {
        user.id: user
        for user in db.query(User).filter(User.id.in_({e.actor_id for e in entries})).all()
    } if entries else {}

    return ActivityListResponse(
        entries=[
            ActivityEntry(
                id=entry.id,
                familyId=entry.family_id,
                familyName=family_names.get(entry.family_id),
                actorId=entry.actor_id,
                actorEmail=actors[entry.actor_id].email if entry.actor_id in actors else None,
                actorName=actors[entry.actor_id].name if entry.actor_id in actors else None,
                appId=entry.app_id,
                action=entry.action,
                resourceId=entry.resource_id,
                createdAt=_iso(entry.created_at),
            )
            for entry in entries
        ],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/health", response_model=HealthResponse)
def get_health(
    _admin: User = Depends(require_platform_admin),
    db: Session = Depends(get_db),
):
    """Database connectivity check plus row counts for the main tables."""
    db.execute(select(1))
    return HealthResponse(
        status="ok",
        database=db.get_bind().dialect.name,
        checkedAt=_iso(_now()),
        tableCounts={
            "users": db.query(func.count(User.id)).scalar(),
            "families": db.query(func.count(Family.id)).scalar(),
            "family_memberships": db.query(func.count(FamilyMembership.id)).scalar(),
            "family_sessions": db.query(func.count(FamilySession.token_hash)).scalar(),
            "email_codes": db.query(func.count(EmailCode.id)).scalar(),
            "family_apps": db.query(func.count(FamilyApp.id)).scalar(),
            "planner_items": db.query(func.count(PlannerItem.id)).scalar(),
            "planner_item_completions": db.query(func.count(PlannerItemCompletion.id)).scalar(),
            "family_audit_logs": db.query(func.count(FamilyAuditLog.id)).scalar(),
        },
    )
