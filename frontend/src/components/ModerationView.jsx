export default function ModerationView({ role }) {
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
      <div className="title-row">
        <h1>Moderation queue</h1>
        <span className="live">Live</span>
      </div>
      <p className="hint">One entry per comment. Approve or Remove closes all open reports on that comment.</p>
      <p>No comments waiting for review.</p>
    </main>
  );
}
