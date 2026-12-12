from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # App
    APP_NAME: str = "FamilyHub"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = True
    
    # Database
    DATABASE_URL: str = "sqlite:///./familyhub.db"
    # For PostgreSQL: postgresql://user:password@localhost:5432/familyhub
    
    # Security
    SECRET_KEY: str = "your-secret-key-change-in-production"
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
    
    # API
    CORS_ORIGINS: list = ["http://localhost:5173", "http://localhost:8000", "http://127.0.0.1:5173"]
    
    # Auth
    EMAIL_VERIFICATION_EXPIRE_MINUTES: int = 15
    FAMILY_INVITATION_EXPIRE_MINUTES: int = 7 * 24 * 60  # 7 days
    
    # Deployment
    DEPLOYMENT_MODE: str = "full"  # "simple" or "full"
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
