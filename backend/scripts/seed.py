from app.db import get_connection

MAIN_THREAD_TITLE = "Welcome to the discussion"


def insert_thread(conn, title):
    row = conn.execute(
        "INSERT INTO threads (title) VALUES (%s) RETURNING id",
        (title,),
    ).fetchone()
    return row["id"]


def insert_comment(conn, thread_id, parent_id, author, body):
    row = conn.execute(
        """
        INSERT INTO comments (thread_id, parent_id, author, body)
        VALUES (%s, %s, %s, %s)
        RETURNING id
        """,
        (thread_id, parent_id, author, body),
    ).fetchone()
    return row["id"]


def seed():
    with get_connection() as conn:
        already_seeded = conn.execute(
            "SELECT 1 FROM threads WHERE title = %s",
            (MAIN_THREAD_TITLE,),
        ).fetchone()
        if already_seeded:
            print("Seed data already exists, nothing to do.")
            return

        thread_id = insert_thread(conn, MAIN_THREAD_TITLE)
        insert_thread(conn, "Off-topic")

        insert_comment(conn, thread_id, None, "alice", "Hello everyone, glad to be here.")
        insert_comment(conn, thread_id, None, "bob", "Does anyone know when the next meetup is?")
        insert_comment(conn, thread_id, None, "carol", "Please keep things friendly in here.")

        # A chain: one top-level comment and 5 levels of replies under it.
        parent_id = insert_comment(conn, thread_id, None, "alice", "Start of a long reply chain.")
        for level in range(1, 6):
            parent_id = insert_comment(conn, thread_id, parent_id, "bob", f"Reply at level {level}.")

        # One comment with 50 direct replies, to try paging.
        popular_id = insert_comment(conn, thread_id, None, "carol", "This comment has 50 replies.")
        for number in range(1, 51):
            insert_comment(conn, thread_id, popular_id, "dave", f"Reply number {number}.")

    print("Seeded 2 threads and 60 comments.")


if __name__ == "__main__":
    seed()
