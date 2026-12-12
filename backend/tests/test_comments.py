import math

import pytest

from app.db import get_connection
from app.routes.comments import PAGE_SIZE
from app.services import rate_limiter

HEADERS = {"X-User-Name": "tester"}


# These tests post many comments as one user to test nesting and paging, not speed.
@pytest.fixture(autouse=True)
def no_rate_limit(monkeypatch):
    monkeypatch.setattr(rate_limiter, "RATE_LIMIT_POSTS", math.inf)
    rate_limiter.reset()


def post_comment(client, thread_id, body):
    return client.post(f"/threads/{thread_id}/comments", json={"body": body}, headers=HEADERS)


def post_reply(client, parent_id, body):
    return client.post(f"/comments/{parent_id}/replies", json={"body": body}, headers=HEADERS)


def test_replies_nest_five_levels_deep(client, thread_id):
    chain = [post_comment(client, thread_id, "level 0").json()["id"]]
    for level in range(1, 6):
        response = post_reply(client, chain[-1], f"level {level}")
        assert response.status_code == 201
        chain.append(response.json()["id"])

    # Walk back down through the API: each level has exactly one reply, the next one.
    for level in range(1, 6):
        replies = client.get(f"/comments/{chain[level - 1]}/replies").json()["comments"]
        assert [reply["id"] for reply in replies] == [chain[level]]
        assert replies[0]["body"] == f"level {level}"
        assert replies[0]["thread_id"] == thread_id
    assert client.get(f"/comments/{chain[5]}/replies").json()["comments"] == []


def test_paging_through_50_replies_has_no_repeats_or_gaps(client, thread_id):
    reply_total = 50
    expected_pages = math.ceil(reply_total / PAGE_SIZE)
    parent_id = post_comment(client, thread_id, "popular").json()["id"]
    created_ids = [
        post_reply(client, parent_id, f"reply {n}").json()["id"] for n in range(reply_total)
    ]

    seen_ids = []
    after = None
    pages = 0
    while True:
        params = {} if after is None else {"after": after}
        page = client.get(f"/comments/{parent_id}/replies", params=params).json()
        assert len(page["comments"]) <= PAGE_SIZE
        seen_ids += [comment["id"] for comment in page["comments"]]
        pages += 1
        assert pages <= expected_pages, "more pages than the replies should need"
        if not page["has_more"]:
            break
        after = page["next_cursor"]

    # Same ids in the same order: nothing repeated and nothing skipped.
    assert seen_ids == created_ids
    assert pages == expected_pages
    assert page["next_cursor"] is None


def test_paging_through_top_level_comments_goes_newest_first_without_gaps(client, thread_id):
    comment_total = 12
    created_ids = [post_comment(client, thread_id, f"comment {n}").json()["id"] for n in range(comment_total)]

    seen_ids = []
    before = None
    while True:
        params = {} if before is None else {"before": before}
        page = client.get(f"/threads/{thread_id}/comments", params=params).json()
        assert len(page["comments"]) <= PAGE_SIZE
        seen_ids += [comment["id"] for comment in page["comments"]]
        if not page["has_more"]:
            break
        before = page["next_cursor"]

    assert seen_ids == list(reversed(created_ids))


def test_empty_comment_is_rejected(client, thread_id):
    response = post_comment(client, thread_id, "   ")
    assert response.status_code == 422
    assert client.get(f"/threads/{thread_id}/comments").json()["comments"] == []


def test_reply_to_missing_parent_is_rejected(client):
    with get_connection() as conn:
        missing_id = conn.execute(
            "SELECT COALESCE(MAX(id), 0) + 1 AS id FROM comments"
        ).fetchone()["id"]
    response = post_reply(client, missing_id, "hello?")
    assert response.status_code == 404
