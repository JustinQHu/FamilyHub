"""Family appliances endpoints for FamilyHub."""

import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.activity import record_family_event
from app.schemas import ApplianceResponse, ApplianceToggle
from app.models import Appliance, FamilyAppliance, FamilyMembership
from app.depends import get_current_user, get_current_family, require_family_owner
from datetime import datetime

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/appliances")
async def list_appliances(
    db: Session = Depends(get_db)
):
    """
    List all available appliances in the catalog.
    Public endpoint (no authentication required).
    
    Returns list of all appliances with their details and enabled_by_default setting.
    """
    try:
        appliances = db.query(Appliance).all()
        
        return [
            {
                "id": a.id,
                "name": a.name,
                "description": a.description,
                "icon": a.icon,
                "category": a.category,
                "enabledByDefault": a.enabled_by_default
            }
            for a in appliances
        ]
    
    except Exception as e:
        logger.error(f"Error listing appliances: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve appliances"
        )


@router.get("/family/appliances")
async def get_family_appliances(
    auth_data: dict = Depends(get_current_family),
    db: Session = Depends(get_db)
):
    """
    Get family's enabled appliances.
    
    Returns list of appliances and their enabled status for the current family.
    """
    try:
        family = auth_data["family"]
        
        # Get family's appliances
        family_appliances = db.query(FamilyAppliance).filter(
            FamilyAppliance.family_id == family.id
        ).all()
        
        return [
            {
                "id": fa.appliance.id,
                "name": fa.appliance.name,
                "description": fa.appliance.description,
                "icon": fa.appliance.icon,
                "category": fa.appliance.category,
                "enabled": fa.enabled
            }
            for fa in family_appliances
        ]
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting family appliances: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve family appliances"
        )


@router.post("/family/appliances/{appliance_id}/toggle")
async def toggle_appliance(
    appliance_id: str,
    toggle: ApplianceToggle,
    auth_data: dict = Depends(require_family_owner),
    db: Session = Depends(get_db)
):
    """
    Toggle an appliance enabled/disabled for the family.
    
    Path parameters:
        appliance_id: str - The appliance ID
    
    Request body:
        {
            "enabled": bool
        }
    """
    try:
        family = auth_data["family"]
        user = auth_data["membership"].user
        
        # Check if appliance exists
        appliance = db.query(Appliance).filter(
            Appliance.id == appliance_id
        ).first()
        
        if not appliance:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Appliance '{appliance_id}' not found"
            )
        
        # Get or create family appliance
        family_appliance = db.query(FamilyAppliance).filter(
            FamilyAppliance.family_id == family.id,
            FamilyAppliance.appliance_id == appliance_id
        ).first()
        
        if not family_appliance:
            # Create new entry
            family_appliance = FamilyAppliance(
                family_id=family.id,
                appliance_id=appliance_id,
                enabled=toggle.enabled,
                enabled_at=datetime.utcnow()
            )
            db.add(family_appliance)
        else:
            # Update existing entry
            family_appliance.enabled = toggle.enabled
            family_appliance.enabled_at = datetime.utcnow()
        
        record_family_event(db, family.id, user.id, "appliance.toggled", appliance_id, notification_kind="family")
        db.commit()
        db.refresh(family_appliance)
        
        logger.info(f"User {user.id} toggled appliance {appliance_id} to {toggle.enabled} in family {family.id}")
        
        return {
            "id": appliance.id,
            "name": appliance.name,
            "description": appliance.description,
            "icon": appliance.icon,
            "category": appliance.category,
            "enabled": family_appliance.enabled
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error toggling appliance: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to toggle appliance"
        )

