"""A Telegram that only exists in memory, with the few calls the app makes."""

from datetime import timedelta
from types import SimpleNamespace as Thing

from telethon import errors

from app.db.base import utcnow

NOW = utcnow().replace(microsecond=0)


def person(id, first="Bo", **more):
    values = dict(
        username=None, last_name=None, phone=None, bot=False, is_self=False, deleted=False, access_hash=id * 7
    )
    return Thing(id=id, first_name=first, **{**values, **more})


def said(id, text="hi", out=False, days=0, **more):
    date = NOW - timedelta(days=days) + timedelta(seconds=id)
    return Thing(**{"id": id, "message": text, "out": out, "date": date, "action": None, "media": None, **more})


class FakeTelegram:
    authorized = True
    password = None

    def __init__(self):
        self.talks, self.sent, self.connected, self.logged_out = [], [], 0, 0
        self.session = Thing(save=lambda: "the-session")

    def talk(self, who, *messages, is_user=True):
        self.talks.append((who, sorted(messages, key=lambda m: -m.id), is_user))

    async def connect(self):
        self.connected += 1

    async def disconnect(self):
        self.connected -= 1

    async def is_user_authorized(self):
        return self.authorized

    async def log_out(self):
        self.logged_out += 1

    async def send_code_request(self, phone):
        if phone == "+0000000":
            raise errors.PhoneNumberInvalidError(None)
        return Thing(phone_code_hash="h")

    async def sign_in(self, phone=None, code=None, *, password=None, phone_code_hash=None):
        if password is not None:
            if password != self.password:
                raise errors.PasswordHashInvalidError(None)
        elif code != "12345":
            raise errors.PhoneCodeInvalidError(None)
        elif self.password:
            raise errors.SessionPasswordNeededError(None)

    async def iter_dialogs(self, limit):
        for who, messages, is_user in self.talks[:limit]:
            yield Thing(entity=who, input_entity=who, is_user=is_user, date=messages[0].date)

    async def iter_messages(self, who, limit):
        for m in next(ms for w, ms, _ in self.talks if w is who)[:limit]:
            yield m

    async def send_message(self, peer, text, reply_to=None, parse_mode="md"):
        self.sent.append((peer.user_id, peer.access_hash, text, reply_to, parse_mode))
