"""Dynamic sitemap.xml generation."""
from datetime import datetime
from app.config.settings import settings


def generate_sitemap(posts: list, categories: list, tags: list) -> str:
    """
    Generate a complete sitemap.xml string from posts, categories, and tags.
    Each item should be an object with slug and updated_at/published_at attributes.
    """
    lines = ['<?xml version="1.0" encoding="UTF-8"?>']
    lines.append('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">')

    # Homepage
    lines.append("  <url>")
    lines.append(f"    <loc>{settings.APP_URL}/</loc>")
    lines.append(f"    <changefreq>daily</changefreq>")
    lines.append(f"    <priority>1.0</priority>")
    lines.append("  </url>")

    # Static pages
    static_pages = [
        ("/about", "monthly", "0.5"),
        ("/privacy", "monthly", "0.3"),
        ("/terms", "monthly", "0.3"),
        ("/contact", "monthly", "0.5"),
    ]
    for path, freq, priority in static_pages:
        lines.append("  <url>")
        lines.append(f"    <loc>{settings.APP_URL}{path}</loc>")
        lines.append(f"    <changefreq>{freq}</changefreq>")
        lines.append(f"    <priority>{priority}</priority>")
        lines.append("  </url>")

    # Blog posts
    for post in posts:
        if hasattr(post, "status") and post.status.value != "published":
            continue
        lastmod = (post.updated_at or post.published_at or datetime.utcnow()).strftime("%Y-%m-%d")
        lines.append("  <url>")
        lines.append(f"    <loc>{settings.APP_URL}/blog/{post.slug}</loc>")
        lines.append(f"    <lastmod>{lastmod}</lastmod>")
        lines.append(f"    <changefreq>weekly</changefreq>")
        lines.append(f"    <priority>0.8</priority>")
        lines.append("  </url>")

    # Categories
    for cat in categories:
        lines.append("  <url>")
        lines.append(f"    <loc>{settings.APP_URL}/category/{cat.slug}</loc>")
        lines.append(f"    <changefreq>weekly</changefreq>")
        lines.append(f"    <priority>0.6</priority>")
        lines.append("  </url>")

    # Tags
    for tag in tags:
        lines.append("  <url>")
        lines.append(f"    <loc>{settings.APP_URL}/tag/{tag.slug}</loc>")
        lines.append(f"    <changefreq>weekly</changefreq>")
        lines.append(f"    <priority>0.5</priority>")
        lines.append("  </url>")

    lines.append("</urlset>")
    return "\n".join(lines)