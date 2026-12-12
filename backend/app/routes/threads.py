from fastapi import APIRouter

from app.db import get_connection

router = APIRouter()


@router.get("/threads")
def list_threads():
    with get_connection() as conn:
        # LEFT JOIN keeps threads that have no comments yet, with a count of 0.
        return conn.execute(
            """
            SELECT t.id, t.title, COUNT(c.id) AS comment_count
            FROM threads t
            LEFT JOIN comments c ON c.thread_id = t.id
            GROUP BY t.id
            ORDER BY t.id
            """
        ).fetchall()
