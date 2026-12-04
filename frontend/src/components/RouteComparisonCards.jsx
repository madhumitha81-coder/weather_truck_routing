import React from "react";
import { ShieldCheck } from "lucide-react";
import { formatDuration } from "../utils/risk";

export default function RouteComparisonCards({
  routes,
  selectedRouteIndex,
  onSelectRoute,
}) {
  if (!routes || routes.length === 0) return null;

  return (
    <section aria-label="Route Safety Comparison">
      <div className="routes-grid">
        {routes.map((route, idx) => {
          const isSelected = idx === selectedRouteIndex;
          const severeMiles = Number(route.severe_miles || 0);
          const highMiles = Number(route.high_miles || 0);

          return (
            <button
              key={route.id || route.route_name}
              type="button"
              className={`route-card ${isSelected ? "selected" : ""}`}
              onClick={() => onSelectRoute(idx)}
            >
              <div className="route-card-top">
                <span className="route-card-name">
                  {route.is_recommended && (
                    <ShieldCheck size={16} color="#059669" />
                  )}
                  {route.route_name}
                </span>
                <span
                  className={`rank-tag ${
                    route.is_recommended ? "recommended" : "alternate"
                  }`}
                >
                  {route.is_recommended
                    ? "#1 Safest"
                    : `Rank #${route.recommendation_rank}`}
                </span>
              </div>

              <div className="route-metrics-grid">
                <div className="route-metric">
                  <span className="route-metric-label">Distance</span>
                  <span className="route-metric-val">
                    {route.distance_miles} mi
                  </span>
                </div>

                <div className="route-metric">
                  <span className="route-metric-label">Drive Time</span>
                  <span className="route-metric-val">
                    {formatDuration(route.duration_minutes)}
                  </span>
                </div>

                <div className="route-metric">
                  <span className="route-metric-label">Severe / Stop</span>
                  <span
                    className="route-metric-val"
                    style={{ color: severeMiles > 0 ? "#dc2626" : "#065f46" }}
                  >
                    {severeMiles} mi
                  </span>
                </div>

                <div className="route-metric">
                  <span className="route-metric-label">High Risk</span>
                  <span
                    className="route-metric-val"
                    style={{ color: highMiles > 0 ? "#d97706" : "#0f2933" }}
                  >
                    {highMiles} mi
                  </span>
                </div>
              </div>

              <div className="route-card-footer">
                <span>
                  Avg Risk: <strong>{Number(route.average_risk).toFixed(2)}</strong> / 4.00
                </span>
                <span>{route.checkpoints?.length || 0} checkpoints</span>
              </div>
            </button>
          );
        })}
      </div>
    </section>
  );
}
