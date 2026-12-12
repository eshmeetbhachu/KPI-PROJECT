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
