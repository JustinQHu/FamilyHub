from pydantic_settings import BaseSettings
from pydantic import field_validator
from typing import Optional, Union, List
import json


class Settings(BaseSettings):
    # App
    APP_NAME: str = "FamilyHub"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = True
    
    # Database
    DATABASE_URL: str = "sqlite:///./familyhub.db"
    AUTO_MIGRATE: bool = True
    # For PostgreSQL: postgresql://user:password@localhost:5432/familyhub
    
    # Security
    SECRET_KEY: str = "your-secret-key-change-in-production"
    BACKEND_API_KEY: str = ""
    # Platform admins (comma-separated emails). Fail-closed: when empty,
    # no user can access /api/admin/* endpoints.
    ADMIN_EMAILS: Union[List[str], str] = []
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    
    # Email Configuration
    # Provider: "sendgrid", "smtp", or "console" (console for development)
    EMAIL_PROVIDER: str = "console"
    
    # SendGrid configuration
    SENDGRID_API_KEY: Optional[str] = None
    
    # SMTP configuration (for other providers)
    SMTP_HOST: str = "localhost"
    SMTP_PORT: int = 587
    SMTP_USE_TLS: bool = True
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    
    # Email sender
    EMAILS_FROM_EMAIL: str = "noreply@familyhub.local"
    EMAILS_FROM_NAME: str = "FamilyHub"
    
    # Frontend
    FRONTEND_URL: str = "http://localhost:5173"  # Vite dev server or production URL
    
    # API - Accept as either list or string
    CORS_ORIGINS: Union[List[str], str] = ["http://localhost:5173", "http://localhost:5174", "http://localhost:8000", "http://127.0.0.1:5173", "http://127.0.0.1:5174"]
    
    # Auth
    EMAIL_VERIFICATION_EXPIRE_MINUTES: int = 15
    FAMILY_INVITATION_EXPIRE_MINUTES: int = 7 * 24 * 60  # 7 days
    
    # Deployment
    DEPLOYMENT_MODE: str = "full"  # "simple" or "full"
    
    class Config:
        env_file = ".env"
        case_sensitive = True
    
    @field_validator("ADMIN_EMAILS", mode="before")
    @classmethod
    def parse_admin_emails(cls, v):
        """Parse ADMIN_EMAILS from a comma-separated string or list."""
        if isinstance(v, str):
            return [email.strip().lower() for email in v.split(",") if email.strip()]
        if isinstance(v, list):
            return [str(email).strip().lower() for email in v if str(email).strip()]
        return v

    def get_admin_emails(self) -> List[str]:
        """Return the normalized (lowercase) platform-admin email allowlist."""
        emails = self.ADMIN_EMAILS
        if isinstance(emails, str):
            return [email.strip().lower() for email in emails.split(",") if email.strip()]
        return [str(email).strip().lower() for email in emails if str(email).strip()] if isinstance(emails, list) else []

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        """Parse CORS_ORIGINS from string or list."""
        if isinstance(v, str):
            # Try JSON parsing first
            try:
                return json.loads(v)
            except (json.JSONDecodeError, ValueError):
                # Fallback to comma-separated
                return [origin.strip() for origin in v.split(",") if origin.strip()]
        elif isinstance(v, list):
            return v
        return v
    
    def get_cors_origins(self) -> List[str]:
        """Get CORS origins as list."""
        origins = self.CORS_ORIGINS
        if isinstance(origins, str):
            try:
                return json.loads(origins)
            except (json.JSONDecodeError, ValueError):
                return [o.strip() for o in origins.split(",") if o.strip()]
        return origins if isinstance(origins, list) else []


settings = Settings()
