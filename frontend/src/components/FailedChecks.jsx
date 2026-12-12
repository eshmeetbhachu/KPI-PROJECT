import { useEffect, useState } from "react";
import { getFailedChecks, recheckComment } from "../api.js";

// Comments whose AI check failed (timeout, error, bad answer). A moderator can run it again.
export default function FailedChecks({ refreshCount }) {
  const [items, setItems] = useState([]);
  const [message, setMessage] = useState("");

  function loadFailed() {
    getFailedChecks()
      .then(setItems)
      .catch((loadError) => setMessage(loadError.message));
  }

  useEffect(() => {
    loadFailed();
  }, [refreshCount]);

  async function recheck(commentId) {
    setMessage("");
    try {
      await recheckComment(commentId);
      setMessage("Check started. If it flags the comment, it appears in the queue above.");
    } catch (recheckError) {
      setMessage(recheckError.message);
    }
    loadFailed();
  }

  if (items.length === 0 && !message) {
    return null;
  }

  return (
    <section className="failed-checks">
      <h2>Failed AI checks</h2>
      {message && <p className="hint">{message}</p>}
      <ul>
        {items.map((item) => (
          <li key={item.comment_id}>
            <span>
              {item.thread_title}: {item.status === "removed" ? "[removed by moderator]" : `${item.author}: ${item.body}`}
            </span>
            <button className="link-button" onClick={() => recheck(item.comment_id)}>
              Check again
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}
