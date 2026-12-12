import { useState } from "react";

const MAX_BODY_LENGTH = 2000;

export default function CommentBox({ submitLabel, onPost, onCancel }) {
  const [text, setText] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState(null);

  async function submit() {
    setSending(true);
    setError(null);
    try {
      await onPost(text);
      setText("");
    } catch (postError) {
      // The typed text stays in the box so nothing is lost.
      setError(postError);
    } finally {
      setSending(false);
    }
  }

  return (
    <div className="comment-box">
      <textarea
        value={text}
        maxLength={MAX_BODY_LENGTH}
        onChange={(event) => setText(event.target.value)}
      />
      <div className="actions">
        <span>
          {text.length} / {MAX_BODY_LENGTH}
        </span>
        <button className="primary" disabled={sending || text.trim() === ""} onClick={submit}>
          {submitLabel}
        </button>
        {onCancel && <button onClick={onCancel}>Cancel</button>}
      </div>
      {error && error.status === 429 && (
        <p className="banner" role="alert">
          You are posting too fast. Try again in {secondsToWait(error.message)} seconds.
        </p>
      )}
      {error && error.status !== 429 && <p className="error">{error.message}</p>}
    </div>
  );
}

// The number is read from the message, because the browser hides the Retry-After header.
function secondsToWait(message) {
  const match = message.match(/\d+/);
  return match ? match[0] : "a few";
}
