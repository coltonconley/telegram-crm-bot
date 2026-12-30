from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app import crud, schemas
from app.core.config import settings
from app.core.security import create_access_token
from app.db.session import get_db

router = APIRouter()


def _open(db: Session) -> bool:
    return settings.ALLOW_REGISTRATION or crud.user.count(db) == 0


@router.get("/status", response_model=schemas.AuthStatus)
def auth_status(db: Session = Depends(get_db)):
    return {"registration_open": _open(db)}


@router.post("/register", response_model=schemas.Token, status_code=status.HTTP_201_CREATED)
def register(data: schemas.UserCreate, db: Session = Depends(get_db)):
    """The first account is the owner's. More of them only with ALLOW_REGISTRATION."""
    if not _open(db):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Registration is closed.")
    if crud.user.by_email(db, data.email):
        raise HTTPException(status.HTTP_409_CONFLICT, "There is already an account with this email.")
    return {"access_token": create_access_token(crud.user.create(db, data.email, data.password).id)}


@router.post("/login", response_model=schemas.Token)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = crud.user.authenticate(db, form.username, form.password)
    if user is None or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong email or password")
    return {"access_token": create_access_token(user.id)}
