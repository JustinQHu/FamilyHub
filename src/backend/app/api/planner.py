from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import PlannerResponse, PlannerUpdate

router = APIRouter()


# TODO: Add authentication middleware to get current user and family


@router.get("/planner")
async def get_planner(
    db: Session = Depends(get_db)
):
    """
    Get the family planner state.
    TODO: Implement authentication and family lookup
    """
    return {
        "state": {
            "pendingItems": [],
            "completedItems": [],
            "updatedAt": None
        },
        "revision": None
    }


@router.put("/planner")
async def update_planner(
    planner_update: PlannerUpdate,
    db: Session = Depends(get_db)
):
    """
    Update the family planner state.
    TODO: Implement authentication, family lookup, and revision control
    """
    return {
        "state": planner_update.state,
        "revision": None
    }
