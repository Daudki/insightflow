"""System models: settings, notifications, audit logs, redirects, tasks."""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey, Index, BigInteger, Float
from sqlalchemy.orm import relationship
from app.config.database.connection import Base


class SiteSetting(Base):
    __tablename__ = "site_settings"

    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(100), unique=True, nullable=False, index=True)
    value = Column(Text, default="")
    setting_type = Column(String(20), default="string")
    group = Column(String(50), default="general", index=True)
    description = Column(String(500), default="")
    is_public = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        Index("ix_site_settings_group_key", "group", "key"),
    )

    def __repr__(self):
        return f"<SiteSetting {self.key}={self.value[:30]}>"


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    type = Column(String(50), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    message = Column(Text, default="")
    link = Column(String(500), default="")
    is_read = Column(Boolean, default=False, index=True)
    is_archived = Column(Boolean, default=False)
    read_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="notifications")

    __table_args__ = (
        Index("ix_notifications_user_read", "user_id", "is_read"),
        Index("ix_notifications_user_created", "user_id", "created_at"),
    )

    def __repr__(self):
        return f"<Notification {self.type}: {self.title}>"


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    action = Column(String(100), nullable=False, index=True)
    resource_type = Column(String(50), nullable=True, index=True)
    resource_id = Column(Integer, nullable=True)
    details = Column(Text, default="")
    old_values = Column(Text, nullable=True)
    new_values = Column(Text, nullable=True)
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    user = relationship("User", back_populates="audit_logs")

    __table_args__ = (
        Index("ix_audit_logs_user_action", "user_id", "action"),
        Index("ix_audit_logs_resource", "resource_type", "resource_id"),
        Index("ix_audit_logs_created_action", "created_at", "action"),
        {"sqlite_autoincrement": True},
    )

    def __repr__(self):
        return f"<AuditLog {self.action} on {self.resource_type}#{self.resource_id}>"


class Redirect(Base):
    __tablename__ = "redirects"

    id = Column(Integer, primary_key=True, index=True)
    old_path = Column(String(500), unique=True, nullable=False, index=True)
    new_path = Column(String(500), nullable=False)
    status_code = Column(Integer, default=301)
    is_active = Column(Boolean, default=True, index=True)
    hit_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<Redirect {self.old_path} -> {self.new_path}>"


class ScheduledTask(Base):
    __tablename__ = "scheduled_tasks"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    task_type = Column(String(100), nullable=False, index=True)
    payload = Column(Text, default="")
    status = Column(String(20), default="pending", index=True)
    priority = Column(Integer, default=0)
    retry_count = Column(Integer, default=0)
    max_retries = Column(Integer, default=3)
    error_message = Column(Text, nullable=True)
    scheduled_at = Column(DateTime, nullable=False, index=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index("ix_scheduled_tasks_status_type", "status", "task_type"),
        Index("ix_scheduled_tasks_scheduled", "scheduled_at", "status"),
    )

    def __repr__(self):
        return f"<ScheduledTask {self.name} [{self.status}]>"


class FailedJob(Base):
    __tablename__ = "failed_jobs"

    id = Column(Integer, primary_key=True, index=True)
    task_type = Column(String(100), nullable=False, index=True)
    payload = Column(Text, default="")
    error_message = Column(Text, nullable=True)
    error_traceback = Column(Text, nullable=True)
    failed_at = Column(DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<FailedJob {self.task_type} at {self.failed_at}>"


class TokenBlacklist(Base):
    """Persistent JWT token blacklist — survives server restart."""
    __tablename__ = "token_blacklist"

    id = Column(Integer, primary_key=True, index=True)
    jti = Column(String(64), unique=True, nullable=False, index=True)
    token_type = Column(String(20), default="access", index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    expires_at = Column(DateTime, nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<TokenBlacklist jti={self.jti[:16]}>"


class LoginAttempt(Base):
    """Persistent record of login attempts for account lockout."""
    __tablename__ = "login_attempts"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), nullable=False, index=True)
    ip_address = Column(String(45), nullable=True)
    was_successful = Column(Boolean, default=False)
    attempted_at = Column(DateTime, default=datetime.utcnow, index=True)

    __table_args__ = (
        Index("ix_login_attempts_email_time", "email", "attempted_at"),
    )

    def __repr__(self):
        return f"<LoginAttempt {self.email} at {self.attempted_at}>"
