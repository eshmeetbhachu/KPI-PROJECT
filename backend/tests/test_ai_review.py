import pytest

from app.db import get_connection
from app.services import ai_review, rate_limiter
from app.services.ai_check import AICheckFailed

AUTHOR = {"X-User-Name": "author"}
MODERATOR = {"X-User-Name": "mod", "X-User-Role": "moderator"}


@pytest.fixture(autouse=True)
def empty_rate_limiter():
    rate_limiter.reset()


# The checker always fails and counts how often it was asked.
@pytest.fixture
def broken_checker(monkeypatch):
    calls = []

    def fail(text):
        calls.append(text)
        raise AICheckFailed("Gemini did not answer within 10 seconds")

    monkeypatch.setattr(ai_review, "check_comment", fail)
    return calls


# TestClient runs background tasks before it returns, so the check is already done here.
def post_comment(client, thread_id, body):
    response = client.post(f"/threads/{thread_id}/comments", json={"body": body}, headers=AUTHOR)
    assert response.status_code == 201
    return response.json()["id"]


def ai_status(comment_id):
    with get_connection() as conn:
        return conn.execute("SELECT ai_status FROM comments WHERE id = %s", (comment_id,)).fetchone()["ai_status"]


def queue_entries(client, comment_id):
    queue = client.get("/moderation/queue", headers=MODERATOR).json()
    return [item for item in queue if item["comment_id"] == comment_id]


def test_normal_comment_passes(client, thread_id):
    comment_id = post_comment(client, thread_id, "Nice explanation, thanks")
    assert ai_status(comment_id) == "passed"
    assert queue_entries(client, comment_id) == []


def test_spam_comment_is_flagged_and_queued_but_stays_visible(client, thread_id):
    comment_id = post_comment(client, thread_id, "Buy now, cheap watches")
    assert ai_status(comment_id) == "flagged"
    [entry] = queue_entries(client, comment_id)
    assert entry["reports"] == [{"source": "ai", "reporter": None, "reason": 'contains "buy now"'}]
    shown = client.get(f"/threads/{thread_id}/comments").json()["comments"][0]
    assert (shown["status"], shown["body"]) == ("visible", "Buy now, cheap watches")


def test_spam_reply_is_flagged(client, thread_id):
    parent_id = post_comment(client, thread_id, "a question")
    reply = client.post(f"/comments/{parent_id}/replies", json={"body": "free money here"}, headers=AUTHOR)
    assert ai_status(reply.json()["id"]) == "flagged"


def test_approve_closes_the_ai_report(client, thread_id):
    comment_id = post_comment(client, thread_id, "free money")
    assert client.post(f"/moderation/comments/{comment_id}/approve", headers=MODERATOR).status_code == 200
    assert queue_entries(client, comment_id) == []


def test_failed_check_is_tried_twice_then_marked_failed(client, thread_id, broken_checker):
    comment_id = post_comment(client, thread_id, "hello")
    assert len(broken_checker) == 2
    assert ai_status(comment_id) == "failed"
    failed = client.get("/moderation/failed-checks", headers=MODERATOR).json()
    assert comment_id in [item["comment_id"] for item in failed]


def test_failed_check_leaves_the_comment_visible_and_out_of_the_queue(client, thread_id, broken_checker):
    comment_id = post_comment(client, thread_id, "hello")
    shown = client.get(f"/threads/{thread_id}/comments").json()["comments"][0]
    assert (shown["id"], shown["status"]) == (comment_id, "visible")
    assert queue_entries(client, comment_id) == []


def test_recheck_runs_the_check_again(client, thread_id, broken_checker, monkeypatch):
    comment_id = post_comment(client, thread_id, "buy now")
    assert ai_status(comment_id) == "failed"

    monkeypatch.setattr(ai_review, "check_comment", lambda text: (True, "spam"))
    response = client.post(f"/moderation/comments/{comment_id}/recheck", headers=MODERATOR)
    assert response.status_code == 202
    assert ai_status(comment_id) == "flagged"
    assert queue_entries(client, comment_id)[0]["reports"][0]["reason"] == "spam"


def test_recheck_of_a_comment_that_did_not_fail_gives_409(client, thread_id):
    comment_id = post_comment(client, thread_id, "hello")
    response = client.post(f"/moderation/comments/{comment_id}/recheck", headers=MODERATOR)
    assert response.status_code == 409


def test_normal_user_cannot_recheck_or_list_failed(client, thread_id):
    comment_id = post_comment(client, thread_id, "hello")
    user = {"X-User-Name": "bob"}
    assert client.get("/moderation/failed-checks", headers=user).status_code == 403
    assert client.post(f"/moderation/comments/{comment_id}/recheck", headers=user).status_code == 403
