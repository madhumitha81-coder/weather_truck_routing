import React from "react";
import {
  AlertCircle,
  ArrowUpDown,
  CalendarClock,
  Loader2,
  MapPin,
  Navigation,
  Scale,
  Truck,
} from "lucide-react";
import { SAMPLE_ROUTES } from "../utils/risk";

const WEIGHT_PRESETS = [20000, 25000, 35000, 45000];
const INTERVAL_OPTIONS = [10, 25, 50];

export default function TripPlannerForm({
  form,
  onChange,
  onSwap,
  onApplySample,
  onSubmit,
  loading,
  error,
}) {
  const weightVal = Number(form.load_weight) || 0;

  let weightNote = "Standard crosswind thresholds apply.";
  if (weightVal > 40000) {
    weightNote = "Heavy load (>40k lbs): 35+ mph wind elevates risk to Severe/No-Travel.";
  } else if (weightVal > 30000) {
    weightNote = "Mid-heavy load (>30k lbs): 45+ mph wind triggers No-Travel.";
  }

  return (
    <section className="panel-card" aria-label="Trip Configuration">
      <div className="panel-header">
        <div>
          <h2 className="panel-title">
            <Truck size={18} />
            Plan Truck Trip
          </h2>
          <p className="panel-subtitle">
            Compare alternative HGV corridors by live checkpoint weather risk
          </p>
        </div>
      </div>

      <form className="trip-form-body" onSubmit={onSubmit}>
        <div className="sample-strip">
          <span className="sample-label">Quick Corridors</span>
          <div className="sample-chips">
            {SAMPLE_ROUTES.map((sample) => (
              <button
                key={sample.label}
                type="button"
                className="sample-chip"
                onClick={() => onApplySample(sample)}
              >
                {sample.label}
              </button>
            ))}
          </div>
        </div>

        <div className="route-inputs-wrap">
          <div className="form-field">
            <label className="form-label" htmlFor="origin-input">
              Origin
            </label>
            <div className="input-box">
              <MapPin size={15} className="input-icon" />
              <input
                id="origin-input"
                type="text"
                className="form-input"
                placeholder="e.g. Hyderabad, Telangana, India"
                value={form.origin}
                onChange={(e) => onChange("origin", e.target.value)}
                required
              />
            </div>
          </div>

          <button
            type="button"
            className="swap-btn"
            title="Swap origin and destination"
            aria-label="Swap origin and destination"
            onClick={onSwap}
          >
            <ArrowUpDown size={14} />
          </button>

          <div className="form-field">
            <label className="form-label" htmlFor="destination-input">
              Destination
            </label>
            <div className="input-box">
              <Navigation size={15} className="input-icon" />
              <input
                id="destination-input"
                type="text"
                className="form-input"
                placeholder="e.g. Bengaluru, Karnataka, India"
                value={form.destination}
                onChange={(e) => onChange("destination", e.target.value)}
                required
              />
            </div>
          </div>
        </div>

        <div className="form-field">
          <label className="form-label" htmlFor="departure-input">
            Departure Time
            <span className="form-hint">Next 16 days</span>
          </label>
          <div className="input-box">
            <CalendarClock size={15} className="input-icon" />
            <input
              id="departure-input"
              type="datetime-local"
              className="form-input"
              value={form.departure_time}
              onChange={(e) => onChange("departure_time", e.target.value)}
              required
            />
          </div>
        </div>

        <div className="form-field">
          <label className="form-label" htmlFor="weight-input">
            Load Weight (lbs)
            <span className="form-hint">Affects wind risk</span>
          </label>
          <div className="input-box">
            <Scale size={15} className="input-icon" />
            <input
              id="weight-input"
              type="number"
              min="1"
              step="500"
              className="form-input"
              value={form.load_weight}
              onChange={(e) => onChange("load_weight", e.target.value)}
              required
            />
          </div>
          <div className="weight-presets">
            {WEIGHT_PRESETS.map((preset) => (
              <button
                key={preset}
                type="button"
                className={`preset-pill ${
                  Number(form.load_weight) === preset ? "active" : ""
                }`}
                onClick={() => onChange("load_weight", preset)}
              >
                {preset.toLocaleString()} lbs
              </button>
            ))}
          </div>
          <span className="form-hint">{weightNote}</span>
        </div>

        <div className="form-field">
          <span className="form-label">
            Checkpoint Interval
            <span className="form-hint">Miles between weather checks</span>
          </span>
          <div className="segmented-control" role="group" aria-label="Checkpoint interval">
            {INTERVAL_OPTIONS.map((miles) => (
              <button
                key={miles}
                type="button"
                className={`segmented-btn ${
                  Number(form.checkpoint_interval) === miles ? "active" : ""
                }`}
                onClick={() => onChange("checkpoint_interval", miles)}
              >
                {miles} miles
              </button>
            ))}
          </div>
        </div>

        {error && (
          <div className="error-banner" role="alert">
            <AlertCircle size={16} style={{ flexShrink: 0, marginTop: 1 }} />
            <span>{error}</span>
          </div>
        )}

        <button type="submit" className="primary-btn" disabled={loading}>
          {loading ? (
            <>
              <Loader2 size={17} className="spin" />
              Analyzing Routes & Weather...
            </>
          ) : (
            <>
              <Navigation size={16} />
              Analyze Safest Route
            </>
          )}
        </button>

        <div className="info-note">
          Routes are ranked by lowest severe/no-travel mileage, fewest high-risk
          miles, lowest distance-weighted average risk, and shortest duration.
        </div>
      </form>
    </section>
  );
}
