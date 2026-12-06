
const API_BASE = "https://weather-truck-routing-mfg5-5i969j7sd-developer-061d.vercel.app";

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
  return requestJson("/analyze/", {
    method: "POST",
    body: JSON.stringify(tripPayload),
  });
}

export function fetchTripHistory() {
  return requestJson("/trips/");
}

export function fetchTripDetail(tripId) {
  return requestJson(`/trips/${tripId}/`);
}
