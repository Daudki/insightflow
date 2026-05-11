"""Structured data / Schema.org markup generation."""
import json
from app.config.settings import settings


def generate_article_schema(post, author_name: str = "", category_name: str = "") -> str:
    """Generate JSON-LD schema markup for a blog post."""
    schema = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": post.title,
        "description": post.meta_description or post.excerpt,
        "image": post.featured_image or f"{settings.APP_URL}/static/images/og-default.jpg",
        "author": {
            "@type": "Person",
            "name": author_name or post.author.display_name or post.author.username,
        },
        "publisher": {
            "@type": "Organization",
            "name": settings.APP_NAME,
            "logo": {
                "@type": "ImageObject",
                "url": f"{settings.APP_URL}/static/images/logo.png",
            },
        },
        "url": f"{settings.APP_URL}/blog/{post.slug}",
        "datePublished": post.published_at.isoformat() if post.published_at else None,
        "dateModified": post.updated_at.isoformat() if post.updated_at else None,
        "mainEntityOfPage": {
            "@type": "WebPage",
            "@id": f"{settings.APP_URL}/blog/{post.slug}",
        },
    }
    if category_name:
        schema["articleSection"] = category_name

    # Remove None values
    schema = {k: v for k, v in schema.items() if v is not None}
    return json.dumps(schema, indent=2)


def generate_website_schema() -> str:
    """Generate JSON-LD schema for the website itself."""
    schema = {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": settings.APP_NAME,
        "url": settings.APP_URL,
        "potentialAction": {
            "@type": "SearchAction",
            "target": f"{settings.APP_URL}/search?q={{search_term_string}}",
            "query-input": "required name=search_term_string",
        },
    }
    return json.dumps(schema, indent=2)


def generate_organization_schema() -> str:
    """Generate JSON-LD schema for the organization."""
    schema = {
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": settings.APP_NAME,
        "url": settings.APP_URL,
        "logo": f"{settings.APP_URL}/static/images/logo.png",
        "sameAs": [
            "https://twitter.com/insightflow",
            "https://github.com/insightflow",
        ],
    }
    return json.dumps(schema, indent=2)


def generate_breadcrumb_schema(items: list) -> str:
    """Generate breadcrumb schema from a list of (name, url) tuples."""
    schema = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": i + 1,
                "name": name,
                "item": url,
            }
            for i, (name, url) in enumerate(items)
        ],
    }
    return json.dumps(schema, indent=2)