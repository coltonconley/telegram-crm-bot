from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.db.base import Base, UTCDateTime, utcnow


class Message(Base):
    """One message somebody sent to the user. Answers are kept on the message they answer."""

    __tablename__ = "messages"
    __table_args__ = (
        UniqueConstraint("contact_id", "telegram_message_id"),
        Index("ix_messages_user_id_timestamp", "user_id", "timestamp"),
        Index("ix_messages_user_id_is_responded", "user_id", "is_responded"),
    )

    id = Column(Integer, primary_key=True)
    user_id = Column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    contact_id = Column(ForeignKey("contacts.id", ondelete="CASCADE"), nullable=False)
    telegram_message_id = Column(BigInteger, nullable=False)
    message_text = Column(Text)
    media_info = Column(String(255))
    timestamp = Column(UTCDateTime, nullable=False)
    created_at = Column(UTCDateTime, default=utcnow, nullable=False)
    is_read = Column(Boolean, default=False, nullable=False)
    is_responded = Column(Boolean, default=False, nullable=False)
    response_text = Column(Text)
    response_timestamp = Column(UTCDateTime)
    category = Column(String(50))
    priority = Column(String(10), default="Medium", nullable=False)
    action_notes = Column(Text)
    ai_category = Column(String(50))
    ai_confidence = Column(Float)
    ai_reasoning = Column(Text)
    ai_categorized_at = Column(UTCDateTime)

    contact = relationship("Contact", back_populates="messages")

    @property
    def contact_name(self) -> str:
        return self.contact.name
