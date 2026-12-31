import pytest
from sqlalchemy import select

from app.models import Contact, Message, User
from app.services import ai_categorization, telegram
from tests.conftest import sign_up
from tests.fake_telegram import FakeTelegram, person, said


@pytest.fixture
def fake(monkeypatch):
    it = FakeTelegram()
    monkeypatch.setattr(telegram, "_client", lambda session="": it)
    telegram._logins.clear()
    yield it
    assert it.connected == 0, "a connection to Telegram was left open"


def connect(web, who, **more):
    auth_id = web.post("telegram/connect", headers=who, json={"phone": "+1 555 000 1234"}).json()["auth_id"]
    return auth_id, web.post("telegram/confirm", headers=who, json={"auth_id": auth_id, "code": "12345", **more})


@pytest.fixture
def linked(web, ada, fake):
    assert connect(web, ada)[1].json() == {"status": "connected"}
    return ada


def test_connect_stores_an_encrypted_session(web, linked, db):
    assert web.get("users/me", headers=linked).json()["telegram_connected"] is True
    assert "the-session" not in db.scalar(select(User)).telegram_session


def test_a_wrong_code_can_be_put_right(web, ada, fake):
    auth_id = web.post("telegram/connect", headers=ada, json={"phone": "+15550001234"}).json()["auth_id"]
    wrong = web.post("telegram/confirm", headers=ada, json={"auth_id": auth_id, "code": "1"})
    assert wrong.status_code == 400 and "Try again" in wrong.json()["detail"]
    right = web.post("telegram/confirm", headers=ada, json={"auth_id": auth_id, "code": "12345"})
    assert right.json() == {"status": "connected"}


def test_two_step_password(web, ada, fake):
    fake.password = "swordfish"
    auth_id, first = connect(web, ada)
    assert first.json() == {"status": "password_needed"}
    ask = {"auth_id": auth_id, "password": "tuna"}
    assert web.post("telegram/confirm", headers=ada, json=ask).status_code == 400
    ask["password"] = "swordfish"
    assert web.post("telegram/confirm", headers=ada, json=ask).json() == {"status": "connected"}


def test_nobody_finishes_the_login_of_another(web, ada, fake):
    auth_id = web.post("telegram/connect", headers=ada, json={"phone": "+15550001234"}).json()["auth_id"]
    eve = sign_up(web, "eve@example.com")
    assert web.post("telegram/confirm", headers=eve, json={"auth_id": auth_id, "code": "12345"}).status_code == 400
    assert web.post("telegram/confirm", headers=ada, json={"auth_id": auth_id, "code": "12345"}).status_code == 200


def test_bad_number(web, ada, fake):
    r = web.post("telegram/connect", headers=ada, json={"phone": "+0000000"})
    assert r.status_code == 400 and "country code" in r.json()["detail"]


def test_sync(web, linked, fake):
    bo, cy = person(5_000_000_000, "Bo"), person(2, "Cy")
    fake.talk(bo, said(1, "one"), said(2, "my answer", out=True), said(3, "two?"))
    fake.talk(cy, said(4, "old", days=40), said(5, "done?"), said(6, "yes", out=True))
    fake.talk(person(3, bot=True), said(7))
    fake.talk(person(777000, "Telegram"), said(8, "Login code: 1"))
    fake.talk(person(4), said(9), is_user=False)
    assert web.post("telegram/sync", headers=linked).json() == {"contacts": 2, "new_messages": 3, "unresponded": 1}
    waiting = web.get("messages", headers=linked, params={"is_responded": False})
    assert [(m["message_text"], m["contact_name"]) for m in waiting.json()] == [("two?", "Bo")]
    assert waiting.headers["x-total-count"] == "1"
    # The same again brings nothing new, and an answer given on the phone counts.
    fake.talks[0][1].insert(0, said(10, "answered on the phone", out=True))
    assert web.post("telegram/sync", headers=linked).json() == {"contacts": 2, "new_messages": 0, "unresponded": 0}


def test_sync_keeps_what_was_typed(web, linked, fake, db):
    web.post("contacts", headers=linked, json={"telegram_id": 5, "first_name": "Robert", "phone_number": "1"})
    fake.talk(person(5, "Bob", username="bob", phone="2"), said(1))
    web.post("telegram/sync", headers=linked)
    c = db.scalar(select(Contact))
    assert (c.first_name, c.phone_number, c.username, c.access_hash) == ("Robert", "1", "bob", 35)


def test_answer(web, linked, fake):
    fake.talk(person(5), said(1, "first"), said(2, "second"), said(3, "third"))
    web.post("telegram/sync", headers=linked)
    ids = {m["message_text"]: m["id"] for m in web.get("messages", headers=linked).json()}
    r = web.post(f"messages/{ids['second']}/respond", headers=linked, json={"response_text": "a *star*"})
    assert r.json()["is_responded"] and r.json()["response_text"] == "a *star*"
    assert fake.sent == [(5, 35, "a *star*", 2, None)]
    left = web.get("messages", headers=linked, params={"is_responded": False}).json()
    assert [m["message_text"] for m in left] == ["third"]


def test_answer_that_fails_stays_open(web, linked, fake):
    fake.talk(person(5), said(1))
    web.post("telegram/sync", headers=linked)
    id = web.get("messages", headers=linked).json()[0]["id"]
    fake.authorized = False
    r = web.post(f"messages/{id}/respond", headers=linked, json={"response_text": "x"})
    assert r.status_code == 502 and "Connect Telegram again" in r.json()["detail"]
    assert web.get(f"messages/{id}", headers=linked).json()["is_responded"] is False


def test_messages_are_private_and_editable(web, linked, fake):
    fake.talk(person(5), said(1, "100% sure"), said(2, "100 sure"))
    web.post("telegram/sync", headers=linked)
    rows = web.get("messages", headers=linked, params={"search": "0% s"}).json()
    assert [m["message_text"] for m in rows] == ["100% sure"]
    path = f"messages/{rows[0]['id']}"
    change = {"priority": "High", "action_notes": "call", "category": "Question"}
    assert web.put(path, headers=linked, json=change).json()["priority"] == "High"
    assert web.put(path, headers=linked, json={"priority": "Soon"}).status_code == 422
    assert web.get("messages", headers=linked, params={"category": "Question"}).headers["x-total-count"] == "1"
    eve = sign_up(web, "eve@example.com")
    assert web.get("messages", headers=eve).json() == []
    for answer in (
        web.get(path, headers=eve),
        web.put(path, headers=eve, json={}),
        web.post(f"{path}/respond", headers=eve, json={"response_text": "x"}),
        web.post(f"{path}/categorize", headers=eve),
        web.post("ml/predict", headers=eve, json={"message_id": rows[0]["id"]}),
        web.post("ml/feedback", headers=eve, json={"message_id": rows[0]["id"], "correct_category": "x"}),
    ):
        assert answer.status_code == 404


def test_learning(web, linked, fake):
    fake.talk(
        person(5),
        *(said(n, f"can you send the invoice number {n}?") for n in range(1, 8)),
        *(said(n, f"lovely dinner yesterday, thanks {n}") for n in range(8, 15)),
    )
    web.post("telegram/sync", headers=linked)
    rows = web.get("messages", headers=linked).json()
    assert web.post("ml/predict", headers=linked, json={"message_id": rows[0]["id"]}).status_code == 409
    assert web.post("ml/retrain", headers=linked).status_code == 409
    for m in rows:
        label = "Request" if "invoice" in m["message_text"] else "Feedback"
        web.put(f"messages/{m['id']}", headers=linked, json={"category": label})
    # Changing one's mind counts once.
    web.put(f"messages/{rows[0]['id']}", headers=linked, json={"category": None})
    web.post("ml/feedback", headers=linked, json={"message_id": rows[0]["id"], "correct_category": "Feedback"})
    stats = web.post("ml/retrain", headers=linked).json()
    assert stats["model_exists"] and stats["last_trained"]
    assert stats["training_data_count"] == 14 and stats["category_distribution"] == {"Request": 7, "Feedback": 7}
    fake.talk(person(6), said(20, "please send me the invoice"))
    web.post("telegram/sync", headers=linked)
    new = web.get("messages", headers=linked, params={"search": "please"}).json()[0]
    assert new["category"] == "Request"
    guess = web.post("ml/predict", headers=linked, json={"message_id": new["id"]}).json()
    assert guess["predicted_category"] == "Request" and abs(sum(guess["confidence_scores"].values()) - 1) < 1e-6
    # A guess is not something to learn from.
    assert web.get("ml/stats", headers=linked).json()["training_data_count"] == 14


def test_ai(web, linked, fake, monkeypatch):
    fake.talk(person(5), said(1, "can we talk?"))
    web.post("telegram/sync", headers=linked)
    path = f"messages/{web.get('messages', headers=linked).json()[0]['id']}/categorize"
    assert "OPENAI_API_KEY" in web.post(path, headers=linked).json()["detail"]
    monkeypatch.setattr(ai_categorization.settings, "OPENAI_API_KEY", "k")
    answer = '{"category": "followup_required", "confidence": 0.9, "reasoning": "A question."}'

    async def post(url, headers, body):
        assert body["messages"][1] == {"role": "user", "content": "can we talk?"}
        return {"choices": [{"message": {"content": answer}}]}

    monkeypatch.setattr(ai_categorization, "_post", post)
    assert web.post(path, headers=linked).json()["ai_category"] == "followup_required"
    assert web.get("ml/stats", headers=linked).json()["ai_category_distribution"] == {"followup_required": 1}
    answer = '{"category": "spam"}'
    assert web.post(path, headers=linked).status_code == 502


def test_disconnect_and_delete(web, linked, fake, db):
    fake.talk(person(5), said(1))
    web.post("telegram/sync", headers=linked)
    assert web.delete("telegram/session", headers=linked).status_code == 204
    assert fake.logged_out == 1
    assert web.get("users/me", headers=linked).json()["telegram_connected"] is False
    assert web.post("telegram/sync", headers=linked).status_code == 502
    assert web.delete("users/me", headers=linked).status_code == 204
    assert not db.scalars(select(Message)).all() and not db.scalars(select(Contact)).all()
    assert web.get("users/me", headers=linked).status_code == 401
