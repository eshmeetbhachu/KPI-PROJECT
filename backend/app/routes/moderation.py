from fastapi import APIRouter, Depends

from app.caller import get_moderator
from app.db import get_connection

router = APIRouter()

QUEUE_LIMIT = 100


@router.get("/moderation/queue")
def get_queue(moderator=Depends(get_moderator)):
    # One row per comment: its open reports are grouped into one list.
    # A removed comment keeps its blank author and body here too.
    with get_connection() as conn:
        return conn.execute(
            """
            SELECT c.id AS comment_id, c.thread_id, t.title AS thread_title,
                   CASE WHEN c.status = 'removed' THEN NULL ELSE c.author END AS author,
                   CASE WHEN c.status = 'removed' THEN NULL ELSE c.body END AS body,
                   c.status,
                   COUNT(*) AS open_report_count,
                   json_agg(
                     json_build_object('source', r.source, 'reporter', r.reporter, 'reason', r.reason)
                     ORDER BY r.id
                   ) AS reports
            FROM reports r
            JOIN comments c ON c.id = r.comment_id
            JOIN threads t ON t.id = c.thread_id
            WHERE r.resolved_at IS NULL
            GROUP BY c.id, t.id
            ORDER BY MIN(r.created_at), c.id
            LIMIT %s
            """,
            (QUEUE_LIMIT,),
        ).fetchall()
