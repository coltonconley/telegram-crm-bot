from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import models, schemas
from app.api.deps import get_current_user
from app.core.security import encrypt_session
from app.db.session import get_db
from app.services import telegram

router = APIRouter()


@router.post("/connect", response_model=schemas.TelegramStarted)
async def connect(data: schemas.TelegramPhone, user: models.User = Depends(get_current_user)):
    """Telegram sends a code to the app of whoever has this number."""
    try:
        return {"auth_id": await telegram.start(user.id, data.phone)}
    except telegram.Problem as e:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(e)) from e


@router.post("/confirm", response_model=schemas.TelegramStatus)
async def confirm(
    data: schemas.TelegramCode, user: models.User = Depends(get_current_user), db: Session = Depends(get_db)
):
    try:
        session = await telegram.confirm(user.id, data.auth_id, data.code, data.password)
    except telegram.Problem as e:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(e)) from e
    if session is None:
        return {"status": "password_needed"}
    if user.telegram_session:
        await telegram.log_out(user)  # the one it replaces
    user.telegram_session = encrypt_session(session)
    db.commit()
    return {"status": "connected"}


@router.post("/sync", response_model=schemas.SyncResult)
async def sync(user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Fetch private conversations of the last weeks. Groups, channels and bots are left alone."""
    try:
        return await telegram.sync(db, user)
    except telegram.Problem as e:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(e)) from e


@router.delete("/session", status_code=status.HTTP_204_NO_CONTENT)
async def disconnect(user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    await telegram.log_out(user)
    user.telegram_session = None
    db.commit()
