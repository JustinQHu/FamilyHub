"""Dependency functions for FastAPI endpoints."""

from datetime import datetime
from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, FamilySession, FamilyMembership


async def get_current_user(
    request: Request,
    db: Session = Depends(get_db)
) -> User:
    """
    Extract and validate the current authenticated user from session cookie.
    
    Raises:
        HTTPException: 401 if not authenticated or session invalid/expired
    """
    session_token = request.cookies.get("session_token")
    
    if not session_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated"
        )
    
    # Look up session in database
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
    
    user = db.query(User).filter(User.id == session_obj.user_id).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )
    
    return user


async def get_current_family(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> dict:
    """
    Get the current user's active family.
    
    Returns the user's most recently active family, or raises 404 if no families.
    """
    membership = db.query(FamilyMembership).filter(
        FamilyMembership.user_id == user.id
    ).order_by(FamilyMembership.created_at.desc()).first()
    
    if not membership:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User has no families"
        )
    
    return {
        "family": membership.family,
        "membership": membership
    }


async def require_family_owner(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> dict:
    """
    Ensure current user is an owner of their active family.
    
    Raises HTTPException 403 if user is not an owner.
    """
    membership = db.query(FamilyMembership).filter(
        FamilyMembership.user_id == user.id,
        FamilyMembership.role == "owner"
    ).order_by(FamilyMembership.created_at.desc()).first()
    
    if not membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User is not a family owner"
        )
    
    return {
        "user": user,
        "family": membership.family,
        "membership": membership
    }
