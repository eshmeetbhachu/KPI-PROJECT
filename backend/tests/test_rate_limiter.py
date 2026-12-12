import math

import pytest

from app.db import get_connection
from app.services import rate_limiter
from app.services.rate_limiter import check_rate_limit

LIMIT = rate_limiter.RATE_LIMIT_POSTS
WINDOW = rate_limiter.RATE_LIMIT_WINDOW_SECONDS

# The "now" values in these tests are a fake clock in seconds, so nothing has to sleep.


@pytest.fixture(autouse=True)
def empty_counters():
    rate_limiter.reset()


def post_many(name, count, now):
    return [check_rate_limit(name, now) for _ in range(count)]


def test_allows_posts_up_to_the_limit():
    assert post_many("bob", LIMIT, now=0) == [0] * LIMIT


def test_blocks_the_post_over_the_limit():
    post_many("bob", LIMIT, now=0)
    assert check_rate_limit("bob", WINDOW / 2) == math.ceil(WINDOW / 2)


def test_allows_again_after_the_window_passes():
    post_many("bob", LIMIT, now=0)
    assert check_rate_limit("bob", WINDOW - 0.5) == 1
    assert check_rate_limit("bob", WINDOW) == 0


def test_different_names_do_not_affect_each_other():
    post_many("bob", LIMIT, now=0)
    assert check_rate_limit("bob", 1) > 0
    assert check_rate_limit("alice", 1) == 0


def test_blocked_request_does_not_count():
    post_many("bob", LIMIT, now=0)
    blocked = post_many("bob", LIMIT, now=WINDOW / 2)
    assert all(wait > 0 for wait in blocked)
    # If the blocked attempts had been recorded, bob would still be full here.
    assert check_rate_limit("bob", WINDOW) == 0


# Through the real endpoints: comments and replies share one limit, and a blocked post saves nothing.
def test_post_over_the_limit_gets_429_and_is_not_saved(client, thread_id):
    headers = {"X-User-Name": "fast poster"}
    ids = []
    for n in range(LIMIT):
        response = client.post(f"/threads/{thread_id}/comments", json={"body": f"post {n}"}, headers=headers)
        assert response.status_code == 201
        ids.append(response.json()["id"])

    blocked = client.post(f"/comments/{ids[0]}/replies", json={"body": "one more"}, headers=headers)
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) > 0
    with get_connection() as conn:
        saved = conn.execute("SELECT COUNT(*) AS n FROM comments WHERE thread_id = %s", (thread_id,)).fetchone()
    assert saved["n"] == LIMIT
