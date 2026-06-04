"""Security middleware for headers, CSRF, rate limiting, CSP nonces, origin validation."""
import time
import secrets
from collections import defaultdict
from flask import abort, request
from app.config.settings import settings
from app.auth.security_utils import get_client_ip

_rate_limits = defaultdict(list)
_auth_requests = defaultdict(list)
_contact_requests = defaultdict(list)


def init_security(app):
    @app.before_request
    def enforce_security():
        content_length = request.headers.get("content-length")
        if content_length:
            try:
                size = int(content_length)
                max_body = settings.MAX_REQUEST_BODY_SIZE_MB * 1024 * 1024
                if size > max_body:
                    abort(413)
            except (ValueError, TypeError):
                pass

        client_ip = get_client_ip(request)
        now = time.time()
        path = request.path

        is_auth = path.startswith("/auth/")
        is_contact = path == "/contact"

        if is_auth:
            request_log = _auth_requests
            max_req = settings.AUTH_RATE_LIMIT_PER_MINUTE
        elif is_contact:
            request_log = _contact_requests
            max_req = 5
        else:
            request_log = _rate_limits
            max_req = settings.RATE_LIMIT_PER_MINUTE

        request_log[client_ip] = [t for t in request_log[client_ip] if now - t < 60]
        if len(request_log[client_ip]) >= max_req:
            abort(429)

        request_log[client_ip].append(now)
        if is_auth:
            _rate_limits[client_ip].append(now)

        if request.method in {"GET", "HEAD", "OPTIONS"}:
            return None

        origin = request.headers.get("Origin", "")
        referer = request.headers.get("Referer", "")
        allowed_origins = {"http://localhost:8000", "http://127.0.0.1:8000"}
        if settings.APP_URL:
            allowed_origins.add(settings.APP_URL.rstrip("/"))
        for ao in settings.ALLOWED_ORIGINS:
            if ao.strip():
                allowed_origins.add(ao.strip().rstrip("/"))

        is_valid_origin = False
        if origin:
            is_valid_origin = any(origin.rstrip("/") == ao for ao in allowed_origins) or origin.rstrip("/").endswith(".insightflow.com")
        elif referer:
            is_valid_origin = any(referer.rstrip("/").startswith(ao) for ao in allowed_origins) or "insightflow.com" in referer

        if not is_valid_origin and settings.is_production:
            abort(403)

        if path.startswith("/api/"):
            auth_header = request.headers.get("Authorization", "")
            if auth_header.startswith("Bearer "):
                return None
            if not is_valid_origin:
                abort(403)
            return None

        if path.startswith("/auth/"):
            return None

        cookie_token = request.cookies.get("csrf_token")
        if not cookie_token:
            abort(403)

        header_token = request.headers.get("X-CSRF-Token", "")
        form_token = ""
        content_type = request.headers.get("content-type", "")
        if "form-urlencoded" in content_type or "multipart" in content_type:
            try:
                form_token = request.form.get("csrf_token", "")
            except Exception:
                pass

        submitted_token = header_token or form_token
        if not submitted_token:
            abort(403)
        if not secrets.compare_digest(cookie_token, submitted_token):
            abort(403)

        return None

    @app.after_request
    def add_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=(), interest-cohort=()"
        response.headers["Content-Security-Policy"] = "; ".join([
            "default-src 'self'",
            "script-src 'self' 'unsafe-inline' https://cdn.tailwindcss.com https://fonts.googleapis.com https://pagead2.googlesyndication.com",
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com https://cdn.tailwindcss.com",
            "img-src 'self' data: https: blob:",
            "font-src 'self' https://fonts.gstatic.com data:",
            "connect-src 'self'",
            "frame-src https://pagead2.googlesyndication.com",
            "object-src 'none'",
            "base-uri 'self'",
            "form-action 'self'",
        ])
        if settings.is_production:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains; preload"
        if request.method in {"GET", "HEAD", "OPTIONS"} and "csrf_token" not in request.cookies:
            response.set_cookie(
                "csrf_token",
                secrets.token_hex(32),
                httponly=True,
                secure=settings.is_production,
                samesite="Strict",
                max_age=86400,
            )
        return response
