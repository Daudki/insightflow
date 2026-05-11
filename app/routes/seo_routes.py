"""SEO-specific routes: robots.txt, sitemap.xml, RSS feed."""
from fastapi import APIRouter, Response, Depends
from sqlalchemy.orm import Session
from app.config.database.connection import get_db
from app.models import Post, PostStatus
from app.models import Category
from app.models import Tag
from app.seo.sitemap import generate_sitemap
from app.config.settings import settings
from app.utils.helpers import format_date
from xml.sax.saxutils import escape as xml_escape

router = APIRouter()


@router.get("/robots.txt")
async def robots_txt():
    """Generate robots.txt for search engine crawlers."""
    lines = [
        "User-agent: *",
        "Allow: /",
        "Disallow: /admin/",
        "Disallow: /api/",
        "Disallow: /auth/",
        "",
        f"Sitemap: {settings.APP_URL}/sitemap.xml",
        "",
    ]
    return Response(content="\n".join(lines), media_type="text/plain")


@router.get("/sitemap.xml")
async def sitemap_xml(db: Session = Depends(get_db)):
    """Generate dynamic sitemap.xml for search engines."""
    posts = db.query(Post).filter(Post.status == PostStatus.PUBLISHED).all()
    categories = db.query(Category).all()
    tags = db.query(Tag).all()

    sitemap = generate_sitemap(posts, categories, tags)
    return Response(content=sitemap, media_type="application/xml")


@router.get("/rss.xml")
async def rss_feed(db: Session = Depends(get_db)):
    """Generate RSS feed for blog posts."""
    posts = (
        db.query(Post)
        .filter(Post.status == PostStatus.PUBLISHED)
        .order_by(Post.published_at.desc())
        .limit(20)
        .all()
    )

    items = ""
    for post in posts:
        pub_date = post.published_at.strftime('%a, %d %b %Y %H:%M:%S GMT') if post.published_at else ''
        author_name = xml_escape(post.author.display_name or post.author.username or '')
        category_tag = f"<category>{xml_escape(post.category.name)}</category>" if post.category else ""
        items += f"""
        <item>
            <title>{xml_escape(post.title)}</title>
            <link>{settings.APP_URL}/blog/{post.slug}</link>
            <description>{xml_escape(post.excerpt or '')}</description>
            <pubDate>{pub_date}</pubDate>
            <guid>{settings.APP_URL}/blog/{post.slug}</guid>
            <author>{author_name}</author>
            {category_tag}
        </item>"""

    rss = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
    <channel>
        <title>{xml_escape(settings.APP_NAME)}</title>
        <link>{settings.APP_URL}</link>
        <description>Latest articles from {xml_escape(settings.APP_NAME)}</description>
        <language>en-us</language>
        <atom:link href="{settings.APP_URL}/rss.xml" rel="self" type="application/rss+xml"/>
        {items}
    </channel>
</rss>"""

    return Response(content=rss, media_type="application/xml")


@router.get("/.well-known/security.txt")
async def security_txt():
    """Security.txt for vulnerability disclosure."""
    content = (
        "Contact: mailto:security@insightflow.com\n"
        "Expires: 2027-01-01T00:00:00.000Z\n"
        "Preferred-Languages: en\n"
        "Canonical: https://insightflow.com/.well-known/security.txt\n"
        "Policy: https://insightflow.com/security-policy\n"
    )
    return Response(content=content, media_type="text/plain")