export const RISK_META = {
  low: {
    label: "Low",
    color: "#10b981",
    short: "Clear",
  },
  moderate: {
    label: "Moderate",
    color: "#f59e0b",
    short: "Caution",
  },
  high: {
    label: "High",
    color: "#f97316",
    short: "High Risk",
  },
  severe: {
    label: "Severe",
    color: "#ef4444",
    short: "Severe",
  },
  no_travel: {
    label: "No Travel",
    color: "#991b1b",
    short: "Stop",
  },
};

export function getRiskMeta(level) {
  return RISK_META[level] || RISK_META.low;
}

export function formatDuration(minutes) {
  const total = Math.round(Number(minutes) || 0);
  const hours = Math.floor(total / 60);
  const mins = total % 60;
  if (hours <= 0) return `${mins}m`;
  return `${hours}h ${mins}m`;
}

export function formatArrivalTime(isoString) {
  if (!isoString) return { local: "—", utc: "" };
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return { local: isoString, utc: "" };

  const local = date.toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });

  const utc = date.toLocaleString("en-US", {
    timeZone: "UTC",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  });

  return { local, utc: `${utc} UTC` };
}

export function getDefaultDepartureLocal() {
  const tomorrow = new Date(Date.now() + 24 * 60 * 60 * 1000);
  tomorrow.setMinutes(0, 0, 0);
  const pad = (n) => String(n).padStart(2, "0");
  return `${tomorrow.getFullYear()}-${pad(tomorrow.getMonth() + 1)}-${pad(
    tomorrow.getDate()
  )}T${pad(tomorrow.getHours())}:00`;
}

export const SAMPLE_ROUTES = [
  {
    label: "Hyderabad → Bengaluru",
    origin: "Hyderabad, Telangana, India",
    destination: "Bengaluru, Karnataka, India",
    load_weight: 25000,
    checkpoint_interval: 25,
  },
  {
    label: "Chicago → Detroit",
    origin: "Chicago, Illinois, USA",
    destination: "Detroit, Michigan, USA",
    load_weight: 38000,
    checkpoint_interval: 25,
  },
  {
    label: "Denver → Salt Lake City",
    origin: "Denver, Colorado, USA",
    destination: "Salt Lake City, Utah, USA",
    load_weight: 44000,
    checkpoint_interval: 50,
  },
];
