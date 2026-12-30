from datetime import datetime
from typing import Dict, Optional

from pydantic import BaseModel, Field


class MLTarget(BaseModel):
    message_id: int


class MLFeedbackIn(MLTarget):
    correct_category: str = Field(min_length=1, max_length=50)


class MLPrediction(BaseModel):
    message_id: int
    predicted_category: str
    confidence: float
    confidence_scores: Dict[str, float]


class MLFeedback(BaseModel):
    message_id: int
    correct_category: str


class MLStats(BaseModel):
    training_data_count: int
    category_distribution: Dict[str, int]
    ai_category_distribution: Dict[str, int]
    recent_feedback_count: int
    model_exists: bool
    last_trained: Optional[datetime] = None
