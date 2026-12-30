from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import models, schemas
from app.api.deps import get_current_user, get_own_message
from app.db.session import get_db
from app.services import categories

router = APIRouter()


@router.post("/predict", response_model=schemas.MLPrediction)
def predict(data: schemas.MLTarget, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    message = get_own_message(data.message_id, db, user)
    scores = categories.predict(user.id, message.message_text or "")
    if not scores:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "There is no trained model yet. Choose categories by hand, then train it.",
        )
    best = max(scores, key=scores.get)
    return {
        "message_id": message.id,
        "predicted_category": best,
        "confidence": scores[best],
        "confidence_scores": scores,
    }


@router.post("/feedback", response_model=schemas.MLFeedback)
def feedback(data: schemas.MLFeedbackIn, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    message = get_own_message(data.message_id, db, user)
    categories.learn(db, message, data.correct_category)
    return data


@router.get("/stats", response_model=schemas.MLStats)
def stats(db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    return categories.stats(db, user.id)


@router.post("/retrain", response_model=schemas.MLStats)
def retrain(db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    try:
        categories.train(db, user.id)
    except categories.NotEnough as e:
        raise HTTPException(status.HTTP_409_CONFLICT, str(e)) from e
    return categories.stats(db, user.id)
