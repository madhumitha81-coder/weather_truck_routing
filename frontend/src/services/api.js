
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

async function requestJson(path, options = {}, accessToken = null) {
  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {}),
  };

  if (accessToken) {
    headers.Authorization = `Bearer ${accessToken}`;
  }

  const response = await fetch(`${API_BASE}${path}`, {
    headers,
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

export function analyzeTrip(tripPayload, accessToken) {
  return requestJson("/api/analyze/", {
    method: "POST",
    body: JSON.stringify(tripPayload),
  }, accessToken);
}

export function fetchTripHistory(accessToken) {
  return requestJson("/api/trips/", {}, accessToken);
}

export function fetchTripDetail(tripId, accessToken) {
  return requestJson(`/api/trips/${tripId}/`, {}, accessToken);
}

export function fetchUserInfo(accessToken) {
  return requestJson("/api/user/", {}, accessToken);
}

export function googleLogin(credential) {
  return requestJson("/api/auth/social/google/", {
    method: "POST",
    body: JSON.stringify({ id_token: credential }),
  });
}

export function logoutUser(accessToken) {
  return requestJson("/api/auth/logout/", {
    method: "POST",
  }, accessToken);
}

export function refreshToken(refreshToken) {
  return requestJson("/api/auth/token/refresh/", {
    method: "POST",
    body: JSON.stringify({ refresh: refreshToken }),
  });
}
