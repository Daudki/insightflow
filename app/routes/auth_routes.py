"""Authentication routes: register, login, logout, password reset, verification."""
import secrets
from datetime import datetime, timedelta
from fastapi import APIRouter, Request, Depends, HTTPException, status, Response
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session
from app.config.database.connection import get_db
from app.models import User, UserRole
from app.auth.security import hash_password, verify_password
from app.auth.jwt_handler import (
    create_access_token, create_refresh_token, decode_token,
    create_verification_token, create_password_reset_token,
)
from app.auth.dependencies import get_current_user, get_current_user_optional
from app.auth.security_utils import (
    record_failed_login, is_account_locked, reset_login_attempts,
    blacklist_jti, blacklist_user_tokens, clear_user_blacklist,
    get_client_ip, get_failed_login_count, check_rate_limit,
)
from app.utils.validators import validate_email, validate_password, validate_username
from app.services.email_service import EmailService
from app.services.audit_service import log_action
from app.config.settings import settings
from html import escape

router = APIRouter(prefix="/auth")


def _generate_otp() -> str:
    """Generate a 6-digit OTP code."""
    return f"{secrets.randbelow(1000000):06d}"


@router.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    """Render the registration page."""
    from app.utils.helpers import generate_csrf_token
    return request.app.state.templates.TemplateResponse(
        "auth/register.html",
        {"request": request, "title": "Register", "app_name": settings.APP_NAME},
    )


@router.post("/register")
async def register_submit(
    request: Request,
    db: Session = Depends(get_db),
):
    """Process registration form submission."""
    form = await request.form()
    username = form.get("username", "").strip()
    email = form.get("email", "").strip()
    password = form.get("password", "")
    confirm_password = form.get("confirm_password", "")

    errors = []

    # Validate username
    username_error = validate_username(username)
    if username_error:
        errors.append(username_error)

    # Validate email
    if not validate_email(email):
        errors.append("Please enter a valid email address")

    # Validate password
    password_error = validate_password(password)
    if password_error:
        errors.append(password_error)

    # Check passwords match
    if password != confirm_password:
        errors.append("Passwords do not match")

    # Check uniqueness (generic message to prevent enumeration)
    existing_user = db.query(User).filter(
        (User.username == username) | (User.email == email)
    ).first()
    if existing_user:
        errors.append("An account with this username or email already exists")

    if errors:
        return request.app.state.templates.TemplateResponse(
            "auth/register.html",
            {
                "request": request,
                "title": "Register",
                "app_name": settings.APP_NAME,
                "errors": errors,
                "username": escape(username),
                "email": escape(email),
            },
        )

    # Create user
    user = User(
        username=username,
        email=email,
        hashed_password=hash_password(password),
        display_name=username,
        role=UserRole.READER,
        is_active=True,
        is_verified=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # Generate link token + OTP
    token = create_verification_token(email)
    otp = _generate_otp()
    otp_expires = datetime.utcnow() + timedelta(hours=1)
    user.verification_token = token
    user.verification_otp = otp
    user.verification_otp_expires = otp_expires
    db.commit()

    # Send verification email with both link and OTP
    EmailService.send_verification_email(email, token, otp)

    success_msg = "Account created! Please check your email to verify your account."
    if settings.DEBUG:
        token_verify_url = f"{settings.APP_URL}/auth/verify?token={token}"
        success_msg += f' In development mode, you can verify directly: <a href="{token_verify_url}" style="color:#3b82f6;">Click here to verify</a>'

    return request.app.state.templates.TemplateResponse(
        "auth/register.html",
        {
            "request": request,
            "title": "Register",
            "app_name": settings.APP_NAME,
            "success": success_msg,
        },
    )


@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    """Render the login page."""
    return request.app.state.templates.TemplateResponse(
        "auth/login.html",
        {"request": request, "title": "Login", "app_name": settings.APP_NAME},
    )


@router.post("/login")
async def login_submit(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    """Process login form submission with account lockout protection."""
    form = await request.form()
    email = form.get("email", "").strip()
    password = form.get("password", "")
    remember = form.get("remember") == "on"

    # Check account lockout (DB-backed)
    if is_account_locked(email, max_attempts=5, db=db):
        remaining = 15  # minutes
        log_action(
            db, user_id=None, action="login_locked",
            details=f"Account locked due to too many failed attempts: {email}",
            ip_address=get_client_ip(request),
            user_agent=request.headers.get("user-agent"),
        )
        return request.app.state.templates.TemplateResponse(
            "auth/login.html",
            {
                "request": request,
                "title": "Login",
                "app_name": settings.APP_NAME,
                "error": f"Too many login attempts. Please try again in {remaining} minutes.",
            },
        )

    user = db.query(User).filter(User.email == email).first()

    if not user or not verify_password(password, user.hashed_password):
        record_failed_login(email, db=db, ip_address=get_client_ip(request))
        log_action(
            db, user_id=user.id if user else None, action="login_failed",
            details=f"Failed login attempt for {email}",
            ip_address=get_client_ip(request),
            user_agent=request.headers.get("user-agent"),
        )
        return request.app.state.templates.TemplateResponse(
            "auth/login.html",
            {
                "request": request,
                "title": "Login",
                "app_name": settings.APP_NAME,
                "error": "Invalid email or password",
                "email": escape(email),
            },
        )

    if not user.is_active:
        return request.app.state.templates.TemplateResponse(
            "auth/login.html",
            {
                "request": request,
                "title": "Login",
                "app_name": settings.APP_NAME,
                "error": "Your account has been deactivated",
            },
        )

    if not user.is_verified:
        return request.app.state.templates.TemplateResponse(
            "auth/login.html",
            {
                "request": request,
                "title": "Login",
                "app_name": settings.APP_NAME,
                "error": "Please verify your email before logging in.",
                "verify_email": email,
            },
        )

    # Clear blacklists and failed attempts on successful login
    reset_login_attempts(email)
    clear_user_blacklist(user.id)

    # Update last login
    user.last_login_at = datetime.utcnow()
    user.last_login_ip = get_client_ip(request)
    db.commit()

    # Create tokens
    access_token = create_access_token({"sub": str(user.id)})
    refresh_token = create_refresh_token({"sub": str(user.id)})

    log_action(
        db, user_id=user.id, action="login_success",
        details=f"Successful login: {user.email}",
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )

    # Set cookies with secure defaults
    max_age = 86400 * 7 if remember else 86400  # 7 days or 1 day
    response = RedirectResponse(url="/", status_code=303)
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        max_age=max_age,
        secure=settings.is_production,
        samesite="lax",
    )
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        max_age=86400 * 30,
        secure=settings.is_production,
        samesite="lax",
    )

    return response


@router.get("/logout")
async def logout_get(request: Request):
    """GET logout just redirects home (actual logout requires POST to prevent CSRF)."""
    return RedirectResponse(url="/", status_code=303)


@router.post("/logout")
async def logout_post(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_optional),
):
    """Clear auth cookies, blacklist tokens, and redirect to homepage."""
    token = request.cookies.get("access_token")
    if token:
        payload = decode_token(token, expected_type="access")
        if payload and payload.get("jti"):
            blacklist_jti(payload["jti"], db=db)
        user_id = current_user.id if current_user else (int(payload["sub"]) if payload and payload.get("sub") else None)
        log_action(
            db, user_id=user_id, action="logout",
            details="User logged out",
            ip_address=get_client_ip(request),
            user_agent=request.headers.get("user-agent"),
        )

    response = RedirectResponse(url="/", status_code=303)
    response.delete_cookie("access_token")
    response.delete_cookie("refresh_token")
    return response


@router.get("/verify", response_class=HTMLResponse)
async def verify_email(request: Request, token: str, db: Session = Depends(get_db)):
    """Verify user email with token."""
    payload = decode_token(token, expected_type="verification")
    if not payload:
        return request.app.state.templates.TemplateResponse(
            "auth/login.html",
            {
                "request": request,
                "title": "Login",
                "app_name": settings.APP_NAME,
                "error": "Invalid or expired verification link",
            },
        )

    email = payload.get("sub")
    user = db.query(User).filter(User.email == email).first()
    if user and not user.is_verified:
        user.is_verified = True
        user.verification_token = None
        user.verification_otp = None
        user.verification_otp_expires = None
        db.commit()

    return request.app.state.templates.TemplateResponse(
        "auth/login.html",
        {
            "request": request,
            "title": "Login",
            "app_name": settings.APP_NAME,
            "success": "Email verified successfully! You can now log in.",
        },
    )


@router.get("/verify-otp", response_class=HTMLResponse)
async def verify_otp_page(request: Request, email: str = ""):
    """Render OTP verification page."""
    return request.app.state.templates.TemplateResponse(
        "auth/verify_otp.html",
        {"request": request, "title": "Verify Email", "app_name": settings.APP_NAME, "email": escape(email)},
    )


@router.post("/verify-otp")
async def verify_otp_submit(request: Request, db: Session = Depends(get_db)):
    """Verify email using OTP code with rate limiting."""
    form = await request.form()
    email = form.get("email", "").strip()
    otp = form.get("otp", "").strip()

    if not email or not otp:
        return request.app.state.templates.TemplateResponse(
            "auth/verify_otp.html",
            {
                "request": request, "title": "Verify Email", "app_name": settings.APP_NAME,
                "email": escape(email), "error": "Email and OTP are required.",
            },
        )

    # Rate limit: max 5 OTP attempts per email per 15 minutes
    if not check_rate_limit(f"otp:{email}", "otp_verify", max_requests=5, window_seconds=900):
        return request.app.state.templates.TemplateResponse(
            "auth/verify_otp.html",
            {
                "request": request, "title": "Verify Email", "app_name": settings.APP_NAME,
                "email": escape(email), "error": "Too many OTP attempts. Please try again later.",
            },
        )

    user = db.query(User).filter(User.email == email).first()
    if not user:
        return request.app.state.templates.TemplateResponse(
            "auth/verify_otp.html",
            {
                "request": request, "title": "Verify Email", "app_name": settings.APP_NAME,
                "email": escape(email), "error": "No account found with this email.",
            },
        )

    if user.is_verified:
        return request.app.state.templates.TemplateResponse(
            "auth/verify_otp.html",
            {
                "request": request, "title": "Verify Email", "app_name": settings.APP_NAME,
                "email": escape(email), "error": "This email is already verified. Please log in.",
            },
        )

    expected_otp = user.verification_otp
    otp_expires = user.verification_otp_expires

    if expected_otp is None or otp_expires is None:
        return request.app.state.templates.TemplateResponse(
            "auth/verify_otp.html",
            {
                "request": request, "title": "Verify Email", "app_name": settings.APP_NAME,
                "email": escape(email), "error": "No OTP found. Please register again.",
            },
        )

    if datetime.utcnow() > otp_expires:
        return request.app.state.templates.TemplateResponse(
            "auth/verify_otp.html",
            {
                "request": request, "title": "Verify Email", "app_name": settings.APP_NAME,
                "email": escape(email), "error": "OTP has expired. Please register again.",
            },
        )

    if not secrets.compare_digest(expected_otp, otp):
        return request.app.state.templates.TemplateResponse(
            "auth/verify_otp.html",
            {
                "request": request, "title": "Verify Email", "app_name": settings.APP_NAME,
                "email": escape(email), "error": "Invalid OTP. Please try again.",
            },
        )

    user.is_verified = True
    user.verification_otp = None
    user.verification_otp_expires = None
    user.verification_token = None
    db.commit()

    return request.app.state.templates.TemplateResponse(
        "auth/login.html",
        {
            "request": request, "title": "Login", "app_name": settings.APP_NAME,
            "success": "Email verified successfully via OTP! You can now log in.",
        },
    )


@router.get("/forgot-password", response_class=HTMLResponse)
async def forgot_password_page(request: Request):
    """Render forgot password page."""
    return request.app.state.templates.TemplateResponse(
        "auth/forgot_password.html",
        {"request": request, "title": "Forgot Password", "app_name": settings.APP_NAME},
    )


@router.post("/forgot-password")
async def forgot_password_submit(request: Request, db: Session = Depends(get_db)):
    """Send password reset email with rate limiting."""
    form = await request.form()
    email = form.get("email", "").strip()

    # Rate limit: max 3 password reset requests per email per hour
    if not check_rate_limit(f"reset:{email}", "password_reset", max_requests=3, window_seconds=3600):
        return request.app.state.templates.TemplateResponse(
            "auth/forgot_password.html",
            {
                "request": request,
                "title": "Forgot Password",
                "app_name": settings.APP_NAME,
                "success": "If an account exists with that email, you will receive a reset link shortly.",
            },
        )

    user = db.query(User).filter(User.email == email).first()
    if user:
        token = create_password_reset_token(email)
        from app.auth.security import hash_password
        user.reset_token = hash_password(token)
        user.reset_token_expires = datetime.utcnow() + timedelta(hours=1)
        db.commit()
        EmailService.send_password_reset_email(email, token)

    # Always show success to prevent email enumeration
    return request.app.state.templates.TemplateResponse(
        "auth/forgot_password.html",
        {
            "request": request,
            "title": "Forgot Password",
            "app_name": settings.APP_NAME,
            "success": "If an account exists with that email, you will receive a reset link shortly.",
        },
    )


@router.get("/reset-password", response_class=HTMLResponse)
async def reset_password_page(request: Request, token: str, db: Session = Depends(get_db)):
    """Render reset password form."""
    payload = decode_token(token, expected_type="reset")
    if not payload:
        return request.app.state.templates.TemplateResponse(
            "auth/forgot_password.html",
            {
                "request": request,
                "title": "Forgot Password",
                "app_name": settings.APP_NAME,
                "error": "Invalid or expired reset link",
            },
        )
    return request.app.state.templates.TemplateResponse(
        "auth/forgot_password.html",
        {
            "request": request,
            "title": "Reset Password",
            "app_name": settings.APP_NAME,
            "token": token,
        },
    )


@router.post("/reset-password")
async def reset_password_submit(request: Request, db: Session = Depends(get_db)):
    """Process password reset."""
    form = await request.form()
    token = form.get("token", "")
    password = form.get("password", "")
    confirm_password = form.get("confirm_password", "")

    payload = decode_token(token, expected_type="reset")
    if not payload:
        return request.app.state.templates.TemplateResponse(
            "auth/forgot_password.html",
            {
                "request": request,
                "title": "Reset Password",
                "app_name": settings.APP_NAME,
                "error": "Invalid or expired reset link",
            },
        )

    password_error = validate_password(password)
    if password_error:
        return request.app.state.templates.TemplateResponse(
            "auth/forgot_password.html",
            {
                "request": request,
                "title": "Reset Password",
                "app_name": settings.APP_NAME,
                "error": password_error,
                "token": token,
            },
        )

    if password != confirm_password:
        return request.app.state.templates.TemplateResponse(
            "auth/forgot_password.html",
            {
                "request": request,
                "title": "Reset Password",
                "app_name": settings.APP_NAME,
                "error": "Passwords do not match",
                "token": token,
            },
        )

    email = payload.get("sub")
    user = db.query(User).filter(User.email == email).first()
    if user:
        # Verify the reset token hasn't been used (constant-time compare)
        from app.auth.security import verify_password as verify_reset_token
        if not user.reset_token or not verify_reset_token(token, user.reset_token):
            return request.app.state.templates.TemplateResponse(
                "auth/forgot_password.html",
                {
                    "request": request,
                    "title": "Reset Password",
                    "app_name": settings.APP_NAME,
                    "error": "Invalid or expired reset link",
                },
            )
        if user.reset_token_expires and datetime.utcnow() > user.reset_token_expires:
            return request.app.state.templates.TemplateResponse(
                "auth/forgot_password.html",
                {
                    "request": request,
                    "title": "Reset Password",
                    "app_name": settings.APP_NAME,
                    "error": "Reset link has expired. Please request a new one.",
                },
            )
        user.hashed_password = hash_password(password)
        user.reset_token = None
        user.reset_token_expires = None
        # Invalidate all existing sessions by blacklisting user
        blacklist_user_tokens(user.id)
        log_action(
            db, user_id=user.id, action="password_reset",
            details="Password reset completed",
            ip_address=get_client_ip(request),
            user_agent=request.headers.get("user-agent"),
        )
        db.commit()

    return request.app.state.templates.TemplateResponse(
        "auth/login.html",
        {
            "request": request,
            "title": "Login",
            "app_name": settings.APP_NAME,
            "success": "Password reset successfully! Please log in.",
        },
    )