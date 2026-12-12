import pytest
from fastapi.testclient import TestClient

from app.db import get_connection
from app.main import app
from app.services import ai_check


# Tests never call the real Gemini API, even when .env has a key: the fake checker is used.
@pytest.fixture(autouse=True)
def fake_ai_checker(monkeypatch):
    monkeypatch.setattr(ai_check, "GEMINI_API_KEY", "")


@pytest.fixture
def client():
    return TestClient(app)


# Each test gets its own new thread, deleted again afterwards.
@pytest.fixture
def thread_id():
    with get_connection() as conn:
        row = conn.execute(
            "INSERT INTO threads (title) VALUES ('test thread') RETURNING id"
        ).fetchone()
    yield row["id"]
    with get_connection() as conn:
        conn.execute("DELETE FROM events WHERE thread_id = %s", (row["id"],))
        # Reports point at comments, so they have to go first.
        conn.execute(
            "DELETE FROM reports WHERE comment_id IN (SELECT id FROM comments WHERE thread_id = %s)",
            (row["id"],),
        )
        # One statement may delete comments that point at each other.
        conn.execute("DELETE FROM comments WHERE thread_id = %s", (row["id"],))
        conn.execute("DELETE FROM threads WHERE id = %s", (row["id"],))
