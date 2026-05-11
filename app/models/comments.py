"""Comment model with threading and likes support."""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey, Index, UniqueConstraint
from sqlalchemy.orm import relationship
from app.config.database.connection import Base


class Comment(Base):
    __tablename__ = "comments"

    id = Column(Integer, primary_key=True, index=True)
    content = Column(Text, nullable=False)
    is_approved = Column(Boolean, default=False, index=True)
    is_spam = Column(Boolean, default=False, index=True)
    is_pinned = Column(Boolean, default=False)
    like_count = Column(Integer, default=0)
    reply_count = Column(Integer, default=0)
    post_id = Column(Integer, ForeignKey("posts.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    parent_id = Column(Integer, ForeignKey("comments.id", ondelete="CASCADE"), nullable=True)
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    post = relationship("Post", back_populates="comments")
    user = relationship("User", back_populates="comments")
    parent = relationship("Comment", remote_side=[id], back_populates="replies")
    replies = relationship("Comment", back_populates="parent", lazy="select", cascade="all, delete-orphan")
    likes = relationship("CommentLike", back_populates="comment", lazy="dynamic", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_comments_post_approved", "post_id", "is_approved"),
        Index("ix_comments_post_created", "post_id", "created_at"),
        Index("ix_comments_user_created", "user_id", "created_at"),
    )

    def __repr__(self):
        return f"<Comment {self.id} on Post {self.post_id}>"


class CommentLike(Base):
    __tablename__ = "comment_likes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    comment_id = Column(Integer, ForeignKey("comments.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="comment_likes")
    comment = relationship("Comment", back_populates="likes")

    __table_args__ = (
        UniqueConstraint("user_id", "comment_id", name="unique_comment_like"),
    )

    def __repr__(self):
        return f"<CommentLike user={self.user_id} comment={self.comment_id}>"
