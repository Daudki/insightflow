from fastapi import APIRouter, Request, Depends, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session
from app.config.database.connection import get_db
from app.models import PostSeries, Post, PostStatus, User
from app.auth.dependencies import get_current_user, get_current_user_optional
from app.config.settings import settings
from app.seo.meta_tags import generate_meta_tags
from app.seo.schema import generate_breadcrumb_schema
from app.utils.slugify import generate_unique_slug
from html import escape

router = APIRouter()


@router.get("/series", response_class=HTMLResponse)
async def series_list(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_optional),
):
    series = db.query(PostSeries).filter(PostSeries.is_active == True).order_by(PostSeries.created_at.desc()).all()
    meta = generate_meta_tags(title="Post Series")
    return request.app.state.templates.TemplateResponse(
        "series/list.html",
        {
            "request": request,
            "title": f"Series | {settings.APP_NAME}",
            "app_name": settings.APP_NAME,
            "meta": meta,
            "series_list": series,
            "current_user": current_user,
        },
    )


@router.get("/series/{slug}", response_class=HTMLResponse)
async def series_detail(
    request: Request,
    slug: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_optional),
):
    series = db.query(PostSeries).filter(PostSeries.slug == slug).first()
    if not series:
        raise HTTPException(status_code=404, detail="Series not found")

    posts = (
        db.query(Post)
        .join(Post.series_list)
        .filter(PostSeries.id == series.id, Post.status == PostStatus.PUBLISHED)
        .all()
    )

    breadcrumb = generate_breadcrumb_schema([
        ("Home", settings.APP_URL),
        ("Series", f"{settings.APP_URL}/series"),
        (series.title, f"{settings.APP_URL}/series/{series.slug}"),
    ])

    meta = generate_meta_tags(title=series.title, description=series.description)
    return request.app.state.templates.TemplateResponse(
        "series/detail.html",
        {
            "request": request,
            "title": f"{series.title} | {settings.APP_NAME}",
            "app_name": settings.APP_NAME,
            "meta": meta,
            "breadcrumb_schema": breadcrumb,
            "series": series,
            "posts": posts,
            "current_user": current_user,
        },
    )


@router.post("/series/create")
async def create_series(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    form = await request.form()
    title = escape(form.get("title", "").strip())[:255]
    description = escape(form.get("description", "").strip())

    if not title:
        return RedirectResponse(url="/create-post", status_code=303)

    slug = generate_unique_slug(title, db, PostSeries)
    series = PostSeries(title=title, slug=slug, description=description, author_id=current_user.id)
    db.add(series)
    db.commit()

    return RedirectResponse(url=f"/series/{slug}", status_code=303)


@router.post("/series/{series_id}/add-post")
async def add_post_to_series(
    request: Request,
    series_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    form = await request.form()
    post_id = form.get("post_id")

    if not post_id:
        return RedirectResponse(url=f"/edit-post/{post_id}", status_code=303)

    series = db.query(PostSeries).filter(PostSeries.id == series_id).first()
    post = db.query(Post).filter(Post.id == int(post_id)).first()

    if series and post:
        if post not in series.posts:
            series.posts.append(post)
            series.post_count = len(series.posts)
            db.commit()

    return RedirectResponse(url=f"/series/{series.slug}", status_code=303)
