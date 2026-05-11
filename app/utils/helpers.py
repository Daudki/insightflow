"""General utility helpers."""
import markdown
import secrets


def render_markdown(text: str) -> str:
    """Convert Markdown text to HTML with extensions."""
    md = markdown.Markdown(
        extensions=["extra", "codehilite", "toc", "nl2br", "fenced_code"],
        extension_configs={
            "codehilite": {"css_class": "highlight", "linenums": False},
        },
    )
    return md.convert(text)


def truncate_text(text: str, max_length: int = 160) -> str:
    """Truncate text to a maximum length, adding ellipsis."""
    if len(text) <= max_length:
        return text
    return text[: max_length - 3].rsplit(" ", 1)[0] + "..."


def generate_excerpt(content: str, max_length: int = 200) -> str:
    """Generate a clean excerpt from HTML/Markdown content."""
    import re
    # Strip HTML tags
    clean = re.sub(r"<[^>]+>", "", content)
    # Strip Markdown syntax
    clean = re.sub(r"[#*`_~\[\]()!]", "", clean)
    return truncate_text(clean.strip(), max_length)


def format_date(dt) -> str:
    """Format a datetime object for display."""
    if dt is None:
        return ""
    return dt.strftime("%B %d, %Y")


def format_date_iso(dt) -> str:
    """Format a datetime for ISO 8601 (SEO)."""
    if dt is None:
        return ""
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def get_reading_time(content: str) -> int:
    """Estimate reading time from content string."""
    word_count = len(content.split()) if content else 0
    return max(1, word_count // 200)


def generate_csrf_token() -> str:
    """Generate a cryptographically secure CSRF token."""
    return secrets.token_hex(32)