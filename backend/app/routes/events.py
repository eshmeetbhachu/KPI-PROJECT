import asyncio
import json

from fastapi import APIRouter, Header, HTTPException, Request
from fastapi.responses import StreamingResponse

from app.config import EVENTS_POLL_SECONDS
from app.db import get_connection
from app.services.events import (
    MODERATION_EVENT_TYPES,
    THREAD_EVENT_TYPES,
    events_after,
    latest_event_id,
    prune_old_events,
)

router = APIRouter()

KEEP_ALIVE_SECONDS = 15


# These open their own short connection, and run in a worker thread (asyncio.to_thread),
# so a waiting stream holds neither a connection nor a thread.
def read_latest_id():
    with get_connection() as conn:
        return latest_event_id(conn)


def read_events(after_id, thread_id, types):
    with get_connection() as conn:
        return events_after(conn, after_id, thread_id, types)


def prune():
    with get_connection() as conn:
        prune_old_events(conn)


# EventSource sends Last-Event-ID by itself when it reconnects; ?after= is for the first connect.
async def find_start_id(last_event_id, after):
    value = last_event_id if last_event_id else after
    if value is None:
        return await asyncio.to_thread(read_latest_id)
    try:
        return int(value)
    except ValueError:
        raise HTTPException(status_code=400, detail="Event id must be a number")


def format_event(event):
    return f"id: {event['id']}\nevent: {event['type']}\ndata: {json.dumps(event['payload'])}\n\n"


async def stream_events(request, after_id, thread_id, types):
    await asyncio.to_thread(prune)
    # A comment line (starting with ":") is ignored by the browser; it just opens the stream.
    yield ": connected\n\n"
    quiet_seconds = 0
    while not await request.is_disconnected():
        reset, events = await asyncio.to_thread(read_events, after_id, thread_id, types)
        if reset:
            yield "event: reset\ndata: {}\n\n"
            return
        for event in events:
            yield format_event(event)
            after_id = event["id"]
        quiet_seconds = 0 if events else quiet_seconds + EVENTS_POLL_SECONDS
        # Some proxies and browsers drop a connection that stays silent too long.
        if quiet_seconds >= KEEP_ALIVE_SECONDS:
            yield ": keep-alive\n\n"
            quiet_seconds = 0
        await asyncio.sleep(EVENTS_POLL_SECONDS)


def event_stream_response(events):
    return StreamingResponse(events, media_type="text/event-stream", headers={"Cache-Control": "no-cache"})


@router.get("/threads/{thread_id}/events/latest")
def get_latest_event_id(thread_id: int):
    return {"last_id": read_latest_id()}


@router.get("/threads/{thread_id}/events")
async def thread_events(
    thread_id: int, request: Request, after: str | None = None, last_event_id: str | None = Header(default=None)
):
    start_id = await find_start_id(last_event_id, after)
    return event_stream_response(stream_events(request, start_id, thread_id, THREAD_EVENT_TYPES))


# Public like the thread stream: it only carries empty nudges. The queue itself needs a moderator.
@router.get("/moderation/events")
async def moderation_events(request: Request, after: str | None = None, last_event_id: str | None = Header(default=None)):
    start_id = await find_start_id(last_event_id, after)
    return event_stream_response(stream_events(request, start_id, None, MODERATION_EVENT_TYPES))
