import { useEffect, useRef, useState } from "react";
import {
  Navigation,
  Clock,
  MapPin,
  AlertTriangle,
  RotateCcw,
  LocateFixed,
  Play,
  Square,
  ChevronLeft,
  ChevronRight,
  ChevronDown,
  CornerUpRight,
  Bike,
  Car,
  Footprints,
  PersonStanding,
} from "lucide-react";

const TRAVEL_MODES = [
  { id: "bike", label: "Bike", icon: Bike },
  { id: "car", label: "Car", icon: Car },
  { id: "cycle", label: "Cycle", icon: Bike },
  { id: "run", label: "Running", icon: PersonStanding },
  { id: "walk", label: "Walking", icon: Footprints },
];
import MapPanel from "./components/MapPanel";
import {
  calculateEmergencyRoute,
  calculateRoute,
  fetchHealth,
  searchLocations,
} from "./services/api";
import { PUNE_INSTANT_PLACES } from "./data/puneInstantPlaces";

const clientSearchCache = new Map();

function haversineMeters(lat1, lng1, lat2, lng2) {
  const R = 6371000;
  const toRad = (d) => (d * Math.PI) / 180;
  const dLat = toRad(lat2 - lat1);
  const dLng = toRad(lng2 - lng1);
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLng / 2) ** 2;
  return 2 * R * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}

function formatDist(meters) {
  if (meters >= 1000) return `${(meters / 1000).toFixed(1)} km`;
  return `${Math.round(meters)} m`;
}

function formatDuration(totalMinutes) {
  const mins = Math.round(totalMinutes);
  if (mins < 60) return `${mins} min`;
  const hrs = Math.floor(mins / 60);
  const rem = mins % 60;
  return rem === 0 ? `${hrs} hr` : `${hrs} hr ${rem} min`;
}

export default function App() {
  const [start, setStart] = useState(null);
  const [destination, setDestination] = useState(null);
  const [originQuery, setOriginQuery] = useState("");
  const [destQuery, setDestQuery] = useState("");
  const [originResults, setOriginResults] = useState([]);
  const [destResults, setDestResults] = useState([]);

  const [primaryRoute, setPrimaryRoute] = useState(null);
  const [loading, setLoading] = useState(false);
  const [locating, setLocating] = useState(false);
  const [error, setError] = useState("");
  const [health, setHealth] = useState(null);

  const [flyToTarget, setFlyToTarget] = useState(null);
  const [liveLocation, setLiveLocation] = useState(null);
  const [travelMode, setTravelMode] = useState("bike");
  const [modeMenuOpen, setModeMenuOpen] = useState(false);
  const [isNavigating, setIsNavigating] = useState(false);
  const [stepIndex, setStepIndex] = useState(0);
  const watchIdRef = useRef(null);
  const originTimerRef = useRef(null);
  const destTimerRef = useRef(null);
  const searchSeqRef = useRef({ origin: 0, dest: 0 });

  useEffect(() => {
    fetchHealth().then(setHealth).catch(() => {});
    return () => {
      if (watchIdRef.current !== null && navigator.geolocation) {
        navigator.geolocation.clearWatch(watchIdRef.current);
      }
    };
  }, []);

  async function runRouteCalculation(orig, dest, origLabel, destLabel, modeOverride) {
    setError("");
    setLoading(true);
    setIsNavigating(false);
    setStepIndex(0);
    try {
      const data = await calculateRoute({
        start_lat: orig[0],
        start_lng: orig[1],
        destination_lat: dest[0],
        destination_lng: dest[1],
        origin_name: origLabel || "Origin",
        destination_name: destLabel || "Destination",
        algorithm: "astar",
        preference: "fastest",
        travel_mode: modeOverride || travelMode,
        weather: "clear",
      });
      setPrimaryRoute(data.primary_route);
    } catch (err) {
      setError(err?.response?.data?.detail || "Could not connect to SmartRoute backend.");
    } finally {
      setLoading(false);
    }
  }

  function handleMapClick(coords) {
    if (isNavigating) return;
    if (!start) {
      setStart(coords);
      setOriginQuery(`${coords[0].toFixed(4)}, ${coords[1].toFixed(4)}`);
    } else if (!destination) {
      const destLabel = `${coords[0].toFixed(4)}, ${coords[1].toFixed(4)}`;
      setDestination(coords);
      setDestQuery(destLabel);
      runRouteCalculation(start, coords, originQuery, destLabel);
    } else {
      setStart(coords);
      setOriginQuery(`${coords[0].toFixed(4)}, ${coords[1].toFixed(4)}`);
      setDestination(null);
      setDestQuery("");
      setPrimaryRoute(null);
    }
  }

  function handleSearch(query, isOrigin) {
    const key = isOrigin ? "origin" : "dest";
    const timerRef = isOrigin ? originTimerRef : destTimerRef;
    const setResults = isOrigin ? setOriginResults : setDestResults;

    if (isOrigin) setOriginQuery(query);
    else setDestQuery(query);

    if (timerRef.current) clearTimeout(timerRef.current);

    const trimmed = query.trim();
    if (trimmed.length < 2) {
      setResults([]);
      return;
    }

    const q = trimmed.toLowerCase();

    // 1. Instant local match (< 5ms, zero network wait!)
    const localHits = PUNE_INSTANT_PLACES.filter(
      (p) => p.name.toLowerCase().includes(q) || p.display_name.toLowerCase().includes(q)
    ).slice(0, 6);

    const cached = clientSearchCache.get(q);
    if (cached && cached.length > 0) {
      setResults(cached);
      return;
    }
    if (localHits.length > 0) {
      setResults(localHits);
    }

    // 2. Fetch deeper OSM places in background to enrich dropdown seamlessly
    const seq = ++searchSeqRef.current[key];
    timerRef.current = setTimeout(async () => {
      try {
        const res = await searchLocations(trimmed);
        if (searchSeqRef.current[key] === seq) {
          const remote = res.results || [];
          const merged = [...localHits];
          const seen = new Set(merged.map((m) => `${m.name.toLowerCase()}|${m.lat.toFixed(3)}|${m.lng.toFixed(3)}`));
          for (const r of remote) {
            const k = `${r.name.toLowerCase()}|${r.lat.toFixed(3)}|${r.lng.toFixed(3)}`;
            if (!seen.has(k)) {
              seen.add(k);
              merged.push(r);
            }
          }
          const final = merged.slice(0, 8);
          if (final.length > 0) clientSearchCache.set(q, final);
          setResults(final);
        }
      } catch {
        // keep instant localHits
      }
    }, 80);
  }

  async function handleEmergency() {
    const loc = liveLocation || start || [18.5204, 73.8567];
    setLoading(true);
    setError("");
    setIsNavigating(false);
    try {
      const data = await calculateEmergencyRoute({
        lat: loc[0],
        lng: loc[1],
        emergency_type: "medical",
      });
      setStart(loc);
      setOriginQuery(liveLocation ? "My Location (GPS)" : originQuery || "Selected Location");
      setDestination([data.nearest_facility.lat, data.nearest_facility.lng]);
      setDestQuery(data.nearest_facility.name);
      setPrimaryRoute(data.route);
    } catch {
      setError("Emergency routing failed. Ensure backend is running.");
    } finally {
      setLoading(false);
    }
  }

  function handleUseGPS() {
    if (!navigator.geolocation) {
      setError("Geolocation is not supported by your browser.");
      return;
    }
    setError("");
    setLocating(true);
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const coords = [pos.coords.latitude, pos.coords.longitude];
        setLiveLocation(coords);
        setStart(coords);
        setOriginQuery("My Location (GPS)");
        setFlyToTarget({ coords, zoom: 15, ts: Date.now() });
        setLocating(false);
        if (destination) {
          runRouteCalculation(coords, destination, "My Location (GPS)", destQuery);
        }
      },
      (err) => {
        setLocating(false);
        if (err.code === 1) {
          setError("Location permission denied. Allow location access in your browser.");
        } else if (err.code === 2) {
          setError("Location unavailable. Check your device GPS/network.");
        } else {
          setError("Could not get current location (timed out).");
        }
      },
      { enableHighAccuracy: true, timeout: 10000, maximumAge: 0 }
    );
  }

  function handleStartJourney() {
    if (!primaryRoute) return;
    setIsNavigating(true);
    setStepIndex(0);
    setError("");

    const firstStep = primaryRoute.steps?.[0];
    if (firstStep?.location?.length === 2) {
      setFlyToTarget({ coords: firstStep.location, zoom: 16, ts: Date.now() });
    } else if (start) {
      setFlyToTarget({ coords: start, zoom: 16, ts: Date.now() });
    }

    if (navigator.geolocation) {
      watchIdRef.current = navigator.geolocation.watchPosition(
        (pos) => {
          const coords = [pos.coords.latitude, pos.coords.longitude];
          setLiveLocation(coords);
          // Auto-advance turn-by-turn step when user reaches within 35m of current/next turn
          const routeSteps = primaryRoute.steps || [];
          if (routeSteps.length > 1) {
            setStepIndex((curr) => {
              const currStep = routeSteps[curr];
              const nextStep = routeSteps[curr + 1];
              if (nextStep?.location?.length === 2) {
                const distToNext = haversineMeters(coords[0], coords[1], nextStep.location[0], nextStep.location[1]);
                const distToCurr =
                  currStep?.location?.length === 2
                    ? haversineMeters(coords[0], coords[1], currStep.location[0], currStep.location[1])
                    : Infinity;
                if (distToNext < 35 || (distToCurr > 60 && distToNext < distToCurr)) {
                  setFlyToTarget({ coords: nextStep.location, zoom: 16, ts: Date.now() });
                  return curr + 1;
                }
              }
              return curr;
            });
          }
        },
        () => {
          // silently allow previewing steps indoors
        },
        { enableHighAccuracy: true, maximumAge: 3000 }
      );
    }
  }

  function handleStopJourney() {
    setIsNavigating(false);
    setStepIndex(0);
    if (watchIdRef.current !== null && navigator.geolocation) {
      navigator.geolocation.clearWatch(watchIdRef.current);
      watchIdRef.current = null;
    }
  }

  function goToStep(newIdx) {
    const steps = primaryRoute?.steps || [];
    if (newIdx < 0 || newIdx >= steps.length) return;
    setStepIndex(newIdx);
    const loc = steps[newIdx]?.location;
    if (loc && loc.length === 2) {
      setFlyToTarget({ coords: loc, zoom: 16, ts: Date.now() });
    }
  }

  function handleReset() {
    handleStopJourney();
    setStart(null);
    setDestination(null);
    setPrimaryRoute(null);
    setOriginQuery("");
    setDestQuery("");
    setError("");
  }

  const steps = primaryRoute?.steps || [];
  const activeStep = steps[stepIndex] || null;

  const mapHint = loading
    ? "Finding best fast, short & fuel-saving route..."
    : locating
    ? "Detecting your real GPS location..."
    : !start
    ? "Double-click anywhere on the map or use GPS to set your starting point"
    : !destination
    ? "Move cursor and double-click to set your destination"
    : "Route ready — press Start Journey to navigate";

  return (
    <div style={{ display: "flex", flexDirection: "column", height: "100vh", width: "100vw", background: "#0b0709", color: "#f8fafc", overflow: "hidden" }}>
      {/* Shiny Red & Yellow Glassmorphic Top Bar (RidePilot Style) */}
      <header className="sr-header" style={{ padding: "12px 20px", display: "flex", flexWrap: "wrap", alignItems: "center", gap: "12px", zIndex: 30 }}>
        <div className="sr-header-flash" />
        <div style={{ display: "flex", alignItems: "center", gap: "8px", marginRight: "8px", position: "relative", zIndex: 2 }}>
          <div style={{ width: "32px", height: "32px", borderRadius: "10px", background: "linear-gradient(135deg, #facc15, #ef4444)", display: "flex", alignItems: "center", justifyContent: "center", boxShadow: "0 4px 14px rgba(250, 204, 21, 0.45)" }}>
            <Navigation size={18} color="#1c0705" />
          </div>
          <span style={{ fontWeight: 800, fontSize: "18px", letterSpacing: "-0.3px", color: "#fff", textShadow: "0 2px 10px rgba(0,0,0,0.35)" }}>SmartRoute</span>
          <span style={{ width: "8px", height: "8px", borderRadius: "50%", background: health ? "#facc15" : "#f87171", boxShadow: health ? "0 0 8px #facc15" : "none" }} title={health ? "Backend Online" : "Backend Offline"} />
        </div>

        {/* Origin */}
        <div style={{ position: "relative", flex: "1 1 220px", maxWidth: "300px", zIndex: 5 }}>
          <div style={{ display: "flex", gap: "6px" }}>
            <input
              className="sr-input"
              value={originQuery}
              onChange={(e) => handleSearch(e.target.value, true)}
              placeholder="Starting point (society, area, street...)"
            />
            <button
              className="sr-btn-glass"
              onClick={handleUseGPS}
              disabled={locating}
              title="Use Current Location (GPS)"
              style={{ whiteSpace: "nowrap" }}
            >
              <LocateFixed size={15} /> {locating ? "..." : "GPS"}
            </button>
          </div>
          {originResults.length > 0 && (
            <div className="sr-dropdown">
              {originResults.map((r, i) => (
                <div
                  key={i}
                  onClick={() => {
                    const coords = [r.lat, r.lng];
                    setStart(coords);
                    setOriginQuery(r.name);
                    setOriginResults([]);
                    setFlyToTarget({ coords, zoom: 15, ts: Date.now() });
                    if (destination) runRouteCalculation(coords, destination, r.name, destQuery);
                  }}
                  style={{ padding: "8px 12px", cursor: "pointer", borderBottom: "1px solid rgba(255,255,255,0.08)" }}
                >
                  <div style={{ fontSize: "13px", fontWeight: 600, color: "#fef08a" }}>{r.name}</div>
                  <div style={{ fontSize: "11px", color: "#cbd5e1", marginTop: "2px", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>{r.display_name}</div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Destination */}
        <div style={{ position: "relative", flex: "1 1 220px", maxWidth: "300px", zIndex: 5 }}>
          <input
            className="sr-input"
            value={destQuery}
            onChange={(e) => handleSearch(e.target.value, false)}
            placeholder="Destination (society, area, street...)"
          />
          {destResults.length > 0 && (
            <div className="sr-dropdown">
              {destResults.map((r, i) => (
                <div
                  key={i}
                  onClick={() => {
                    const coords = [r.lat, r.lng];
                    setDestination(coords);
                    setDestQuery(r.name);
                    setDestResults([]);
                    setFlyToTarget({ coords, zoom: 15, ts: Date.now() });
                    if (start) runRouteCalculation(start, coords, originQuery, r.name);
                  }}
                  style={{ padding: "8px 12px", cursor: "pointer", borderBottom: "1px solid rgba(255,255,255,0.08)" }}
                >
                  <div style={{ fontSize: "13px", fontWeight: 600, color: "#fef08a" }}>{r.name}</div>
                  <div style={{ fontSize: "11px", color: "#cbd5e1", marginTop: "2px", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>{r.display_name}</div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div style={{ marginLeft: "auto", display: "flex", gap: "8px", position: "relative", zIndex: 2 }}>
          <button
            onClick={handleEmergency}
            disabled={loading}
            title="Route to Nearest Hospital"
            style={{ padding: "8px 14px", borderRadius: "10px", border: "1px solid rgba(254, 202, 202, 0.55)", background: "rgba(220, 38, 38, 0.9)", color: "#fff", fontWeight: 700, cursor: "pointer", display: "flex", alignItems: "center", gap: "6px", fontSize: "12px", boxShadow: "0 4px 16px rgba(220, 38, 38, 0.45)" }}
          >
            <AlertTriangle size={14} /> Nearest Hospital
          </button>

          {(start || destination) && (
            <button className="sr-btn-glass" onClick={handleReset}>
              <RotateCcw size={14} /> Reset
            </button>
          )}
        </div>
      </header>

      {/* Full-Screen Map */}
      <main style={{ position: "relative", flex: 1, width: "100%" }}>
        <MapPanel
          start={start}
          destination={destination}
          primaryRoute={primaryRoute}
          onSelectPoint={handleMapClick}
          flyToTarget={flyToTarget}
          liveLocation={liveLocation}
          activeStepLocation={activeStep?.location}
          isNavigating={isNavigating}
        />

        {/* Turn-by-Turn Navigation Banner OR Subtle Hint */}
        {isNavigating && activeStep ? (
          <div className="sr-glass-card" style={{ position: "absolute", top: "14px", left: "50%", transform: "translateX(-50%)", zIndex: 25, padding: "12px 18px", borderRadius: "16px", display: "flex", alignItems: "center", gap: "14px", maxWidth: "90vw", minWidth: "320px", borderColor: "rgba(250, 204, 21, 0.65)" }}>
            <CornerUpRight size={28} color="#facc15" />
            <div style={{ flex: 1 }}>
              <div style={{ fontSize: "15px", fontWeight: 700, color: "#fff" }}>{activeStep.instruction}</div>
              <div style={{ fontSize: "12px", color: "#fde047" }}>
                {activeStep.distance_m > 0 ? `${formatDist(activeStep.distance_m)} • ` : ""}
                Step {stepIndex + 1} of {steps.length}
              </div>
            </div>
            <div style={{ display: "flex", gap: "4px" }}>
              <button onClick={() => goToStep(stepIndex - 1)} disabled={stepIndex === 0} className="sr-btn-glass" style={{ padding: "6px", opacity: stepIndex === 0 ? 0.4 : 1 }}>
                <ChevronLeft size={16} />
              </button>
              <button onClick={() => goToStep(stepIndex + 1)} disabled={stepIndex >= steps.length - 1} className="sr-btn-glass" style={{ padding: "6px", opacity: stepIndex >= steps.length - 1 ? 0.4 : 1 }}>
                <ChevronRight size={16} />
              </button>
            </div>
          </div>
        ) : (
          <div className="sr-glass-card" style={{ position: "absolute", top: "14px", left: "50%", transform: "translateX(-50%)", zIndex: 20, padding: "7px 16px", borderRadius: "999px", fontSize: "12px", color: "#fef3c7", pointerEvents: "none" }}>
            {error ? <span style={{ color: "#fca5a5" }}>{error}</span> : mapHint}
          </div>
        )}

        {/* Glassy Minimal Route Summary Card + Travel Mode + Start Journey */}
        {primaryRoute && (
          <div className="sr-glass-card" style={{ position: "absolute", bottom: "24px", left: "50%", transform: "translateX(-50%)", zIndex: 25, borderRadius: "16px", padding: "14px 20px", display: "flex", alignItems: "center", gap: "20px", flexWrap: "wrap", justifyContent: "center" }}>
            <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
              <Clock size={19} color="#facc15" />
              <div>
                <div style={{ fontSize: "10px", color: "#fde68a", textTransform: "uppercase", letterSpacing: "0.5px" }}>Est. Time</div>
                <div style={{ fontSize: "17px", fontWeight: 800, color: "#fff" }}>{formatDuration(primaryRoute.duration_minutes)}</div>
              </div>
            </div>

            <div style={{ width: "1px", height: "30px", background: "rgba(251, 191, 36, 0.25)" }} />

            <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
              <MapPin size={19} color="#f87171" />
              <div>
                <div style={{ fontSize: "10px", color: "#fde68a", textTransform: "uppercase", letterSpacing: "0.5px" }}>Distance</div>
                <div style={{ fontSize: "17px", fontWeight: 800, color: "#fff" }}>{primaryRoute.distance_km} km</div>
              </div>
            </div>

            <div style={{ width: "1px", height: "30px", background: "rgba(251, 191, 36, 0.25)" }} />

            {/* Travel Mode Selector */}
            <div style={{ position: "relative" }}>
              <button
                onClick={() => setModeMenuOpen((o) => !o)}
                className="sr-btn-glass"
                style={{ padding: "6px 10px", color: "#fff" }}
              >
                {(() => {
                  const activeMode = TRAVEL_MODES.find((m) => m.id === travelMode) || TRAVEL_MODES[0];
                  const Icon = activeMode.icon;
                  return (
                    <>
                      <Icon size={18} color="#facc15" />
                      <div style={{ textAlign: "left" }}>
                        <div style={{ fontSize: "10px", color: "#fde68a", textTransform: "uppercase", letterSpacing: "0.5px" }}>Mode</div>
                        <div style={{ fontSize: "14px", fontWeight: 700, display: "flex", alignItems: "center", gap: "3px" }}>
                          {activeMode.label} <ChevronDown size={13} />
                        </div>
                      </div>
                    </>
                  );
                })()}
              </button>

              {modeMenuOpen && (
                <div
                  className="sr-glass-card"
                  style={{
                    position: "absolute",
                    bottom: "calc(100% + 10px)",
                    left: "50%",
                    transform: "translateX(-50%)",
                    borderRadius: "12px",
                    padding: "6px",
                    display: "flex",
                    flexDirection: "column",
                    gap: "2px",
                    minWidth: "145px",
                    zIndex: 40,
                  }}
                >
                  {TRAVEL_MODES.map((m) => {
                    const Icon = m.icon;
                    const active = travelMode === m.id;
                    return (
                      <button
                        key={m.id}
                        onClick={() => {
                          setTravelMode(m.id);
                          setModeMenuOpen(false);
                          if (start && destination) {
                            runRouteCalculation(start, destination, originQuery, destQuery, m.id);
                          }
                        }}
                        style={{
                          display: "flex",
                          alignItems: "center",
                          gap: "8px",
                          padding: "8px 10px",
                          borderRadius: "8px",
                          border: "none",
                          background: active ? "rgba(250, 204, 21, 0.22)" : "transparent",
                          color: active ? "#facc15" : "#f8fafc",
                          fontWeight: active ? 700 : 500,
                          fontSize: "13px",
                          cursor: "pointer",
                          textAlign: "left",
                        }}
                      >
                        <Icon size={16} /> {m.label}
                      </button>
                    );
                  })}
                </div>
              )}
            </div>

            <div style={{ width: "1px", height: "30px", background: "rgba(251, 191, 36, 0.25)" }} />

            <div>
              <div style={{ fontSize: "10px", color: "#fde68a", textTransform: "uppercase", letterSpacing: "0.5px" }}>Traffic</div>
              <div style={{ fontSize: "14px", fontWeight: 700, color: primaryRoute.congestion_level === "high" ? "#f87171" : primaryRoute.congestion_level === "moderate" ? "#facc15" : "#4ade80", textTransform: "capitalize" }}>
                {primaryRoute.congestion_level}
              </div>
            </div>

            {!isNavigating ? (
              <button onClick={handleStartJourney} className="sr-btn-flash">
                <Play size={15} fill="#1c0705" /> Start Journey
              </button>
            ) : (
              <button
                onClick={handleStopJourney}
                style={{ padding: "10px 18px", borderRadius: "10px", border: "1px solid rgba(254, 202, 202, 0.55)", background: "#dc2626", color: "#ffffff", fontWeight: 700, fontSize: "13px", cursor: "pointer", display: "flex", alignItems: "center", gap: "6px", boxShadow: "0 6px 18px rgba(220, 38, 38, 0.5)" }}
              >
                <Square size={14} fill="#ffffff" /> Exit
              </button>
            )}
          </div>
        )}
      </main>
    </div>
  );
}
