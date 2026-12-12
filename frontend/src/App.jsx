import { useEffect, useState } from "react";
import { loadCaller, saveCaller } from "./api.js";
import ModerationView from "./components/ModerationView.jsx";
import TopBar from "./components/TopBar.jsx";

export default function App() {
  const [name, setName] = useState(() => loadCaller().name);
  const [role, setRole] = useState(() => loadCaller().role);
  const [page, setPage] = useState("thread");

  useEffect(() => {
    saveCaller(name, role);
  }, [name, role]);

  return (
    <div className="app">
      <TopBar
        name={name}
        role={role}
        onNameChange={setName}
        onRoleChange={setRole}
        onOpenModeration={() => setPage("moderation")}
      />
      {page === "moderation" ? <ModerationView role={role} /> : <p>Thread view comes next.</p>}
    </div>
  );
}
