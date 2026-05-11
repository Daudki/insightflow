"""Static page routes: About, Privacy, Terms, Contact - essential for AdSense."""
from fastapi import APIRouter, Request, Depends
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session
from app.config.database.connection import get_db
from app.auth.dependencies import get_current_user_optional
from app.seo.meta_tags import generate_meta_tags
from app.config.settings import settings
from html import escape

router = APIRouter()


@router.get("/about", response_class=HTMLResponse)
async def about_page(request: Request, db: Session = Depends(get_db)):
    """About Us page - required for AdSense approval."""
    meta = generate_meta_tags(
        title="About Us",
        description=f"Learn about {settings.APP_NAME}, our mission, team, and commitment to delivering quality tech content.",
        url=f"{settings.APP_URL}/about",
    )
    current_user = get_current_user_optional(request, db)
    return request.app.state.templates.TemplateResponse(
        "pages/about.html",
        {
            "request": request,
            "title": f"About Us | {settings.APP_NAME}",
            "app_name": settings.APP_NAME,
            "meta": meta,
            "current_user": current_user,
        },
    )


@router.get("/privacy", response_class=HTMLResponse)
async def privacy_page(request: Request, db: Session = Depends(get_db)):
    """Privacy Policy page - required for AdSense approval."""
    meta = generate_meta_tags(
        title="Privacy Policy",
        description=f"Privacy Policy for {settings.APP_NAME}. Learn how we collect, use, and protect your personal information.",
        url=f"{settings.APP_URL}/privacy",
    )
    current_user = get_current_user_optional(request, db)
    return request.app.state.templates.TemplateResponse(
        "pages/privacy.html",
        {
            "request": request,
            "title": f"Privacy Policy | {settings.APP_NAME}",
            "app_name": settings.APP_NAME,
            "meta": meta,
            "current_user": current_user,
        },
    )


@router.get("/terms", response_class=HTMLResponse)
async def terms_page(request: Request, db: Session = Depends(get_db)):
    """Terms & Conditions page - required for AdSense approval."""
    meta = generate_meta_tags(
        title="Terms & Conditions",
        description=f"Terms and Conditions for using {settings.APP_NAME}. Read our terms of service and community guidelines.",
        url=f"{settings.APP_URL}/terms",
    )
    current_user = get_current_user_optional(request, db)
    return request.app.state.templates.TemplateResponse(
        "pages/terms.html",
        {
            "request": request,
            "title": f"Terms & Conditions | {settings.APP_NAME}",
            "app_name": settings.APP_NAME,
            "meta": meta,
            "current_user": current_user,
        },
    )


@router.get("/contact", response_class=HTMLResponse)
async def contact_page(request: Request, db: Session = Depends(get_db)):
    """Contact page - required for AdSense approval."""
    meta = generate_meta_tags(
        title="Contact Us",
        description=f"Get in touch with the {settings.APP_NAME} team. We'd love to hear from you.",
        url=f"{settings.APP_URL}/contact",
    )
    current_user = get_current_user_optional(request, db)
    return request.app.state.templates.TemplateResponse(
        "pages/contact.html",
        {
            "request": request,
            "title": f"Contact Us | {settings.APP_NAME}",
            "app_name": settings.APP_NAME,
            "meta": meta,
            "current_user": current_user,
        },
    )


@router.post("/contact")
async def contact_submit(request: Request, db: Session = Depends(get_db)):
    """Handle contact form submission."""
    from app.models import ContactMessage
    form = await request.form()
    name = escape(form.get("name", "").strip())[:100]
    email = escape(form.get("email", "").strip())[:255]
    subject = escape(form.get("subject", "").strip())[:255]
    message = escape(form.get("message", "").strip())

    if name and email and message:
        msg = ContactMessage(
            name=name,
            email=email,
            subject=subject,
            message=message,
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent", "")[:500],
        )
        db.add(msg)
        db.commit()

    return request.app.state.templates.TemplateResponse(
        "pages/contact.html",
        {
            "request": request,
            "title": f"Contact Us | {settings.APP_NAME}",
            "app_name": settings.APP_NAME,
            "success": "Thank you for your message! We'll get back to you soon.",
        },
    )