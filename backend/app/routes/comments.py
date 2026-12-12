import time

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel

from app.caller import get_caller
from app.db import get_connection
from app.services.ai_review import run_ai_check
from app.services.rate_limiter import check_rate_limit

router = APIRouter()

MAX_BODY_LENGTH = 2000
PAGE_SIZE = 5


class NewComment(BaseModel):
    body: str


def clean_body(body):
    body = body.strip()
    if not body:
        raise HTTPException(status_code=422, detail="Comment cannot be empty")
    if len(body) > MAX_BODY_LENGTH:
        raise HTTPException(
            status_code=422,
            detail=f"Comment must be at most {MAX_BODY_LENGTH} characters",
        )
    return body


def enforce_rate_limit(name):
    seconds_to_wait = check_rate_limit(name, time.monotonic())
    if seconds_to_wait > 0:
        raise HTTPException(
            status_code=429,
            detail=f"You are posting too fast. Try again in {seconds_to_wait} seconds.",
            headers={"Retry-After": str(seconds_to_wait)},
        )


# The query asks for PAGE_SIZE + 1 rows; getting the extra row means another page exists.
def make_page(rows):
    has_more = len(rows) > PAGE_SIZE
    comments = rows[:PAGE_SIZE]
    next_cursor = comments[-1]["id"] if has_more else None
    return {"comments": comments, "next_cursor": next_cursor, "has_more": has_more}


@router.get("/threads/{thread_id}/comments")
def list_comments(thread_id: int, before: int | None = None):
    with get_connection() as conn:
        thread = conn.execute("SELECT id FROM threads WHERE id = %s", (thread_id,)).fetchone()
        if thread is None:
            raise HTTPException(status_code=404, detail="Thread not found")
        # Newest first. "before" is the last id the client has; no cursor means the first page.
        # Removed comments keep their row, but their author and body never leave the server.
        rows = conn.execute(
            """
            SELECT c.id, c.thread_id, c.parent_id,
                   CASE WHEN c.status = 'removed' THEN NULL ELSE c.author END AS author,
                   CASE WHEN c.status = 'removed' THEN NULL ELSE c.body END AS body,
                   c.status, c.created_at,
                   (SELECT COUNT(*) FROM comments r WHERE r.parent_id = c.id) AS reply_count
            FROM comments c
            WHERE c.thread_id = %(thread_id)s
              AND c.parent_id IS NULL
              AND (%(before)s::bigint IS NULL OR c.id < %(before)s)
            ORDER BY c.id DESC
            LIMIT %(limit)s
            """,
            {"thread_id": thread_id, "before": before, "limit": PAGE_SIZE + 1},
        ).fetchall()
    return make_page(rows)


@router.get("/comments/{comment_id}/replies")
def list_replies(comment_id: int, after: int | None = None):
    with get_connection() as conn:
        parent = conn.execute("SELECT id FROM comments WHERE id = %s", (comment_id,)).fetchone()
        if parent is None:
            raise HTTPException(status_code=404, detail="Comment not found")
        # Oldest first, so a conversation reads in order. "after" is the last id the client has.
        # Removed comments keep their row, but their author and body never leave the server.
        rows = conn.execute(
            """
            SELECT c.id, c.thread_id, c.parent_id,
                   CASE WHEN c.status = 'removed' THEN NULL ELSE c.author END AS author,
                   CASE WHEN c.status = 'removed' THEN NULL ELSE c.body END AS body,
                   c.status, c.created_at,
                   (SELECT COUNT(*) FROM comments r WHERE r.parent_id = c.id) AS reply_count
            FROM comments c
            WHERE c.parent_id = %(parent_id)s
              AND (%(after)s::bigint IS NULL OR c.id > %(after)s)
            ORDER BY c.id
            LIMIT %(limit)s
            """,
            {"parent_id": comment_id, "after": after, "limit": PAGE_SIZE + 1},
        ).fetchall()
    return make_page(rows)


@router.post("/threads/{thread_id}/comments", status_code=201)
def post_comment(thread_id: int, comment: NewComment, background_tasks: BackgroundTasks, caller=Depends(get_caller)):
    body = clean_body(comment.body)
    enforce_rate_limit(caller["name"])
    with get_connection() as conn:
        # Selecting from threads means a missing thread inserts nothing.
        new_comment = conn.execute(
            """
            INSERT INTO comments (thread_id, author, body)
            SELECT id, %s, %s FROM threads WHERE id = %s
            RETURNING id, thread_id, parent_id, author, body, status, created_at
            """,
            (caller["name"], body, thread_id),
        ).fetchone()
    if new_comment is None:
        raise HTTPException(status_code=404, detail="Thread not found")
    background_tasks.add_task(run_ai_check, new_comment["id"], body)
    return {**new_comment, "reply_count": 0}


@router.post("/comments/{comment_id}/replies", status_code=201)
def post_reply(comment_id: int, reply: NewComment, background_tasks: BackgroundTasks, caller=Depends(get_caller)):
    body = clean_body(reply.body)
    enforce_rate_limit(caller["name"])
    with get_connection() as conn:
        # thread_id is copied from the parent, and the status check sits in the
        # same statement, so a parent removed a moment earlier is never replied to.
        new_reply = conn.execute(
            """
            INSERT INTO comments (thread_id, parent_id, author, body)
            SELECT thread_id, id, %s, %s FROM comments
            WHERE id = %s AND status = 'visible'
            RETURNING id, thread_id, parent_id, author, body, status, created_at
            """,
            (caller["name"], body, comment_id),
        ).fetchone()
        if new_reply is None:
            parent = conn.execute(
                "SELECT status FROM comments WHERE id = %s",
                (comment_id,),
            ).fetchone()
            if parent is None:
                raise HTTPException(status_code=404, detail="Comment not found")
            raise HTTPException(
                status_code=409,
                detail="This comment was removed, so you can't reply to it",
            )
    background_tasks.add_task(run_ai_check, new_reply["id"], body)
    return {**new_reply, "reply_count": 0}
