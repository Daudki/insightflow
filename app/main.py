"""
InsightFlow Blog Platform - Main Application Entry Point
========================================================
FastAPI application with Jinja2 templates, authentication, SEO optimization,
and full blogging capabilities.
"""
from fastapi import FastAPI, Request, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from starlette.middleware.sessions import SessionMiddleware
from pathlib import Path
import os

from app.config.settings import settings
from app.config.database.connection import init_db
from app.config.database.seed import seed_database
from app.routes import all_routers
from app.middleware.security_middleware import (
    SecurityHeadersMiddleware,
    RateLimitMiddleware,
    CSRFMiddleware,
)

# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    description="A modern, SEO-optimized blogging platform built with FastAPI",
    version="1.0.0",
    docs_url="/api/docs" if settings.DEBUG else None,
    redoc_url="/api/redoc" if settings.DEBUG else None,
)

# Validate settings in production
if settings.is_production:
    settings.validate_production_settings()

# Session middleware must come before security middleware (outer wraps inner)
if not settings.SESSION_SECRET_KEY:
    raise RuntimeError("SESSION_SECRET_KEY is required. Set it in .env")
app.add_middleware(SessionMiddleware, secret_key=settings.SESSION_SECRET_KEY, max_age=86400, same_site="lax", https_only=settings.is_production)

# Security middleware (inner — runs after session is established)
app.add_middleware(RateLimitMiddleware, max_requests=settings.RATE_LIMIT_PER_MINUTE)
app.add_middleware(CSRFMiddleware)
app.add_middleware(SecurityHeadersMiddleware)

# Static files
static_dir = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

# Upload directory
upload_dir = Path(settings.UPLOAD_DIR)
upload_dir.mkdir(exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(upload_dir)), name="uploads")

# Jinja2 templates via Starlette
from starlette.templating import Jinja2Templates

templates_dir = Path(__file__).parent / "templates"
templates = Jinja2Templates(directory=str(templates_dir))

# Custom template filters
templates.env.filters["format_date"] = lambda dt: dt.strftime("%B %d, %Y") if dt else ""
templates.env.filters["truncate"] = lambda text, n=160: (text[:n-3] + "...") if len(text) > n else text

# Safe HTML filter — re-sanitizes content at render time to prevent stored XSS
def safe_html_filter(html_content: str) -> str:
    from app.utils.validators import sanitize_html
    return sanitize_html(html_content) if html_content else ""

templates.env.filters["safe_html"] = safe_html_filter

# Add csrf_token global for templates
templates.env.globals["get_csrf_token"] = lambda request: request.cookies.get("csrf_token", "") if request else ""
templates.env.globals["app_url"] = settings.APP_URL

# Store templates on app state
app.state.templates = templates

# Register all routers
for router in all_routers:
    app.include_router(router)


# Custom 404 handler
@app.exception_handler(404)
async def not_found_handler(request: Request, exc):
    return templates.TemplateResponse(
        "base.html",
        {"request": request, "title": "Page Not Found", "app_name": settings.APP_NAME, "error": "The page you're looking for doesn't exist.", "current_user": None},
        status_code=404,
    )


# Startup event: initialize database and seed data
@app.on_event("startup")
async def startup():
    """Initialize database and load persisted security state on startup."""
    init_db()
    from app.config.database.connection import SessionLocal
    db = SessionLocal()
    try:
        seed_database(db)
        from app.auth.security_utils import load_persisted_blacklist
        load_persisted_blacklist(db)
    finally:
        db.close()
    print(f"🚀 {settings.APP_NAME} started successfully!")
    print(f"   Environment: {settings.APP_ENV}")
    print(f"   Database: {'configured' if settings.DATABASE_URL else 'not configured'}")
    print(f"   URL: {settings.APP_URL}")


# Health check endpoint
@app.get("/health")
async def health_check(request: Request):
    """Health check — restricted to localhost in production."""
    if settings.is_production:
        client_host = request.client.host if request.client else ""
        if client_host not in ("127.0.0.1", "::1", "localhost"):
            raise HTTPException(status_code=404, detail="Not found")
    return {"status": "healthy"}


# Run with uvicorn
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
    )