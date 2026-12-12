from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import ApplianceResponse, ApplianceToggle

router = APIRouter()


# TODO: Add authentication middleware for family-specific endpoints


@router.get("/appliances")
async def list_appliances(
    db: Session = Depends(get_db)
):
    """
    List all available appliances in the catalog.
    Public endpoint (no authentication required).
    """
    # TODO: Query appliances from database
    return []


@router.get("/family/appliances")
async def get_family_appliances(
    db: Session = Depends(get_db)
):
    """
    Get family's enabled appliances.
    Requires authentication.
    """
    # TODO: Implement authentication, get family, return family's appliances
    return []


@router.get("/family/appliances/{appliance_id}/enabled")
async def check_appliance_status(
    appliance_id: str,
    db: Session = Depends(get_db)
):
    """
    Check if a specific appliance is enabled for the family.
    """
    # TODO: Implement authentication, check status
    return {"appliance_id": appliance_id, "enabled": False}


@router.post("/family/appliances/{appliance_id}/toggle")
async def toggle_appliance(
    appliance_id: str,
    toggle: ApplianceToggle,
    db: Session = Depends(get_db)
):
    """
    Toggle an appliance enabled/disabled for the family.
    """
    # TODO: Implement authentication, toggle appliance
    return {
        "appliance_id": appliance_id,
        "enabled": toggle.enabled
    }
