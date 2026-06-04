"""Install FastAPI module aliases so existing route modules run on Flask."""
import sys
import types

from app import flask_compat as compat_module


def install_fastapi_shim() -> None:
    """Map fastapi / starlette import paths to app.flask_compat."""
    sys.modules["fastapi"] = compat_module

    fastapi_responses = types.ModuleType("fastapi.responses")
    for name in ("HTMLResponse", "RedirectResponse", "JSONResponse", "Response"):
        setattr(fastapi_responses, name, getattr(compat_module, name))
    sys.modules["fastapi.responses"] = fastapi_responses

    fastapi_security = types.ModuleType("fastapi.security")
    fastapi_security.HTTPBearer = compat_module.HTTPBearer
    fastapi_security.HTTPAuthorizationCredentials = compat_module.HTTPAuthorizationCredentials
    sys.modules["fastapi.security"] = fastapi_security

    fastapi_staticfiles = types.ModuleType("fastapi.staticfiles")
    fastapi_staticfiles.StaticFiles = compat_module.StaticFiles
    sys.modules["fastapi.staticfiles"] = fastapi_staticfiles

    starlette_sessions = types.ModuleType("starlette.middleware.sessions")
    starlette_sessions.SessionMiddleware = type("SessionMiddleware", (), {})
    sys.modules["starlette.middleware.sessions"] = starlette_sessions
