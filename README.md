# SmartRoute — Intelligent Route Optimisation & Traffic Prediction Platform



![Smart Route Tracker Preview](https://raw.githubusercontent.com/VaibhavDevram/VaibhavDevram.github.io/main/assets/smart-route.jpg)

**Live Demo:** https://smart-route-tracker-vd.netlify.app/  
**API Docs (FastAPI):** https://smart-route-tracker-api.onrender.com/docs

SmartRoute is a full-stack intelligent navigation platform focused on **Pune & Pimpri-Chinchwad (PCMC), Maharashtra, India**, built primarily with a **Python (FastAPI, NetworkX, Scikit-learn, SQLAlchemy)** backend and a **React + Vite + Leaflet** frontend.

## Key Features
- **Custom Road-Network Routing (Python)**: In-memory Pune road graph (`backend/app/services/pune_graph.py`) with custom **Dijkstra** and **A\*** implementations.
- **Street-Level Shortest Route Selection**: Fetches alternative real-road routes from OSRM and scores them in Python using a shortest-first balanced formula (`65% distance + 25% travel time + 10% fuel` for motorized modes).
- **ML Traffic Prediction**: `RandomForestRegressor` (`backend/app/services/ml_traffic.py`) trained on simulated Pune traffic data (hour, day, road type, weather), persisted via `joblib` (`traffic_model.joblib`).
  - *Note*: Traffic predictions currently use a synthetic Pune peak-hour dataset (`simulated_pune_traffic_v1`) and are labeled transparently in API responses.
- **Multi-Mode Travel Support**: Supports **Bike** (default), **Car**, **Cycle**, **Running**, and **Walking** with mode-adjusted ETAs.
- **Live Turn-by-Turn Navigation**: Double-click the map (prevents accidental taps) or use instant search / real GPS, then click **Start Journey** for auto-advancing turn-by-turn directions (`watchPosition`).
- **Emergency Hospital Routing**: One-click routing to the nearest Pune hospital with priority corridor ETA.
- **Instant & Fuzzy Location Search**: Client-side Pune/PCMC index (`< 10ms`) + fuzzy typo matching (`difflib`) + Photon OSM autocomplete + Nominatim fallback with in-memory caching.
- **Route History & Analytics**: SQLite persistence via SQLAlchemy.

## API Endpoints
- `GET /api/health` — Backend status, graph stats, ML model metrics (`R²`, `MAE`)
- `POST /api/route` — Calculate optimal route + turn-by-turn steps
- `GET /api/geocode?q=...` — Instant fuzzy & OSM location search
- `GET /api/landmarks` — List built-in Pune landmarks & hospitals
- `GET /api/history` — Recent route history from SQLite
- `POST /api/traffic/predict` — Predict congestion for a given hour/day/road/weather
- `GET /api/traffic/hourly-forecast` — 24-hour congestion forecast
- `POST /api/emergency/route` — Priority route to nearest hospital
- `GET /api/analytics/summary` — Route stats & ML evaluation metrics

## Running Locally

### 1. Backend (Python)
```powershell
cd backend
.\venv\Scripts\pip.exe install -r requirements.txt
.\venv\Scripts\python.exe -m uvicorn app.main:app --reload
```
API docs: `http://127.0.0.1:8000/docs`

### 2. Frontend (React + Vite)
```powershell
npm install
npm run dev
```
Open: `http://localhost:5173`

### 3. Docker (Backend)
```powershell
docker compose up --build
```

### 4. Run Tests
```powershell
cd backend
.\venv\Scripts\python.exe -m pytest -v
```
