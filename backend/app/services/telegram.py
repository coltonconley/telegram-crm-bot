"""Everything that talks to Telegram, through the user's own account."""

import asyncio
import logging
import time
import uuid
from collections import defaultdict
from contextlib import asynccontextmanager
from datetime import timedelta
from typing import Any, Dict, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session
from telethon import TelegramClient, errors
from telethon.sessions import StringSession
from telethon.tl.types import InputPeerUser

from app import crud
from app.core.config import settings
from app.core.security import decrypt_session
from app.db.base import utcnow
from app.models import Contact, Message, User
from app.services import categories

logger = logging.getLogger(__name__)

DAYS, DIALOGS, PER_DIALOG = 30, 100, 200  # how far back a sync looks
WAIT = 600  # seconds to type the code
SERVICE = 777000  # Telegram itself. Its messages are login codes


class Problem(Exception):
    """Something the user should read."""


# A login that waits for its code. It lives in this process, so run one worker.
_logins: Dict[str, Dict[str, Any]] = {}
_syncing: Dict[int, asyncio.Lock] = defaultdict(asyncio.Lock)


def _client(session: str = "") -> TelegramClient:
    if not settings.TELEGRAM_API_ID or not settings.TELEGRAM_API_HASH:
        raise Problem("Set TELEGRAM_API_ID and TELEGRAM_API_HASH in .env first. They come from my.telegram.org/apps.")
    return TelegramClient(StringSession(session), settings.TELEGRAM_API_ID, settings.TELEGRAM_API_HASH)


def _words(e: Exception) -> str:
    if isinstance(e, errors.FloodWaitError):
        return f"Telegram asks you to wait {e.seconds} seconds before you try again."
    if isinstance(e, errors.PhoneNumberInvalidError):
        return "Telegram does not know this phone number. Write it with the country code, like +1 555 123 4567."
    if isinstance(e, (OSError, asyncio.TimeoutError)):
        return "Telegram could not be reached."
    logger.error("Telegram: %s", type(e).__name__)
    return f"Telegram refused this ({type(e).__name__})."


# ------------------------------------------------------------ signing in


async def _drop(auth_id: str) -> None:
    login = _logins.pop(auth_id, None)
    if login:
        await login["client"].disconnect()


async def start(user_id: int, phone: str) -> str:
    for auth_id, login in list(_logins.items()):
        if login["user_id"] == user_id or time.monotonic() - login["at"] > WAIT:
            await _drop(auth_id)
    client = _client()
    try:
        await client.connect()
        sent = await client.send_code_request(phone)
    except Exception as e:
        await client.disconnect()
        raise Problem(_words(e)) from e
    auth_id = str(uuid.uuid4())
    _logins[auth_id] = {
        "client": client,
        "user_id": user_id,
        "phone": phone,
        "hash": sent.phone_code_hash,
        "at": time.monotonic(),
    }
    return auth_id


async def confirm(user_id: int, auth_id: str, code: Optional[str], password: Optional[str]) -> Optional[str]:
    """The session, or None when the account wants its two-step password as well. A typo can be put right."""
    login = _logins.get(auth_id)
    if not login or login["user_id"] != user_id or time.monotonic() - login["at"] > WAIT:
        raise Problem("This login has expired. Start again with your phone number.")
    client = login["client"]
    try:
        if password:
            await client.sign_in(password=password)
        elif code:
            await client.sign_in(login["phone"], code, phone_code_hash=login["hash"])
        else:
            raise Problem("Enter the code Telegram sent you.")
    except errors.SessionPasswordNeededError:
        return None
    except errors.PhoneCodeInvalidError as e:
        raise Problem("That is not the code Telegram sent. Try again.") from e
    except errors.PasswordHashInvalidError as e:
        raise Problem("That is not your two-step verification password. Try again.") from e
    except Problem:
        raise
    except Exception as e:
        await _drop(auth_id)
        if isinstance(e, errors.PhoneCodeExpiredError):
            raise Problem("The code has expired. Start again with your phone number.") from e
        if isinstance(e, errors.PhoneNumberUnoccupiedError):
            raise Problem("There is no Telegram account with this number.") from e
        raise Problem(_words(e)) from e
    session = client.session.save()
    await _drop(auth_id)
    return session


@asynccontextmanager
async def _connected(user: User):
    if not user.telegram_session:
        raise Problem("Connect your Telegram account first.")
    try:
        client = _client(decrypt_session(user.telegram_session))
    except ValueError as e:
        raise Problem(str(e)) from e
    try:
        await client.connect()
        if not await client.is_user_authorized():
            raise Problem("Telegram has ended this session. Connect Telegram again.")
        yield client
    except Problem:
        raise
    except (errors.RPCError, OSError, asyncio.TimeoutError) as e:
        raise Problem(_words(e)) from e
    finally:
        await client.disconnect()


async def log_out(user: User) -> None:
    """End the session at Telegram too. If that fails the user can still end it in the Telegram app."""
    try:
        async with _connected(user) as client:
            await client.log_out()
    except Problem as e:
        logger.warning("The Telegram session was only removed here: %s", e)


# ------------------------------------------------------------ messages


async def _peer(client: TelegramClient, contact: Contact) -> Any:
    if contact.access_hash is not None:
        return InputPeerUser(contact.telegram_id, contact.access_hash)
    # Added by hand: Telegram only knows them by a username or from the list of conversations.
    try:
        if contact.username:
            entity = await client.get_entity(contact.username)
            if entity.id == contact.telegram_id:
                return entity
        await client.get_dialogs(limit=None)
        return await client.get_input_entity(contact.telegram_id)
    except ValueError as e:
        raise Problem("Telegram cannot find this contact. Write to them in Telegram once, then sync.") from e


async def send(user: User, contact: Contact, text: str, reply_to: Optional[int] = None) -> None:
    async with _connected(user) as client:
        await client.send_message(await _peer(client, contact), text, reply_to=reply_to, parse_mode=None)


def _save_contact(db: Session, user_id: int, entity: Any) -> Contact:
    contact = crud.contact.by_telegram_id(db, user_id, entity.id)
    if contact is None:
        contact = Contact(user_id=user_id, telegram_id=entity.id)
        db.add(contact)
    contact.access_hash = entity.access_hash
    # What Telegram has is news. What it does not have must not wipe what the user typed.
    for field, value in (
        ("username", entity.username),
        ("first_name", entity.first_name),
        ("last_name", entity.last_name),
        ("phone_number", entity.phone),
    ):
        if value and not getattr(contact, field):
            setattr(contact, field, value)
    db.flush()
    return contact


async def sync(db: Session, user: User) -> Dict[str, int]:
    async with _syncing[user.id]:
        since, contacts, fresh = utcnow() - timedelta(days=DAYS), 0, 0
        async with _connected(user) as client:
            async for dialog in client.iter_dialogs(limit=DIALOGS):
                who = dialog.entity
                if not dialog.is_user or who.bot or who.is_self or who.deleted or who.id == SERVICE:
                    continue
                if dialog.date and dialog.date < since:
                    continue
                contact = _save_contact(db, user.id, who)
                contacts += 1
                fresh += await _sync_dialog(db, client, user, contact, dialog, since)
                db.commit()  # one conversation at a time, so that an interruption loses little
        waiting = select(func.count(Message.id)).where(Message.user_id == user.id, Message.is_responded.is_(False))
        return {"contacts": contacts, "new_messages": fresh, "unresponded": db.scalar(waiting)}


async def _sync_dialog(db: Session, client: Any, user: User, contact: Contact, dialog: Any, since: Any) -> int:
    known = set(db.scalars(select(Message.telegram_message_id).where(Message.contact_id == contact.id)))
    last_answer, fresh = 0, 0
    async for m in client.iter_messages(dialog.input_entity, limit=PER_DIALOG):  # the newest first
        if m.date < since:
            break
        if m.action:  # a call, a new phone number and the like
            continue
        contact.last_message_time = max(contact.last_message_time or m.date, m.date)
        if m.out:
            last_answer = max(last_answer, m.id)
            continue
        if m.id in known:
            continue
        db.add(
            Message(
                user_id=user.id,
                contact_id=contact.id,
                telegram_message_id=m.id,
                message_text=m.message or None,
                media_info=type(m.media).__name__.replace("MessageMedia", "") if m.media else None,
                timestamp=m.date,
                category=_guess(user, m.message),
                is_responded=m.id < last_answer,
            )
        )
        fresh += 1
    db.flush()
    if last_answer:
        crud.message.mark_answered(db, contact.id, last_answer)
    return fresh


def _guess(user: User, text: Optional[str]) -> Optional[str]:
    if not user.auto_categorization or not text:
        return None
    scores = categories.predict(user.id, text)
    return max(scores, key=scores.get) if scores else None
