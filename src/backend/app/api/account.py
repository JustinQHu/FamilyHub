"""Account management endpoints for FamilyHub."""

import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session
from datetime import datetime

from app.database import get_db
from app.activity import record_family_event
from app.schemas import AccountResponse, FamilyCreate, FamilyResponse, AccountInfo, FamilyInfo
from app.models import User, FamilyMembership, FamilyInvitation, FamilySession
from app.crud import (
    create_family,
    get_user_families,
    get_user_family_role,
    invite_family_member,
    accept_family_invitation
)
from app.depends import find_active_membership, get_current_session, get_current_user, require_family_owner
from app.utils.email import send_invitation_email

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/account")
async def get_account_info(
    user: User = Depends(get_current_user),
    session_obj: FamilySession = Depends(get_current_session),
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
        membership = find_active_membership(db, user.id, session_obj)

        active_family = None
        if membership:
            active_family = {
                "id": membership.family.id,
                "name": membership.family.name,
                "role": membership.role
            }
        
        pending = db.query(FamilyInvitation).filter(
            func.lower(FamilyInvitation.email) == user.email.lower(),
            FamilyInvitation.status == "pending",
            FamilyInvitation.expires_at > datetime.utcnow()
        ).order_by(FamilyInvitation.created_at.desc()).all()
        joined = {f["id"] for f in family_list}
        invitations = [
            {"id": inv.id, "familyName": inv.family.name, "invitedBy": inv.invited_by.name or inv.invited_by.email}
            for inv in pending if inv.family_id not in joined
        ]

        return {
            "mode": "accounts",
            "account": {
                "email": user.email,
                "name": user.name,
                "userId": user.id,
                "createdAt": user.created_at.isoformat(),
                "activeFamily": active_family,
                "families": family_list,
                "invitations": invitations
            }
        }
    
    except Exception as e:
        logger.error(f"Error getting account info: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get account information"
        )


@router.post("/account/switch-family")
async def switch_family_endpoint(
    data: dict,
    user: User = Depends(get_current_user),
    session_obj: FamilySession = Depends(get_current_session),
    db: Session = Depends(get_db)
):
    """Make another family the active one for this session (body: {"familyId": str})."""
    family_id = data.get("familyId")
    membership = db.query(FamilyMembership).filter(
        FamilyMembership.user_id == user.id,
        FamilyMembership.family_id == family_id
    ).first() if isinstance(family_id, str) else None
    if not membership:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Family not found")

    session_obj.active_family_id = membership.family_id
    db.commit()
    return {"id": membership.family.id, "name": membership.family.name, "role": membership.role}


@router.post("/account/create-family")
async def create_family_endpoint(
    family_data: FamilyCreate,
    user: User = Depends(get_current_user),
    session_obj: FamilySession = Depends(get_current_session),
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
        family = create_family(db, family_data.name.strip(), user.id, commit=False)
        session_obj.active_family_id = family.id
        record_family_event(db, family.id, user.id, "family.created", family.id)
        db.commit()
        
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
        invitation = invite_family_member(db, family.id, email, user.id, commit=False)
        record_family_event(db, family.id, user.id, "member.invited", invitation.id, notification_kind="family")
        db.commit()
        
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
    session_obj: FamilySession = Depends(get_current_session),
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
        membership = accept_family_invitation(db, invitation_id, user.id, commit=False)
        
        if not membership:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Invitation not found or has expired"
            )
        
        session_obj.active_family_id = membership.family_id
        record_family_event(db, membership.family_id, user.id, "member.joined", membership.id, notification_kind="family")
        db.commit()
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

