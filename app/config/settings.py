"""
Application configuration management.
Loads settings from environment variables with sensible defaults.
"""
import os
from dotenv import load_dotenv

load_dotenv()


class SettingsError(Exception):
    pass


class Settings:
    """Central configuration class for the entire application."""

    # Application
    APP_NAME: str = os.getenv("APP_NAME", "InsightFlow")
    APP_ENV: str = os.getenv("APP_ENV", "development")
    APP_URL: str = os.getenv("APP_URL", "http://localhost:8000")
    SECRET_KEY: str = os.getenv("SECRET_KEY", "")
    DEBUG: bool = os.getenv("DEBUG", "False").lower() == "true"

    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./blog.db")

    # Redis
    REDIS_URL: str = os.getenv("REDIS_URL", "")
    CACHE_ENABLED: bool = bool(os.getenv("REDIS_URL", ""))

    # JWT Authentication
    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", "")
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    JWT_ACCESS_TOKEN_EXPIRES_MINUTES: int = int(
        os.getenv("JWT_ACCESS_TOKEN_EXPIRES_MINUTES", "30")
    )
    JWT_REFRESH_TOKEN_EXPIRES_DAYS: int = int(
        os.getenv("JWT_REFRESH_TOKEN_EXPIRES_DAYS", "7")
    )

    # Session
    SESSION_SECRET_KEY: str = os.getenv("SESSION_SECRET_KEY", "")
    SESSION_MAX_AGE: int = int(os.getenv("SESSION_MAX_AGE", "86400"))
    REMEMBER_ME_MAX_AGE: int = int(os.getenv("REMEMBER_ME_MAX_AGE", "604800"))

    # Email
    SMTP_HOST: str = os.getenv("SMTP_HOST", "smtp.gmail.com")
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER: str = os.getenv("SMTP_USER", "")
    SMTP_PASSWORD: str = os.getenv("SMTP_PASSWORD", "")
    EMAIL_FROM: str = os.getenv("EMAIL_FROM", "noreply@insightflow.com")

    # Uploads
    UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", "uploads")
    MAX_UPLOAD_SIZE_MB: int = int(os.getenv("MAX_UPLOAD_SIZE_MB", "5"))

    # Admin defaults
    ADMIN_EMAIL: str = os.getenv("ADMIN_EMAIL", "admin@insightflow.com")
    ADMIN_PASSWORD: str = os.getenv("ADMIN_PASSWORD", "")

    # AdSense
    ADSENSE_CLIENT_ID: str = os.getenv("ADSENSE_CLIENT_ID", "")

    # Analytics
    GOOGLE_ANALYTICS_ID: str = os.getenv("GOOGLE_ANALYTICS_ID", "")

    # Pagination
    POSTS_PER_PAGE: int = 9
    ADMIN_POSTS_PER_PAGE: int = 20

    # Rate limiting
    RATE_LIMIT_PER_MINUTE: int = 60
    AUTH_RATE_LIMIT_PER_MINUTE: int = 10
    CONTACT_RATE_LIMIT_PER_MINUTE: int = 5

    # Security
    MAX_REQUEST_BODY_SIZE_MB: int = int(os.getenv("MAX_REQUEST_BODY_SIZE_MB", "5"))
    PASSWORD_MIN_LENGTH: int = int(os.getenv("PASSWORD_MIN_LENGTH", "8"))
    ACCOUNT_LOCKOUT_THRESHOLD: int = int(os.getenv("ACCOUNT_LOCKOUT_THRESHOLD", "5"))
    ACCOUNT_LOCKOUT_MINUTES: int = int(os.getenv("ACCOUNT_LOCKOUT_MINUTES", "15"))
    ALLOWED_ORIGINS: list = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "").split(",") if o.strip()]



    @property
    def is_production(self) -> bool:
        return self.APP_ENV == "production"

    @property
    def is_development(self) -> bool:
        return self.APP_ENV == "development"

    def validate_production_settings(self):
        if not self.is_production:
            return
        errors = []
        if not self.SECRET_KEY or len(self.SECRET_KEY) < 32:
            errors.append("SECRET_KEY must be at least 32 characters in production")
        if not self.JWT_SECRET_KEY or len(self.JWT_SECRET_KEY) < 32:
            errors.append("JWT_SECRET_KEY must be at least 32 characters in production")
        if not self.SESSION_SECRET_KEY or len(self.SESSION_SECRET_KEY) < 32:
            errors.append("SESSION_SECRET_KEY must be at least 32 characters in production")
        if self.DEBUG:
            errors.append("DEBUG must be False in production")
        if not self.ADMIN_PASSWORD or len(self.ADMIN_PASSWORD) < 12:
            errors.append("ADMIN_PASSWORD must be at least 12 characters in production")
        if errors:
            raise SettingsError(
                "Production configuration validation failed:\n" + "\n".join(f"  - {e}" for e in errors)
            )


settings = Settings()