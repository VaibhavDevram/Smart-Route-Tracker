import { useEffect, useState } from "react";
import {
  MapContainer,
  TileLayer,
  Marker,
  Popup,
  Polyline,
  CircleMarker,
  useMap,
  useMapEvents,
} from "react-leaflet";
import L from "leaflet";
import "leaflet/dist/leaflet.css";

// Fix default Leaflet marker icons in Vite
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png",
  iconUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png",
  shadowUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png",
});

function buildCurvedLine(p1, p2, segments = 24) {
  const midLat = (p1[0] + p2[0]) / 2;
  const midLng = (p1[1] + p2[1]) / 2;
  const dLat = p2[0] - p1[0];
  const dLng = p2[1] - p1[1];
  const ctrlLat = midLat - dLng * 0.2;
  const ctrlLng = midLng + dLat * 0.2;

  const pts = [];
  for (let i = 0; i <= segments; i++) {
    const t = i / segments;
    const lat = (1 - t) * (1 - t) * p1[0] + 2 * (1 - t) * t * ctrlLat + t * t * p2[0];
    const lng = (1 - t) * (1 - t) * p1[1] + 2 * (1 - t) * t * ctrlLng + t * t * p2[1];
    pts.push([lat, lng]);
  }
  return pts;
}

function MapEvents({ onSelectPoint, onHoverPoint }) {
  useMapEvents({
    dblclick(e) {
      onSelectPoint([e.latlng.lat, e.latlng.lng]);
    },
    mousemove(e) {
      onHoverPoint([e.latlng.lat, e.latlng.lng]);
    },
  });
  return null;
}

function MapController({ flyToTarget, routeCoords }) {
  const map = useMap();

  useEffect(() => {
    if (flyToTarget && flyToTarget.coords) {
      map.flyTo(flyToTarget.coords, flyToTarget.zoom || 15, { duration: 1.0 });
    }
  }, [flyToTarget, map]);

  useEffect(() => {
    if (routeCoords && routeCoords.length > 1) {
      const bounds = L.latLngBounds(routeCoords);
      map.fitBounds(bounds, { padding: [70, 70] });
    }
  }, [routeCoords, map]);

  return null;
}

export default function MapPanel({
  start,
  destination,
  primaryRoute,
  onSelectPoint,
  flyToTarget,
  liveLocation,
  activeStepLocation,
  isNavigating,
}) {
  const puneCenter = [18.5204, 73.8567];
  const [hoverPoint, setHoverPoint] = useState(null);

  const previewCurve =
    start && !destination && hoverPoint && !isNavigating
      ? buildCurvedLine(start, hoverPoint)
      : null;

  return (
    <MapContainer
      center={puneCenter}
      zoom={12}
      doubleClickZoom={false}
      style={{ width: "100%", height: "100%", zIndex: 0 }}
    >
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
        url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
        maxZoom={19}
      />
      <MapEvents onSelectPoint={onSelectPoint} onHoverPoint={setHoverPoint} />
      <MapController
        flyToTarget={flyToTarget}
        routeCoords={isNavigating ? null : primaryRoute?.coordinates}
      />

      {/* Real Live GPS Blue Dot */}
      {liveLocation && (
        <>
          <CircleMarker
            center={liveLocation}
            radius={14}
            pathOptions={{ color: "#3b82f6", fillColor: "#3b82f6", fillOpacity: 0.22, weight: 1 }}
          />
          <CircleMarker
            center={liveLocation}
            radius={6}
            pathOptions={{ color: "#ffffff", fillColor: "#2563eb", fillOpacity: 1, weight: 2 }}
          >
            <Popup>Your Live Location</Popup>
          </CircleMarker>
        </>
      )}

      {start && (
        <Marker position={start}>
          <Popup>Starting Point</Popup>
        </Marker>
      )}

      {destination && (
        <Marker position={destination}>
          <Popup>Destination</Popup>
        </Marker>
      )}

      {previewCurve && (
        <Polyline
          positions={previewCurve}
          pathOptions={{
            color: "#facc15",
            weight: 3,
            dashArray: "8 8",
            opacity: 0.95,
          }}
        />
      )}

      {primaryRoute && (
        <>
          <Polyline
            positions={primaryRoute.coordinates}
            pathOptions={{
              color: "#065f46",
              weight: isNavigating ? 10 : 9,
              opacity: 0.85,
              lineCap: "round",
              lineJoin: "round",
            }}
          />
          <Polyline
            positions={primaryRoute.coordinates}
            pathOptions={{
              color: isNavigating ? "#4ade80" : "#22c55e",
              weight: isNavigating ? 6 : 5,
              opacity: 0.98,
              lineCap: "round",
              lineJoin: "round",
            }}
          />
        </>
      )}

      {/* Highlight current turn maneuver during navigation */}
      {isNavigating && activeStepLocation && activeStepLocation.length === 2 && (
        <CircleMarker
          center={activeStepLocation}
          radius={9}
          pathOptions={{ color: "#10b981", fillColor: "#ffffff", fillOpacity: 1, weight: 4 }}
        />
      )}
    </MapContainer>
  );
}
