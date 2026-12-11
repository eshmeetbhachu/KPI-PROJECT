import { useEffect, useState } from "react";
import { getHealth } from "./api.js";

export default function App() {
  const [status, setStatus] = useState("checking...");

  useEffect(() => {
    getHealth()
      .then((data) => setStatus(data.status))
      .catch((error) => setStatus(`error: ${error.message}`));
  }, []);

  return <p>Backend status: {status}</p>;
}
