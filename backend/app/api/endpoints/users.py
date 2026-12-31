from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app import models, schemas
from app.api.deps import get_current_user
from app.db.session import get_db
from app.services import categories, telegram

router = APIRouter()


@router.get("/me", response_model=schemas.User)
def me(user: models.User = Depends(get_current_user)):
    return user


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete_me(user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    """The account with every contact, message and trained model."""
    if user.telegram_session:
        await telegram.log_out(user)
    user_id = user.id
    db.delete(user)
    db.commit()
    categories.forget(user_id)


@router.get("/me/settings", response_model=schemas.UserSettings)
def read_settings(user: models.User = Depends(get_current_user)):
    return user


@router.put("/me/settings", response_model=schemas.UserSettings)
def save_settings(
    data: schemas.UserSettings, user: models.User = Depends(get_current_user), db: Session = Depends(get_db)
):
    user.auto_categorization = data.auto_categorization
    db.commit()
    return user
