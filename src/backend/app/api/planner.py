"""Family planner endpoints for FamilyHub."""

import json
import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.activity import record_family_event
from app.schemas import PlannerResponse, PlannerUpdate, PlannerState
from app.models import FamilyPlanner, FamilyMembership
from app.depends import get_current_user, get_current_family, require_family_owner

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/planner")
async def get_planner(
    auth_data: dict = Depends(require_family_owner),
    db: Session = Depends(get_db)
):
    """
    Get the family planner state.
    
    Returns the current planner state and revision number for conflict detection.
    """
    try:
        family = auth_data["family"]
        
        # Get or create planner for this family
        planner = db.query(FamilyPlanner).filter(
            FamilyPlanner.family_id == family.id
        ).first()
        
        if not planner:
            # Create default empty planner
            planner = FamilyPlanner(
                family_id=family.id,
                state_json=json.dumps({
                    "pendingItems": [],
                    "completedItems": []
                }),
                revision=0
            )
            db.add(planner)
            db.commit()
            db.refresh(planner)
        
        # Parse state JSON
        state = json.loads(planner.state_json)
        
        return {
            "state": state,
            "revision": planner.revision,
            "updatedAt": planner.updated_at.isoformat()
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting planner: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve planner"
        )


@router.put("/planner")
async def update_planner(
    planner_update: PlannerUpdate,
    expected_revision: int = None,
    auth_data: dict = Depends(require_family_owner),
    db: Session = Depends(get_db)
):
    """
    Update the family planner state with optimistic concurrency control.
    
    Uses revision numbers to prevent conflicts when multiple users update simultaneously.
    If the expected_revision doesn't match current revision, returns 409 Conflict.
    
    Query parameters:
        expected_revision: int - The revision number you're updating from (optional)
    
    Request body:
        {
            "state": {
                "pendingItems": [...],
                "completedItems": [...]
            }
        }
    """
    try:
        family = auth_data["family"]
        user = auth_data["membership"].user
        
        # Get current planner
        planner = db.query(FamilyPlanner).filter(
            FamilyPlanner.family_id == family.id
        ).first()
        
        if not planner:
            # Create new planner
            planner = FamilyPlanner(
                family_id=family.id,
                state_json=json.dumps(planner_update.state.dict()),
                revision=1
            )
            db.add(planner)
            record_family_event(db, family.id, user.id, "planner.legacy_updated")
            db.commit()
            db.refresh(planner)
            
            return {
                "state": planner_update.state.dict(),
                "revision": 1,
                "updatedAt": planner.updated_at.isoformat()
            }
        
        # Check revision conflict
        if expected_revision is not None and expected_revision != planner.revision:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Planner was updated by another user. Expected revision {expected_revision}, got {planner.revision}",
                headers={"X-Current-Revision": str(planner.revision)}
            )
        
        # Update planner
        planner.state_json = json.dumps(planner_update.state.dict())
        planner.revision += 1
        
        from datetime import datetime
        planner.updated_at = datetime.utcnow()
        record_family_event(db, family.id, user.id, "planner.legacy_updated")
        db.commit()
        db.refresh(planner)
        
        logger.info(f"User {user.id} updated family {family.id} planner to revision {planner.revision}")
        
        return {
            "state": planner_update.state.dict(),
            "revision": planner.revision,
            "updatedAt": planner.updated_at.isoformat()
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating planner: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update planner"
        )

