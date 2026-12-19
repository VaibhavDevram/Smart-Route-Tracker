from fastapi.testclient import TestClient
from app.core.database import init_db
from app.main import app
from app.services.pune_graph import pune_graph

init_db()
client = TestClient(app)


def test_health_endpoint():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"
    assert data["graph_nodes"] >= 25
    assert data["ml_model_loaded"] is True


def test_dijkstra_and_astar():
    path_dijkstra = pune_graph.dijkstra("shivajinagar", "hinjewadi_1", "fastest", 1.0)
    path_astar = pune_graph.astar("shivajinagar", "hinjewadi_1", "fastest", 1.0)
    assert len(path_dijkstra) >= 2
    assert path_dijkstra[0] == "shivajinagar"
    assert path_dijkstra[-1] == "hinjewadi_1"
    assert len(path_astar) >= 2
    assert path_astar[0] == "shivajinagar"
    assert path_astar[-1] == "hinjewadi_1"


def test_route_calculation_and_history():
    payload = {
        "start_lat": 18.5308,
        "start_lng": 73.8475,
        "destination_lat": 18.5913,
        "destination_lng": 73.7389,
        "origin_name": "Shivajinagar",
        "destination_name": "Hinjewadi Phase 1",
        "algorithm": "astar",
        "preference": "fastest",
        "weather": "clear",
    }
    resp = client.post("/api/route", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert data["primary_route"]["distance_km"] > 0
    assert data["primary_route"]["duration_minutes"] > 0
    assert len(data["alternatives"]) >= 1

    hist = client.get("/api/history")
    assert hist.status_code == 200
    assert hist.json()["count"] >= 1


def test_geocode_pune():
    resp = client.get("/api/geocode", params={"q": "Shivajinagar"})
    assert resp.status_code == 200
    results = resp.json()["results"]
    assert len(results) >= 1
    assert "Shivajinagar" in results[0]["name"]

    # Fuzzy typo checks for PCMC / Pune District
    r_akurdi = client.get("/api/geocode", params={"q": "akrudi"})
    assert r_akurdi.status_code == 200
    assert any("Akurdi" in item["name"] for item in r_akurdi.json()["results"])

    r_talegaon = client.get("/api/geocode", params={"q": "talegoan"})
    assert r_talegaon.status_code == 200
    assert any("Talegaon" in item["name"] for item in r_talegaon.json()["results"])


def test_traffic_ml_prediction_and_forecast():
    resp = client.post(
        "/api/traffic/predict",
        json={"zone_name": "Shivajinagar", "hour_of_day": 18, "day_of_week": 1, "road_type": "arterial", "weather": "rain"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert 0.0 <= data["congestion_index"] <= 1.0
    assert data["is_simulated"] is True

    forecast = client.get("/api/traffic/hourly-forecast")
    assert forecast.status_code == 200
    assert len(forecast.json()["forecast"]) == 24


def test_emergency_routing():
    resp = client.post("/api/emergency/route", json={"lat": 18.5204, "lng": 73.8567, "emergency_type": "medical"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert data["nearest_facility"]["type"] == "hospital"


def test_analytics_summary():
    resp = client.get("/api/analytics/summary")
    assert resp.status_code == 200
    data = resp.json()
    assert "total_routes_calculated" in data
    assert "ml_model_metrics" in data
