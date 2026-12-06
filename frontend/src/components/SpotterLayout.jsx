import React from "react";
import { History, Navigation, LogOut, User } from "lucide-react";
import { useAuth } from "../context/AuthContext";

export default function SpotterLayout({
  activeTab,
  onTabChange,
  historyCount,
  apiStatus,
  children,
}) {
  const { user, logout, isAuthenticated } = useAuth();

  const statusLabel =
    apiStatus === "online"
      ? "Backend Connected"
      : apiStatus === "offline"
      ? "Backend Offline"
      : "Checking API...";

  return (
    <div className="spotter-shell">
      <header className="spotter-header">
        <div className="spotter-header-inner">
          <div className="spotter-brand">
            <a
              href="#top"
              className="spotter-logo"
              onClick={(e) => {
                e.preventDefault();
                onTabChange("planner");
              }}
            >
              <span className="spotter-dots" aria-hidden="true">
                <span className="spotter-dot spotter-dot-coral" />
                <span className="spotter-dot spotter-dot-mist" />
                <span className="spotter-dot spotter-dot-white" />
              </span>
              <span className="spotter-wordmark">spotter</span>
            </a>

            <div className="spotter-tagline">
              <span className="spotter-tagline-title">
                Weather-Aware HGV Route Intelligence
              </span>
              <span className="spotter-tagline-sub">
                Safest truck corridor selection across live hourly forecasts
              </span>
            </div>
          </div>

          <div className="spotter-header-controls">
            <nav className="spotter-nav-tabs" aria-label="Primary sections">
              <button
                type="button"
                className={`spotter-nav-tab ${
                  activeTab === "planner" ? "active" : ""
                }`}
                onClick={() => onTabChange("planner")}
              >
                <Navigation size={14} />
                Route Analyzer
              </button>
              <button
                type="button"
                className={`spotter-nav-tab ${
                  activeTab === "history" ? "active" : ""
                }`}
                onClick={() => onTabChange("history")}
              >
                <History size={14} />
                Trip History
                <span className="spotter-tab-count">{historyCount}</span>
              </button>
            </nav>

            <div className="spotter-user-menu">
              {isAuthenticated && user && (
                <div className="user-info">
                  <div className="user-avatar">
                    <User size={16} />
                  </div>
                  <span className="user-email">{user.email}</span>
                  <button
                    type="button"
                    className="logout-btn"
                    onClick={logout}
                    title="Sign out"
                    aria-label="Sign out"
                  >
                    <LogOut size={16} />
                  </button>
                </div>
              )}
            </div>

            <div className="api-status-pill" title="Django REST API status">
              <span className={`api-status-dot ${apiStatus}`} />
              <span>{statusLabel}</span>
            </div>
          </div>
        </div>
      </header>

      <svg
        className="spotter-wave-top"
        viewBox="0 0 1440 44"
        preserveAspectRatio="none"
        aria-hidden="true"
      >
        <path d="M0,0 L1440,0 L1440,6 Q720,46 0,6 Z" fill="#053844" />
      </svg>

      <main className="spotter-main">{children}</main>

      <svg
        className="spotter-wave-bottom"
        viewBox="0 0 1440 44"
        preserveAspectRatio="none"
        aria-hidden="true"
      >
        <path d="M0,38 Q720,-4 1440,38 L1440,44 L0,44 Z" fill="#053844" />
      </svg>

      <footer className="spotter-footer">
        <div className="spotter-footer-inner">
          <div className="spotter-footer-brand">
            <span className="spotter-dots" aria-hidden="true">
              <span className="spotter-dot spotter-dot-coral" />
              <span className="spotter-dot spotter-dot-mist" />
              <span className="spotter-dot spotter-dot-white" />
            </span>
            <span>spotter</span>
          </div>
          <span>
            Profile: Heavy Goods Vehicle (driving-hgv) · Routing via
            OpenRouteService · Forecasts via Open-Meteo
          </span>
        </div>
      </footer>
    </div>
  );
}
