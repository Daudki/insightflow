"""Blog routes: homepage, post detail, categories, tags, search, create/edit posts."""
from fastapi import APIRouter, Request, Depends, HTTPException, status
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session
from app.config.database.connection import get_db
from app.models import Post, PostStatus, Category, Tag, Comment, User
from app.auth.dependencies import get_current_user, get_current_user_optional
from app.auth.security_utils import get_client_ip, check_rate_limit
from app.services.post_service import PostService
from app.services.seo_service import SEOService
from app.seo.meta_tags import generate_meta_tags
from app.seo.schema import generate_article_schema, generate_website_schema, generate_breadcrumb_schema
from app.config.settings import settings
from app.utils.validators import sanitize_html
from html import escape
import math

router = APIRouter()


@router.get("/", response_class=HTMLResponse)
async def homepage(request: Request, db: Session = Depends(get_db), page: int = 1):
    """Render the homepage with featured and latest posts."""
    # Get featured posts
    featured_posts = PostService.get_featured_posts(db, limit=3)

    # Get paginated published posts
    posts, total = PostService.get_published_posts(db, page=page, per_page=settings.POSTS_PER_PAGE)
    total_pages = math.ceil(total / settings.POSTS_PER_PAGE)

    # Get categories for sidebar
    categories = db.query(Category).order_by(Category.name).all()

    # Get trending posts
    trending_posts = PostService.get_trending_posts(db, limit=5)

    # SEO
    meta = generate_meta_tags(
        title="",
        description=f"{settings.APP_NAME} - Insightful articles on technology, development, and innovation. Stay updated with expert analysis and tutorials.",
        url=settings.APP_URL,
    )
    website_schema = generate_website_schema()

    current_user = get_current_user_optional(request, db)

    return request.app.state.templates.TemplateResponse(
        "blog/home.html",
        {
            "request": request,
            "title": f"{settings.APP_NAME} - Modern Tech Blog",
            "app_name": settings.APP_NAME,
            "meta": meta,
            "schema_markup": website_schema,
            "featured_posts": featured_posts,
            "posts": posts,
            "categories": categories,
            "trending_posts": trending_posts,
            "page": page,
            "total_pages": total_pages,
            "total_posts": total,
            "current_user": current_user,
            "adsense_id": settings.ADSENSE_CLIENT_ID,
            "ga_id": settings.GOOGLE_ANALYTICS_ID,
        },
    )


@router.get("/blog/{slug}", response_class=HTMLResponse)
async def post_detail(request: Request, slug: str, db: Session = Depends(get_db)):
    """Render a single blog post with full SEO markup."""
    post = db.query(Post).filter(Post.slug == slug).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    if post.status != PostStatus.PUBLISHED:
        current_user = get_current_user_optional(request, db)
        if not current_user or (current_user.id != post.author_id and not current_user.is_admin):
            raise HTTPException(status_code=404, detail="Post not found")

    # Increment view count
    PostService.increment_view_count(db, post)

    # Get approved comments
    comments = (
        db.query(Comment)
        .filter(Comment.post_id == post.id, Comment.is_approved == True, Comment.parent_id == None)
        .order_by(Comment.created_at.desc())
        .all()
    )

    # Get related posts
    related_posts = PostService.get_related_posts(db, post, limit=4)

    # SEO meta tags
    meta = generate_meta_tags(
        title=post.meta_title or post.title,
        description=post.meta_description or post.excerpt,
        keywords=post.meta_keywords,
        image=post.og_image or post.featured_image,
        url=f"{settings.APP_URL}/blog/{post.slug}",
        article_type="article",
        published_time=post.published_at.isoformat() if post.published_at else "",
        author=post.author.display_name or post.author.username,
        section=post.category.name if post.category else "",
    )

    # Schema markup
    article_schema = generate_article_schema(
        post,
        author_name=post.author.display_name or post.author.username,
        category_name=post.category.name if post.category else "",
    )

    breadcrumb_schema = generate_breadcrumb_schema([
        ("Home", settings.APP_URL),
        ("Blog", f"{settings.APP_URL}/"),
        (post.title, f"{settings.APP_URL}/blog/{post.slug}"),
    ])

    current_user = get_current_user_optional(request, db)

    return request.app.state.templates.TemplateResponse(
        "blog/post_detail.html",
        {
            "request": request,
            "title": f"{post.title} | {settings.APP_NAME}",
            "app_name": settings.APP_NAME,
            "post": post,
            "comments": comments,
            "related_posts": related_posts,
            "meta": meta,
            "article_schema": article_schema,
            "breadcrumb_schema": breadcrumb_schema,
            "current_user": current_user,
            "adsense_id": settings.ADSENSE_CLIENT_ID,
            "ga_id": settings.GOOGLE_ANALYTICS_ID,
        },
    )


@router.get("/category/{slug}", response_class=HTMLResponse)
async def category_posts(request: Request, slug: str, db: Session = Depends(get_db), page: int = 1):
    """Show posts filtered by category."""
    category = db.query(Category).filter(Category.slug == slug).first()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")

    posts, total = PostService.get_published_posts(db, page=page, category_slug=slug)
    total_pages = math.ceil(total / settings.POSTS_PER_PAGE)
    categories = db.query(Category).order_by(Category.name).all()

    meta = generate_meta_tags(
        title=f"{category.name} Articles",
        description=category.description,
        url=f"{settings.APP_URL}/category/{category.slug}",
    )

    current_user = get_current_user_optional(request, db)

    return request.app.state.templates.TemplateResponse(
        "blog/category.html",
        {
            "request": request,
            "title": f"{category.name} | {settings.APP_NAME}",
            "app_name": settings.APP_NAME,
            "category": category,
            "posts": posts,
            "categories": categories,
            "meta": meta,
            "page": page,
            "total_pages": total_pages,
            "total_posts": total,
            "current_user": current_user,
            "adsense_id": settings.ADSENSE_CLIENT_ID,
        },
    )


@router.get("/tag/{slug}", response_class=HTMLResponse)
async def tag_posts(request: Request, slug: str, db: Session = Depends(get_db), page: int = 1):
    """Show posts filtered by tag."""
    tag = db.query(Tag).filter(Tag.slug == slug).first()
    if not tag:
        raise HTTPException(status_code=404, detail="Tag not found")

    posts, total = PostService.get_published_posts(db, page=page, tag_slug=slug)
    total_pages = math.ceil(total / settings.POSTS_PER_PAGE)

    meta = generate_meta_tags(
        title=f"Posts tagged '{tag.name}'",
        description=f"Articles tagged with {tag.name} on {settings.APP_NAME}",
        url=f"{settings.APP_URL}/tag/{tag.slug}",
    )

    current_user = get_current_user_optional(request, db)

    return request.app.state.templates.TemplateResponse(
        "blog/tag.html",
        {
            "request": request,
            "title": f"Tag: {tag.name} | {settings.APP_NAME}",
            "app_name": settings.APP_NAME,
            "tag": tag,
            "posts": posts,
            "meta": meta,
            "page": page,
            "total_pages": total_pages,
            "current_user": current_user,
        },
    )


@router.get("/search", response_class=HTMLResponse)
async def search(request: Request, q: str = "", db: Session = Depends(get_db), page: int = 1):
    """Search posts by query string."""
    posts = []
    total = 0
    sanitized_q = escape(q)[:200] if q else ""
    if sanitized_q:
        posts, total = PostService.search_posts(db, sanitized_q, page=page, per_page=settings.POSTS_PER_PAGE)
    total_pages = math.ceil(total / settings.POSTS_PER_PAGE) if total else 0

    meta = generate_meta_tags(
        title=f"Search: {sanitized_q}" if sanitized_q else "Search",
        description=f"Search results for '{sanitized_q}' on {settings.APP_NAME}",
    )

    current_user = get_current_user_optional(request, db)

    return request.app.state.templates.TemplateResponse(
        "blog/search.html",
        {
            "request": request,
            "title": f"Search: {sanitized_q} | {settings.APP_NAME}" if sanitized_q else f"Search | {settings.APP_NAME}",
            "app_name": settings.APP_NAME,
            "query": sanitized_q,
            "posts": posts,
            "total": total,
            "meta": meta,
            "page": page,
            "total_pages": total_pages,
            "current_user": current_user,
        },
    )


@router.get("/create-post", response_class=HTMLResponse)
async def create_post_page(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Render post creation form."""
    if not current_user.is_author:
        raise HTTPException(status_code=403, detail="Author access required")

    categories = db.query(Category).order_by(Category.name).all()
    tags = db.query(Tag).order_by(Tag.name).all()

    return request.app.state.templates.TemplateResponse(
        "blog/create_post.html",
        {
            "request": request,
            "title": "Create Post",
            "app_name": settings.APP_NAME,
            "categories": categories,
            "tags": tags,
            "current_user": current_user,
        },
    )


@router.post("/create-post")
async def create_post_submit(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Process post creation form."""
    if not current_user.is_author:
        raise HTTPException(status_code=403, detail="Author access required")

    form = await request.form()
    title = escape(form.get("title", "").strip())[:255]
    content = sanitize_html(form.get("content", "").strip())
    category_id = form.get("category_id", "")
    tag_names = form.get("tags", "").split(",")
    status_val = form.get("status", "draft")
    excerpt = escape(form.get("excerpt", "").strip())[:500]
    meta_title = escape(form.get("meta_title", "").strip())[:255]
    meta_description = escape(form.get("meta_description", "").strip())[:500]
    meta_keywords = escape(form.get("meta_keywords", "").strip())[:500]
    is_featured = form.get("is_featured") == "on"

    # Handle featured image upload
    featured_image = ""
    upload = form.get("featured_image")
    if upload and hasattr(upload, "filename") and upload.filename:
        from app.services.media_service import MediaService
        featured_image = await MediaService.upload_file(upload, "posts")

    # Clean tag names
    tag_names = [t.strip() for t in tag_names if t.strip()]

    try:
        post_status = PostStatus(status_val)
    except ValueError:
        post_status = PostStatus.DRAFT

    post = PostService.create_post(
        db=db,
        title=title,
        content=content,
        author_id=current_user.id,
        category_id=int(category_id) if category_id else None,
        tag_names=tag_names,
        status=post_status,
        excerpt=excerpt,
        featured_image=featured_image,
        meta_title=meta_title,
        meta_description=meta_description,
        meta_keywords=meta_keywords,
        is_featured=is_featured,
    )

    return RedirectResponse(url=f"/blog/{post.slug}", status_code=303)


@router.get("/edit-post/{post_id}", response_class=HTMLResponse)
async def edit_post_page(
    request: Request,
    post_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Render post editing form."""
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    if post.author_id != current_user.id and not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Not authorized")

    categories = db.query(Category).order_by(Category.name).all()
    tags = db.query(Tag).order_by(Tag.name).all()

    return request.app.state.templates.TemplateResponse(
        "blog/edit_post.html",
        {
            "request": request,
            "title": f"Edit: {post.title}",
            "app_name": settings.APP_NAME,
            "post": post,
            "categories": categories,
            "all_tags": tags,
            "current_user": current_user,
        },
    )


@router.post("/edit-post/{post_id}")
async def edit_post_submit(
    request: Request,
    post_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Process post editing form."""
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    if post.author_id != current_user.id and not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Not authorized")

    form = await request.form()
    title = escape(form.get("title", "").strip())[:255]
    content = sanitize_html(form.get("content", "").strip())
    category_id = form.get("category_id", "")
    tag_names = form.get("tags", "").split(",")
    status_val = form.get("status", post.status.value)
    excerpt = escape(form.get("excerpt", "").strip())[:500]
    meta_title = escape(form.get("meta_title", "").strip())[:255]
    meta_description = escape(form.get("meta_description", "").strip())[:500]
    meta_keywords = escape(form.get("meta_keywords", "").strip())[:500]
    is_featured = form.get("is_featured") == "on"

    # Handle featured image upload
    upload = form.get("featured_image")
    featured_image = post.featured_image
    if upload and hasattr(upload, "filename") and upload.filename:
        from app.services.media_service import MediaService
        featured_image = await MediaService.upload_file(upload, "posts")

    tag_names = [t.strip() for t in tag_names if t.strip()]

    try:
        post_status = PostStatus(status_val)
    except ValueError:
        post_status = post.status

    post = PostService.update_post(
        db=db,
        post=post,
        title=title,
        content=content,
        category_id=int(category_id) if category_id else None,
        tag_names=tag_names,
        status=post_status,
        excerpt=excerpt,
        featured_image=featured_image,
        meta_title=meta_title,
        meta_description=meta_description,
        meta_keywords=meta_keywords,
        is_featured=is_featured,
    )

    return RedirectResponse(url=f"/blog/{post.slug}", status_code=303)


@router.post("/delete-post/{post_id}")
async def delete_post(
    request: Request,
    post_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a blog post."""
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    if post.author_id != current_user.id and not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Not authorized")

    db.delete(post)
    db.commit()
    return RedirectResponse(url="/", status_code=303)


@router.post("/blog/{slug}/comment")
async def add_comment(
    request: Request,
    slug: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Add a comment to a blog post."""
    post = db.query(Post).filter(Post.slug == slug).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    form = await request.form()
    content = sanitize_html(form.get("content", "").strip())
    parent_id = form.get("parent_id")

    if not content:
        return RedirectResponse(url=f"/blog/{slug}", status_code=303)

    comment = Comment(
        content=content,
        post_id=post.id,
        user_id=current_user.id,
        parent_id=int(parent_id) if parent_id else None,
        is_approved=False,  # Require moderation by default
    )
    db.add(comment)
    db.commit()

    return RedirectResponse(url=f"/blog/{slug}#comments", status_code=303)


@router.post("/blog/{slug}/bookmark")
async def toggle_bookmark(
    request: Request,
    slug: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Toggle bookmark on a post."""
    from app.models import Bookmark
    post = db.query(Post).filter(Post.slug == slug).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    existing = db.query(Bookmark).filter(
        Bookmark.user_id == current_user.id,
        Bookmark.post_id == post.id,
    ).first()

    if existing:
        db.delete(existing)
    else:
        bookmark = Bookmark(user_id=current_user.id, post_id=post.id)
        db.add(bookmark)

    db.commit()
    return RedirectResponse(url=f"/blog/{slug}", status_code=303)


@router.post("/newsletter/subscribe")
async def newsletter_subscribe(request: Request, db: Session = Depends(get_db)):
    """Handle newsletter subscription with rate limiting."""
    from app.models import NewsletterSubscriber

    # Rate limit: max 5 subscribe attempts per IP per hour
    ip = get_client_ip(request)
    if not check_rate_limit(ip, "newsletter_subscribe", max_requests=5, window_seconds=3600):
        return RedirectResponse(url="/?subscribed=rate_limited", status_code=303)

    form = await request.form()
    email = form.get("email", "").strip()

    if not email:
        return RedirectResponse(url="/", status_code=303)

    existing = db.query(NewsletterSubscriber).filter(NewsletterSubscriber.email == email).first()
    if not existing:
        subscriber = NewsletterSubscriber(email=email, is_verified=False)
        db.add(subscriber)
        db.commit()

    return RedirectResponse(url="/?subscribed=true", status_code=303)