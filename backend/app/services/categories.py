"""The user's own categories: a small text model trained on the messages they sorted by hand. Runs on this machine."""

import logging
import os
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from typing import Dict

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.base import utcnow
from app.models import Message, TrainingExample

logger = logging.getLogger(__name__)

LEAST = 10  # examples


class NotEnough(Exception):
    pass


def _path(user_id: int) -> Path:
    return Path(settings.ML_MODEL_PATH) / f"user_{user_id}.joblib"


@lru_cache(maxsize=8)
def _load(path: Path, _changed: float):
    return joblib.load(path)


def predict(user_id: int, text: str) -> Dict[str, float]:
    """How likely each category is, or nothing when there is no model that can be used."""
    path = _path(user_id)
    if not path.exists():
        return {}
    try:
        model = _load(path, path.stat().st_mtime)
        likely = model.predict_proba([text])[0]
    except Exception:  # for example written by another version of scikit-learn
        logger.exception("The model of user %s cannot be used. Train it again.", user_id)
        return {}
    return {str(c): float(p) for c, p in zip(model.classes_, likely, strict=True)}


def learn(db: Session, message: Message, category: str) -> None:
    example = db.scalar(select(TrainingExample).where(TrainingExample.message_id == message.id))
    if example is None:
        example = TrainingExample(user_id=message.user_id, message_id=message.id)
        db.add(example)
    example.label, example.created_at = category, utcnow()
    message.category = category
    db.commit()


def unlearn(db: Session, message: Message) -> None:
    db.execute(delete(TrainingExample).where(TrainingExample.message_id == message.id))
    message.category = None
    db.commit()


def train(db: Session, user_id: int) -> None:
    rows = db.execute(
        select(Message.message_text, TrainingExample.label)
        .join(TrainingExample, TrainingExample.message_id == Message.id)
        .where(TrainingExample.user_id == user_id, Message.message_text.is_not(None), Message.message_text != "")
    ).all()
    if len(rows) < LEAST or len({label for _, label in rows}) < 2:
        raise NotEnough(
            f"Sort at least {LEAST} messages with text into two or more categories first. So far there are {len(rows)}."
        )
    # Letter groups work in every language and with little text.
    model = make_pipeline(
        TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), sublinear_tf=True, max_features=50000),
        LogisticRegression(max_iter=1000, class_weight="balanced"),
    )
    model.fit([text for text, _ in rows], [label for _, label in rows])
    path = _path(user_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    fresh = path.with_suffix(".new")
    joblib.dump(model, fresh)
    os.replace(fresh, path)


def forget(user_id: int) -> None:
    _path(user_id).unlink(missing_ok=True)


def stats(db: Session, user_id: int) -> dict:
    labels = dict(
        db.execute(
            select(TrainingExample.label, func.count())
            .where(TrainingExample.user_id == user_id)
            .group_by(TrainingExample.label)
        ).all()
    )
    ai = dict(
        db.execute(
            select(Message.ai_category, func.count())
            .where(Message.user_id == user_id, Message.ai_category.is_not(None))
            .group_by(Message.ai_category)
        ).all()
    )
    recent = db.scalar(
        select(func.count(TrainingExample.id)).where(
            TrainingExample.user_id == user_id, TrainingExample.created_at >= utcnow() - timedelta(days=7)
        )
    )
    path = _path(user_id)
    trained = datetime.fromtimestamp(path.stat().st_mtime, timezone.utc) if path.exists() else None
    return {
        "training_data_count": sum(labels.values()),
        "category_distribution": labels,
        "ai_category_distribution": ai,
        "recent_feedback_count": recent,
        "model_exists": trained is not None,
        "last_trained": trained,
    }
