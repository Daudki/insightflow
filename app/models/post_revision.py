"""Post revision model for version history."""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship
from app.config.database.connection import Base


class PostRevision(Base):
    __tablename__ = "post_revisions"

    id = Column(Integer, primary_key=True, index=True)
    post_id = Column(Integer, ForeignKey("posts.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)
    excerpt = Column(Text, default="")
    change_summary = Column(String(500), default="")
    version = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)

    post = relationship("Post", back_populates="revisions")
    user = relationship("User", back_populates="post_revisions")

    __table_args__ = (
        Index("ix_post_revisions_post_version", "post_id", "version"),
    )

    def __repr__(self):
        return f"<PostRevision post={self.post_id} v{self.version}>"
