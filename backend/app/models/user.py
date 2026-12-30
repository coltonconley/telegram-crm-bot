from sqlalchemy import Boolean, Column, Integer, String, Text

from app.db.base import Base, UTCDateTime, utcnow


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(UTCDateTime, default=utcnow, nullable=False)
    telegram_session = Column(Text)  # encrypted
    auto_categorization = Column(Boolean, default=True, nullable=False)

    @property
    def telegram_connected(self) -> bool:
        return bool(self.telegram_session)
