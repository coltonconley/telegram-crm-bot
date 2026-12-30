from typing import Literal, Optional

from pydantic import BaseModel, Field


class TelegramPhone(BaseModel):
    phone: str = Field(min_length=5, max_length=30)


class TelegramStarted(BaseModel):
    auth_id: str


class TelegramCode(BaseModel):
    auth_id: str
    code: Optional[str] = None
    password: Optional[str] = None  # only for accounts with two-step verification


class TelegramStatus(BaseModel):
    status: Literal["connected", "password_needed"]


class SyncResult(BaseModel):
    contacts: int
    new_messages: int
    unresponded: int
