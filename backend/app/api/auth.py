"""Authentication endpoints for FamilyHub."""

import logging
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.schemas import EmailRequest, LinkToken, ErrorResponse
from app.models import User, EmailToken, FamilySession
from app.utils.auth import (
    create_email_verification_token, 
    verify_email_token, 
    create_session_token,
    hash_password,
    verify_password,
)
from app.utils.email import send_verification_email
from app.utils.rate_limit import limiter, RATE_LIMITS
from app.crud import get_or_create_user

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/request-link")
@limiter.limit(RATE_LIMITS["auth_request_link"])
async def request_verification_link(
    request: Request,
    email_req: EmailRequest,
    db: Session = Depends(get_db)
):
    """
    Request an email verification link.
    
    Sends a verification link to the provided email address.
    The link is valid for EMAIL_VERIFICATION_EXPIRE_MINUTES (default 15 minutes).
    
    Rate limited to 1 request per minute per IP address.
    """
    try:
        # Validate email format
        if not email_req.email or "@" not in email_req.email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid email format"
            )
        
        email_lower = email_req.email.lower().strip()
        
        # Check if user already exists (for future "already registered" message)
        existing_user = db.query(User).filter(User.email == email_lower).first()
        
        # Create verification token
        token_obj = create_email_verification_token(email_lower, db)
        
        # Generate verification link
        verification_link = f"{settings.FRONTEND_URL}/auth/verify?token={token_obj.token}"
        
        # Send verification email
        email_sent = await send_verification_email(email_lower, verification_link)
        
        if not email_sent:
            logger.error(f"Failed to send verification email to {email_lower}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to send verification email. Please try again later."
            )
        
        logger.info(f"Verification email sent to {email_lower}")
        
        return {
            "message": "Verification link sent to email",
            "email": email_lower,
            "expires_in": settings.EMAIL_VERIFICATION_EXPIRE_MINUTES * 60  # seconds
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in request_verification_link: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while processing your request"
        )


@router.post("/confirm-link")
@limiter.limit(RATE_LIMITS["auth_confirm_link"])
async def confirm_verification_link(
    request: Request,
    link: LinkToken,
    response: Response,
    db: Session = Depends(get_db)
):
    """
    Confirm an email verification link and create a session.
    
    Validates the token, creates or updates the user account,
    and sets an HTTP-only secure session cookie.
    
    Rate limited to 5 attempts per minute per IP address.
    """
    try:
        # Verify token and get email
        email = verify_email_token(link.token, db)
        
        if not email:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired verification link"
            )
        
        email_lower = email.lower().strip()
        
        # Get or create user
        user = get_or_create_user(db, email_lower)
        
        # Create session token
        session_token = create_session_token(user, None, db)
        
        # Set HTTP-only secure cookie
        response.set_cookie(
            key="session_token",
            value=session_token.token,
            max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            httponly=True,
            secure=not settings.DEBUG,  # HTTPS only in production
            samesite="lax",
            path="/"
        )
        
        logger.info(f"User {email_lower} authenticated successfully")
        
        return {
            "message": "Email verified and session created",
            "user_id": user.id,
            "email": user.email,
            "authenticated": True
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in confirm_verification_link: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while confirming your email"
        )


@router.post("/logout")
@limiter.limit(RATE_LIMITS["auth_logout"])
async def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db)
):
    """
    Logout by clearing the session cookie and marking token as revoked.
    
    Rate limited to 10 times per minute per IP address.
    """
    try:
        # Get session token from cookie
        session_token = request.cookies.get("session_token")
        
        if session_token:
            # Mark token as revoked in database
            session_obj = db.query(FamilySession).filter(
                FamilySession.token == session_token
            ).first()
            
            if session_obj:
                session_obj.is_revoked = True
                db.commit()
        
        # Clear the cookie
        response.delete_cookie(
            key="session_token",
            path="/",
            secure=not settings.DEBUG,
            httponly=True,
            samesite="lax"
        )
        
        logger.info("User logged out successfully")
        
        return {
            "message": "Logged out successfully",
            "authenticated": False
        }
    
    except Exception as e:
        logger.error(f"Error in logout: {str(e)}")
        # Still clear the cookie even if DB operations fail
        response.delete_cookie(
            key="session_token",
            path="/",
            secure=not settings.DEBUG,
            httponly=True,
            samesite="lax"
        )
        return {
            "message": "Logged out",
            "authenticated": False
        }


@router.get("/me")
async def get_current_user(
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Get current authenticated user info.
    
    Returns user data if valid session token is present,
    otherwise returns 401 Unauthorized.
    """
    try:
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
        
        return {
            "user_id": user.id,
            "email": user.email,
            "created_at": user.created_at.isoformat(),
            "authenticated": True
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in get_current_user: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication error"
        )
