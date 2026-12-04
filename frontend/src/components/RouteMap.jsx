import React, { useEffect, useRef } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { Map as MapIcon } from "lucide-react";
import { RISK_META, formatArrivalTime, getRiskMeta } from "../utils/risk";

function createEndpointIcon(label, bgColor) {
  return L.divIcon({
    className: "spotter-endpoint-pin",
    html: `<div style="
      width: 28px;
      height: 28px;
      border-radius: 999px;
      background: ${bgColor};
      color: #ffffff;
      font-weight: 700;
      font-size: 12px;
      display: flex;
      align-items: center;
      justify-content: center;
      border: 2.5px solid #ffffff;
      box-shadow: 0 3px 10px rgba(5, 56, 68, 0.35);
    ">${label}</div>`,
    iconSize: [28, 28],
    iconAnchor: [14, 14],
  });
}

export default function RouteMap({
  routes,
  selectedRouteIndex,
  onSelectRoute,
  selectedCheckpoint,
  onSelectCheckpoint,
}) {
  const containerRef = useRef(null);
  const mapRef = useRef(null);
  const layerGroupRef = useRef(null);
  const markerByCheckpointRef = useRef({});
  const lastTripRouteKeyRef = useRef("");

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;

    const map = L.map(containerRef.current, {
      zoomControl: true,
      scrollWheelZoom: true,
    }).setView([20.5937, 78.9629], 5);

    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
      maxZoom: 18,
    }).addTo(map);

    layerGroupRef.current = L.layerGroup().addTo(map);
    mapRef.current = map;

    return () => {
      map.remove();
      mapRef.current = null;
      layerGroupRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    const layerGroup = layerGroupRef.current;
    if (!map || !layerGroup) return;

    layerGroup.clearLayers();
    markerByCheckpointRef.current = {};

    if (!routes || routes.length === 0) return;

    const bounds = L.latLngBounds([]);

    // Draw inactive alternative routes underneath first
    routes.forEach((route, idx) => {
      if (idx === selectedRouteIndex) return;
      const coords = (route.geometry?.coordinates || []).map(([lon, lat]) => [
        lat,
        lon,
      ]);
      if (coords.length < 2) return;

      coords.forEach((pt) => bounds.extend(pt));

      const altLine = L.polyline(coords, {
        color: "#8fa7b0",
        weight: 4,
        opacity: 0.72,
        dashArray: "7 6",
      });
      altLine.on("click", () => onSelectRoute(idx));
      altLine.bindTooltip(
        `${route.route_name} · ${route.distance_miles} mi · Avg Risk ${route.average_risk}`,
        { sticky: true }
      );
      altLine.addTo(layerGroup);
    });

    const activeRoute = routes[selectedRouteIndex] || routes[0];
    const activeCoords = (activeRoute?.geometry?.coordinates || []).map(
      ([lon, lat]) => [lat, lon]
    );

    if (activeCoords.length >= 2) {
      activeCoords.forEach((pt) => bounds.extend(pt));

      // Crisp white halo underneath active Spotter teal route line
      L.polyline(activeCoords, {
        color: "#ffffff",
        weight: 8,
        opacity: 0.9,
      }).addTo(layerGroup);

      L.polyline(activeCoords, {
        color: "#053844",
        weight: 5,
        opacity: 0.96,
      }).addTo(layerGroup);

      const startPt = activeCoords[0];
      const endPt = activeCoords[activeCoords.length - 1];

      L.marker(startPt, {
        icon: createEndpointIcon("A", "#053844"),
      })
        .bindPopup("<strong>Origin</strong>")
        .addTo(layerGroup);

      L.marker(endPt, {
        icon: createEndpointIcon("B", "#eb5c74"),
      })
        .bindPopup("<strong>Destination</strong>")
        .addTo(layerGroup);
    }

    // Draw weather checkpoint markers along the active route
    const checkpoints = activeRoute?.checkpoints || [];
    checkpoints.forEach((cp) => {
      const meta = getRiskMeta(cp.overall_risk);
      const isSelected = cp.checkpoint === selectedCheckpoint;
      const eta = formatArrivalTime(cp.arrival_time);

      const marker = L.circleMarker([cp.latitude, cp.longitude], {
        radius: isSelected ? 9 : 6.5,
        color: "#ffffff",
        weight: isSelected ? 3 : 2,
        fillColor: meta.color,
        fillOpacity: 0.95,
      });

      marker.bindPopup(`
        <div style="font-family: Inter, sans-serif; min-width: 190px; line-height: 1.45;">
          <div style="font-weight: 700; color: #053844; margin-bottom: 4px;">
            Checkpoint #${cp.checkpoint} · Mile ${cp.distance_miles}
          </div>
          <div style="font-size: 12px; color: #475569; margin-bottom: 6px;">
            ETA: ${eta.local}
          </div>
          <div style="font-size: 12px;">
            <strong>Risk:</strong> <span style="color: ${meta.color}; font-weight: 700;">${meta.label}</span><br/>
            <strong>Wind:</strong> ${cp.weather?.wind_speed ?? 0} mph (${cp.wind_risk})<br/>
            <strong>Rain:</strong> ${cp.weather?.rain ?? 0} in/hr (${cp.rain_risk})<br/>
            <strong>Snow:</strong> ${cp.weather?.snow ?? 0} in/hr (${cp.snow_risk})
          </div>
        </div>
      `);

      marker.on("click", () => {
        onSelectCheckpoint(cp.checkpoint);
      });

      marker.addTo(layerGroup);
      markerByCheckpointRef.current[cp.checkpoint] = marker;
    });

    const routeKey = `${activeRoute?.id || activeRoute?.route_name}-${routes.length}-${selectedRouteIndex}`;
    if (bounds.isValid() && lastTripRouteKeyRef.current !== routeKey) {
      map.fitBounds(bounds, { padding: [36, 36] });
      lastTripRouteKeyRef.current = routeKey;
    }
  }, [routes, selectedRouteIndex, selectedCheckpoint, onSelectRoute, onSelectCheckpoint]);

  useEffect(() => {
    if (!selectedCheckpoint || !mapRef.current) return;
    const marker = markerByCheckpointRef.current[selectedCheckpoint];
    if (marker) {
      marker.openPopup();
    }
  }, [selectedCheckpoint]);

  const activeRoute = routes?.[selectedRouteIndex];

  return (
    <section className="panel-card" aria-label="Interactive Route Map">
      <div className="panel-header">
        <div>
          <h2 className="panel-title">
            <MapIcon size={18} />
            Corridor & Weather Checkpoint Map
          </h2>
          <p className="panel-subtitle">
            {activeRoute
              ? `Showing ${activeRoute.route_name} (${activeRoute.checkpoints?.length || 0} checkpoints) · Click dashed lines or pins to inspect`
              : "Map will render route corridors and checkpoint hazards"}
          </p>
        </div>
      </div>

      <div className="map-wrapper">
        <div ref={containerRef} className="leaflet-host" />
        <div className="map-legend" aria-label="Weather Risk Legend">
          {Object.entries(RISK_META).map(([key, item]) => (
            <span key={key} className="legend-item">
              <span
                className="legend-dot"
                style={{ backgroundColor: item.color }}
              />
              {item.label}
            </span>
          ))}
        </div>
      </div>
    </section>
  );
}
