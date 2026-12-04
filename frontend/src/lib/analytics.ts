/*
 * Analytics utility — events are sent to the FastAPI backend (POST /api/track), stored in
 * MongoDB and shown in /admin.
 */

// Generate a session ID for this browser session
const SESSION_ID = (() => {
  let id = sessionStorage.getItem("askpranav_session");
  if (!id) {
    id = Math.random().toString(36).slice(2) + Date.now().toString(36);
    sessionStorage.setItem("askpranav_session", id);
  }
  return id;
})();

// Send to server via fetch (non-blocking, fire-and-forget)
function trackServer(event: string, data?: string) {
  fetch("/api/track", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ event, data, sessionId: SESSION_ID }),
    keepalive: true,
  }).catch(() => {}); // Silent fail
}

export function trackEvent(event: string, data?: string | Record<string, string | number>) {
  const dataStr = typeof data === "string" ? data : data ? JSON.stringify(data) : undefined;
  trackServer(event, dataStr);
}

// Pre-defined event helpers
export const analytics = {
  cvDownload: () => trackEvent("cv_download"),
  chatMessage: (query: string) => trackEvent("chat_message", query.slice(0, 200)),
  chipClick: (chip: string) => trackEvent("chip_click", chip),
  shareConversation: () => trackEvent("share_conversation"),
  browseTraditional: () => trackEvent("browse_traditional"),
  themeToggle: (theme: string) => trackEvent("theme_toggle", theme),
  pageView: (page: string) => trackEvent("page_view", page),
};
