import asyncio
import threading

import pytest

from app.db import get_connection
from app.routes.events import find_start_id
from app.services import rate_limiter
from app.services.events import THREAD_EVENT_TYPES, events_after, latest_event_id, prune_old_events

AUTHOR = {"X-User-Name": "author"}
MODERATOR = {"X-User-Name": "mod", "X-User-Role": "moderator"}


@pytest.fixture(autouse=True)
def empty_rate_limiter():
    rate_limiter.reset()


@pytest.fixture
def other_thread_id():
    with get_connection() as conn:
        row = conn.execute("INSERT INTO threads (title) VALUES ('other test thread') RETURNING id").fetchone()
    yield row["id"]
    with get_connection() as conn:
        conn.execute("DELETE FROM events WHERE thread_id = %s", (row["id"],))
        conn.execute("DELETE FROM comments WHERE thread_id = %s", (row["id"],))
        conn.execute("DELETE FROM threads WHERE id = %s", (row["id"],))


def post_comment(client, thread_id, body, headers=AUTHOR):
    return client.post(f"/threads/{thread_id}/comments", json={"body": body}, headers=headers)


def thread_events(thread_id):
    with get_connection() as conn:
        return conn.execute(
            "SELECT id, type, payload FROM events WHERE thread_id = %s ORDER BY id", (thread_id,)
        ).fetchall()


# Marks events as older than the limit inside the given (never committed) transaction.
def make_old(conn, up_to_id):
    conn.execute("UPDATE events SET created_at = now() - interval '25 hours' WHERE id <= %s", (up_to_id,))


def test_replay_gives_only_later_events_of_this_thread_in_order(client, thread_id, other_thread_id):
    first = post_comment(client, thread_id, "one").json()
    post_comment(client, other_thread_id, "elsewhere")
    second = post_comment(client, thread_id, "two").json()
    third = post_comment(client, thread_id, "three").json()
    after_id = thread_events(thread_id)[0]["id"]

    with get_connection() as conn:
        reset, events = events_after(conn, after_id, thread_id, THREAD_EVENT_TYPES)
    assert reset is False
    assert [e["payload"]["id"] for e in events] == [second["id"], third["id"]]
    assert [e["id"] for e in events] == sorted(e["id"] for e in events)
    assert first["id"] not in [e["payload"]["id"] for e in events]


def test_client_older_than_the_oldest_kept_event_gets_reset(client, thread_id):
    for body in ["a", "b", "c"]:
        post_comment(client, thread_id, body)
    ids = [e["id"] for e in thread_events(thread_id)]
    with get_connection() as conn:
        make_old(conn, ids[1])
        prune_old_events(conn)
        # The client last saw the first event, but the second one is gone now.
        assert events_after(conn, ids[0], thread_id, THREAD_EVENT_TYPES) == (True, [])
        # A client that saw the second event missed nothing that was deleted.
        reset, events = events_after(conn, ids[1], thread_id, THREAD_EVENT_TYPES)
        assert reset is False
        assert [e["id"] for e in events] == [ids[2]]
        conn.rollback()


def test_pruning_removes_old_events_but_keeps_new_ones_and_the_newest(client, thread_id):
    for body in ["old", "new"]:
        post_comment(client, thread_id, body)
    old_id, new_id = [e["id"] for e in thread_events(thread_id)]
    with get_connection() as conn:
        make_old(conn, old_id)
        prune_old_events(conn)
        kept = [row["id"] for row in conn.execute("SELECT id FROM events WHERE id IN (%s, %s)", (old_id, new_id))]
        assert kept == [new_id]
        # Even when every event is old, the newest one stays to remember the highest id.
        newest = latest_event_id(conn)
        make_old(conn, newest)
        prune_old_events(conn)
        assert [row["id"] for row in conn.execute("SELECT id FROM events")] == [newest]
        conn.rollback()


def test_removed_event_has_no_author_or_body(client, thread_id):
    comment_id = post_comment(client, thread_id, "secret words").json()["id"]
    client.post(f"/comments/{comment_id}/reports", json={"reason": "spam"}, headers={"X-User-Name": "bob"})
    client.post(f"/moderation/comments/{comment_id}/remove", headers=MODERATOR)

    removed = [e for e in thread_events(thread_id) if e["type"] == "comment_removed"]
    assert [e["payload"] for e in removed] == [{"comment_id": comment_id}]


def test_failed_posts_leave_no_event(client, thread_id):
    comment_id = post_comment(client, thread_id, "parent").json()["id"]
    client.post(f"/comments/{comment_id}/reports", json={"reason": "spam"}, headers={"X-User-Name": "bob"})
    client.post(f"/moderation/comments/{comment_id}/remove", headers=MODERATOR)
    before = thread_events(thread_id)

    assert client.post(f"/comments/{comment_id}/replies", json={"body": "late"}, headers=AUTHOR).status_code == 409
    assert post_comment(client, thread_id, "   ").status_code == 422
    assert post_comment(client, thread_id + 1_000_000, "nowhere").status_code == 404
    assert thread_events(thread_id) == before
    with get_connection() as conn:
        lost = conn.execute("SELECT COUNT(*) AS n FROM events WHERE payload->>'body' = 'nowhere'").fetchone()
    assert lost["n"] == 0


def test_comments_posted_at_once_each_get_one_event_and_a_reader_misses_none(client, thread_id):
    count = 10
    # Like the browser: start from the latest event id, not from 0 (which would be a reset).
    with get_connection() as conn:
        start_id = latest_event_id(conn)
    posted, seen = [], []
    writers_done = threading.Event()

    def write(number):
        response = post_comment(client, thread_id, f"at once {number}", {"X-User-Name": f"writer{number}"})
        posted.append(response.json()["id"])

    # Reads like a live stream: always "after the last id I saw".
    def read():
        last_id = start_id
        with get_connection() as conn:
            while True:
                finished = writers_done.is_set()
                reset, events = events_after(conn, last_id, thread_id, THREAD_EVENT_TYPES)
                conn.commit()
                seen.extend(events)
                last_id = events[-1]["id"] if events else last_id
                if finished:
                    return

    reader = threading.Thread(target=read)
    reader.start()
    writers = [threading.Thread(target=write, args=(n,)) for n in range(count)]
    for writer in writers:
        writer.start()
    for writer in writers:
        writer.join()
    writers_done.set()
    reader.join()

    assert len(posted) == count
    stored = [e for e in thread_events(thread_id) if e["type"] == "comment_created"]
    assert sorted(e["payload"]["id"] for e in stored) == sorted(posted)
    # The reader got every event exactly once, in id order.
    assert [e["id"] for e in seen] == [e["id"] for e in stored]


# The browser's Last-Event-ID header wins over ?after=; anything that is not a number is a 400.
def test_stream_start_id_comes_from_the_header_first(client, thread_id):
    assert asyncio.run(find_start_id("7", "3")) == 7
    assert asyncio.run(find_start_id(None, "3")) == 3
    assert client.get(f"/threads/{thread_id}/events", params={"after": "abc"}).status_code == 400
