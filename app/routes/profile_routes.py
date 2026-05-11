from fastapi import APIRouter, Request, Depends, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session
from app.config.database.connection import get_db
from app.models import User
from app.auth.dependencies import get_current_user
from app.auth.security import hash_password, verify_password
from app.auth.security_utils import blacklist_user_tokens, clear_user_blacklist, get_client_ip
from app.services.audit_service import log_action
from app.config.settings import settings
from app.seo.meta_tags import generate_meta_tags
from html import escape

router = APIRouter()


@router.get("/profile", response_class=HTMLResponse)
async def profile_page(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    meta = generate_meta_tags(title="My Profile")
    return request.app.state.templates.TemplateResponse(
        "profile/profile.html",
        {
            "request": request,
            "title": f"Profile | {settings.APP_NAME}",
            "app_name": settings.APP_NAME,
            "meta": meta,
            "current_user": current_user,
            "active_page": "profile",
        },
    )


@router.post("/profile")
async def profile_update(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    form = await request.form()
    display_name = escape(form.get("display_name", "").strip())[:100]
    bio = escape(form.get("bio", "").strip())[:500]
    avatar = form.get("avatar", "").strip()
    timezone = form.get("timezone", "UTC").strip()[:50]
    language = form.get("language", "en").strip()[:10]

    if display_name:
        current_user.display_name = display_name
    current_user.bio = bio
    if avatar:
        current_user.avatar = avatar
    current_user.timezone = timezone
    current_user.language = language
    db.commit()

    return RedirectResponse(url="/profile?updated=true", status_code=303)


@router.post("/profile/change-password")
async def change_password(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    form = await request.form()
    current_pw = form.get("current_password", "")
    new_pw = form.get("new_password", "")
    confirm_pw = form.get("confirm_password", "")

    if not verify_password(current_pw, current_user.hashed_password):
        return request.app.state.templates.TemplateResponse(
            "profile/profile.html",
            {
                "request": request,
                "title": f"Profile | {settings.APP_NAME}",
                "app_name": settings.APP_NAME,
                "current_user": current_user,
                "error": "Current password is incorrect.",
            },
        )

    from app.utils.validators import validate_password
    pw_error = validate_password(new_pw)
    if pw_error:
        return request.app.state.templates.TemplateResponse(
            "profile/profile.html",
            {
                "request": request,
                "title": f"Profile | {settings.APP_NAME}",
                "app_name": settings.APP_NAME,
                "current_user": current_user,
                "error": pw_error,
            },
        )

    if new_pw != confirm_pw:
        return request.app.state.templates.TemplateResponse(
            "profile/profile.html",
            {
                "request": request,
                "title": f"Profile | {settings.APP_NAME}",
                "app_name": settings.APP_NAME,
                "current_user": current_user,
                "error": "Passwords do not match.",
            },
        )

    current_user.hashed_password = hash_password(new_pw)
    # Invalidate all existing sessions; user must log in again
    blacklist_user_tokens(current_user.id)
    log_action(
        db, user_id=current_user.id, action="password_change",
        details="User changed password",
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()

    # Clear cookies so user is forced to re-login
    response = RedirectResponse(url="/auth/login?password_changed=true", status_code=303)
    response.delete_cookie("access_token")
    response.delete_cookie("refresh_token")
    return response
