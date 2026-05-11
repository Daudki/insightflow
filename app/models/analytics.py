"""Analytics models for tracking page views, searches, and aggregated stats."""
from datetime import datetime, date
from sqlalchemy import Column, Integer, String, Text, DateTime, Date, ForeignKey, Index, BigInteger, Float
from sqlalchemy.orm import relationship
from app.config.database.connection import Base


class PageView(Base):
    __tablename__ = "page_views"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    path = Column(String(500), nullable=False, index=True)
    query_string = Column(String(500), default="")
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(500), nullable=True)
    referrer = Column(String(500), nullable=True)
    referrer_domain = Column(String(255), nullable=True, index=True)
    country = Column(String(100), nullable=True)
    browser = Column(String(100), nullable=True)
    os = Column(String(100), nullable=True)
    device_type = Column(String(50), nullable=True)
    screen_resolution = Column(String(20), nullable=True)
    time_on_page = Column(Integer, nullable=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    post_id = Column(Integer, ForeignKey("posts.id", ondelete="SET NULL"), nullable=True, index=True)
    session_id = Column(String(100), nullable=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    __table_args__ = (
        Index("ix_page_views_path_date", "path", "created_at"),
        Index("ix_page_views_post_date", "post_id", "created_at"),
        Index("ix_page_views_referrer_date", "referrer_domain", "created_at"),
        Index("ix_page_views_session", "session_id"),
    )

    def __repr__(self):
        return f"<PageView {self.path} at {self.created_at}>"


class PostAnalyticsDaily(Base):
    __tablename__ = "post_analytics_daily"

    id = Column(Integer, primary_key=True, index=True)
    post_id = Column(Integer, ForeignKey("posts.id", ondelete="CASCADE"), nullable=False, index=True)
    date = Column(Date, nullable=False, index=True)
    views = Column(Integer, default=0)
    unique_visitors = Column(Integer, default=0)
    likes = Column(Integer, default=0)
    comments = Column(Integer, default=0)
    bookmarks = Column(Integer, default=0)
    avg_time_on_page = Column(Float, default=0.0)
    total_time_spent = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index("ix_post_analytics_daily_post_date", "post_id", "date", unique=True),
    )

    def __repr__(self):
        return f"<PostAnalyticsDaily post={self.post_id} date={self.date} views={self.views}>"


class SearchLog(Base):
    __tablename__ = "search_logs"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    query = Column(String(500), nullable=False, index=True)
    normalized_query = Column(String(500), nullable=True, index=True)
    result_count = Column(Integer, default=0)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    ip_address = Column(String(45), nullable=True)
    session_id = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    __table_args__ = (
        Index("ix_search_logs_query_date", "normalized_query", "created_at"),
    )

    def __repr__(self):
        return f"<SearchLog {self.query} ({self.result_count} results)>"
