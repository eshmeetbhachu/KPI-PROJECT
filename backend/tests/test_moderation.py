import pytest

from app.db import get_connection
from app.services import rate_limiter
from app.services.events import THREAD_EVENT_TYPES, events_after, latest_event_id

AUTHOR = {"X-User-Name": "author"}
MODERATOR = {"X-User-Name": "mod", "X-User-Role": "moderator"}


# Each test posts at most two comments, so an empty limiter is enough.
@pytest.fixture(autouse=True)
def empty_rate_limiter():
    rate_limiter.reset()


def post_comment(client, thread_id, body="some comment"):
    response = client.post(f"/threads/{thread_id}/comments", json={"body": body}, headers=AUTHOR)
    return response.json()["id"]


def report(client, comment_id, reporter, reason="spam"):
    return client.post(
        f"/comments/{comment_id}/reports", json={"reason": reason}, headers={"X-User-Name": reporter}
    )


# The queue holds every open report in the database, so tests look only for their own comment.
def queue_entries(client, comment_id):
    queue = client.get("/moderation/queue", headers=MODERATOR).json()
    return [item for item in queue if item["comment_id"] == comment_id]


def open_report_count(comment_id):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT COUNT(*) AS n FROM reports WHERE comment_id = %s AND resolved_at IS NULL",
            (comment_id,),
        ).fetchone()
    return row["n"]


def test_normal_user_gets_403_on_moderation(client, thread_id):
    comment_id = post_comment(client, thread_id)
    user = {"X-User-Name": "bob", "X-User-Role": "user"}
    assert client.get("/moderation/queue", headers=user).status_code == 403
    assert client.post(f"/moderation/comments/{comment_id}/approve", headers=user).status_code == 403
    assert client.post(f"/moderation/comments/{comment_id}/remove", headers=user).status_code == 403


def test_moderator_role_without_a_name_gets_401(client):
    response = client.get("/moderation/queue", headers={"X-User-Role": "moderator"})
    assert response.status_code == 401


def test_report_shows_in_queue_as_one_entry(client, thread_id):
    comment_id = post_comment(client, thread_id, "bad words")
    assert report(client, comment_id, "bob").status_code == 201

    entries = queue_entries(client, comment_id)
    assert len(entries) == 1
    assert entries[0]["body"] == "bad words"
    assert entries[0]["reports"] == [{"source": "user", "reporter": "bob", "reason": "spam"}]


def test_two_reports_make_one_entry_with_two_labels(client, thread_id):
    comment_id = post_comment(client, thread_id)
    report(client, comment_id, "bob", "spam")
    report(client, comment_id, "carol", "rude")

    entries = queue_entries(client, comment_id)
    assert len(entries) == 1
    assert entries[0]["open_report_count"] == 2
    assert [r["reporter"] for r in entries[0]["reports"]] == ["bob", "carol"]


def test_approve_closes_all_reports_and_keeps_comment(client, thread_id):
    comment_id = post_comment(client, thread_id, "fine really")
    report(client, comment_id, "bob")
    report(client, comment_id, "carol")

    response = client.post(f"/moderation/comments/{comment_id}/approve", headers=MODERATOR)
    assert response.status_code == 200
    assert response.json()["closed_reports"] == 2
    assert open_report_count(comment_id) == 0
    assert queue_entries(client, comment_id) == []
    shown = client.get(f"/threads/{thread_id}/comments").json()["comments"][0]
    assert (shown["status"], shown["body"]) == ("visible", "fine really")


def test_remove_blanks_comment_and_keeps_replies(client, thread_id):
    comment_id = post_comment(client, thread_id, "bad words")
    reply = client.post(f"/comments/{comment_id}/replies", json={"body": "a reply"}, headers=AUTHOR)
    report(client, comment_id, "bob")
    report(client, comment_id, "carol")

    response = client.post(f"/moderation/comments/{comment_id}/remove", headers=MODERATOR)
    assert response.status_code == 200
    assert open_report_count(comment_id) == 0
    shown = client.get(f"/threads/{thread_id}/comments").json()["comments"][0]
    assert (shown["status"], shown["author"], shown["body"]) == ("removed", None, None)
    replies = client.get(f"/comments/{comment_id}/replies").json()["comments"]
    assert [(r["id"], r["body"]) for r in replies] == [(reply.json()["id"], "a reply")]


def test_second_approve_gives_409(client, thread_id):
    comment_id = post_comment(client, thread_id)
    report(client, comment_id, "bob")
    assert client.post(f"/moderation/comments/{comment_id}/approve", headers=MODERATOR).status_code == 200

    response = client.post(f"/moderation/comments/{comment_id}/approve", headers=MODERATOR)
    assert response.status_code == 409
    assert response.json()["detail"] == "Already handled by another moderator"


def test_same_user_reporting_twice_gives_409(client, thread_id):
    comment_id = post_comment(client, thread_id)
    assert report(client, comment_id, "bob").status_code == 201
    assert report(client, comment_id, "bob").status_code == 409
    assert open_report_count(comment_id) == 1


def test_reporting_removed_comment_gives_409(client, thread_id):
    comment_id = post_comment(client, thread_id)
    report(client, comment_id, "bob")
    client.post(f"/moderation/comments/{comment_id}/remove", headers=MODERATOR)

    assert report(client, comment_id, "carol").status_code == 409


# The stream is public, so a replay after removal must not send the removed text either.
def test_replay_after_removal_does_not_contain_the_removed_text(client, thread_id):
    with get_connection() as conn:
        start_id = latest_event_id(conn)
    comment_id = post_comment(client, thread_id, "secret bad words")
    report(client, comment_id, "bob")
    client.post(f"/moderation/comments/{comment_id}/remove", headers=MODERATOR)

    with get_connection() as conn:
        reset, events = events_after(conn, start_id, thread_id, THREAD_EVENT_TYPES)
    created = [e["payload"] for e in events if e["type"] == "comment_created"]
    assert created == [{**created[0], "author": None, "body": None, "status": "removed"}]
