from fastapi import APIRouter, Request, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session
from app.config.database.connection import get_db
from app.models import Notification, User
from app.auth.dependencies import get_current_user
from app.config.settings import settings
from app.seo.meta_tags import generate_meta_tags

router = APIRouter()


@router.get("/notifications", response_class=HTMLResponse)
async def notifications_page(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    notifications = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(50)
        .all()
    )
    unread_count = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id, Notification.is_read == False)
        .count()
    )

    meta = generate_meta_tags(title="Notifications")
    return request.app.state.templates.TemplateResponse(
        "notifications/list.html",
        {
            "request": request,
            "title": f"Notifications | {settings.APP_NAME}",
            "app_name": settings.APP_NAME,
            "meta": meta,
            "current_user": current_user,
            "notifications": notifications,
            "unread_count": unread_count,
            "active_page": "notifications",
        },
    )


@router.post("/notifications/mark-read")
async def mark_all_read(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.query(Notification).filter(
        Notification.user_id == current_user.id,
        Notification.is_read == False,
    ).update({"is_read": True})
    db.commit()
    return RedirectResponse(url="/notifications", status_code=303)


@router.post("/notifications/{notification_id}/read")
async def mark_one_read(
    request: Request,
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    notification = db.query(Notification).filter(
        Notification.id == notification_id,
        Notification.user_id == current_user.id,
    ).first()
    if notification:
        notification.is_read = True
        db.commit()
    return RedirectResponse(url=notification.link or "/notifications", status_code=303)
