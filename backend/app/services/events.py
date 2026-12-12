from fastapi.encoders import jsonable_encoder
from psycopg.types.json import Jsonb

# Any fixed number works; every event writer locks this same one.
EVENTS_LOCK = 8008


# Must be the last statement of the caller's transaction. The lock makes writers take
# turns until they commit, so events become visible in id order and no reader can skip one.
def add_event(conn, thread_id, event_type, payload):
    conn.execute("SELECT pg_advisory_xact_lock(%s)", (EVENTS_LOCK,))
    conn.execute(
        "INSERT INTO events (thread_id, type, payload) VALUES (%s, %s, %s)",
        # jsonable_encoder turns datetimes into the same text the API returns.
        (thread_id, event_type, Jsonb(jsonable_encoder(payload))),
    )
