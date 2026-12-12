const API_URL = "http://127.0.0.1:8000";

// Who is calling is kept in localStorage, so a refresh keeps it and every request can read it.
export function loadCaller() {
  return {
    name: localStorage.getItem("userName") || "",
    role: localStorage.getItem("userRole") || "user",
  };
}

export function saveCaller(name, role) {
  localStorage.setItem("userName", name);
  localStorage.setItem("userRole", role);
}
