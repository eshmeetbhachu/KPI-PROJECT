import { useEffect, useState } from "react";
import { getThreads, loadCaller, saveCaller } from "./api.js";
import ModerationView from "./components/ModerationView.jsx";
import ThreadView from "./components/ThreadView.jsx";
import TopBar from "./components/TopBar.jsx";

export default function App() {
  const [name, setName] = useState(() => loadCaller().name);
  const [role, setRole] = useState(() => loadCaller().role);
  const [page, setPage] = useState("thread");
  const [threads, setThreads] = useState([]);
  const [threadId, setThreadId] = useState(null);
  const [error, setError] = useState("");
  // Bumped after a live "reset", so the thread view starts again from scratch.
  const [resetCount, setResetCount] = useState(0);

  useEffect(() => {
    saveCaller(name, role);
  }, [name, role]);

  useEffect(() => {
    getThreads()
      .then((list) => {
        setThreads(list);
        if (list.length > 0) {
          setThreadId(list[0].id);
        }
      })
      .catch((loadError) => setError(loadError.message));
  }, []);

  // The moderation page is for moderators only, so switching to user leaves it.
  function changeRole(newRole) {
    setRole(newRole);
    if (newRole !== "moderator") {
      setPage("thread");
    }
  }

  function openThread(id) {
    setThreadId(id);
    setPage("thread");
  }

  const thread = threads.find((item) => item.id === threadId);

  return (
    <div className="app">
      <TopBar
        threads={threads}
        threadId={threadId}
        name={name}
        role={role}
        onThreadChange={openThread}
        onNameChange={setName}
        onRoleChange={changeRole}
        onOpenModeration={() => setPage("moderation")}
      />
      {error && <p className="error">{error}</p>}
      {page === "moderation" && <ModerationView role={role} onViewThread={openThread} onBack={() => setPage("thread")} />}
      {/* key makes React start a fresh ThreadView whenever the thread changes or a reset arrives. */}
      {page === "thread" && thread && (
        <ThreadView
          key={`${thread.id}-${resetCount}`}
          thread={thread}
          onReset={() => setResetCount((count) => count + 1)}
        />
      )}
    </div>
  );
}
