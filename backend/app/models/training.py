from sqlalchemy import Column, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.db.base import Base, UTCDateTime, utcnow


class TrainingExample(Base):
    """The category the user gave a message. One per message, and the latest word counts."""

    __tablename__ = "training_examples"

    id = Column(Integer, primary_key=True)
    user_id = Column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    message_id = Column(ForeignKey("messages.id", ondelete="CASCADE"), nullable=False, unique=True)
    label = Column(String(50), nullable=False)
    created_at = Column(UTCDateTime, default=utcnow, nullable=False)

    message = relationship("Message")
