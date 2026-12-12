from datetime import datetime, timedelta, timezone
from typing import Optional
import hashlib
import hmac
import jwt
import secrets
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.config import settings
from app.models import EmailCode, EmailToken, FamilySession, User

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Hash a password using bcrypt."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash."""
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create a JWT access token."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


MAX_CODE_ATTEMPTS = 5


def _code_hash(email: str, code: str) -> str:
    """Keyed hash so a leaked table cannot be brute-forced without SECRET_KEY."""
    message = f"{email.lower()}:{code}".encode()
    return hmac.new(settings.SECRET_KEY.encode(), message, hashlib.sha256).hexdigest()


def create_email_code(email: str, db: Session) -> str:
    """Create a 6-digit sign-in code (invalidating earlier ones) and return it."""
    email = email.lower()
    db.query(EmailCode).filter(EmailCode.email == email, EmailCode.is_used == False).update({"is_used": True})
    code = f"{secrets.randbelow(1_000_000):06d}"
    db.add(EmailCode(
        email=email,
        code_hash=_code_hash(email, code),
        expires_at=datetime.utcnow() + timedelta(minutes=settings.EMAIL_VERIFICATION_EXPIRE_MINUTES),
    ))
    db.commit()
    return code


def get_active_email_code(email: str, db: Session) -> Optional[EmailCode]:
    """Latest unused, unexpired code that still has attempts left."""
    return db.query(EmailCode).filter(
        EmailCode.email == email.lower(),
        EmailCode.is_used == False,
        EmailCode.expires_at > datetime.utcnow(),
        EmailCode.attempts < MAX_CODE_ATTEMPTS,
    ).order_by(EmailCode.created_at.desc()).first()


def email_code_matches(record: EmailCode, email: str, code: str) -> bool:
    return hmac.compare_digest(record.code_hash, _code_hash(email, code))


def create_email_verification_token(email: str, db: Session):
    """Create an email verification token and store it in database."""
    token = secrets.token_hex(32)
    token_hash = _hash_token(token)
    
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.EMAIL_VERIFICATION_EXPIRE_MINUTES)
    
    email_token = EmailToken(
        token_hash=token_hash,
        token=token,
        email=email,
        expires_at=expires_at,
        is_used=False
    )
    db.add(email_token)
    db.commit()
    db.refresh(email_token)
    
    # Return object with token attribute for compatibility
    return email_token


def verify_email_token(token: str, db: Session) -> Optional[str]:
    """Verify an email token and return the email if valid."""
    token_hash = _hash_token(token)
    
    email_token = db.query(EmailToken).filter(
        EmailToken.token_hash == token_hash,
        EmailToken.expires_at > datetime.now(timezone.utc),
        EmailToken.is_used == False
    ).first()
    
    if email_token:
        email = email_token.email
        # Mark as used
        email_token.is_used = True
        db.commit()
        return email
    
    return None


def create_session_token(user: User, family_id: Optional[str], db: Session):
    """Create a session token and store it in database."""
    token = secrets.token_hex(32)
    token_hash = _hash_token(token)
    
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    session = FamilySession(
        token_hash=token_hash,
        token=token,
        user_id=user.id,
        active_family_id=family_id,
        expires_at=expires_at,
        is_revoked=False
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    
    # Return object with token attribute for compatibility
    return session


def verify_session_token(token: str, db: Session) -> Optional[tuple[User, Optional[str]]]:
    """Verify a session token and return the user and family_id if valid."""
    token_hash = _hash_token(token)
    
    session = db.query(FamilySession).filter(
        FamilySession.token_hash == token_hash,
        FamilySession.expires_at > datetime.now(timezone.utc),
        FamilySession.is_revoked == False
    ).first()
    
    if session:
        user = db.query(User).filter(User.id == session.user_id).first()
        if user:
            return user, session.active_family_id
    
    return None


def _hash_token(token: str) -> str:
    """Hash a token using SHA-256 (compatible with Cloudflare Workers implementation)."""
    import hashlib
    return hashlib.sha256(token.encode()).hexdigest()


def clear_session(token: str, db: Session):
    """Clear/invalidate a session token."""
    token_hash = _hash_token(token)
    session = db.query(FamilySession).filter(FamilySession.token_hash == token_hash).first()
    if session:
        db.delete(session)
        db.commit()
