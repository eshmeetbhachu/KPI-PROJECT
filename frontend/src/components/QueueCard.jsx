export default function QueueCard({ item, onApprove, onRemove, onViewThread }) {
  return (
    <div className="queue-card">
      <p className="meta">
        <b>{item.thread_title}</b> <span>{reportCountLabel(item.open_report_count)}</span>
      </p>
      {item.status === "removed" ? (
        <p className="removed">[removed by moderator]</p>
      ) : (
        <p>
          <b>{item.author}</b>: {item.body}
        </p>
      )}
      <ul className="labels">
        {item.reports.map((report, index) => (
          <li key={index}>{reportLabel(report)}</li>
        ))}
      </ul>
      <div className="actions">
        <button className="primary" onClick={onApprove}>Approve</button>
        <button onClick={onRemove}>Remove</button>
        <button className="link-button" onClick={onViewThread}>View in thread</button>
      </div>
    </div>
  );
}

// AI reports have no reporter, only the reason the AI gave.
function reportLabel(report) {
  if (report.source === "ai") {
    return `AI flagged: ${report.reason}`;
  }
  return `Reported by ${report.reporter}: ${report.reason}`;
}

function reportCountLabel(count) {
  return count === 1 ? "1 open report" : `${count} open reports`;
}
