import { useState } from "react";
import { getReplies } from "../api.js";
import { appendNew } from "../lists.js";

export default function Comment({ comment }) {
  const [replies, setReplies] = useState([]);
  const [replyCount, setReplyCount] = useState(comment.reply_count);
  const [nextCursor, setNextCursor] = useState(null);
  // True while some replies are not on screen yet.
  const [hasMore, setHasMore] = useState(comment.reply_count > 0);
  const [error, setError] = useState("");

  function loadReplies() {
    getReplies(comment.id, nextCursor)
      .then((page) => {
        setReplies((shown) => appendNew(shown, page.comments));
        setNextCursor(page.next_cursor);
        setHasMore(page.has_more);
      })
      .catch((loadError) => setError(loadError.message));
  }

  return (
    <div className="comment">
      <p className="meta">
        <b>{comment.author}</b> <span>{timeAgo(comment.created_at)}</span>
      </p>
      <p>{comment.body}</p>
      <div className="actions">
        <button>Reply</button>
        <button>Report</button>
        {replies.length === 0 && hasMore && (
          <button onClick={loadReplies}>Show {replyLabel(replyCount)}</button>
        )}
        {replies.length > 0 && <span>{replyLabel(replyCount)}</span>}
      </div>
      {error && <p className="error">{error}</p>}
      {replies.length > 0 && (
        <div className="replies">
          {replies.map((reply) => (
            <Comment key={reply.id} comment={reply} />
          ))}
        </div>
      )}
    </div>
  );
}

function replyLabel(count) {
  return count === 1 ? "1 reply" : `${count} replies`;
}

function timeAgo(isoTime) {
  const seconds = Math.floor((Date.now() - new Date(isoTime)) / 1000);
  if (seconds < 60) {
    return "just now";
  }
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) {
    return `${minutes} min ago`;
  }
  const hours = Math.floor(minutes / 60);
  if (hours < 24) {
    return `${hours} h ago`;
  }
  return `${Math.floor(hours / 24)} d ago`;
}
