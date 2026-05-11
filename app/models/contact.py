"""Contact message model for the contact form."""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, Index
from app.config.database.connection import Base


class ContactMessage(Base):
    __tablename__ = "contact_messages"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(255), nullable=False)
    subject = Column(String(255), default="")
    message = Column(Text, nullable=False)
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(500), nullable=True)
    is_read = Column(Boolean, default=False, index=True)
    is_replied = Column(Boolean, default=False)
    replied_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index("ix_contact_messages_read_created", "is_read", "created_at"),
    )

    def __repr__(self):
        return f"<ContactMessage {self.subject} from {self.name}>"
