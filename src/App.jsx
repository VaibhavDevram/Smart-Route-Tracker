import { useState } from "react";
import {
  MapContainer,
  TileLayer,
  Marker,
  Popup,
  Polyline,
  useMapEvents,
} from "react-leaflet";
import "leaflet/dist/leaflet.css";

function LocationSelector({ setStart, setDestination }) {
  useMapEvents({
    click(event) {
      const coordinates = [event.latlng.lat, event.latlng.lng];

      setStart((currentStart) => {
        if (currentStart === null) {
          return coordinates;
        }

        setDestination((currentDestination) => {
          if (currentDestination === null) {
            return coordinates;
          }

          return currentDestination;
        });

        return currentStart;
      });
    },
  });

  return null;
}

function App() {
  const [start, setStart] = useState(null);
  const [destination, setDestination] = useState(null);

  const [route, setRoute] = useState(null);
  const [distance, setDistance] = useState(null);
  const [duration, setDuration] = useState(null);
  const [loading, setLoading] = useState(false);

  async function findRoute() {
    if (!start || !destination) {
      alert("Please select both a start and destination.");
      return;
    }

    setLoading(true);

    try {
      const startCoordinates = `${start[1]},${start[0]}`;
      const destinationCoordinates = `${destination[1]},${destination[0]}`;

      const url =
        `https://router.project-osrm.org/route/v1/driving/` +
        `${startCoordinates};${destinationCoordinates}` +
        `?overview=full&geometries=geojson`;

      const response = await fetch(url);

      if (!response.ok) {
        throw new Error("Routing request failed.");
      }

      const data = await response.json();

      if (data.code !== "Ok") {
        throw new Error("No route found.");
      }

      const routeData = data.routes[0];

      const routeCoordinates = routeData.geometry.coordinates.map(
        ([longitude, latitude]) => [latitude, longitude]
      );

      setRoute(routeCoordinates);
      setDistance(routeData.distance / 1000);
      setDuration(routeData.duration / 60);
    } catch (error) {
      console.error(error);
      alert("Could not find a route.");
    } finally {
      setLoading(false);
    }
  }

  function resetLocations() {
    setStart(null);
    setDestination(null);
    setRoute(null);
    setDistance(null);
    setDuration(null);
  }

  return (
    <div style={{ height: "100vh", width: "100%" }}>
      <MapContainer
        center={[18.6298, 73.7997]}
        zoom={13}
        style={{ height: "100%", width: "100%" }}
      >
        <TileLayer
          attribution="&copy; OpenStreetMap contributors"
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        <LocationSelector
          setStart={setStart}
          setDestination={setDestination}
        />

        {start && (
          <Marker position={start}>
            <Popup>
              <b>Start Location</b>
              <br />
              Latitude: {start[0].toFixed(5)}
              <br />
              Longitude: {start[1].toFixed(5)}
            </Popup>
          </Marker>
        )}

        {destination && (
          <Marker position={destination}>
            <Popup>
              <b>Destination</b>
              <br />
              Latitude: {destination[0].toFixed(5)}
              <br />
              Longitude: {destination[1].toFixed(5)}
            </Popup>
          </Marker>
        )}

        {route && (
          <Polyline
            positions={route}
            pathOptions={{
              color: "blue",
              weight: 6,
            }}
          />
        )}
      </MapContainer>

      <div
        style={{
          position: "absolute",
          top: "20px",
          left: "20px",
          zIndex: 1000,
          background: "white",
          padding: "15px",
          borderRadius: "10px",
          boxShadow: "0 2px 10px rgba(0,0,0,0.2)",
          width: "250px",
        }}
      >
        <h2 style={{ marginTop: 0 }}>SmartRoute</h2>

        <p>
          <b>Start:</b>
          <br />
          {start
            ? `${start[0].toFixed(5)}, ${start[1].toFixed(5)}`
            : "Click on map"}
        </p>

        <p>
          <b>Destination:</b>
          <br />
          {destination
            ? `${destination[0].toFixed(5)}, ${destination[1].toFixed(5)}`
            : "Click on map"}
        </p>

        <button
          onClick={findRoute}
          disabled={!start || !destination || loading}
          style={{
            width: "100%",
            padding: "10px",
            marginBottom: "10px",
            cursor: "pointer",
          }}
        >
          {loading ? "Finding Route..." : "Find Route"}
        </button>

        {distance !== null && (
          <div>
            <p>
              <b>Distance:</b> {distance.toFixed(2)} km
            </p>

            <p>
              <b>Estimated Time:</b> {Math.round(duration)} minutes
            </p>
          </div>
        )}

        <button
          onClick={resetLocations}
          style={{
            width: "100%",
            padding: "10px",
            cursor: "pointer",
          }}
        >
          Reset
        </button>
      </div>
    </div>
  );
}

export default App;