from app.db import get_connection


def test_list_threads_includes_comment_count(client, thread_id):
    with get_connection() as conn:
        top_id = conn.execute(
            "INSERT INTO comments (thread_id, author, body) VALUES (%s, 'a', 'top') RETURNING id",
            (thread_id,),
        ).fetchone()["id"]
        conn.execute(
            "INSERT INTO comments (thread_id, parent_id, author, body) VALUES (%s, %s, 'b', 'reply')",
            (thread_id, top_id),
        )

    response = client.get("/threads")
    assert response.status_code == 200
    ours = [thread for thread in response.json() if thread["id"] == thread_id]
    assert ours == [{"id": thread_id, "title": "test thread", "comment_count": 2}]
