from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.message import Message


class ContactUpdate(BaseModel):
    display_name: Optional[str] = Field(None, max_length=255)
    username: Optional[str] = Field(None, max_length=255)
    phone_number: Optional[str] = Field(None, max_length=50)
    first_name: Optional[str] = Field(None, max_length=255)
    last_name: Optional[str] = Field(None, max_length=255)
    additional_info: Optional[str] = None


class ContactCreate(ContactUpdate):
    telegram_id: int = Field(gt=0, lt=2**63)


class Contact(ContactUpdate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    telegram_id: int
    created_at: datetime
    updated_at: datetime
    last_message_time: Optional[datetime] = None


class ContactWithMessages(Contact):
    messages: List[Message] = []
