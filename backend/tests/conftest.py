import os
import tempfile

_folder = tempfile.mkdtemp(prefix="telegram-crm-tests-")
os.makedirs(f"{_folder}/work")
os.chdir(f"{_folder}/work")  # away from any real .env
for _name in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "SESSION_ENCRYPTION_KEY", "CORS_ORIGINS"):
    os.environ.pop(_name, None)
os.environ.update(
    SECRET_KEY="0123456789abcdef" * 4,
    ML_MODEL_PATH=_folder,
    TELEGRAM_API_ID="1",
    TELEGRAM_API_HASH="hash",
    ALLOW_REGISTRATION="true",
    AI_PROVIDER="openai",
)
os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL", f"sqlite:///{_folder}/test.db")

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db.base import Base  # noqa: E402
from app.db.session import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402

CONFIG = Config(os.path.join(os.path.dirname(__file__), "..", "alembic.ini"))


@pytest.fixture(scope="session", autouse=True)
def tables():
    """The tests run on what the migrations make, not on what the models would make."""
    command.upgrade(CONFIG, "head")
    yield
    engine.dispose()


@pytest.fixture(autouse=True)
def empty():
    yield
    with engine.begin() as connection:
        for table in reversed(Base.metadata.sorted_tables):
            connection.execute(table.delete())


@pytest.fixture
def db():
    with SessionLocal() as session:
        yield session


@pytest.fixture
def web():
    return TestClient(app, base_url="http://test/api/v1/")


def sign_up(web, email="ada@example.com"):
    r = web.post("auth/register", json={"email": email, "password": "long enough"})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def ada(web):
    return sign_up(web)
