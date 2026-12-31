from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.crud._search import like
from app.models import Contact


def get(db: Session, user_id: int, contact_id: int) -> Optional[Contact]:
    return db.scalar(select(Contact).where(Contact.id == contact_id, Contact.user_id == user_id))


def by_telegram_id(db: Session, user_id: int, telegram_id: int) -> Optional[Contact]:
    return db.scalar(select(Contact).where(Contact.user_id == user_id, Contact.telegram_id == telegram_id))


def page(db: Session, user_id: int, skip: int, limit: int, search: Optional[str] = None) -> Tuple[List[Contact], int]:
    where = [Contact.user_id == user_id]
    if search:
        fields = (
            Contact.display_name,
            Contact.first_name,
            Contact.last_name,
            Contact.username,
            Contact.phone_number,
        )
        where.append(or_(*(f.ilike(like(search.strip().lstrip("@")), escape="!") for f in fields)))
    rows = db.scalars(
        select(Contact)
        .where(*where)
        .order_by(Contact.last_message_time.is_(None), Contact.last_message_time.desc(), Contact.id)
        .offset(skip)
        .limit(limit)
    )
    return list(rows), db.scalar(select(func.count(Contact.id)).where(*where))


def create(db: Session, user_id: int, data: Dict[str, Any]) -> Contact:
    contact = Contact(user_id=user_id, **data)
    db.add(contact)
    db.commit()
    return contact


def update(db: Session, contact: Contact, data: Dict[str, Any]) -> Contact:
    for field, value in data.items():
        setattr(contact, field, value)
    db.commit()
    return contact
