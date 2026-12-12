from fastapi import APIRouter, Depends, HTTPException
from psycopg.errors import UniqueViolation
from pydantic import BaseModel

from app.caller import get_caller
from app.db import get_connection
from app.services.events import add_event

router = APIRouter()

MAX_REASON_LENGTH = 100


class NewReport(BaseModel):
    reason: str


def clean_reason(reason):
    reason = reason.strip()
    if not reason:
        raise HTTPException(status_code=422, detail="Reason cannot be empty")
    if len(reason) > MAX_REASON_LENGTH:
        raise HTTPException(
            status_code=422,
            detail=f"Reason must be at most {MAX_REASON_LENGTH} characters",
        )
    return reason


@router.post("/comments/{comment_id}/reports", status_code=201)
def report_comment(comment_id: int, report: NewReport, caller=Depends(get_caller)):
    reason = clean_reason(report.reason)
    with get_connection() as conn:
        # Selecting from comments with the status check means a removed comment gets no report.
        try:
            new_report = conn.execute(
                """
                INSERT INTO reports (comment_id, source, reporter, reason)
                SELECT id, 'user', %s, %s FROM comments
                WHERE id = %s AND status = 'visible'
                RETURNING id, comment_id, source, reporter, reason, created_at
                """,
                (caller["name"], reason, comment_id),
            ).fetchone()
        except UniqueViolation:
            # The unique index allows one open report per person per comment.
            raise HTTPException(status_code=409, detail="You have already reported this comment")
        if new_report is None:
            comment = conn.execute("SELECT id FROM comments WHERE id = %s", (comment_id,)).fetchone()
            if comment is None:
                raise HTTPException(status_code=404, detail="Comment not found")
            raise HTTPException(status_code=409, detail="This comment was removed, so it can't be reported")
        # An empty nudge: moderator pages reload the queue themselves.
        add_event(conn, None, "report_created", {})
    return new_report
