"""Register all route modules."""
from app.routes.auth_routes import router as auth_router
from app.routes.blog_routes import router as blog_router
from app.routes.admin_routes import router as admin_router
from app.routes.page_routes import router as page_router
from app.routes.api_routes import router as api_router
from app.routes.seo_routes import router as seo_router
from app.routes.profile_routes import router as profile_router
from app.routes.media_routes import router as media_router
from app.routes.poll_routes import router as poll_router
from app.routes.series_routes import router as series_router
from app.routes.notification_routes import router as notification_router
from app.routes.cognitive_mirror_routes import router as cognitive_mirror_router

all_routers = [
    auth_router,
    blog_router,
    admin_router,
    page_router,
    api_router,
    seo_router,
    profile_router,
    media_router,
    poll_router,
    series_router,
    notification_router,
    cognitive_mirror_router,
]