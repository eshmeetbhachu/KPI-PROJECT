from fastapi.encoders import jsonable_encoder
from psycopg.types.json import Jsonb

from app.config import EVENTS_KEEP_HOURS

# Any fixed number works; every event writer locks this same one.
EVENTS_LOCK = 8008

THREAD_EVENT_TYPES = ["comment_created", "comment_removed"]
MODERATION_EVENT_TYPES = ["report_created", "reports_resolved"]


# Must be the last statement of the caller's transaction. The lock makes writers take
# turns until they commit, so events become visible in id order and no reader can skip one.
def add_event(conn, thread_id, event_type, payload):
    conn.execute("SELECT pg_advisory_xact_lock(%s)", (EVENTS_LOCK,))
    conn.execute(
        "INSERT INTO events (thread_id, type, payload) VALUES (%s, %s, %s)",
        # jsonable_encoder turns datetimes into the same text the API returns.
        (thread_id, event_type, Jsonb(jsonable_encoder(payload))),
    )


def latest_event_id(conn):
    return conn.execute("SELECT COALESCE(MAX(id), 0) AS last_id FROM events").fetchone()["last_id"]


# Called when a client connects, so no scheduled job is needed. It deletes a solid block
# from the oldest id up, and never the newest event, so the reset rule below stays exact.
def prune_old_events(conn):
    conn.execute(
        """
        DELETE FROM events
        WHERE id <= (SELECT MAX(id) FROM events WHERE created_at < now() - %s * interval '1 hour')
          AND id < (SELECT MAX(id) FROM events)
        """,
        (EVENTS_KEEP_HOURS,),
    )


# The replay: events after after_id of the given types (and thread, unless None), in order.
# Returns (True, []) for a reset: the client may have missed events that are gone.
def events_after(conn, after_id, thread_id, types):
    events = conn.execute(
        """
        SELECT id, type, payload FROM events
        WHERE id > %(after_id)s
          AND type = ANY(%(types)s)
          AND (%(thread_id)s::bigint IS NULL OR thread_id = %(thread_id)s)
        ORDER BY id
        """,
        {"after_id": after_id, "types": types, "thread_id": thread_id},
    ).fetchall()
    # Checked after the read: a prune in between can only cause a harmless extra reset.
    bounds = conn.execute("SELECT MIN(id) AS oldest, COALESCE(MAX(id), 0) AS newest FROM events").fetchone()
    events_were_pruned = bounds["oldest"] is not None and after_id < bounds["oldest"] - 1
    # An id above the newest means the database was emptied since the client last looked.
    if events_were_pruned or after_id > bounds["newest"]:
        return True, []
    return False, events
