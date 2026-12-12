from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import EmailRequest, LinkToken, ErrorResponse
from app.utils.auth import create_email_verification_token, verify_email_token, create_session_token
from app.crud import get_or_create_user

router = APIRouter()


@router.post("/request-link")
async def request_verification_link(
    email_req: EmailRequest,
    db: Session = Depends(get_db)
):
    """
    Request an email verification link.
    TODO: Integrate email sending (SendGrid, AWS SES, etc.)
    """
    # Get or create user
    user = get_or_create_user(db, email_req.email)
    
    # Create verification token
    token = create_email_verification_token(email_req.email, db)
    
    # TODO: Send email with verification link
    # email_service.send_verification_email(email_req.email, token)
    
    # For now, return the token (in production, this would be sent via email)
    return {
        "message": "Verification link sent to email",
        "token": token  # TODO: Remove in production
    }


@router.post("/confirm-link")
async def confirm_verification_link(
    link: LinkToken,
    db: Session = Depends(get_db)
):
    """
    Confirm an email verification link and create a session.
    """
    email = verify_email_token(link.token, db)
    if not email:
        raise HTTPException(status_code=400, detail="Invalid or expired verification link")
    
    # Get or create user
    user = get_or_create_user(db, email)
    
    # Create session token
    session_token = create_session_token(user, None, db)
    
    # TODO: Set HTTP-only secure cookie with session_token
    # For now, return token for testing
    return {
        "authenticated": True,
        "token": session_token
    }


@router.post("/logout")
async def logout(
    db: Session = Depends(get_db)
):
    """
    Logout by clearing the session.
    TODO: Get token from cookie and clear it
    """
    return {"message": "Logged out successfully"}
