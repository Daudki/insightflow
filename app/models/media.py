"""Media/uploaded files management with folder organization."""
from datetime import datetime
from sqlalchemy import Column, Integer, String, BigInteger, DateTime, ForeignKey, Text, Index, UniqueConstraint
from sqlalchemy.orm import relationship
from app.config.database.connection import Base


class MediaFolder(Base):
    __tablename__ = "media_folders"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    slug = Column(String(120), nullable=False)
    description = Column(String(500), default="")
    parent_id = Column(Integer, ForeignKey("media_folders.id", ondelete="CASCADE"), nullable=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    parent = relationship("MediaFolder", remote_side=[id], back_populates="children")
    children = relationship("MediaFolder", back_populates="parent", lazy="select", cascade="all, delete-orphan")
    files = relationship("Media", back_populates="folder", lazy="dynamic")

    __table_args__ = (
        UniqueConstraint("slug", "parent_id", name="unique_folder_slug_per_parent"),
        Index("ix_media_folders_user", "user_id"),
    )

    def __repr__(self):
        return f"<MediaFolder {self.name}>"


class Media(Base):
    __tablename__ = "media"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    filepath = Column(String(500), nullable=False)
    filesize = Column(BigInteger, default=0)
    mime_type = Column(String(100), default="application/octet-stream")
    uploaded_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    folder_id = Column(Integer, ForeignKey("media_folders.id", ondelete="SET NULL"), nullable=True, index=True)
    alt_text = Column(String(500), default="")
    caption = Column(Text, default="")
    width = Column(Integer, nullable=True)
    height = Column(Integer, nullable=True)
    is_used = Column(Integer, default=0)
    usage_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    uploader = relationship("User", back_populates="uploads")
    folder = relationship("MediaFolder", back_populates="files")

    __table_args__ = (
        Index("ix_media_uploaded_by_created", "uploaded_by", "created_at"),
        Index("ix_media_folder_mime", "folder_id", "mime_type"),
    )

    def __repr__(self):
        return f"<Media {self.filename}>"
