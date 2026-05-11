"""Admin dashboard routes with analytics and management."""
from fastapi import APIRouter, Request, Depends, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from app.config.database.connection import get_db
from app.models import User, UserRole
from app.models import Post, PostStatus
from app.models import Comment
from app.models import Category
from app.models import Tag
from app.models import NewsletterSubscriber
from app.auth.security_utils import get_client_ip
from app.services.audit_service import log_action
from app.auth.dependencies import require_admin
from app.config.settings import settings
import math

router = APIRouter(prefix="/admin")


@router.get("/dashboard", response_class=HTMLResponse)
async def admin_dashboard(
    request: Request,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Admin dashboard with statistics overview."""
    # Statistics
    total_posts = db.query(Post).count()
    published_posts = db.query(Post).filter(Post.status == PostStatus.PUBLISHED).count()
    draft_posts = db.query(Post).filter(Post.status == PostStatus.DRAFT).count()
    total_users = db.query(User).count()
    total_comments = db.query(Comment).count()
    total_views = db.query(func.sum(Post.view_count)).scalar() or 0
    total_subscribers = db.query(NewsletterSubscriber).filter(NewsletterSubscriber.is_active == True).count()

    # Recent posts
    recent_posts = db.query(Post).order_by(Post.created_at.desc()).limit(5).all()

    # Recent comments
    recent_comments = (
        db.query(Comment).order_by(Comment.created_at.desc()).limit(5).all()
    )

    # Posts by category
    category_stats = (
        db.query(Category.name, func.count(Post.id))
        .outerjoin(Post, Category.id == Post.category_id)
        .group_by(Category.name)
        .all()
    )

    return request.app.state.templates.TemplateResponse(
        "admin/dashboard.html",
        {
            "request": request,
            "title": "Admin Dashboard",
            "app_name": settings.APP_NAME,
            "current_user": current_user,
            "total_posts": total_posts,
            "published_posts": published_posts,
            "draft_posts": draft_posts,
            "total_users": total_users,
            "total_comments": total_comments,
            "total_views": total_views,
            "total_subscribers": total_subscribers,
            "recent_posts": recent_posts,
            "recent_comments": recent_comments,
            "category_stats": category_stats,
            "active_page": "dashboard",
        },
    )


@router.get("/posts", response_class=HTMLResponse)
async def admin_posts(
    request: Request,
    page: int = 1,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Manage all posts."""
    per_page = settings.ADMIN_POSTS_PER_PAGE
    posts = (
        db.query(Post)
        .order_by(Post.created_at.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
        .all()
    )
    total = db.query(Post).count()
    total_pages = math.ceil(total / per_page)

    return request.app.state.templates.TemplateResponse(
        "admin/posts.html",
        {
            "request": request,
            "title": "Manage Posts",
            "app_name": settings.APP_NAME,
            "current_user": current_user,
            "posts": posts,
            "page": page,
            "total_pages": total_pages,
            "total": total,
            "active_page": "posts",
        },
    )


@router.post("/posts/{post_id}/toggle-status")
async def toggle_post_status(
    request: Request,
    post_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Toggle post between published and draft."""
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    old_status = post.status.value
    if post.status == PostStatus.PUBLISHED:
        post.status = PostStatus.DRAFT
    else:
        post.status = PostStatus.PUBLISHED
        if not post.published_at:
            from datetime import datetime
            post.published_at = datetime.utcnow()
    log_action(
        db, user_id=current_user.id, action="post_toggle_status",
        resource_type="post", resource_id=post_id,
        old_values=old_status, new_values=post.status.value,
        details=f"Toggled post status: {old_status} -> {post.status.value}",
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    return RedirectResponse(url="/admin/posts", status_code=303)


@router.post("/posts/{post_id}/delete")
async def admin_delete_post(
    request: Request,
    post_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Delete a post from admin panel."""
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    log_action(
        db, user_id=current_user.id, action="post_delete",
        resource_type="post", resource_id=post_id,
        details=f"Deleted post: {post.title}",
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.delete(post)
    db.commit()
    return RedirectResponse(url="/admin/posts", status_code=303)


@router.get("/users", response_class=HTMLResponse)
async def admin_users(
    request: Request,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Manage users."""
    users = db.query(User).order_by(User.created_at.desc()).all()
    return request.app.state.templates.TemplateResponse(
        "admin/users.html",
        {
            "request": request,
            "title": "Manage Users",
            "app_name": settings.APP_NAME,
            "current_user": current_user,
            "users": users,
            "active_page": "users",
        },
    )


@router.post("/users/{user_id}/toggle-active")
async def toggle_user_active(
    request: Request,
    user_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Toggle user active status."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot deactivate yourself")
    old_active = user.is_active
    user.is_active = not user.is_active
    log_action(
        db, user_id=current_user.id, action="user_toggle_active",
        resource_type="user", resource_id=user_id,
        old_values=str(old_active), new_values=str(user.is_active),
        details=f"Toggled user {user.email} active: {old_active} -> {user.is_active}",
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    return RedirectResponse(url="/admin/users", status_code=303)


@router.post("/users/{user_id}/change-role")
async def change_user_role(
    request: Request,
    user_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Change user role."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    form = await request.form()
    new_role = form.get("role", user.role.value)
    old_role = user.role.value
    try:
        user.role = UserRole(new_role)
        log_action(
            db, user_id=current_user.id, action="user_role_change",
            resource_type="user", resource_id=user_id,
            old_values=old_role, new_values=new_role,
            details=f"Changed user {user.email} role: {old_role} -> {new_role}",
            ip_address=get_client_ip(request),
            user_agent=request.headers.get("user-agent"),
        )
    except ValueError:
        pass
    db.commit()
    return RedirectResponse(url="/admin/users", status_code=303)


@router.get("/comments", response_class=HTMLResponse)
async def admin_comments(
    request: Request,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Manage comments."""
    comments = db.query(Comment).order_by(Comment.created_at.desc()).limit(50).all()
    return request.app.state.templates.TemplateResponse(
        "admin/comments.html",
        {
            "request": request,
            "title": "Manage Comments",
            "app_name": settings.APP_NAME,
            "current_user": current_user,
            "comments": comments,
            "active_page": "comments",
        },
    )


@router.post("/comments/{comment_id}/toggle-approve")
async def toggle_comment_approve(
    request: Request,
    comment_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Approve or unapprove a comment."""
    comment = db.query(Comment).filter(Comment.id == comment_id).first()
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")
    comment.is_approved = not comment.is_approved
    log_action(
        db, user_id=current_user.id, action="comment_toggle_approve",
        resource_type="comment", resource_id=comment_id,
        details=f"Toggled comment approval: is_approved={comment.is_approved}",
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    return RedirectResponse(url="/admin/comments", status_code=303)


@router.post("/comments/{comment_id}/delete")
async def admin_delete_comment(
    request: Request,
    comment_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Delete a comment with audit logging."""
    comment = db.query(Comment).filter(Comment.id == comment_id).first()
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")
    log_action(
        db, user_id=current_user.id, action="comment_delete",
        resource_type="comment", resource_id=comment_id,
        details=f"Deleted comment by user {comment.user_id}",
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.delete(comment)
    db.commit()
    return RedirectResponse(url="/admin/comments", status_code=303)


@router.get("/categories", response_class=HTMLResponse)
async def admin_categories(
    request: Request,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Manage categories."""
    categories = db.query(Category).order_by(Category.name).all()
    return request.app.state.templates.TemplateResponse(
        "admin/categories.html",
        {
            "request": request,
            "title": "Manage Categories",
            "app_name": settings.APP_NAME,
            "current_user": current_user,
            "categories": categories,
            "active_page": "categories",
        },
    )


@router.post("/categories/create")
async def create_category(
    request: Request,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Create a new category."""
    form = await request.form()
    name = form.get("name", "").strip()
    description = form.get("description", "").strip()
    color = form.get("color", "#3b82f6")

    if not name:
        return RedirectResponse(url="/admin/categories", status_code=303)

    from app.utils.slugify import generate_unique_slug
    slug = generate_unique_slug(name, db, Category)

    category = Category(name=name, slug=slug, description=description, color=color)
    db.add(category)
    db.commit()
    return RedirectResponse(url="/admin/categories", status_code=303)


@router.get("/messages", response_class=HTMLResponse)
async def admin_messages(
    request: Request,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """View contact messages."""
    from app.models import ContactMessage
    messages = db.query(ContactMessage).order_by(ContactMessage.created_at.desc()).all()
    return request.app.state.templates.TemplateResponse(
        "admin/messages.html",
        {
            "request": request,
            "title": "Contact Messages",
            "app_name": settings.APP_NAME,
            "current_user": current_user,
            "messages": messages,
            "active_page": "messages",
        },
    )


@router.post("/messages/{message_id}/toggle-read")
async def toggle_message_read(
    request: Request,
    message_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Mark message as read/unread."""
    from app.models import ContactMessage
    msg = db.query(ContactMessage).filter(ContactMessage.id == message_id).first()
    if msg:
        msg.is_read = not msg.is_read
        db.commit()
    return RedirectResponse(url="/admin/messages", status_code=303)


@router.get("/settings", response_class=HTMLResponse)
async def admin_settings(
    request: Request,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Admin settings page."""
    return request.app.state.templates.TemplateResponse(
        "admin/settings.html",
        {
            "request": request,
            "title": "Settings",
            "app_name": settings.APP_NAME,
            "current_user": current_user,
            "settings": settings,
            "active_page": "settings",
        },
    )