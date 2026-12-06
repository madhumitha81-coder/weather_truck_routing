
const API_BASE = (
  import.meta.env.VITE_API_BASE_URL ||
  (import.meta.env.DEV
    ? "http://127.0.0.1:8000"
    : "https://weather-truck-routing-seven.vercel.app")
).replace(/\/$/, "");

function parseApiError(payload, fallback) {
  if (!payload || typeof payload !== "object") return fallback;
  if (typeof payload.error === "string" && payload.error) return payload.error;
  if (typeof payload.detail === "string" && payload.detail) return payload.detail;

  const fieldMessages = Object.entries(payload)
    .map(([field, msgs]) => {
      const text = Array.isArray(msgs) ? msgs.join(" ") : String(msgs);
      return `${field.replace(/_/g, " ")}: ${text}`;
    })
    .filter(Boolean);

  return fieldMessages.length ? fieldMessages.join(" · ") : fallback;
}

async function requestJson(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });

  let data = null;

  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    throw new Error(
      parseApiError(data, `Request failed with status ${response.status}`)
    );
  }

  return data;
}

export function checkApiHealth() {
  return requestJson("/");
}

export function analyzeTrip(tripPayload) {
  return requestJson("/api/analyze/", {
    method: "POST",
    body: JSON.stringify(tripPayload),
  });
}

export function fetchTripHistory() {
  return requestJson("/api/trips/");
}

export function fetchTripDetail(tripId) {
  return requestJson(`/api/trips/${tripId}/`);
}
