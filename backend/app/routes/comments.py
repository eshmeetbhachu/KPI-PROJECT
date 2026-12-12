from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.caller import get_caller
from app.db import get_connection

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


@router.post("/threads/{thread_id}/comments", status_code=201)
def post_comment(thread_id: int, comment: NewComment, caller=Depends(get_caller)):
    body = clean_body(comment.body)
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
    return {**new_comment, "reply_count": 0}


@router.post("/comments/{comment_id}/replies", status_code=201)
def post_reply(comment_id: int, reply: NewComment, caller=Depends(get_caller)):
    body = clean_body(reply.body)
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
    return {**new_reply, "reply_count": 0}
