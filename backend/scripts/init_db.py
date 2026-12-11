from pathlib import Path

from app.db import get_connection

SCHEMA_PATH = Path(__file__).resolve().parents[1] / "app" / "schema.sql"


def init_db():
    schema = SCHEMA_PATH.read_text()
    with get_connection() as conn:
        conn.execute(schema)
    print("Schema applied.")


if __name__ == "__main__":
    init_db()
