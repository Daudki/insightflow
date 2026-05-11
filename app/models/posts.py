"""Post model with full SEO support and related content models."""
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Text, Boolean, DateTime, ForeignKey,
    Index, Enum, Table, Float, UniqueConstraint
)
from sqlalchemy.orm import relationship
from app.config.database.connection import Base
import enum


class PostStatus(str, enum.Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    SCHEDULED = "scheduled"
    ARCHIVED = "archived"


post_tags = Table(
    "post_tags",
    Base.metadata,
    Column("post_id", Integer, ForeignKey("posts.id", ondelete="CASCADE"), primary_key=True),
    Column("tag_id", Integer, ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True),
)


class Post(Base):
    __tablename__ = "posts"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False, index=True)
    slug = Column(String(300), unique=True, index=True, nullable=False)
    content = Column(Text, nullable=False)
    excerpt = Column(Text, default="")
    featured_image = Column(String(500), default="")
    meta_title = Column(String(255), default="")
    meta_description = Column(String(500), default="")
    meta_keywords = Column(String(500), default="")
    canonical_url = Column(String(500), default="")
    og_title = Column(String(255), default="")
    og_description = Column(String(500), default="")
    og_image = Column(String(500), default="")
    status = Column(Enum(PostStatus), default=PostStatus.DRAFT, nullable=False, index=True)
    is_featured = Column(Boolean, default=False, index=True)
    is_pinned = Column(Boolean, default=False, index=True)
    is_sponsored = Column(Boolean, default=False)
    allow_comments = Column(Boolean, default=True)
    reading_time = Column(Integer, default=0)
    view_count = Column(Integer, default=0)
    like_count = Column(Integer, default=0)
    comment_count = Column(Integer, default=0)
    share_count = Column(Integer, default=0)
    word_count = Column(Integer, default=0)
    published_at = Column(DateTime, nullable=True, index=True)
    scheduled_at = Column(DateTime, nullable=True)
    author_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    category_id = Column(Integer, ForeignKey("categories.id", ondelete="SET NULL"), nullable=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    author = relationship("User", back_populates="posts")
    category = relationship("Category", back_populates="posts")
    tags = relationship("Tag", secondary=post_tags, back_populates="posts")
    comments = relationship("Comment", back_populates="post", lazy="dynamic", cascade="all, delete-orphan")
    bookmarks = relationship("Bookmark", back_populates="post", lazy="dynamic", cascade="all, delete-orphan")
    revisions = relationship("PostRevision", back_populates="post", lazy="dynamic", cascade="all, delete-orphan")
    reading_progress = relationship("ReadingProgress", back_populates="post", lazy="dynamic", cascade="all, delete-orphan")
    images = relationship("PostImage", back_populates="post", lazy="dynamic", cascade="all, delete-orphan")
    meta_fields = relationship("PostMeta", back_populates="post", lazy="dynamic", cascade="all, delete-orphan")
    related_from = relationship("PostRelated", foreign_keys="PostRelated.post_id", back_populates="post", lazy="dynamic", cascade="all, delete-orphan")
    likes = relationship("PostLike", back_populates="post", lazy="dynamic", cascade="all, delete-orphan")
    series_list = relationship("PostSeries", secondary="series_posts", back_populates="posts")

    __table_args__ = (
        Index("ix_posts_status_published", "status", "published_at"),
        Index("ix_posts_author_status", "author_id", "status"),
        Index("ix_posts_category_status", "category_id", "status"),
    )

    def calculate_reading_time(self) -> int:
        word_count = len(self.content.split()) if self.content else 0
        return max(1, word_count // 200)

    def __repr__(self):
        return f"<Post {self.title}>"


class PostMeta(Base):
    __tablename__ = "post_meta"

    id = Column(Integer, primary_key=True, index=True)
    post_id = Column(Integer, ForeignKey("posts.id", ondelete="CASCADE"), nullable=False, index=True)
    key = Column(String(100), nullable=False)
    value = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    post = relationship("Post", back_populates="meta_fields")

    __table_args__ = (
        UniqueConstraint("post_id", "key", name="unique_post_meta"),
        Index("ix_post_meta_key", "key"),
    )

    def __repr__(self):
        return f"<PostMeta {self.key}={self.value[:30]}>"


class PostImage(Base):
    __tablename__ = "post_images"

    id = Column(Integer, primary_key=True, index=True)
    post_id = Column(Integer, ForeignKey("posts.id", ondelete="CASCADE"), nullable=False, index=True)
    media_id = Column(Integer, ForeignKey("media.id", ondelete="SET NULL"), nullable=True)
    url = Column(String(500), nullable=False)
    alt_text = Column(String(500), default="")
    caption = Column(Text, default="")
    sort_order = Column(Integer, default=0)
    width = Column(Integer, nullable=True)
    height = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    post = relationship("Post", back_populates="images")

    __table_args__ = (
        Index("ix_post_images_post_order", "post_id", "sort_order"),
    )

    def __repr__(self):
        return f"<PostImage {self.url} for Post {self.post_id}>"


class PostRelated(Base):
    __tablename__ = "post_related"

    id = Column(Integer, primary_key=True, index=True)
    post_id = Column(Integer, ForeignKey("posts.id", ondelete="CASCADE"), nullable=False, index=True)
    related_post_id = Column(Integer, ForeignKey("posts.id", ondelete="CASCADE"), nullable=False, index=True)
    relation_type = Column(String(50), default="manual")
    sort_order = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    post = relationship("Post", foreign_keys=[post_id], back_populates="related_from")

    __table_args__ = (
        UniqueConstraint("post_id", "related_post_id", name="unique_related_pair"),
        Index("ix_post_related_type", "relation_type"),
    )

    def __repr__(self):
        return f"<PostRelated {self.post_id} -> {self.related_post_id}>"


class PostLike(Base):
    __tablename__ = "post_likes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    post_id = Column(Integer, ForeignKey("posts.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="post_likes")
    post = relationship("Post", back_populates="likes")

    __table_args__ = (
        UniqueConstraint("user_id", "post_id", name="unique_post_like"),
    )

    def __repr__(self):
        return f"<PostLike user={self.user_id} post={self.post_id}>"


class Bookmark(Base):
    __tablename__ = "bookmarks"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    post_id = Column(Integer, ForeignKey("posts.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="bookmarks")
    post = relationship("Post", back_populates="bookmarks")

    __table_args__ = (
        Index("ix_bookmark_user_post", "user_id", "post_id", unique=True),
    )
