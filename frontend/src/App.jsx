import React, { useCallback, useEffect, useState } from "react";
import {
  ArrowRight,
  CalendarClock,
  Compass,
  Scale,
  ShieldCheck,
} from "lucide-react";
import SpotterLayout from "./components/SpotterLayout";
import TripPlannerForm from "./components/TripPlannerForm";
import RouteMap from "./components/RouteMap";
import RouteComparisonCards from "./components/RouteComparisonCards";
import CheckpointBreakdown from "./components/CheckpointBreakdown";
import TripHistoryPanel from "./components/TripHistoryPanel";
import LoginPage from "./components/LoginPage";
import { AuthProvider, useAuth } from "./context/AuthContext";
import {
  analyzeTrip,
  checkApiHealth,
  fetchTripDetail,
  fetchTripHistory,
} from "./services/api";
import { formatArrivalTime, getDefaultDepartureLocal } from "./utils/risk";

function AppContent() {
  const { accessToken, isAuthenticated, loading: authLoading } = useAuth();
  const [activeTab, setActiveTab] = useState("planner");
  const [apiStatus, setApiStatus] = useState("checking");

  const [form, setForm] = useState({
    origin: "Hyderabad, Telangana, India",
    destination: "Bengaluru, Karnataka, India",
    departure_time: getDefaultDepartureLocal(),
    load_weight: 25000,
    checkpoint_interval: 25,
  });

  const [tripResult, setTripResult] = useState(null);
  const [selectedRouteIndex, setSelectedRouteIndex] = useState(0);
  const [selectedCheckpoint, setSelectedCheckpoint] = useState(null);

  const [history, setHistory] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [loadingTripId, setLoadingTripId] = useState(null);

  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState("");

  const loadHistory = useCallback(async () => {
    if (!accessToken) return [];
    setHistoryLoading(true);
    try {
      const data = await fetchTripHistory(accessToken);
      setHistory(Array.isArray(data) ? data : []);
      return Array.isArray(data) ? data : [];
    } catch {
      return [];
    } finally {
      setHistoryLoading(false);
    }
  }, [accessToken]);

  const handleLoadTripDetail = useCallback(async (tripId) => {
    if (!accessToken) return;
    setLoadingTripId(tripId);
    setError("");
    try {
      const detail = await fetchTripDetail(tripId, accessToken);
      setTripResult(detail);
      setSelectedRouteIndex(0);
      setSelectedCheckpoint(null);
      setActiveTab("planner");
    } catch (err) {
      setError(err.message || "Could not load trip details.");
    } finally {
      setLoadingTripId(null);
    }
  }, [accessToken]);

  useEffect(() => {
    let active = true;
    checkApiHealth()
      .then(() => {
        if (active) setApiStatus("online");
      })
      .catch(() => {
        if (active) setApiStatus("offline");
      });

    if (isAuthenticated) {
      loadHistory().then((items) => {
        if (active && items.length > 0 && !tripResult) {
          handleLoadTripDetail(items[0].id);
        }
      });
    }

    return () => {
      active = false;
    };
  }, [isAuthenticated, loadHistory, handleLoadTripDetail, tripResult]);

  const handleFieldChange = (field, value) => {
    setForm((prev) => ({ ...prev, [field]: value }));
  };

  const handleSwap = () => {
    setForm((prev) => ({
      ...prev,
      origin: prev.destination,
      destination: prev.origin,
    }));
  };

  const handleApplySample = (sample) => {
    setForm((prev) => ({
      ...prev,
      origin: sample.origin,
      destination: sample.destination,
      load_weight: sample.load_weight,
      checkpoint_interval: sample.checkpoint_interval,
    }));
    setError("");
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!accessToken) return;
    setAnalyzing(true);
    setError("");

    try {
      const departureDate = new Date(form.departure_time);
      if (Number.isNaN(departureDate.getTime())) {
        throw new Error("Please select a valid departure date and time.");
      }

      const payload = {
        origin: form.origin.trim(),
        destination: form.destination.trim(),
        departure_time: departureDate.toISOString(),
        load_weight: Number(form.load_weight),
        checkpoint_interval: Number(form.checkpoint_interval),
      };

      const result = await analyzeTrip(payload, accessToken);
      setTripResult(result);
      setSelectedRouteIndex(0);
      setSelectedCheckpoint(null);
      setApiStatus("online");
      loadHistory();
    } catch (err) {
      setError(err.message || "Failed to analyze routes.");
    } finally {
      setAnalyzing(false);
    }
  };

  const handleSelectRoute = (idx) => {
    setSelectedRouteIndex(idx);
    setSelectedCheckpoint(null);
  };

  const activeRoute = tripResult?.routes?.[selectedRouteIndex] || null;
  const departureDisplay = tripResult?.departure_time
    ? formatArrivalTime(tripResult.departure_time)
    : null;

  if (authLoading) {
    return (
      <SpotterLayout
        activeTab={activeTab}
        onTabChange={setActiveTab}
        historyCount={0}
        apiStatus={apiStatus}
      >
        <div className="loading-screen">
          <div className="loader" />
        </div>
      </SpotterLayout>
    );
  }

  if (!isAuthenticated) {
    return <LoginPage />;
  }

  return (
    <SpotterLayout
      activeTab={activeTab}
      onTabChange={setActiveTab}
      historyCount={history.length}
      apiStatus={apiStatus}
    >
      {activeTab === "history" ? (
        <TripHistoryPanel
          trips={history}
          loading={historyLoading}
          loadingTripId={loadingTripId}
          onLoadTrip={handleLoadTripDetail}
        />
      ) : (
        <div className="workspace-grid">
          <TripPlannerForm
            form={form}
            onChange={handleFieldChange}
            onSwap={handleSwap}
            onApplySample={handleApplySample}
            onSubmit={handleSubmit}
            loading={analyzing}
            error={error}
          />

          <div className="results-stack">
            {tripResult ? (
              <>
                <div className="trip-summary-banner">
                  <div>
                    <h1 className="trip-route-heading">
                      <span>{tripResult.origin}</span>
                      <ArrowRight size={17} />
                      <span>{tripResult.destination}</span>
                    </h1>

                    <div className="trip-meta-pills">
                      {departureDisplay && (
                        <span className="meta-pill">
                          <CalendarClock size={12} />
                          Departs {departureDisplay.local}
                        </span>
                      )}
                      <span className="meta-pill">
                        <Scale size={12} />
                        {Number(tripResult.load_weight).toLocaleString()} lbs
                      </span>
                      <span className="meta-pill">
                        {tripResult.routes_count} alternative corridor
                        {tripResult.routes_count === 1 ? "" : "s"}
                      </span>
                    </div>
                  </div>

                  {tripResult.recommended_route && (
                    <div className="recommended-highlight">
                      <ShieldCheck size={16} />
                      Recommended: {tripResult.recommended_route}
                    </div>
                  )}
                </div>

                <RouteComparisonCards
                  routes={tripResult.routes}
                  selectedRouteIndex={selectedRouteIndex}
                  onSelectRoute={handleSelectRoute}
                />

                <RouteMap
                  routes={tripResult.routes}
                  selectedRouteIndex={selectedRouteIndex}
                  onSelectRoute={handleSelectRoute}
                  selectedCheckpoint={selectedCheckpoint}
                  onSelectCheckpoint={setSelectedCheckpoint}
                />

                <CheckpointBreakdown
                  route={activeRoute}
                  selectedCheckpoint={selectedCheckpoint}
                  onSelectCheckpoint={setSelectedCheckpoint}
                />
              </>
            ) : (
              <section className="panel-card empty-state">
                <div className="empty-icon-circle">
                  <Compass size={26} />
                </div>
                <h3>Ready to Analyze Truck Corridors</h3>
                <p>
                  Enter an origin, destination, departure time, and trailer load
                  weight on the left to evaluate alternative HGV routes against
                  hourly wind, rain, and snowfall forecasts.
                </p>
              </section>
            )}
          </div>
        </div>
      )}
    </SpotterLayout>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <AppContent />
    </AuthProvider>
  );
}
