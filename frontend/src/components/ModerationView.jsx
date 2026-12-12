import { useEffect, useState } from "react";
import { approveComment, getModerationQueue, removeComment } from "../api.js";
import FailedChecks from "./FailedChecks.jsx";
import QueueCard from "./QueueCard.jsx";

export default function ModerationView({ role, onViewThread, onBack }) {
  const [items, setItems] = useState(null);
  const [alreadyHandled, setAlreadyHandled] = useState(false);
  const [error, setError] = useState("");

  function loadQueue() {
    getModerationQueue()
      .then(setItems)
      .catch((loadError) => setError(loadError.message));
  }

  useEffect(() => {
    if (role === "moderator") {
      loadQueue();
    }
  }, [role]);

  // After any action the queue is loaded again, so it never shows stale cards.
  async function act(action, commentId) {
    setAlreadyHandled(false);
    setError("");
    try {
      await action(commentId);
    } catch (actionError) {
      if (actionError.status === 409) {
        setAlreadyHandled(true);
      } else {
        setError(actionError.message);
      }
    }
    loadQueue();
  }

  if (role !== "moderator") {
    return (
      <main>
        <h1>Moderation queue</h1>
        <p>Moderators only.</p>
      </main>
    );
  }

  return (
    <main>
      <button className="link-button" onClick={onBack}>
        Back to threads
      </button>
      <div className="title-row">
        <h1>Moderation queue</h1>
        <span className="live">Live</span>
      </div>
      <p className="hint">One entry per comment. Approve or Remove closes all open reports on that comment.</p>
      {alreadyHandled && (
        <p className="banner" role="alert">
          Already handled: another moderator dealt with this comment a moment ago. The queue has been refreshed.
        </p>
      )}
      {error && <p className="error">{error}</p>}
      {items && items.length === 0 && <p>No comments waiting for review.</p>}
      {items &&
        items.map((item) => (
          <QueueCard
            key={item.comment_id}
            item={item}
            onApprove={() => act(approveComment, item.comment_id)}
            onRemove={() => act(removeComment, item.comment_id)}
            onViewThread={() => onViewThread(item.thread_id)}
          />
        ))}
      <FailedChecks />
    </main>
  );
}
