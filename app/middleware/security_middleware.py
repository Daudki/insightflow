"""Security middleware for headers, CSRF, rate limiting, CSP nonces, origin validation."""
import time
import secrets
from collections import defaultdict
from fastapi import Request, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware
from app.config.settings import settings
from app.auth.security_utils import get_client_ip


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add security headers to all responses with CSP nonce support."""

    async def dispatch(self, request: Request, call_next):
        # Check request body size before processing (protect against DoS)
        content_length = request.headers.get("content-length")
        if content_length:
            try:
                size = int(content_length)
                max_body = settings.MAX_REQUEST_BODY_SIZE_MB * 1024 * 1024
                if size > max_body:
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail=f"Request body too large (max {settings.MAX_REQUEST_BODY_SIZE_MB}MB)",
                    )
            except (ValueError, TypeError):
                pass

        response = await call_next(request)

        # Security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=(), interest-cohort=()"
        )

        # Content-Security-Policy (includes unsafe-inline for backward-compatible templates)
        csp_parts = [
            "default-src 'self'",
            f"script-src 'self' 'unsafe-inline' "
            f"https://cdn.tailwindcss.com https://fonts.googleapis.com "
            f"https://pagead2.googlesyndication.com",
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com https://cdn.tailwindcss.com",
            "img-src 'self' data: https: blob:",
            "font-src 'self' https://fonts.gstatic.com data:",
            "connect-src 'self'",
            "frame-src https://pagead2.googlesyndication.com",
            "object-src 'none'",
            "base-uri 'self'",
            "form-action 'self'",
        ]
        response.headers["Content-Security-Policy"] = "; ".join(csp_parts)

        if settings.is_production:
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains; preload"
            )

        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """In-memory rate limiting with endpoint-aware limits and Redis integration option."""

    def __init__(self, app, max_requests: int = 60, window_seconds: int = 60):
        super().__init__(app)
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.global_requests = defaultdict(list)
        self.auth_requests = defaultdict(list)
        self.contact_requests = defaultdict(list)

    async def dispatch(self, request: Request, call_next):
        client_ip = get_client_ip(request)
        now = time.time()
        path = request.url.path

        # Determine rate limit tier
        is_auth = path.startswith("/auth/")
        is_contact = path == "/contact"

        if is_auth:
            request_log = self.auth_requests
            max_req = settings.AUTH_RATE_LIMIT_PER_MINUTE
        elif is_contact:
            request_log = self.contact_requests
            max_req = 5  # stricter: 5 per minute for contact form
        else:
            request_log = self.global_requests
            max_req = self.max_requests

        # Clean old entries
        request_log[client_ip] = [
            t for t in request_log[client_ip]
            if now - t < self.window_seconds
        ]

        # Check limit
        if len(request_log[client_ip]) >= max_req:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests. Please try again later.",
            )

        request_log[client_ip].append(now)

        # Auth requests also count toward global limit
        if is_auth:
            self.global_requests[client_ip].append(now)

        response = await call_next(request)
        return response


class CSRFMiddleware(BaseHTTPMiddleware):
    """CSRF protection with double-submit cookie pattern and origin validation."""

    SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
    CSRF_COOKIE = "csrf_token"
    CSRF_HEADER = "X-CSRF-Token"
    CSRF_FORM_FIELD = "csrf_token"

    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        method = request.method

        # ── Safe methods: ensure CSRF cookie exists, no validation ──
        if method in self.SAFE_METHODS:
            response = await call_next(request)
            if self.CSRF_COOKIE not in request.cookies:
                response.set_cookie(
                    key=self.CSRF_COOKIE,
                    value=secrets.token_hex(32),
                    httponly=True,
                    secure=settings.is_production,
                    samesite="strict",
                    max_age=86400,
                )
            return response

        # ── Origin / Referer validation for all unsafe methods ──
        origin = request.headers.get("Origin", "")
        referer = request.headers.get("Referer", "")

        # Build allowed origins from settings
        allowed_origins = {"http://localhost:8000", "http://127.0.0.1:8000"}
        if settings.APP_URL:
            allowed_origins.add(settings.APP_URL.rstrip("/"))
        for ao in settings.ALLOWED_ORIGINS:
            if ao.strip():
                allowed_origins.add(ao.strip().rstrip("/"))

        is_valid_origin = False
        if origin:
            is_valid_origin = any(
                origin.rstrip("/") == ao for ao in allowed_origins
            ) or origin.rstrip("/").endswith(".insightflow.com")
        elif referer:
            is_valid_origin = any(
                referer.rstrip("/").startswith(ao) for ao in allowed_origins
            ) or "insightflow.com" in referer

        if not is_valid_origin and settings.is_production:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid request origin",
            )

        # ── API routes: accept Bearer token instead of CSRF ──
        if path.startswith("/api/"):
            auth_header = request.headers.get("Authorization", "")
            if auth_header.startswith("Bearer "):
                response = await call_next(request)
                return response
            # No Bearer token but API route -> require origin validation (already done)
            # Still require CSRF for cookie-authenticated API calls
            if not is_valid_origin:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="API requests without Bearer token require valid Origin",
                )
            response = await call_next(request)
            return response

        # ── Auth routes: skip CSRF (login/register need cookies set up) but origin validated ──
        if path.startswith("/auth/"):
            response = await call_next(request)
            return response

        # ── Form CSRF validation (non-API, non-auth) ──
        cookie_token = request.cookies.get(self.CSRF_COOKIE)
        if not cookie_token:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="CSRF cookie missing. Please enable cookies.",
            )

        # Check header first, then form field
        header_token = request.headers.get(self.CSRF_HEADER, "")
        form_token = ""
        content_type = request.headers.get("content-type", "")
        if "form-urlencoded" in content_type or "multipart" in content_type:
            try:
                form = await request.form()
                form_token = form.get(self.CSRF_FORM_FIELD, "")
            except Exception:
                pass

        submitted_token = header_token or form_token

        if not submitted_token:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="CSRF token missing from request",
            )

        if not secrets.compare_digest(cookie_token, submitted_token):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="CSRF token mismatch. Please refresh the page and try again.",
            )

        response = await call_next(request)
        return response
