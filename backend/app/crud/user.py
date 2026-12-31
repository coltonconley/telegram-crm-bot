from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import get_password_hash, verify_password
from app.models import User

_NOBODY = get_password_hash("nobody")  # so that an unknown address takes as long as a wrong password


def count(db: Session) -> int:
    return db.scalar(select(func.count(User.id)))


def by_email(db: Session, email: str) -> Optional[User]:
    return db.scalar(select(User).where(User.email == email.strip().lower()))


def create(db: Session, email: str, password: str) -> User:
    user = User(email=email.strip().lower(), hashed_password=get_password_hash(password))
    db.add(user)
    db.commit()
    return user


def authenticate(db: Session, email: str, password: str) -> Optional[User]:
    user = by_email(db, email)
    right = verify_password(password, user.hashed_password if user else _NOBODY)
    return user if user and right else None
