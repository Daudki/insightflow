"""Input validation utilities."""
import re
from typing import Optional
from app.config.settings import settings


def validate_email(email: str) -> bool:
    """Basic email format validation."""
    pattern = r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"
    return bool(re.match(pattern, email))


def validate_password(password: str) -> Optional[str]:
    """
    Validate password strength.
    Returns None if valid, error message if invalid.
    """
    min_len = settings.PASSWORD_MIN_LENGTH
    if len(password) < min_len:
        return f"Password must be at least {min_len} characters long"
    if not re.search(r"[A-Z]", password):
        return "Password must contain at least one uppercase letter"
    if not re.search(r"[a-z]", password):
        return "Password must contain at least one lowercase letter"
    if not re.search(r"\d", password):
        return "Password must contain at least one digit"
    if not re.search(r"[!@#$%^&*(),.?\":{}|<>_\-+=\[\]\\;'/`~]", password):
        return "Password must contain at least one special character"
    return None


def validate_username(username: str) -> Optional[str]:
    """Validate username format."""
    if len(username) < 3:
        return "Username must be at least 3 characters long"
    if len(username) > 50:
        return "Username must be 50 characters or less"
    if not re.match(r"^[a-zA-Z0-9_-]+$", username):
        return "Username can only contain letters, numbers, underscores, and hyphens"
    return None


def sanitize_html(html_content: str) -> str:
    """Basic HTML sanitization to prevent XSS."""
    import bleach
    allowed_tags = [
        "p", "br", "strong", "em", "u", "h1", "h2", "h3", "h4", "h5", "h6",
        "ul", "ol", "li", "a", "img", "blockquote", "pre", "code",
        "table", "thead", "tbody", "tr", "th", "td", "span", "div",
    ]
    allowed_attrs = {
        "*": ["class", "id"],
        "a": ["href", "title", "target"],
        "img": ["src", "alt", "title", "width", "height"],
        "code": ["class"],
        "pre": ["class"],
    }
    return bleach.clean(html_content, tags=allowed_tags, attributes=allowed_attrs)