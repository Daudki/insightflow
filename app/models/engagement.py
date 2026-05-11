"""Engagement models: follows, polls, reading progress."""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Boolean, Float, DateTime, ForeignKey, Index, UniqueConstraint
from sqlalchemy.orm import relationship
from app.config.database.connection import Base


class UserFollow(Base):
    __tablename__ = "user_follows"

    id = Column(Integer, primary_key=True, index=True)
    follower_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    following_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    follower = relationship("User", foreign_keys=[follower_id], backref="following_relations")
    following = relationship("User", foreign_keys=[following_id], backref="follower_relations")

    __table_args__ = (
        UniqueConstraint("follower_id", "following_id", name="unique_follower_following"),
    )

    def __repr__(self):
        return f"<UserFollow follower={self.follower_id} following={self.following_id}>"


class ReadingProgress(Base):
    __tablename__ = "reading_progress"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    post_id = Column(Integer, ForeignKey("posts.id", ondelete="CASCADE"), nullable=False, index=True)
    progress_percentage = Column(Float, default=0.0)
    last_read_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    time_spent_seconds = Column(Integer, default=0)

    user = relationship("User", back_populates="reading_progress")
    post = relationship("Post", back_populates="reading_progress")

    __table_args__ = (
        UniqueConstraint("user_id", "post_id", name="unique_user_post_progress"),
    )

    def __repr__(self):
        return f"<ReadingProgress user={self.user_id} post={self.post_id} progress={self.progress_percentage}%>"


class Poll(Base):
    __tablename__ = "polls"

    id = Column(Integer, primary_key=True, index=True)
    post_id = Column(Integer, ForeignKey("posts.id", ondelete="SET NULL"), nullable=True, index=True)
    question = Column(String(500), nullable=False)
    is_multiple_choice = Column(Boolean, default=False)
    is_closed = Column(Boolean, default=False, index=True)
    expires_at = Column(DateTime, nullable=True)
    total_votes = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    options = relationship("PollOption", back_populates="poll", lazy="select", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_polls_post", "post_id"),
    )

    def __repr__(self):
        return f"<Poll {self.question[:50]}>"


class PollOption(Base):
    __tablename__ = "poll_options"

    id = Column(Integer, primary_key=True, index=True)
    poll_id = Column(Integer, ForeignKey("polls.id", ondelete="CASCADE"), nullable=False, index=True)
    text = Column(String(500), nullable=False)
    vote_count = Column(Integer, default=0)
    sort_order = Column(Integer, default=0)

    poll = relationship("Poll", back_populates="options")
    votes = relationship("PollVote", back_populates="option", lazy="dynamic", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_poll_options_poll_order", "poll_id", "sort_order"),
    )

    def __repr__(self):
        return f"<PollOption {self.text[:40]}>"


class PollVote(Base):
    __tablename__ = "poll_votes"

    id = Column(Integer, primary_key=True, index=True)
    poll_id = Column(Integer, ForeignKey("polls.id", ondelete="CASCADE"), nullable=False, index=True)
    option_id = Column(Integer, ForeignKey("poll_options.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    option = relationship("PollOption", back_populates="votes")

    __table_args__ = (
        UniqueConstraint("poll_id", "user_id", name="unique_poll_user_vote"),
        Index("ix_poll_votes_option", "option_id"),
    )

    def __repr__(self):
        return f"<PollVote user={self.user_id} option={self.option_id}>"
