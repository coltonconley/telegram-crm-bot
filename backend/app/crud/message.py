from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, joinedload

from app.crud._search import like
from app.db.base import utcnow
from app.models import Message


def get(db: Session, user_id: int, message_id: int) -> Optional[Message]:
    return db.scalar(select(Message).where(Message.id == message_id, Message.user_id == user_id))


def page(
    db: Session, user_id: int, skip: int, limit: int, search: Optional[str] = None, **filters: Any
) -> Tuple[List[Message], int]:
    where = [Message.user_id == user_id]
    where += [getattr(Message, name) == value for name, value in filters.items() if value is not None]
    if search:
        where.append(Message.message_text.ilike(like(search.strip()), escape="!"))
    rows = db.scalars(
        select(Message)
        .options(joinedload(Message.contact))
        .where(*where)
        .order_by(Message.timestamp.desc(), Message.id.desc())
        .offset(skip)
        .limit(limit)
    )
    return list(rows), db.scalar(select(func.count(Message.id)).where(*where))


def change(db: Session, message: Message, data: Dict[str, Any]) -> Message:
    for field, value in data.items():
        setattr(message, field, value)
    db.commit()
    return message


def mark_answered(db: Session, contact_id: int, up_to: int) -> None:
    """Everything they wrote up to this Telegram message has had an answer. Does not commit."""
    db.execute(
        update(Message)
        .where(Message.contact_id == contact_id, Message.telegram_message_id <= up_to)
        .where(Message.is_responded.is_(False))
        .values(is_responded=True)
    )


def answered(db: Session, message: Message, text: str) -> Message:
    message.response_text, message.response_timestamp, message.is_read = text, utcnow(), True
    db.flush()
    mark_answered(db, message.contact_id, message.telegram_message_id)
    db.commit()
    db.refresh(message)
    return message
