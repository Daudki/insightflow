"""Newsletter models: subscribers, campaigns, and delivery logs."""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship
from app.config.database.connection import Base


class NewsletterSubscriber(Base):
    __tablename__ = "newsletter_subscribers"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    name = Column(String(100), default="")
    is_active = Column(Boolean, default=True)
    verification_token = Column(String(255), nullable=True)
    is_verified = Column(Boolean, default=False)
    subscribed_at = Column(DateTime, default=datetime.utcnow)
    unsubscribed_at = Column(DateTime, nullable=True)

    def __repr__(self):
        return f"<Subscriber {self.email}>"


class NewsletterCampaign(Base):
    __tablename__ = "newsletter_campaigns"

    id = Column(Integer, primary_key=True, index=True)
    subject = Column(String(255), nullable=False)
    preview_text = Column(String(255), default="")
    content = Column(Text, nullable=False)
    status = Column(String(20), default="draft", index=True)
    sent_count = Column(Integer, default=0)
    open_count = Column(Integer, default=0)
    click_count = Column(Integer, default=0)
    scheduled_at = Column(DateTime, nullable=True)
    sent_at = Column(DateTime, nullable=True)
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    logs = relationship("NewsletterLog", back_populates="campaign", lazy="dynamic", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<NewsletterCampaign {self.subject}>"


class NewsletterLog(Base):
    __tablename__ = "newsletter_logs"

    id = Column(Integer, primary_key=True, index=True)
    campaign_id = Column(Integer, ForeignKey("newsletter_campaigns.id", ondelete="CASCADE"), nullable=False, index=True)
    subscriber_id = Column(Integer, ForeignKey("newsletter_subscribers.id", ondelete="CASCADE"), nullable=False, index=True)
    sent_at = Column(DateTime, default=datetime.utcnow)
    opened_at = Column(DateTime, nullable=True)
    clicked_at = Column(DateTime, nullable=True)

    campaign = relationship("NewsletterCampaign", back_populates="logs")

    __table_args__ = (
        Index("ix_newsletter_logs_campaign", "campaign_id"),
        Index("ix_newsletter_logs_subscriber", "subscriber_id"),
    )

    def __repr__(self):
        return f"<NewsletterLog campaign={self.campaign_id} sub={self.subscriber_id}>"
