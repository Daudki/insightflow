"""Security utilities: JTI blacklisting, account lockout, CSP nonces, file validation."""
import secrets
import struct
from datetime import datetime, timedelta
from collections import defaultdict
from typing import Optional, Set
from app.flask_compat import Request


# ─── JTI Blacklisting (in-memory cache + DB-backed) ─────────────────────

_jti_blacklist: Set[str] = set()
_jti_expiry: dict = {}  # jti -> expiry timestamp


def blacklist_jti(jti: str, expires_at: Optional[datetime] = None, db=None):
    """Add a JWT ID to the blacklist.
    If db is provided, persists to database for survival across restarts."""
    _jti_blacklist.add(jti)
    if expires_at:
        _jti_expiry[jti] = expires_at.timestamp()
    if db:
        from app.models.system import TokenBlacklist
        existing = db.query(TokenBlacklist).filter(TokenBlacklist.jti == jti).first()
        if not existing:
            entry = TokenBlacklist(
                jti=jti,
                token_type="access",
                expires_at=expires_at or (datetime.utcnow() + timedelta(days=7)),
            )
            db.add(entry)
            db.commit()


def is_jti_blacklisted(jti: str, db=None) -> bool:
    """Check if a JWT ID has been blacklisted. Checks in-memory first, then DB."""
    if jti in _jti_blacklist:
        expiry = _jti_expiry.get(jti)
        if expiry and datetime.utcnow().timestamp() > expiry:
            _jti_blacklist.discard(jti)
            _jti_expiry.pop(jti, None)
            return False
        return True
    if db:
        from app.models.system import TokenBlacklist
        from sqlalchemy import and_
        entry = db.query(TokenBlacklist).filter(
            and_(
                TokenBlacklist.jti == jti,
                TokenBlacklist.expires_at > datetime.utcnow(),
            )
        ).first()
        if entry:
            _jti_blacklist.add(jti)
            _jti_expiry[jti] = entry.expires_at.timestamp()
            return True
    return False


def blacklist_user_tokens(user_id: int):
    """Add a marker so user's tokens are rejected.
    Uses 'user:{id}' as sentinel cleared on next valid login."""
    _jti_blacklist.add(f"user_blacklisted:{user_id}_tokens")


def is_user_blacklisted(user_id: int) -> bool:
    return f"user_blacklisted:{user_id}_tokens" in _jti_blacklist


def clear_user_blacklist(user_id: int):
    _jti_blacklist.discard(f"user_blacklisted:{user_id}_tokens")


def load_persisted_blacklist(db):
    """Load persisted blacklisted JTIs into memory on startup."""
    from app.models.system import TokenBlacklist
    now = datetime.utcnow()
    entries = db.query(TokenBlacklist).filter(
        TokenBlacklist.expires_at > now
    ).all()
    for entry in entries:
        _jti_blacklist.add(entry.jti)
        _jti_expiry[entry.jti] = entry.expires_at.timestamp()


# ─── Account Lockout (in-memory + DB-backed) ────────────────────────────

_login_attempts: dict = {}  # email -> [timestamps]


def record_failed_login(email: str, db=None, ip_address: str = ""):
    """Record a failed login attempt in memory and optionally in DB."""
    now = datetime.utcnow()
    if email not in _login_attempts:
        _login_attempts[email] = []
    _login_attempts[email] = [
        t for t in _login_attempts[email]
        if (now - t).total_seconds() < 900  # 15 min window
    ]
    _login_attempts[email].append(now)
    if db:
        from app.models.system import LoginAttempt
        attempt = LoginAttempt(email=email, ip_address=ip_address, was_successful=False)
        db.add(attempt)
        db.commit()


def is_account_locked(email: str, max_attempts: int = 5, db=None) -> bool:
    """Check if account should be locked due to too many failed attempts."""
    now = datetime.utcnow()
    attempts = _login_attempts.get(email, [])
    attempts = [t for t in attempts if (now - t).total_seconds() < 900]
    _login_attempts[email] = attempts
    mem_locked = len(attempts) >= max_attempts
    if mem_locked:
        return True
    if db:
        from app.models.system import LoginAttempt
        cutoff = now - timedelta(minutes=15)
        db_attempts = db.query(LoginAttempt).filter(
            LoginAttempt.email == email,
            LoginAttempt.was_successful == False,
            LoginAttempt.attempted_at > cutoff,
        ).count()
        if db_attempts >= max_attempts:
            return True
    return False


def reset_login_attempts(email: str):
    """Clear failed login attempts on successful login."""
    _login_attempts.pop(email, None)


def get_failed_login_count(email: str) -> int:
    """Get number of failed login attempts in the last 15 minutes."""
    now = datetime.utcnow()
    attempts = _login_attempts.get(email, [])
    return len([t for t in attempts if (now - t).total_seconds() < 900])


# ─── CSP Nonce ────────────────────────────────────────────────────────────

_nonce_cache: dict = {}


def generate_nonce() -> str:
    """Generate a cryptographically random nonce for CSP."""
    return secrets.token_hex(16)


def get_csp_nonce(request: Request) -> str:
    """Get or create a CSP nonce for the current request."""
    req_id = id(request)
    if req_id not in _nonce_cache:
        _nonce_cache[req_id] = generate_nonce()
    return _nonce_cache[req_id]


def clear_nonce(request: Request):
    """Clean up nonce after request."""
    _nonce_cache.pop(id(request), None)


# ─── File Upload Security ─────────────────────────────────────────────────

ALLOWED_EXTENSIONS = frozenset({
    '.jpg', '.jpeg', '.png', '.gif', '.webp', '.svg', '.ico',
    '.pdf', '.doc', '.docx', '.mp4', '.webm', '.ogg',
})

ALLOWED_MIME_TYPES = frozenset({
    'image/jpeg', 'image/png', 'image/gif', 'image/webp',
    'image/svg+xml', 'image/x-icon',
    'application/pdf',
    'application/msword',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'video/mp4', 'video/webm', 'video/ogg',
})

MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024  # 10MB

SVG_DANGEROUS_PATTERNS = [
    b'<script', b'onload', b'onclick', b'onerror', b'onmouseover',
    b'onfocus', b'onblur', b'onchange', b'onsubmit', b'onreset',
    b'javascript:', b'<foreignObject', b'<foreignobject',
]


def validate_file_extension(filename: str) -> bool:
    ext = '.' + filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''
    return ext in ALLOWED_EXTENSIONS


def validate_file_magic(content: bytes, filename: str) -> bool:
    """Validate file content by magic bytes (MIME type detection)."""
    ext = '.' + filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''

    magic_map = {
        b'\xff\xd8\xff': ('image/jpeg', ['.jpg', '.jpeg']),
        b'\x89PNG\r\n\x1a\n': ('image/png', ['.png']),
        b'GIF87a': ('image/gif', ['.gif']),
        b'GIF89a': ('image/gif', ['.gif']),
        b'RIFF': ('image/webp', ['.webp']),
        b'\x89\x50\x4e\x47': ('image/png', ['.png']),
        b'%PDF': ('application/pdf', ['.pdf']),
    }

    for magic, (mime, exts) in magic_map.items():
        if content[:len(magic)] == magic:
            if ext in exts:
                return True
            return False

    if ext == '.svg':
        text_start = content[:200].decode('utf-8', errors='ignore').strip().lower()
        if text_start.startswith('<?xml') or text_start.startswith('<svg'):
            for pattern in SVG_DANGEROUS_PATTERNS:
                if pattern in content.lower():
                    return False
            return True

    return ext in ALLOWED_EXTENSIONS


def validate_uploaded_file(content: bytes, filename: str, content_type: str = "") -> tuple:
    """Validate uploaded file. Returns (is_valid: bool, error_message: str)."""
    if not filename or not filename.strip():
        return False, "Filename is required"

    if len(content) == 0:
        return False, "File is empty"

    if len(content) > MAX_FILE_SIZE_BYTES:
        return False, f"File exceeds maximum size of {MAX_FILE_SIZE_BYTES // (1024*1024)}MB"

    if not validate_file_extension(filename):
        return False, "File type not allowed"

    if not validate_file_magic(content, filename):
        return False, "File content does not match its extension"

    return True, ""


# ─── Rate Limiting Helpers ────────────────────────────────────────────────

_ip_rate_limits: dict = {}


def check_rate_limit(
    ip: str,
    path_prefix: str,
    max_requests: int,
    window_seconds: int = 60,
) -> bool:
    """Check if IP is within rate limit. Returns True if allowed."""
    now = datetime.utcnow().timestamp()
    key = f"{ip}:{path_prefix}"
    timestamps = _ip_rate_limits.get(key, [])
    timestamps = [t for t in timestamps if now - t < window_seconds]
    if len(timestamps) >= max_requests:
        return False
    timestamps.append(now)
    _ip_rate_limits[key] = timestamps
    return True


def get_client_ip(request: Request) -> str:
    """Extract client IP from request, respecting proxies."""
    forwarded = request.headers.get("X-Forwarded-For", "")
    if forwarded:
        return forwarded.split(",")[0].strip()

    client = getattr(request, "client", None)
    if client is not None:
        return getattr(client, "host", None) or "unknown"

    remote_addr = getattr(request, "remote_addr", None)
    if remote_addr:
        return remote_addr

    flask_request = getattr(request, "_flask_request", None)
    if flask_request is not None:
        return getattr(flask_request, "remote_addr", "unknown")

    return "unknown"


# ─── Sanitization Helpers ─────────────────────────────────────────────────

def sanitize_filename(filename: str) -> str:
    """Remove path traversal and dangerous characters from filenames."""
    import os
    filename = os.path.basename(filename)
    filename = filename.replace('\x00', '')
    if len(filename) > 255:
        name, ext = os.path.splitext(filename)
        filename = name[:250] + ext[:5]
    return filename
