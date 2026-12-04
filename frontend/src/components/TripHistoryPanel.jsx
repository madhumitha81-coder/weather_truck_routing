import React, { useState } from "react";
import {
  ArrowRight,
  CalendarClock,
  FolderOpen,
  History,
  Loader2,
  Scale,
  Search,
  ShieldCheck,
} from "lucide-react";
import { formatArrivalTime, formatDuration } from "../utils/risk";

export default function TripHistoryPanel({
  trips,
  loading,
  loadingTripId,
  onLoadTrip,
}) {
  const [query, setQuery] = useState("");

  const filteredTrips = (trips || []).filter((trip) => {
    const q = query.trim().toLowerCase();
    if (!q) return true;
    return (
      trip.origin.toLowerCase().includes(q) ||
      trip.destination.toLowerCase().includes(q) ||
      String(trip.id).includes(q)
    );
  });

  return (
    <section className="panel-card" aria-label="Analyzed Trip History">
      <div className="panel-header" style={{ flexWrap: "wrap" }}>
        <div>
          <h2 className="panel-title">
            <History size={18} />
            Saved Trip History
          </h2>
          <p className="panel-subtitle">
            Reload previously analyzed trips and route weather snapshots from SQLite
          </p>
        </div>

        <div className="input-box" style={{ width: 280, maxWidth: "100%" }}>
          <Search size={15} className="input-icon" />
          <input
            type="text"
            className="form-input"
            placeholder="Filter by city or trip ID..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
        </div>
      </div>

      {loading ? (
        <div className="empty-state">
          <Loader2 size={28} className="spin" color="#053844" />
          <p>Loading trip history...</p>
        </div>
      ) : filteredTrips.length === 0 ? (
        <div className="empty-state">
          <div className="empty-icon-circle">
            <History size={24} />
          </div>
          <h3>No matching trips found</h3>
          <p>
            Run a route weather analysis in the Route Analyzer tab to save and
            compare corridors here.
          </p>
        </div>
      ) : (
        <div className="history-grid">
          {filteredTrips.map((trip) => {
            const dep = formatArrivalTime(trip.departure_time);
            const summary = trip.recommended_summary;
            const isBusy = loadingTripId === trip.id;

            return (
              <article key={trip.id} className="history-card">
                <div className="route-card-top">
                  <span className="rank-tag alternate">Trip #{trip.id}</span>
                  {trip.recommended_route && (
                    <span className="rank-tag recommended">
                      <ShieldCheck
                        size={12}
                        style={{ marginRight: 4, verticalAlign: -2 }}
                      />
                      {trip.recommended_route}
                    </span>
                  )}
                </div>

                <h3 className="history-route-title">
                  {trip.origin}{" "}
                  <ArrowRight
                    size={14}
                    style={{ verticalAlign: -2, margin: "0 2px" }}
                  />{" "}
                  {trip.destination}
                </h3>

                <div className="trip-meta-pills">
                  <span className="meta-pill">
                    <Scale size={12} />
                    {Number(trip.load_weight).toLocaleString()} lbs
                  </span>
                  <span className="meta-pill">
                    <CalendarClock size={12} />
                    {dep.local}
                  </span>
                  <span className="meta-pill">
                    Every {trip.checkpoint_interval} mi
                  </span>
                </div>

                {summary && (
                  <div className="route-metrics-grid">
                    <div className="route-metric">
                      <span className="route-metric-label">Safest Dist</span>
                      <span className="route-metric-val">
                        {summary.distance_miles} mi
                      </span>
                    </div>
                    <div className="route-metric">
                      <span className="route-metric-label">Est. Time</span>
                      <span className="route-metric-val">
                        {formatDuration(summary.duration_minutes)}
                      </span>
                    </div>
                    <div className="route-metric">
                      <span className="route-metric-label">Avg Risk</span>
                      <span className="route-metric-val">
                        {Number(summary.average_risk).toFixed(2)}
                      </span>
                    </div>
                    <div className="route-metric">
                      <span className="route-metric-label">Routes Scored</span>
                      <span className="route-metric-val">
                        {trip.routes_count}
                      </span>
                    </div>
                  </div>
                )}

                <div className="history-actions">
                  <span className="form-hint">
                    Saved {formatArrivalTime(trip.created_at).local}
                  </span>
                  <button
                    type="button"
                    className="secondary-btn"
                    disabled={isBusy}
                    onClick={() => onLoadTrip(trip.id)}
                  >
                    {isBusy ? (
                      <>
                        <Loader2 size={14} className="spin" />
                        Opening...
                      </>
                    ) : (
                      <>
                        <FolderOpen size={14} />
                        Open Analysis
                      </>
                    )}
                  </button>
                </div>
              </article>
            );
          })}
        </div>
      )}
    </section>
  );
}
