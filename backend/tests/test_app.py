import pytest
from alembic import command
from alembic.config import Config
from pydantic import ValidationError

from app.core.config import Settings
from app.core.security import create_access_token, decrypt_session, encrypt_session
from tests.conftest import CONFIG, sign_up

GOOD = "f" * 64


def test_health(web):
    assert web.get("health").json() == {"status": "ok"}


def test_migrations_make_what_the_models_say():
    assert isinstance(CONFIG, Config)
    command.check(CONFIG)


@pytest.mark.parametrize("key", ["", "short", "please-change-this-to-a-random-secure-string"])
def test_no_start_without_a_real_secret(key):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, SECRET_KEY=key)


def test_settings_from_text(monkeypatch):
    for line, expected in [
        ("http://a.test/, http://b.test", ["http://a.test", "http://b.test"]),
        ('["http://a.test"]', ["http://a.test"]),
    ]:
        monkeypatch.setenv("CORS_ORIGINS", line)
        assert Settings(_env_file=None, SECRET_KEY=GOOD).CORS_ORIGINS == expected
    monkeypatch.setenv("DATABASE_URL", "postgres://u:p@host/db")
    assert Settings(_env_file=None, SECRET_KEY=GOOD).DATABASE_URL == "postgresql+psycopg://u:p@host/db"


def test_example_file_names_real_settings():
    import re
    from pathlib import Path

    text = (Path(__file__).parents[2] / ".env.example").read_text()
    names = set(re.findall(r"^#?\s?([A-Z][A-Z_]+)=", text, re.M)) - {"POSTGRES_PASSWORD"}
    assert names and names <= set(Settings.model_fields)


def test_sign_in(web, ada):
    form = {"username": "ADA@example.com", "password": "long enough"}
    token = web.post("auth/login", data=form).json()["access_token"]
    me = web.get("users/me", headers={"Authorization": f"Bearer {token}"}).json()
    assert me["email"] == "ada@example.com" and me["telegram_connected"] is False
    assert "session" not in str(me) and "password" not in str(me)
    assert web.post("auth/login", data={**form, "password": "wrong"}).status_code == 401
    assert web.post("auth/login", data={**form, "username": "nobody@example.com"}).status_code == 401


def test_tokens_are_checked(web, ada):
    for path in ("users/me", "messages", "contacts", "ml/stats"):
        assert web.get(path).status_code == 401
        assert web.get(path, headers={"Authorization": "Bearer nonsense"}).status_code == 401
        assert web.get(path, headers={"Authorization": f"Bearer {create_access_token(999999)}"}).status_code == 401


def test_registration_closes_after_the_first_account(web, monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "ALLOW_REGISTRATION", False)
    assert web.get("auth/status").json() == {"registration_open": True}
    sign_up(web)
    assert web.get("auth/status").json() == {"registration_open": False}
    assert web.post("auth/register", json={"email": "b@example.com", "password": "long enough"}).status_code == 403


def test_registration_rules(web, ada):
    for email, password, status in [
        ("ada@example.com", "long enough", 409),
        ("b@example.com", "short", 422),
        ("b@example.com", "x" * 73, 422),
        ("not an address", "long enough", 422),
    ]:
        assert web.post("auth/register", json={"email": email, "password": password}).status_code == status


def test_settings_page(web, ada):
    assert web.get("users/me/settings", headers=ada).json() == {"auto_categorization": True}
    web.put("users/me/settings", headers=ada, json={"auto_categorization": False})
    assert web.get("users/me/settings", headers=ada).json() == {"auto_categorization": False}


def test_session_is_encrypted():
    stored = encrypt_session("secret-session")
    assert "secret-session" not in stored and decrypt_session(stored) == "secret-session"
    with pytest.raises(ValueError):
        decrypt_session("something else")


def test_contacts(web, ada):
    bo = web.post("contacts", headers=ada, json={"telegram_id": 5_000_000_000, "first_name": "Bo"}).json()
    assert bo["telegram_id"] == 5_000_000_000
    assert web.post("contacts", headers=ada, json={"telegram_id": 5_000_000_000}).status_code == 409
    web.post("contacts", headers=ada, json={"telegram_id": 2, "username": "a_b"})
    web.post("contacts", headers=ada, json={"telegram_id": 3, "username": "axb"})
    found = web.get("contacts", headers=ada, params={"search": "@a_b"})
    assert [c["telegram_id"] for c in found.json()] == [2] and found.headers["x-total-count"] == "1"
    page = web.get("contacts", headers=ada, params={"limit": 1, "skip": 1})
    assert len(page.json()) == 1 and page.headers["x-total-count"] == "3"
    changed = web.put(f"contacts/{bo['id']}", headers=ada, json={"additional_info": "met in Rome"}).json()
    assert changed["additional_info"] == "met in Rome" and changed["first_name"] == "Bo"


def test_everybody_only_sees_their_own(web, ada):
    bo = web.post("contacts", headers=ada, json={"telegram_id": 1}).json()["id"]
    eve = sign_up(web, "eve@example.com")
    assert web.get("contacts", headers=eve).json() == []
    assert web.get(f"contacts/{bo}", headers=eve).status_code == 404
    assert web.put(f"contacts/{bo}", headers=eve, json={}).status_code == 404
    assert web.get(f"contacts/{bo}/with-messages", headers=eve).status_code == 404
    assert web.post("contacts", headers=eve, json={"telegram_id": 1}).status_code == 201


def test_browser_may_read_the_total(web):
    r = web.get("health", headers={"Origin": "http://localhost:3000"})
    assert r.headers["access-control-allow-origin"] == "http://localhost:3000"
    assert "X-Total-Count" in r.headers["access-control-expose-headers"]
