from fastapi import APIRouter, HTTPException

from app.db import get_connection

router = APIRouter()

PAGE_SIZE = 5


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
