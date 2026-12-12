import { useEffect, useRef, useState } from "react";
import { getComments, getLatestEventId, openThreadStream, postComment } from "../api.js";
import { appendNew } from "../lists.js";
import Comment from "./Comment.jsx";
import CommentBox from "./CommentBox.jsx";

const STATUS_TEXT = { connecting: "Connecting...", live: "Live", reconnecting: "Reconnecting..." };

export default function ThreadView({ thread, onReset }) {
  const [comments, setComments] = useState([]);
  const [nextCursor, setNextCursor] = useState(null);
  const [hasMore, setHasMore] = useState(false);
  const [error, setError] = useState("");
  const [status, setStatus] = useState("connecting");
  // Comment id -> that Comment's function for live events. Each Comment adds itself.
  const live = useRef(new Map()).current;

  function loadComments(before) {
    return getComments(thread.id, before)
      .then((page) => {
        setComments((shown) => appendNew(shown, page.comments));
        setNextCursor(page.next_cursor);
        setHasMore(page.has_more);
      })
      .catch((loadError) => setError(loadError.message));
  }

  // New comments go to the top, unless already shown (my own post arrives twice).
  function addTopComment(comment) {
    setComments((shown) => (shown.some((item) => item.id === comment.id) ? shown : [comment, ...shown]));
  }

  // Order matters: latest event id first, then the comments, then the stream from that id.
  // Every event up to that id is already part of the comments we load.
  useEffect(() => {
    let stream = null;
    let closed = false;
    getLatestEventId(thread.id)
      .then(({ last_id }) => loadComments(null).then(() => last_id))
      .then((lastId) => {
        if (closed) {
          return;
        }
        stream = openThreadStream(thread.id, lastId, {
          onOpen: () => setStatus("live"),
          onError: () => setStatus("reconnecting"),
          onEvent: handleEvent,
        });
      })
      .catch((loadError) => setError(loadError.message));
    // Leaving the thread or the page closes the stream.
    return () => {
      closed = true;
      if (stream) {
        stream.close();
      }
    };
  }, []);

  function handleEvent(type, data) {
    if (type === "reset") {
      // Missed events may be gone from the server: start this thread again from scratch.
      onReset();
    } else if (type === "comment_created" && data.parent_id === null) {
      addTopComment(data);
    } else if (type === "comment_created") {
      // Only a parent that is on screen needs it; others load it later with their replies.
      live.get(data.parent_id)?.(type, data);
    } else if (type === "comment_removed") {
      live.get(data.comment_id)?.(type, data);
    }
  }

  async function addComment(body) {
    addTopComment(await postComment(thread.id, body));
  }

  return (
    <main>
      <div className="title-row">
        <h1>{thread.title}</h1>
        <span className={status === "live" ? "live" : "live offline"}>{STATUS_TEXT[status]}</span>
      </div>
      <p className="hint">Top-level comments newest first. Replies oldest first.</p>
      <CommentBox submitLabel="Post comment" onPost={addComment} />
      {error && <p className="error">{error}</p>}
      {comments.map((comment) => (
        <Comment key={comment.id} comment={comment} live={live} />
      ))}
      {hasMore && (
        <button className="load-more" onClick={() => loadComments(nextCursor)}>
          Load more comments
        </button>
      )}
    </main>
  );
}
