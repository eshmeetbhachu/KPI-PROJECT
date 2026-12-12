import { useEffect, useState } from "react";
import { getComments } from "../api.js";
import { appendNew } from "../lists.js";

export default function ThreadView({ thread }) {
  const [comments, setComments] = useState([]);
  const [nextCursor, setNextCursor] = useState(null);
  const [hasMore, setHasMore] = useState(false);
  const [error, setError] = useState("");

  function loadComments(before) {
    getComments(thread.id, before)
      .then((page) => {
        setComments((shown) => appendNew(shown, page.comments));
        setNextCursor(page.next_cursor);
        setHasMore(page.has_more);
      })
      .catch((loadError) => setError(loadError.message));
  }

  useEffect(() => {
    loadComments(null);
  }, []);

  return (
    <main>
      <div className="title-row">
        <h1>{thread.title}</h1>
        <span className="live">Live</span>
      </div>
      <p className="hint">Top-level comments newest first. Replies oldest first.</p>
      {error && <p className="error">{error}</p>}
      <ul>
        {comments.map((comment) => (
          <li key={comment.id}>
            <b>{comment.author}</b>: {comment.body}
          </li>
        ))}
      </ul>
    </main>
  );
}
