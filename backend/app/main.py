from fastapi import FastAPI

from app.db import get_connection

app = FastAPI()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/health/db")
def health_db():
    with get_connection() as conn:
        result = conn.execute("SELECT 1").fetchone()[0]
    return {"db": result}
