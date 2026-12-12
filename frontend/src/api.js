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

async function request(path, options = {}) {
  const caller = loadCaller();
  const response = await fetch(API_URL + path, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      "X-User-Name": caller.name,
      "X-User-Role": caller.role,
    },
  });
  // A crash can return plain text instead of JSON, so a failed parse just gives null.
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const error = new Error(errorMessage(data, response.status));
    error.status = response.status;
    throw error;
  }
  return data;
}

// Our own errors have a text "detail"; FastAPI's input errors have a list instead.
function errorMessage(data, status) {
  if (data && typeof data.detail === "string") {
    return data.detail;
  }
  return `Request failed (${status})`;
}

// Adds ?name=value only when there is a value, so the first page sends no cursor.
function withCursor(path, name, value) {
  return value == null ? path : `${path}?${name}=${value}`;
}

export function getThreads() {
  return request("/threads");
}

export function getComments(threadId, before) {
  return request(withCursor(`/threads/${threadId}/comments`, "before", before));
}

export function getReplies(commentId, after) {
  return request(withCursor(`/comments/${commentId}/replies`, "after", after));
}

export function postComment(threadId, body) {
  return request(`/threads/${threadId}/comments`, {
    method: "POST",
    body: JSON.stringify({ body }),
  });
}

export function postReply(commentId, body) {
  return request(`/comments/${commentId}/replies`, {
    method: "POST",
    body: JSON.stringify({ body }),
  });
}

export function reportComment(commentId, reason) {
  return request(`/comments/${commentId}/reports`, {
    method: "POST",
    body: JSON.stringify({ reason }),
  });
}

export function getModerationQueue() {
  return request("/moderation/queue");
}

export function approveComment(commentId) {
  return request(`/moderation/comments/${commentId}/approve`, { method: "POST" });
}

export function removeComment(commentId) {
  return request(`/moderation/comments/${commentId}/remove`, { method: "POST" });
}

export function getFailedChecks() {
  return request("/moderation/failed-checks");
}

export function recheckComment(commentId) {
  return request(`/moderation/comments/${commentId}/recheck`, { method: "POST" });
}

export function getLatestEventId(threadId) {
  return request(`/threads/${threadId}/events/latest`);
}

// EventSource reconnects by itself and then sends Last-Event-ID, so the server replays what was missed.
// It cannot send our name headers, which is why the streams carry nothing private.
export function openThreadStream(threadId, afterId, { onOpen, onError, onEvent }) {
  const stream = new EventSource(`${API_URL}/threads/${threadId}/events?after=${afterId}`);
  listenFor(stream, ["comment_created", "comment_removed", "reset"], onEvent);
  stream.onopen = onOpen;
  stream.onerror = onError;
  return stream;
}

export function openModerationStream({ onOpen, onError, onNudge }) {
  const stream = new EventSource(`${API_URL}/moderation/events`);
  listenFor(stream, ["report_created", "reports_resolved"], onNudge);
  stream.onopen = onOpen;
  stream.onerror = onError;
  return stream;
}

function listenFor(stream, types, onEvent) {
  for (const type of types) {
    stream.addEventListener(type, (message) => onEvent(type, JSON.parse(message.data)));
  }
}
