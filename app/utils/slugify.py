"""URL slug generation with uniqueness checking."""
import re
import unicodedata
from sqlalchemy.orm import Session


def slugify(text: str) -> str:
    """
    Convert text to a URL-friendly slug.
    Removes special characters, converts spaces to hyphens.
    """
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    text = text.lower()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[-\s]+", "-", text)
    text = text.strip("-_")
    return text


def generate_unique_slug(text: str, db: Session, model, exclude_id: int = None) -> str:
    """Generate a slug that is unique within the given model's table."""
    base_slug = slugify(text)
    slug = base_slug
    counter = 1

    query = db.query(model).filter(model.slug == slug)
    if exclude_id:
        query = query.filter(model.id != exclude_id)

    while query.first():
        slug = f"{base_slug}-{counter}"
        counter += 1
        query = db.query(model).filter(model.slug == slug)
        if exclude_id:
            query = query.filter(model.id != exclude_id)

    return slug