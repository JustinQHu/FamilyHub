"""Authentication endpoints for FamilyHub."""

import logging
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.schemas import EmailRequest, LoginRequest, VerifyCodeRequest, RegisterRequest
from app.models import User, FamilySession
from app.utils.auth import (
    create_email_code,
    create_session_token,
    email_code_matches,
    get_active_email_code,
    hash_password,
    verify_password,
)
from app.utils.email import send_verification_code_email
from app.utils.rate_limit import limiter, RATE_LIMITS
from app.crud import create_user

logger = logging.getLogger(__name__)

router = APIRouter()

# Verified against when the email is unknown so response time doesn't reveal accounts
_DUMMY_HASH = hash_password("not-a-real-password")


def _set_session_cookie(response: Response, user: User, db: Session) -> None:
    session = create_session_token(user, None, db)
    response.set_cookie(
        key="session_token",
        value=session.token,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        httponly=True,
        secure=not settings.DEBUG,  # HTTPS only in production
        samesite="lax",
        path="/"
    )


def _check_code(email: str, code: str, db: Session):
    """Return the matching code record; count a failed attempt otherwise."""
    record = get_active_email_code(email, db)
    if not record:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Verification code expired or too many attempts. Request a new code."
        )
    if not email_code_matches(record, email, code):
        record.attempts += 1
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect verification code.")
    return record


@router.post("/register/start")
@limiter.limit(RATE_LIMITS["auth_start"])
async def register_start(request: Request, email_req: EmailRequest, db: Session = Depends(get_db)):
    """Registration step 1: email a verification code to a not-yet-registered address."""
    email = email_req.email.lower().strip()
    user = db.query(User).filter(User.email == email).first()
    if user and user.password_hash:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists. Please log in."
        )

    code = create_email_code(email, db)
    if not await send_verification_code_email(email, code):
        logger.error("Failed to send verification code to %s", email)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not send the verification code. Please try again later."
        )
    return {"email": email, "expires_in": settings.EMAIL_VERIFICATION_EXPIRE_MINUTES * 60}


@router.post("/register/verify")
@limiter.limit(RATE_LIMITS["auth_complete"])
async def register_verify(request: Request, body: VerifyCodeRequest, db: Session = Depends(get_db)):
    """Registration step 2: check the emailed code (not consumed until the profile is submitted)."""
    _check_code(body.email.lower().strip(), body.code, db)
    return {"verified": True}


@router.post("/register")
@limiter.limit(RATE_LIMITS["auth_complete"])
async def register(request: Request, body: RegisterRequest, response: Response, db: Session = Depends(get_db)):
    """Registration step 3: with a valid code, save name + password, create the account, and sign in."""
    email = body.email.lower().strip()
    record = _check_code(email, body.code, db)

    user = db.query(User).filter(User.email == email).first()
    if user and user.password_hash:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists. Please log in."
        )

    record.is_used = True
    password_hash = hash_password(body.password)
    if user:
        user.name = body.name.strip()
        user.password_hash = password_hash
        db.commit()
    else:
        user = create_user(db, email, password_hash, body.name.strip())

    _set_session_cookie(response, user, db)
    logger.info("User %s registered", user.id)
    return {"authenticated": True, "email": user.email, "name": user.name, "user_id": user.id}


@router.post("/login")
@limiter.limit(RATE_LIMITS["auth_complete"])
async def login(request: Request, body: LoginRequest, response: Response, db: Session = Depends(get_db)):
    """Existing users sign in with email and password."""
    email = body.email.lower().strip()
    user = db.query(User).filter(User.email == email).first()
    valid = verify_password(body.password, user.password_hash if user and user.password_hash else _DUMMY_HASH)
    if not (user and user.password_hash and valid):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect email or password.")

    _set_session_cookie(response, user, db)
    return {"authenticated": True, "email": user.email, "name": user.name, "user_id": user.id}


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
