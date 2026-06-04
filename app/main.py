"""
InsightFlow Blog Platform - Main Application Entry Point
========================================================
Flask application with Jinja2 templates, authentication, SEO optimization,
and full blogging capabilities.
"""
import secrets
import sys
from pathlib import Path
from types import SimpleNamespace

# MindLens (optional): local cognitive-mirror package on PYTHONPATH
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "cognitive-mirror"))

# FastAPI-style imports in route modules resolve to flask_compat
from app.fastapi_shim import install_fastapi_shim

install_fastapi_shim()

from flask import Flask, abort, jsonify, request, send_from_directory, url_for as flask_url_for

from app.config.settings import settings
from app.config.database.connection import init_db
from app.config.database.seed import seed_database
from app.flask_compat import Templates, register_error_handlers
from app.middleware.security_middleware import init_security
from app.routes import all_routers

# Create Flask app with built-in static support and template folder.
static_dir = Path(__file__).parent / "static"
templates_dir = Path(__file__).parent / "templates"
app = Flask(
    __name__,
    static_folder=str(static_dir),
    static_url_path="/static",
    template_folder=str(templates_dir),
)

# Validate settings in production
if settings.is_production:
    settings.validate_production_settings()

if not settings.SESSION_SECRET_KEY:
    if settings.is_production:
        raise RuntimeError("SESSION_SECRET_KEY is required. Set it in .env")
    settings.SESSION_SECRET_KEY = secrets.token_hex(32)
    print("Warning: SESSION_SECRET_KEY was not set. Using a temporary development secret.")
app.secret_key = settings.SESSION_SECRET_KEY
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SECURE"] = settings.is_production

# Upload directory
upload_dir = Path(settings.UPLOAD_DIR)
upload_dir.mkdir(exist_ok=True)

# Templates and custom filters
app.state = SimpleNamespace()
app.state.templates = Templates(app)
app.jinja_env.filters["format_date"] = lambda dt: dt.strftime("%B %d, %Y") if dt else ""
app.jinja_env.filters["truncate"] = lambda text, n=160: (text[: n - 3] + "...") if len(text) > n else text


def safe_html_filter(html_content: str) -> str:
    from app.utils.validators import sanitize_html

    return sanitize_html(html_content) if html_content else ""


app.jinja_env.filters["safe_html"] = safe_html_filter

def get_csrf_token(request_obj=None):
    if request_obj is None:
        try:
            return request.cookies.get("csrf_token", "")
        except RuntimeError:
            return ""
    return getattr(request_obj, "cookies", {}).get("csrf_token", "")

app.jinja_env.globals["get_csrf_token"] = get_csrf_token


def url_for(endpoint: str, **values):
    """Support Starlette-style url_for('static', path='...') in templates."""
    if endpoint == "static" and "path" in values:
        values = dict(values)
        values["filename"] = values.pop("path")
    return flask_url_for(endpoint, **values)


app.jinja_env.globals["url_for"] = url_for
app.jinja_env.globals["app_url"] = settings.APP_URL

# Security middleware and API error formatting
init_security(app)
register_error_handlers(app)


@app.route("/uploads/<path:filename>")
def uploads(filename):
    return send_from_directory(str(upload_dir), filename)


# Register all blueprints (from FastAPI-style APIRouter modules)
for router in all_routers:
    app.register_blueprint(router.bp)


@app.errorhandler(404)
def not_found_handler(exc):
    return app.state.templates.TemplateResponse(
        "base.html",
        {
            "request": request,
            "title": "Page Not Found",
            "app_name": settings.APP_NAME,
            "error": "The page you're looking for doesn't exist.",
            "current_user": None,
        },
        status_code=404,
    )


def startup():
    """Initialize database and load persisted security state on first request."""
    if app.config.get("startup_done"):
        return
    init_db()
    from app.config.database.connection import SessionLocal

    db = SessionLocal()
    try:
        try:
            seed_database(db)
        except Exception as _seed_exc:
            print(f"Warning: database seeding failed: {_seed_exc}")
        try:
            from app.auth.security_utils import load_persisted_blacklist

            load_persisted_blacklist(db)
        except Exception as _blk_exc:
            print(f"Warning: loading persisted blacklist failed: {_blk_exc}")
    finally:
        db.close()
    app.config["startup_done"] = True
    print(f"🚀 {settings.APP_NAME} started successfully!")
    print(f"   Environment: {settings.APP_ENV}")
    print(f"   Database: {'configured' if settings.DATABASE_URL else 'not configured'}")
    print(f"   URL: {settings.APP_URL}")


@app.before_request
def ensure_startup():
    startup()


@app.route("/health")
def health_check():
    if settings.is_production:
        client_host = request.remote_addr or ""
        if client_host not in ("127.0.0.1", "::1", "localhost"):
            abort(404)
    return jsonify({"status": "healthy"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=settings.DEBUG)
