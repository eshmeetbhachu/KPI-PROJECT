export default function TopBar({
  threads,
  threadId,
  name,
  role,
  onThreadChange,
  onNameChange,
  onRoleChange,
  onOpenModeration,
}) {
  return (
    <header className="top-bar">
      <strong>Threads</strong>
      <select value={threadId ?? ""} onChange={(event) => onThreadChange(Number(event.target.value))}>
        {threads.map((thread) => (
          <option key={thread.id} value={thread.id}>
            {thread.title} ({thread.comment_count})
          </option>
        ))}
      </select>
      <label className="viewing-as">
        Viewing as{" "}
        <input
          value={name}
          maxLength={30}
          placeholder="your name"
          onChange={(event) => onNameChange(event.target.value)}
        />
      </label>
      <span className="switch">
        <button className={role === "user" ? "active" : ""} onClick={() => onRoleChange("user")}>
          User
        </button>
        <button
          className={role === "moderator" ? "active" : ""}
          onClick={() => onRoleChange("moderator")}
        >
          Moderator
        </button>
      </span>
      {role === "moderator" && <button onClick={onOpenModeration}>Moderation queue</button>}
      {role === "moderator" && <small>moderators only</small>}
    </header>
  );
}
