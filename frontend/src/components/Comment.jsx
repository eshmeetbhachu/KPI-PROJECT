import { useEffect, useRef, useState } from "react";
import { getReplies, postReply } from "../api.js";
import { appendNew } from "../lists.js";
import CommentBox from "./CommentBox.jsx";
import ReportBox from "./ReportBox.jsx";

export default function Comment({ comment, live }) {
  const [replies, setReplies] = useState([]);
  const [replyCount, setReplyCount] = useState(comment.reply_count);
  const [nextCursor, setNextCursor] = useState(null);
  // True while some replies are not on screen yet.
  const [hasMore, setHasMore] = useState(comment.reply_count > 0);
  const [error, setError] = useState("");
  const [replying, setReplying] = useState(false);
  const [reporting, setReporting] = useState(false);
  const [reported, setReported] = useState(false);
  // Set by a live comment_removed event; a comment loaded as removed already has its status.
  const [removedLive, setRemovedLive] = useState(false);
  // Every reply id counted so far. My own reply comes twice: from the POST and from the stream.
  const countedIds = useRef(new Set());

  function loadReplies() {
    getReplies(comment.id, nextCursor)
      .then((page) => {
        setReplies((shown) => appendNew(shown, page.comments));
        setNextCursor(page.next_cursor);
        setHasMore(page.has_more);
      })
      .catch((loadError) => setError(loadError.message));
  }

  // A new reply goes at the end only when every reply is already on screen.
  // Otherwise only the count changes, and "Load more" fetches it later in the right order.
  function addReply(reply) {
    if (countedIds.current.has(reply.id) || replies.some((shown) => shown.id === reply.id)) {
      return;
    }
    countedIds.current.add(reply.id);
    if (!hasMore) {
      setReplies((shown) => appendNew(shown, [reply]));
    }
    setReplyCount((count) => count + 1);
  }

  async function sendReply(body) {
    const reply = await postReply(comment.id, body);
    addReply(reply);
    setReplying(false);
  }

  function handleLiveEvent(type, data) {
    if (type === "comment_created") {
      addReply(data);
    } else if (type === "comment_removed") {
      setRemovedLive(true);
      setReplying(false);
      setReporting(false);
    }
  }

  // Registered again after every render, so ThreadView always calls the version with fresh state.
  useEffect(() => {
    live.set(comment.id, handleLiveEvent);
    return () => live.delete(comment.id);
  });

  // When removed, the author and text are not drawn, whatever the comment object still holds.
  const removed = comment.status === "removed" || removedLive;

  return (
    <div className="comment">
      {removed ? (
        <p className="removed">[removed by moderator]</p>
      ) : (
        <>
          <p className="meta">
            <b>{comment.author}</b> <span>{timeAgo(comment.created_at)}</span>
          </p>
          <p>{comment.body}</p>
        </>
      )}
      <div className="actions">
        {!removed && <button className="link-button" onClick={() => setReplying(true)}>Reply</button>}
        {!removed && !reported && (
          <button className="link-button" onClick={() => setReporting(true)}>
            Report
          </button>
        )}
        {reported && <span>Reported</span>}
        {replies.length === 0 && hasMore && (
          <button className="link-button" onClick={loadReplies}>
            Show {replyLabel(replyCount)}
          </button>
        )}
        {replies.length > 0 && <span>{replyLabel(replyCount)}</span>}
      </div>
      {replying && (
        <CommentBox submitLabel="Post reply" onPost={sendReply} onCancel={() => setReplying(false)} />
      )}
      {reporting && !removed && (
        <ReportBox
          commentId={comment.id}
          onReported={() => {
            setReporting(false);
            setReported(true);
          }}
          onCancel={() => setReporting(false)}
        />
      )}
      {error && <p className="error">{error}</p>}
      {replies.length > 0 && (
        <div className="replies">
          {replies.map((reply) => (
            <Comment key={reply.id} comment={reply} live={live} />
          ))}
          {hasMore && (
            <button className="load-more" onClick={loadReplies}>
              Load more replies ({replyCount - replies.length} left)
            </button>
          )}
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
