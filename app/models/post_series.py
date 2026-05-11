"""Post series model for grouping related posts."""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Boolean, Table
from sqlalchemy.orm import relationship
from app.config.database.connection import Base


class PostSeries(Base):
    __tablename__ = "post_series"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False, index=True)
    slug = Column(String(300), unique=True, index=True, nullable=False)
    description = Column(Text, default="")
    featured_image = Column(String(500), default="")
    author_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    is_active = Column(Boolean, default=True, index=True)
    post_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    author = relationship("User", back_populates="post_series")
    posts = relationship("Post", secondary="series_posts", back_populates="series_list")

    def __repr__(self):
        return f"<PostSeries {self.title}>"


series_posts = Table(
    "series_posts",
    Base.metadata,
    Column("series_id", Integer, ForeignKey("post_series.id", ondelete="CASCADE"), primary_key=True),
    Column("post_id", Integer, ForeignKey("posts.id", ondelete="CASCADE"), primary_key=True),
    Column("order", Integer, default=0),
)
