from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class MessageUpdate(BaseModel):
    category: Optional[str] = Field(None, max_length=50)
    priority: Literal["Low", "Medium", "High", "Urgent"] = "Medium"
    action_notes: Optional[str] = None
    is_read: bool = False
    is_responded: bool = False


class MessageReply(BaseModel):
    response_text: str = Field(min_length=1, max_length=4096)  # the limit of Telegram


class Message(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    contact_id: int
    contact_name: str
    telegram_message_id: int
    message_text: Optional[str] = None
    media_info: Optional[str] = None
    timestamp: datetime
    is_read: bool
    is_responded: bool
    response_text: Optional[str] = None
    response_timestamp: Optional[datetime] = None
    category: Optional[str] = None
    priority: str
    action_notes: Optional[str] = None
    ai_category: Optional[str] = None
    ai_confidence: Optional[float] = None
    ai_reasoning: Optional[str] = None
