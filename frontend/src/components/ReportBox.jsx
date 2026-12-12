import { useState } from "react";
import { reportComment } from "../api.js";

const MAX_REASON_LENGTH = 100;

export default function ReportBox({ commentId, onReported, onCancel }) {
  const [reason, setReason] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");

  async function send() {
    setSending(true);
    setError("");
    try {
      await reportComment(commentId, reason);
      onReported();
    } catch (reportError) {
      // A 409 (already reported, or removed meanwhile) shows its message here too.
      setError(reportError.message);
      setSending(false);
    }
  }

  return (
    <div className="report-box">
      <div className="actions">
        <input
          value={reason}
          maxLength={MAX_REASON_LENGTH}
          placeholder="Reason, e.g. spam"
          onChange={(event) => setReason(event.target.value)}
        />
        <button className="primary" disabled={sending || reason.trim() === ""} onClick={send}>
          Send
        </button>
        <button onClick={onCancel}>Cancel</button>
      </div>
      {error && <p className="error">{error}</p>}
    </div>
  );
}
