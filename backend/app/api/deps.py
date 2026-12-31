from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app import crud, models
from app.core.config import settings
from app.core.security import read_access_token
from app.db.session import get_db

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_PREFIX}/auth/login")


def get_current_user(db: Session = Depends(get_db), token: str = Depends(oauth2_scheme)) -> models.User:
    user_id = read_access_token(token)
    user = db.get(models.User, user_id) if user_id else None
    if user is None or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sign in again.", headers={"WWW-Authenticate": "Bearer"})
    return user


def get_own_message(
    message_id: int, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)
) -> models.Message:
    message = crud.message.get(db, user.id, message_id)
    if message is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Message not found")
    return message


def get_own_contact(
    contact_id: int, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)
) -> models.Contact:
    contact = crud.contact.get(db, user.id, contact_id)
    if contact is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Contact not found")
    return contact
