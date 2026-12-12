import { useEffect, useState } from "react";
import { approveComment, getModerationQueue, openModerationStream, removeComment } from "../api.js";
import FailedChecks from "./FailedChecks.jsx";
import QueueCard from "./QueueCard.jsx";

export default function ModerationView({ role, onViewThread, onBack }) {
  const [items, setItems] = useState(null);
  const [alreadyHandled, setAlreadyHandled] = useState(false);
  const [error, setError] = useState("");
  const [connected, setConnected] = useState(false);
  // Bumped by every nudge and every (re)connect; the queue and failed list reload when it changes.
  const [refreshCount, setRefreshCount] = useState(0);

  function loadQueue() {
    getModerationQueue()
      .then(setItems)
      .catch((loadError) => setError(loadError.message));
  }

  useEffect(() => {
    if (role === "moderator") {
      loadQueue();
    }
  }, [role, refreshCount]);

  // Nudges carry no data: the page reloads through the normal endpoints, which check the role.
  // Reloading on every (re)connect covers any nudge sent while we were disconnected.
  useEffect(() => {
    if (role !== "moderator") {
      return;
    }
    const refresh = () => setRefreshCount((count) => count + 1);
    const stream = openModerationStream({
      onOpen: () => {
        setConnected(true);
        refresh();
      },
      onError: () => setConnected(false),
      onNudge: refresh,
    });
    return () => stream.close();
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
        <span className={connected ? "live" : "live offline"}>{connected ? "Live" : "Reconnecting..."}</span>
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
      <FailedChecks refreshCount={refreshCount} />
    </main>
  );
}
