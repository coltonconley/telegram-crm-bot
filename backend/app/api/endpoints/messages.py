from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app import crud, models, schemas
from app.api.deps import get_current_user, get_own_message
from app.db.base import utcnow
from app.db.session import get_db
from app.services import ai_categorization, categories, telegram

router = APIRouter()


@router.get("", response_model=List[schemas.Message])
def list_messages(
    response: Response,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    contact_id: Optional[int] = None,
    category: Optional[str] = None,
    ai_category: Optional[str] = None,
    is_responded: Optional[bool] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    rows, total = crud.message.page(
        db,
        user.id,
        skip,
        limit,
        search,
        contact_id=contact_id,
        category=category,
        ai_category=ai_category,
        is_responded=is_responded,
    )
    response.headers["X-Total-Count"] = str(total)
    return rows


@router.get("/{message_id}", response_model=schemas.Message)
def read_message(message: models.Message = Depends(get_own_message)):
    return message


@router.put("/{message_id}", response_model=schemas.Message)
def update_message(
    data: schemas.MessageUpdate,
    message: models.Message = Depends(get_own_message),
    db: Session = Depends(get_db),
):
    values = data.model_dump(exclude_unset=True)
    category = values.pop("category", message.category) or None
    if category != message.category:  # chosen by hand, so it is something to learn from
        categories.learn(db, message, category) if category else categories.unlearn(db, message)
    return crud.message.change(db, message, values)


@router.post("/{message_id}/respond", response_model=schemas.Message)
async def respond(
    data: schemas.MessageReply,
    message: models.Message = Depends(get_own_message),
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Send an answer through the user's own Telegram account."""
    try:
        await telegram.send(user, message.contact, data.response_text, message.telegram_message_id)
    except telegram.Problem as e:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(e)) from e
    return crud.message.answered(db, message, data.response_text)


@router.post("/{message_id}/categorize", response_model=schemas.Message)
async def categorize(message: models.Message = Depends(get_own_message), db: Session = Depends(get_db)):
    """Send the text of this one message to the chosen AI provider and keep its verdict."""
    try:
        verdict = await ai_categorization.categorize(message.message_text or "")
    except ai_categorization.NotConfigured as e:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(e)) from e
    except ai_categorization.Failed as e:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(e)) from e
    return crud.message.change(
        db,
        message,
        {
            "ai_category": verdict.category,
            "ai_confidence": verdict.confidence,
            "ai_reasoning": verdict.reasoning,
            "ai_categorized_at": utcnow(),
        },
    )
