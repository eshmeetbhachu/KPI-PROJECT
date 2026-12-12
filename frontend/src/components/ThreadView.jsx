import { useEffect, useState } from "react";
import { getComments, postComment } from "../api.js";
import { appendNew } from "../lists.js";
import Comment from "./Comment.jsx";
import CommentBox from "./CommentBox.jsx";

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

  async function addComment(body) {
    const comment = await postComment(thread.id, body);
    // Newest first, so a new comment goes to the top.
    setComments((shown) => (shown.some((item) => item.id === comment.id) ? shown : [comment, ...shown]));
  }

  return (
    <main>
      <div className="title-row">
        <h1>{thread.title}</h1>
        <span className="live">Live</span>
      </div>
      <p className="hint">Top-level comments newest first. Replies oldest first.</p>
      <CommentBox submitLabel="Post comment" onPost={addComment} />
      {error && <p className="error">{error}</p>}
      {comments.map((comment) => (
        <Comment key={comment.id} comment={comment} />
      ))}
      {hasMore && (
        <button className="load-more" onClick={() => loadComments(nextCursor)}>
          Load more comments
        </button>
      )}
    </main>
  );
}
