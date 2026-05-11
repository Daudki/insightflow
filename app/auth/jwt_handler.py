"""JWT token creation and validation with JTI blacklist checking."""
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from jose import JWTError, jwt
from app.config.settings import settings
from app.auth.security_utils import is_jti_blacklisted, is_user_blacklisted
import secrets


def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """Create a JWT access token."""
    to_encode = data.copy()
    now = datetime.utcnow()
    expire = now + (
        expires_delta or timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRES_MINUTES)
    )
    to_encode.update({
        "exp": expire,
        "iat": now,
        "type": "access",
        "jti": secrets.token_hex(16),
    })
    return jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_refresh_token(data: Dict[str, Any]) -> str:
    """Create a JWT refresh token with longer expiry."""
    to_encode = data.copy()
    now = datetime.utcnow()
    expire = now + timedelta(days=settings.JWT_REFRESH_TOKEN_EXPIRES_DAYS)
    to_encode.update({
        "exp": expire,
        "iat": now,
        "type": "refresh",
        "jti": secrets.token_hex(16),
    })
    return jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str, expected_type: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Decode and validate a JWT token. Returns payload or None.
    Checks JTI blacklist to reject revoked tokens."""
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
            options={"require": ["exp", "iat", "jti"]},
        )
        if expected_type and payload.get("type") != expected_type:
            return None

        # Check JTI blacklist for access/refresh tokens
        jti = payload.get("jti")
        if jti and is_jti_blacklisted(jti):
            return None

        # Check if user-level blacklist is active
        sub = payload.get("sub")
        if sub and expected_type in ("access", "refresh"):
            try:
                uid = int(sub)
                if is_user_blacklisted(uid):
                    return None
            except (ValueError, TypeError):
                pass

        return payload
    except JWTError:
        return None


def create_verification_token(email: str) -> str:
    """Create a token for email verification (24h expiry)."""
    to_encode = {
        "sub": email,
        "type": "verification",
        "iat": datetime.utcnow(),
        "jti": secrets.token_hex(16),
    }
    expire = datetime.utcnow() + timedelta(hours=24)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_password_reset_token(email: str) -> str:
    """Create a token for password reset (1h expiry)."""
    to_encode = {
        "sub": email,
        "type": "reset",
        "iat": datetime.utcnow(),
        "jti": secrets.token_hex(16),
    }
    expire = datetime.utcnow() + timedelta(hours=1)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)