import logging

from app.config import AI_CHECK_RETRIES
from app.db import get_connection
from app.services.ai_check import AICheckFailed, check_comment
from app.services.events import add_event

# uvicorn already prints this logger, so these lines show up in the server terminal.
logger = logging.getLogger("uvicorn.error")


# Runs in the background after a comment is saved, so posting never waits for the AI.
def run_ai_check(comment_id, body):
    try:
        flagged, reason = check_with_retry(body)
    except AICheckFailed as error:
        logger.warning(f"AI check failed for comment {comment_id}: {error}")
        save_failed_check(comment_id)
        return
    save_check_result(comment_id, flagged, reason)


def check_with_retry(body):
    for attempt in range(AI_CHECK_RETRIES + 1):
        try:
            return check_comment(body)
        except AICheckFailed as error:
            last_error = error
    raise last_error


def save_failed_check(comment_id):
    with get_connection() as conn:
        conn.execute("UPDATE comments SET ai_status = 'failed' WHERE id = %s", (comment_id,))


# The status and the AI report are saved in one transaction: both or neither.
def save_check_result(comment_id, flagged, reason):
    with get_connection() as conn:
        conn.execute(
            "UPDATE comments SET ai_status = %s WHERE id = %s",
            ("flagged" if flagged else "passed", comment_id),
        )
        if flagged:
            # A comment removed while the check ran gets no report. The unique index
            # allows one open AI report per comment, so a second one is skipped.
            inserted = conn.execute(
                """
                INSERT INTO reports (comment_id, source, reason)
                SELECT id, 'ai', %s FROM comments WHERE id = %s AND status = 'visible'
                ON CONFLICT DO NOTHING
                """,
                (reason, comment_id),
            )
            if inserted.rowcount == 1:
                add_event(conn, None, "report_created", {})
