import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.db import get_connection
from app.routes import comments, events, moderation, posting, reports, threads
from app.services.ai_check import checker_name

app = FastAPI()

logging.getLogger("uvicorn.error").info(f"AI check: {checker_name()}")

# The Vite dev server runs on a different port, so the browser needs CORS to allow it.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(comments.router)
app.include_router(events.router)
app.include_router(moderation.router)
app.include_router(posting.router)
app.include_router(reports.router)
app.include_router(threads.router)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/health/db")
def health_db():
    with get_connection() as conn:
        return conn.execute("SELECT 1 AS db").fetchone()
