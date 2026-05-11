"""Dynamic SEO meta tag generation."""
from app.config.settings import settings
from app.utils.helpers import truncate_text, format_date_iso


def generate_meta_tags(
    title: str = "",
    description: str = "",
    keywords: str = "",
    image: str = "",
    url: str = "",
    article_type: str = "website",
    published_time: str = "",
    author: str = "",
    section: str = "",
) -> dict:
    """
    Generate a complete set of meta tags for SEO, Open Graph, and Twitter Cards.
    Returns a dictionary of tag name -> content pairs.
    """
    site_name = settings.APP_NAME
    default_desc = f"{site_name} - Insightful articles on technology, development, and innovation."
    default_image = f"{settings.APP_URL}/static/images/og-default.jpg"

    meta_title = f"{title} | {site_name}" if title else f"{site_name} - Modern Blog Platform"
    meta_desc = description or default_desc
    meta_image = image or default_image
    meta_url = url or settings.APP_URL

    tags = {
        # Basic Meta
        "title": meta_title[:60],
        "description": truncate_text(meta_desc, 160),
        "keywords": keywords,
        "robots": "index, follow",
        "canonical": meta_url,
        "author": author,

        # Open Graph
        "og:type": "article" if article_type == "article" else "website",
        "og:title": meta_title[:60],
        "og:description": truncate_text(meta_desc, 200),
        "og:image": meta_image,
        "og:url": meta_url,
        "og:site_name": site_name,
        "og:locale": "en_US",

        # Twitter Card
        "twitter:card": "summary_large_image",
        "twitter:title": meta_title[:60],
        "twitter:description": truncate_text(meta_desc, 200),
        "twitter:image": meta_image,
    }

    # Article-specific tags
    if article_type == "article":
        tags["article:published_time"] = published_time
        tags["article:section"] = section
        tags["article:author"] = author

    return tags