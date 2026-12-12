import psycopg
from psycopg.rows import dict_row

from app.config import DATABASE_URL


def get_connection():
    # dict_row lets code read columns by name, e.g. row["id"].
    return psycopg.connect(DATABASE_URL, row_factory=dict_row)
