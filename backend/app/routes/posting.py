import time

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel

from app.caller import get_caller
from app.db import get_connection
from app.services.ai_review import run_ai_check
from app.services.events import add_event
from app.services.rate_limiter import check_rate_limit

router = APIRouter()

MAX_BODY_LENGTH = 2000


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
        new_comment = {**new_comment, "reply_count": 0}
        # Last statement of the transaction, so the event lock is held only briefly.
        add_event(conn, thread_id, "comment_created", new_comment)
    background_tasks.add_task(run_ai_check, new_comment["id"], body)
    return new_comment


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
        new_reply = {**new_reply, "reply_count": 0}
        add_event(conn, new_reply["thread_id"], "comment_created", new_reply)
    background_tasks.add_task(run_ai_check, new_reply["id"], body)
    return new_reply
