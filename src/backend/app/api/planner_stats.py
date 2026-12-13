"""Statistics and completion history for one accessible planner."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.depends import get_planner_app
from app.models import FamilyApp, PlannerItem, PlannerItemCompletion, User

router = APIRouter(prefix="/planner", tags=["planner-statistics"])


@router.get("/stats/summary")
def planner_summary(app: FamilyApp = Depends(get_planner_app), db: Session = Depends(get_db)):
    items = db.query(PlannerItem).filter(PlannerItem.family_id == app.family_id, PlannerItem.app_id == app.id)
    total = items.count()
    completed = items.filter(PlannerItem.status == "completed").count()
    counts = (
        db.query(PlannerItem.id, PlannerItem.description, func.count(PlannerItemCompletion.id).label("count"))
        .join(PlannerItemCompletion, PlannerItemCompletion.item_id == PlannerItem.id)
        .filter(PlannerItem.family_id == app.family_id, PlannerItem.app_id == app.id)
        .group_by(PlannerItem.id, PlannerItem.description)
        .order_by(func.count(PlannerItemCompletion.id).desc(), PlannerItem.description, PlannerItem.id)
        .limit(10).all()
    )
    members = (
        db.query(User.id, User.name, User.email, func.count(PlannerItemCompletion.id).label("count"))
        .join(PlannerItemCompletion, PlannerItemCompletion.completed_by_id == User.id)
        .join(PlannerItem, PlannerItem.id == PlannerItemCompletion.item_id)
        .filter(PlannerItem.family_id == app.family_id, PlannerItem.app_id == app.id)
        .group_by(User.id, User.name, User.email)
        .order_by(func.count(PlannerItemCompletion.id).desc(), User.id)
        .all()
    )
    return {
        "totalItems": total,
        "completedItems": completed,
        "totalCompletions": sum(member.count for member in members),
        "popularItems": [{"id": row.id, "description": row.description, "count": row.count} for row in counts],
        "members": [{"id": row.id, "name": row.name or row.email, "count": row.count} for row in members],
    }


@router.get("/history")
def planner_history(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    app: FamilyApp = Depends(get_planner_app),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(PlannerItemCompletion, PlannerItem, User)
        .join(PlannerItem, PlannerItem.id == PlannerItemCompletion.item_id)
        .join(User, User.id == PlannerItemCompletion.completed_by_id)
        .filter(PlannerItem.family_id == app.family_id, PlannerItem.app_id == app.id)
        .order_by(PlannerItemCompletion.completed_at.desc(), PlannerItemCompletion.id.desc())
        .offset(offset).limit(limit).all()
    )
    return [{
        "id": completion.id, "itemId": item.id, "description": item.description,
        "member": user.name or user.email, "completedAt": completion.completed_at.isoformat() + "Z",
    } for completion, item, user in rows]
