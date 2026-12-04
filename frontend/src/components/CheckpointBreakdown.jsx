import React, { useState } from "react";
import { CloudRain, Info, Snowflake, Wind } from "lucide-react";
import { formatArrivalTime, getRiskMeta } from "../utils/risk";

export default function CheckpointBreakdown({
  route,
  selectedCheckpoint,
  onSelectCheckpoint,
}) {
  const [onlyElevated, setOnlyElevated] = useState(false);
  const [showRules, setShowRules] = useState(false);

  if (!route) return null;

  const checkpoints = route.checkpoints || [];
  const elevatedCount = checkpoints.filter(
    (cp) => cp.overall_risk !== "low"
  ).length;

  const displayedCheckpoints = onlyElevated
    ? checkpoints.filter((cp) => cp.overall_risk !== "low")
    : checkpoints;

  return (
    <section className="panel-card" aria-label="Checkpoint Weather Analysis">
      <div className="panel-header">
        <div>
          <h2 className="panel-title">
            Checkpoint Weather Breakdown — {route.route_name}
          </h2>
          <p className="panel-subtitle">
            {checkpoints.length} route checkpoints · {elevatedCount} with
            moderate or higher weather risk
          </p>
        </div>

        <div className="checkpoint-controls">
          <button
            type="button"
            className={`filter-pill ${!onlyElevated ? "active" : ""}`}
            onClick={() => setOnlyElevated(false)}
          >
            All ({checkpoints.length})
          </button>
          <button
            type="button"
            className={`filter-pill ${onlyElevated ? "active" : ""}`}
            onClick={() => setOnlyElevated(true)}
          >
            Elevated Risk ({elevatedCount})
          </button>
          <button
            type="button"
            className={`filter-pill ${showRules ? "active" : ""}`}
            onClick={() => setShowRules((prev) => !prev)}
          >
            <Info size={12} style={{ marginRight: 4, verticalAlign: -1 }} />
            Risk Rules
          </button>
        </div>
      </div>

      {showRules && (
        <div className="rules-box">
          <strong>HGV Weather Risk Classification Rules</strong>
          <div className="rules-grid">
            <div className="rules-col">
              <h4>
                <Wind size={13} style={{ verticalAlign: -2, marginRight: 5 }} />
                Wind Speed (mph)
              </h4>
              <ul>
                <li>55+ mph: No Travel</li>
                <li>45–54 mph: No Travel if load &gt; 30,000 lbs, else Severe</li>
                <li>35–44 mph: Severe if load &gt; 40,000 lbs, else High</li>
                <li>25–34 mph: Moderate · &lt; 25 mph: Low</li>
              </ul>
            </div>

            <div className="rules-col">
              <h4>
                <CloudRain
                  size={13}
                  style={{ verticalAlign: -2, marginRight: 5 }}
                />
                Precipitation (in/hr)
              </h4>
              <ul>
                <li>&gt; 1.00 in/hr: No Travel</li>
                <li>0.50–1.00 in/hr: Severe</li>
                <li>0.25–0.49 in/hr: High</li>
                <li>0.10–0.24 in/hr: Moderate · &lt; 0.10: Low</li>
              </ul>
            </div>

            <div className="rules-col">
              <h4>
                <Snowflake
                  size={13}
                  style={{ verticalAlign: -2, marginRight: 5 }}
                />
                Snowfall (in/hr)
              </h4>
              <ul>
                <li>&gt; 3.00 in/hr: No Travel</li>
                <li>2.00–3.00 in/hr: Severe</li>
                <li>1.00–1.99 in/hr: High</li>
                <li>0.50–0.99 in/hr: Moderate · &lt; 0.50: Low</li>
              </ul>
            </div>
          </div>
        </div>
      )}

      {checkpoints.length > 0 && (
        <div className="timeline-strip">
          <span className="sample-label">Corridor Risk Profile (Mile 0 → {route.distance_miles} mi)</span>
          <div className="timeline-bars">
            {checkpoints.map((cp) => {
              const meta = getRiskMeta(cp.overall_risk);
              return (
                <button
                  key={cp.checkpoint}
                  type="button"
                  className="timeline-segment"
                  style={{
                    flexGrow: Math.max(cp.segment_miles || 1, 1),
                    backgroundColor: meta.color,
                  }}
                  title={`CP #${cp.checkpoint} (${cp.distance_miles} mi): ${meta.label}`}
                  onClick={() => onSelectCheckpoint(cp.checkpoint)}
                />
              );
            })}
          </div>
        </div>
      )}

      <div className="table-scroll">
        {displayedCheckpoints.length === 0 ? (
          <div className="info-note" style={{ marginTop: 12 }}>
            No elevated-risk checkpoints along {route.route_name}. All
            checkpoints are forecast as Low risk.
          </div>
        ) : (
          <table className="checkpoint-table">
            <thead>
              <tr>
                <th>CP</th>
                <th>Milepost</th>
                <th>Estimated Arrival</th>
                <th>Wind</th>
                <th>Rain</th>
                <th>Snow</th>
                <th>Overall Risk</th>
              </tr>
            </thead>
            <tbody>
              {displayedCheckpoints.map((cp) => {
                const eta = formatArrivalTime(cp.arrival_time);
                const overall = getRiskMeta(cp.overall_risk);
                const isSelected = cp.checkpoint === selectedCheckpoint;

                return (
                  <tr
                    key={cp.checkpoint}
                    className={`checkpoint-row ${isSelected ? "selected" : ""}`}
                    onClick={() => onSelectCheckpoint(cp.checkpoint)}
                  >
                    <td>
                      <strong>#{cp.checkpoint}</strong>
                    </td>
                    <td>
                      <strong>{cp.distance_miles} mi</strong>
                      <span className="sub-val">+{cp.segment_miles} mi seg</span>
                    </td>
                    <td>
                      <span>{eta.local}</span>
                      <span className="sub-val">{eta.utc}</span>
                    </td>
                    <td>
                      <strong>{cp.weather?.wind_speed ?? 0} mph</strong>
                      <span className="sub-val">{cp.wind_risk}</span>
                    </td>
                    <td>
                      <strong>{cp.weather?.rain ?? 0} in/hr</strong>
                      <span className="sub-val">{cp.rain_risk}</span>
                    </td>
                    <td>
                      <strong>{cp.weather?.snow ?? 0} in/hr</strong>
                      <span className="sub-val">{cp.snow_risk}</span>
                    </td>
                    <td>
                      <span className={`risk-badge ${cp.overall_risk}`}>
                        {overall.label}
                      </span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </div>
    </section>
  );
}
