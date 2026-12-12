from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import AccountResponse, FamilyCreate, FamilyResponse
from app.crud import get_user_families

router = APIRouter()


# TODO: Add authentication middleware to get current user from session/JWT


@router.get("/account")
async def get_account_info(
    db: Session = Depends(get_db)
):
    """
    Get current user account information and active family.
    Returns mode='accounts' for new multi-tenant architecture.
    TODO: Implement authentication to get current user from session/JWT
    """
    # For local dev: return unauthenticated state so HomePage loads
    return {
        "mode": "accounts",
        "account": None
    }


@router.post("/account")
async def account_action(
    action: str,
    db: Session = Depends(get_db)
):
    """
    Handle various account actions:
    - request-verification-link: Request email verification
    - verify-email: Verify email token
    - create-family: Create a new family
    - request-invitation: Request family invitation
    - accept-invitation: Accept family invitation
    - logout: Logout user
    
    TODO: Implement specific actions
    """
    return {"error": f"Action '{action}' not yet implemented"}
