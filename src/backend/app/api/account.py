"""Account management endpoints for FamilyHub."""

import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime

from app.database import get_db
from app.schemas import AccountResponse, FamilyCreate, FamilyResponse, AccountInfo, FamilyInfo
from app.models import User, FamilyMembership, FamilyInvitation
from app.crud import (
    create_family,
    get_user_families,
    get_user_family_role,
    invite_family_member,
    accept_family_invitation
)
from app.depends import get_current_user, require_family_owner
from app.utils.email import send_invitation_email

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/account")
async def get_account_info(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get current user account information and families.
    
    Returns:
        AccountResponse with authenticated user and family list
    """
    try:
        families = get_user_families(db, user.id)
        
        # Build family list with roles
        family_list = []
        for family in families:
            role = get_user_family_role(db, user.id, family.id)
            family_list.append({
                "id": family.id,
                "name": family.name,
                "role": role,
                "createdAt": family.created_at.isoformat()
            })
        
        # Get active family (most recent)
        membership = db.query(FamilyMembership).filter(
            FamilyMembership.user_id == user.id
        ).order_by(FamilyMembership.created_at.desc()).first()
        
        active_family = None
        if membership:
            active_family = {
                "id": membership.family.id,
                "name": membership.family.name,
                "role": membership.role
            }
        
        return {
            "mode": "accounts",
            "account": {
                "email": user.email,
                "name": user.name,
                "userId": user.id,
                "createdAt": user.created_at.isoformat(),
                "activeFamily": active_family,
                "families": family_list
            }
        }
    
    except Exception as e:
        logger.error(f"Error getting account info: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get account information"
        )


@router.post("/account")
async def account_action(
    action: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    **kwargs
):
    """
    Handle various account actions.
    
    Actions:
    - create-family: Create a new family (body: FamilyCreate)
    - invite-member: Invite member to active family (body: {email: str})
    - leave-family: Leave a family (query: family_id)
    """
    try:
        if action == "create-family":
            # This should be handled by POST /account/create-family for better REST design
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Use POST /account/create-family instead"
            )
        
        elif action == "invite-member":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Use POST /account/invite-member instead"
            )
        
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unknown action: {action}"
            )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in account_action: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while processing your request"
        )


@router.post("/account/create-family")
async def create_family_endpoint(
    family_data: FamilyCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create a new family and set current user as owner.
    
    Request body:
        {
            "name": "Family Name"
        }
    """
    try:
        # Validate family name
        if not family_data.name or not family_data.name.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Family name is required"
            )
        
        if len(family_data.name) > 255:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Family name must be less than 255 characters"
            )
        
        # Create family
        family = create_family(db, family_data.name.strip(), user.id)
        
        logger.info(f"User {user.id} created family {family.id}")
        
        return {
            "id": family.id,
            "name": family.name,
            "role": "owner",
            "createdAt": family.created_at.isoformat()
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating family: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create family"
        )


@router.post("/account/invite-member")
async def invite_member_endpoint(
    invite_data: dict,
    auth_data: dict = Depends(require_family_owner),
    db: Session = Depends(get_db)
):
    """
    Invite a member to the current family (owner only).
    
    Request body:
        {
            "email": "member@example.com"
        }
    """
    try:
        if "email" not in invite_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email is required"
            )
        
        email = invite_data["email"].lower().strip()
        user = auth_data["user"]
        family = auth_data["family"]
        
        # Validate email
        if "@" not in email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid email format"
            )
        
        # Check if user is already a member
        existing_membership = db.query(FamilyMembership).filter(
            FamilyMembership.family_id == family.id,
            FamilyMembership.user.has(email=email)
        ).first()
        
        if existing_membership:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User is already a member of this family"
            )
        
        # Create invitation
        invitation = invite_family_member(db, family.id, email, user.id)
        
        # Send invitation email
        await send_invitation_email(email, family.name, invitation.id)
        
        logger.info(f"User {user.id} invited {email} to family {family.id}")
        
        return {
            "invitationId": invitation.id,
            "email": email,
            "status": "pending",
            "expiresAt": invitation.expires_at.isoformat()
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error inviting member: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send invitation"
        )


@router.post("/account/join-family")
async def join_family_endpoint(
    join_data: dict,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Accept a family invitation and join the family.
    
    Request body:
        {
            "invitationId": "invitation-uuid"
        }
    """
    try:
        if "invitationId" not in join_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="invitationId is required"
            )
        
        invitation_id = join_data["invitationId"]
        
        # Accept invitation
        membership = accept_family_invitation(db, invitation_id, user.id)
        
        if not membership:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Invitation not found or has expired"
            )
        
        logger.info(f"User {user.id} joined family {membership.family_id}")
        
        return {
            "familyId": membership.family_id,
            "role": membership.role,
            "joinedAt": membership.created_at.isoformat()
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error joining family: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to join family"
        )

