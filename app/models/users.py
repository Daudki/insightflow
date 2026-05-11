"""User model with role-based access control and related models."""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, Enum, ForeignKey, Index, UniqueConstraint
from sqlalchemy.orm import relationship
from app.config.database.connection import Base
import enum


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    AUTHOR = "author"
    READER = "reader"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    display_name = Column(String(100), default="")
    bio = Column(Text, default="")
    avatar = Column(String(500), default="")
    role = Column(Enum(UserRole), default=UserRole.READER, nullable=False)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    verification_token = Column(String(255), nullable=True)
    verification_otp = Column(String(6), nullable=True)
    verification_otp_expires = Column(DateTime, nullable=True)
    reset_token = Column(String(255), nullable=True)
    reset_token_expires = Column(DateTime, nullable=True)
    last_login_at = Column(DateTime, nullable=True)
    last_login_ip = Column(String(45), nullable=True)
    timezone = Column(String(50), default="UTC")
    language = Column(String(10), default="en")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    posts = relationship("Post", back_populates="author", lazy="dynamic", cascade="all, delete-orphan")
    comments = relationship("Comment", back_populates="user", lazy="dynamic", cascade="all, delete-orphan")
    bookmarks = relationship("Bookmark", back_populates="user", lazy="dynamic", cascade="all, delete-orphan")
    uploads = relationship("Media", back_populates="uploader", lazy="dynamic")
    notifications = relationship("Notification", back_populates="user", lazy="dynamic", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="user", lazy="dynamic")
    post_revisions = relationship("PostRevision", back_populates="user", lazy="dynamic")
    post_series = relationship("PostSeries", back_populates="author", lazy="dynamic")
    reading_progress = relationship("ReadingProgress", back_populates="user", lazy="dynamic", cascade="all, delete-orphan")
    sessions = relationship("UserSession", back_populates="user", lazy="dynamic", cascade="all, delete-orphan")
    post_likes = relationship("PostLike", back_populates="user", lazy="dynamic", cascade="all, delete-orphan")
    comment_likes = relationship("CommentLike", back_populates="user", lazy="dynamic", cascade="all, delete-orphan")
    blocked_users = relationship("UserBlock", foreign_keys="UserBlock.blocker_id", back_populates="blocker", lazy="dynamic", cascade="all, delete-orphan")
    blocked_by = relationship("UserBlock", foreign_keys="UserBlock.blocked_id", back_populates="blocked", lazy="dynamic")

    @property
    def is_admin(self) -> bool:
        return self.role == UserRole.ADMIN

    @property
    def is_author(self) -> bool:
        return self.role in (UserRole.ADMIN, UserRole.AUTHOR)

    def __repr__(self):
        return f"<User {self.username}>"


class UserSession(Base):
    __tablename__ = "user_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    session_token = Column(String(255), unique=True, nullable=False, index=True)
    refresh_token = Column(String(255), nullable=True)
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(500), nullable=True)
    device_type = Column(String(50), default="")
    is_active = Column(Boolean, default=True)
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_activity_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="sessions")

    __table_args__ = (
        Index("ix_user_sessions_user_active", "user_id", "is_active"),
        Index("ix_user_sessions_expires", "expires_at"),
    )

    def __repr__(self):
        return f"<UserSession user={self.user_id} token={self.session_token[:20]}>"


class UserBlock(Base):
    __tablename__ = "user_blocks"

    id = Column(Integer, primary_key=True, index=True)
    blocker_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    blocked_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    reason = Column(String(500), default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    blocker = relationship("User", foreign_keys=[blocker_id], back_populates="blocked_users")
    blocked = relationship("User", foreign_keys=[blocked_id], back_populates="blocked_by")

    __table_args__ = (
        UniqueConstraint("blocker_id", "blocked_id", name="unique_block"),
    )

    def __repr__(self):
        return f"<UserBlock {self.blocker_id} blocked {self.blocked_id}>"


class UserReport(Base):
    __tablename__ = "user_reports"

    id = Column(Integer, primary_key=True, index=True)
    reporter_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    reported_type = Column(String(50), nullable=False, index=True)
    reported_id = Column(Integer, nullable=False, index=True)
    reason = Column(String(500), nullable=False)
    description = Column(Text, default="")
    status = Column(String(20), default="pending", index=True)
    resolved_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index("ix_user_reports_status_type", "status", "reported_type"),
        Index("ix_user_reports_reported", "reported_type", "reported_id"),
    )

    def __repr__(self):
        return f"<UserReport {self.reported_type}#{self.reported_id} by {self.reporter_id}>"
