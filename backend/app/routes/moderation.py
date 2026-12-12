from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException

from app.caller import get_moderator
from app.db import get_connection
from app.services.ai_review import run_ai_check
from app.services.events import add_event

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


# Two moderators at once: the second UPDATE waits for the first one's row locks,
# then sees resolved_at is set and closes nothing, so only one of them succeeds.
def close_open_reports(conn, comment_id, moderator_name):
    closed = conn.execute(
        """
        UPDATE reports SET resolved_at = now(), resolved_by = %s
        WHERE comment_id = %s AND resolved_at IS NULL
        RETURNING id
        """,
        (moderator_name, comment_id),
    ).fetchall()
    if not closed:
        comment = conn.execute("SELECT id FROM comments WHERE id = %s", (comment_id,)).fetchone()
        if comment is None:
            raise HTTPException(status_code=404, detail="Comment not found")
        raise HTTPException(status_code=409, detail="Already handled by another moderator")
    return len(closed)


@router.post("/moderation/comments/{comment_id}/approve")
def approve_comment(comment_id: int, moderator=Depends(get_moderator)):
    with get_connection() as conn:
        closed = close_open_reports(conn, comment_id, moderator["name"])
        add_event(conn, None, "reports_resolved", {})
    return {"comment_id": comment_id, "status": "visible", "closed_reports": closed}


@router.post("/moderation/comments/{comment_id}/remove")
def remove_comment(comment_id: int, moderator=Depends(get_moderator)):
    # Both statements run in one transaction: if anything fails, neither is saved.
    with get_connection() as conn:
        closed = close_open_reports(conn, comment_id, moderator["name"])
        removed = conn.execute(
            "UPDATE comments SET status = 'removed' WHERE id = %s RETURNING thread_id",
            (comment_id,),
        ).fetchone()
        # The stream is public and replays old events, so the earlier "created" event loses its text too.
        conn.execute(
            """
            UPDATE events SET payload = payload || '{"author": null, "body": null, "status": "removed"}'
            WHERE thread_id = %s AND type = 'comment_created' AND (payload->>'id')::bigint = %s
            """,
            (removed["thread_id"], comment_id),
        )
        # Only the id: the removed author and text must never reach a viewer.
        add_event(conn, removed["thread_id"], "comment_removed", {"comment_id": comment_id})
        add_event(conn, None, "reports_resolved", {})
    return {"comment_id": comment_id, "status": "removed", "closed_reports": closed}


@router.get("/moderation/failed-checks")
def list_failed_checks(moderator=Depends(get_moderator)):
    with get_connection() as conn:
        return conn.execute(
            """
            SELECT c.id AS comment_id, c.thread_id, t.title AS thread_title,
                   CASE WHEN c.status = 'removed' THEN NULL ELSE c.author END AS author,
                   CASE WHEN c.status = 'removed' THEN NULL ELSE c.body END AS body,
                   c.status, c.created_at
            FROM comments c
            JOIN threads t ON t.id = c.thread_id
            WHERE c.ai_status = 'failed'
            ORDER BY c.id
            LIMIT %s
            """,
            (QUEUE_LIMIT,),
        ).fetchall()


@router.post("/moderation/comments/{comment_id}/recheck", status_code=202)
def recheck_comment(comment_id: int, background_tasks: BackgroundTasks, moderator=Depends(get_moderator)):
    # Moving failed -> pending in one statement means two moderators can't both start a recheck.
    with get_connection() as conn:
        comment = conn.execute(
            """
            UPDATE comments SET ai_status = 'pending'
            WHERE id = %s AND ai_status = 'failed'
            RETURNING id, body
            """,
            (comment_id,),
        ).fetchone()
        if comment is None:
            exists = conn.execute("SELECT id FROM comments WHERE id = %s", (comment_id,)).fetchone()
            if exists is None:
                raise HTTPException(status_code=404, detail="Comment not found")
            raise HTTPException(status_code=409, detail="Only a failed AI check can be run again")
    background_tasks.add_task(run_ai_check, comment["id"], comment["body"])
    return {"comment_id": comment_id, "ai_status": "pending"}
