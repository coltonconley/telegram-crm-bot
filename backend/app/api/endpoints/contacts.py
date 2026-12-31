from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app import crud, models, schemas
from app.api.deps import get_current_user, get_own_contact
from app.db.session import get_db

router = APIRouter()


@router.get("", response_model=List[schemas.Contact])
def list_contacts(
    response: Response,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    rows, total = crud.contact.page(db, user.id, skip, limit, search)
    response.headers["X-Total-Count"] = str(total)
    return rows


@router.post("", response_model=schemas.Contact, status_code=status.HTTP_201_CREATED)
def create_contact(
    data: schemas.ContactCreate, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)
):
    if crud.contact.by_telegram_id(db, user.id, data.telegram_id):
        raise HTTPException(status.HTTP_409_CONFLICT, "You already have a contact with this Telegram ID.")
    return crud.contact.create(db, user.id, data.model_dump())


@router.get("/{contact_id}", response_model=schemas.Contact)
def read_contact(contact: models.Contact = Depends(get_own_contact)):
    return contact


@router.put("/{contact_id}", response_model=schemas.Contact)
def update_contact(
    data: schemas.ContactUpdate,
    contact: models.Contact = Depends(get_own_contact),
    db: Session = Depends(get_db),
):
    return crud.contact.update(db, contact, data.model_dump(exclude_unset=True))


@router.get("/{contact_id}/with-messages", response_model=schemas.ContactWithMessages)
def read_contact_with_messages(
    limit: int = Query(100, ge=1, le=200),
    contact: models.Contact = Depends(get_own_contact),
    db: Session = Depends(get_db),
):
    rows, _ = crud.message.page(db, contact.user_id, 0, limit, contact_id=contact.id)
    return {**schemas.Contact.model_validate(contact).model_dump(), "messages": rows}
