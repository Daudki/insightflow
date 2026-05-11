"""Business logic for post management."""
from datetime import datetime
from typing import List, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from app.models import Post, PostStatus
from app.models import Category
from app.models import Tag
from app.utils.slugify import generate_unique_slug
from app.utils.helpers import get_reading_time, generate_excerpt


class PostService:
    """Handles all post-related business logic."""

    @staticmethod
    def create_post(
        db: Session,
        title: str,
        content: str,
        author_id: int,
        category_id: Optional[int] = None,
        tag_names: Optional[List[str]] = None,
        status: PostStatus = PostStatus.DRAFT,
        excerpt: str = "",
        featured_image: str = "",
        meta_title: str = "",
        meta_description: str = "",
        meta_keywords: str = "",
        is_featured: bool = False,
        scheduled_at: Optional[datetime] = None,
    ) -> Post:
        """Create a new blog post with all SEO fields."""
        slug = generate_unique_slug(title, db, Post)
        reading_time = get_reading_time(content)
        auto_excerpt = excerpt or generate_excerpt(content)

        post = Post(
            title=title,
            slug=slug,
            content=content,
            excerpt=auto_excerpt,
            featured_image=featured_image,
            meta_title=meta_title or title,
            meta_description=meta_description or auto_excerpt,
            meta_keywords=meta_keywords,
            status=status,
            is_featured=is_featured,
            reading_time=reading_time,
            author_id=author_id,
            category_id=category_id,
            scheduled_at=scheduled_at,
            published_at=datetime.utcnow() if status == PostStatus.PUBLISHED else None,
        )
        db.add(post)
        db.flush()

        # Handle tags
        if tag_names:
            for tag_name in tag_names:
                tag_name = tag_name.strip().lower()
                if tag_name:
                    tag = db.query(Tag).filter(Tag.slug == tag_name.replace(" ", "-")).first()
                    if not tag:
                        tag = Tag(name=tag_name, slug=tag_name.replace(" ", "-"))
                        db.add(tag)
                        db.flush()
                    if tag not in post.tags:
                        post.tags.append(tag)

        return post

    @staticmethod
    def get_published_posts(
        db: Session, page: int = 1, per_page: int = 9
    ) -> Tuple[List[Post], int]:
        """Get paginated published posts."""
        query = db.query(Post).filter(Post.status == PostStatus.PUBLISHED)
        total = query.count()
        posts = (
            query.order_by(Post.published_at.desc())
            .offset((page - 1) * per_page)
            .limit(per_page)
            .all()
        )
        return posts, total

    @staticmethod
    def get_featured_posts(db: Session, limit: int = 3) -> List[Post]:
        """Get featured posts for the homepage."""
        return (
            db.query(Post)
            .filter(Post.status == PostStatus.PUBLISHED, Post.is_featured == True)
            .order_by(Post.published_at.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_trending_posts(db: Session, limit: int = 5) -> List[Post]:
        """Get trending posts based on view count."""
        return (
            db.query(Post)
            .filter(Post.status == PostStatus.PUBLISHED)
            .order_by(Post.view_count.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def search_posts(
        db: Session, query_text: str, page: int = 1, per_page: int = 9
    ) -> Tuple[List[Post], int]:
        """Full-text search across post titles and content."""
        search_filter = f"%{query_text}%"
        query = db.query(Post).filter(
            Post.status == PostStatus.PUBLISHED,
            (Post.title.ilike(search_filter) | Post.content.ilike(search_filter)),
        )
        total = query.count()
        posts = (
            query.order_by(Post.published_at.desc())
            .offset((page - 1) * per_page)
            .limit(per_page)
            .all()
        )
        return posts, total

    @staticmethod
    def increment_view_count(db: Session, post: Post) -> None:
        """Increment the view counter for a post."""
        post.view_count = (post.view_count or 0) + 1
        db.commit()
