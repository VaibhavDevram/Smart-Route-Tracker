from pydantic import BaseModel, Field
from typing import Literal, Optional


class RouteRequest(BaseModel):
    start_lat: float
    start_lng: float
    destination_lat: float
    destination_lng: float
    origin_name: str = "Origin"
    destination_name: str = "Destination"
    algorithm: Literal["dijkstra", "astar"] = "astar"
    preference: Literal["fastest", "shortest", "eco", "safest"] = "fastest"
    travel_mode: Literal["walk", "run", "cycle", "bike", "car"] = "bike"
    hour_of_day: Optional[int] = Field(default=None, ge=0, le=23)
    weather: Literal["clear", "rain", "heavy_rain", "fog"] = "clear"
    vehicle_mileage_kmpl: float = Field(default=15.0, gt=0)


class RouteStep(BaseModel):
    instruction: str
    road_name: str = ""
    distance_m: float = 0.0
    duration_s: float = 0.0
    maneuver_type: str = "continue"
    modifier: str = ""
    location: list[float] = []


class RouteOption(BaseModel):
    route_id: str
    label: str
    algorithm: str
    preference: str
    distance_km: float
    duration_minutes: float
    fuel_liters: float
    co2_kg: float
    safety_score: float
    congestion_level: str
    traffic_multiplier: float
    node_count: int
    waypoints: list[str]
    coordinates: list[list[float]]
    steps: list[RouteStep] = []
    source: str


class RouteResponse(BaseModel):
    success: bool
    message: str = "Route calculated successfully"
    primary_route: Optional[RouteOption] = None
    alternatives: list[RouteOption] = []


class GeocodeResult(BaseModel):
    name: str
    display_name: str
    lat: float
    lng: float
    source: str


class EmergencyRequest(BaseModel):
    lat: float
    lng: float
    emergency_type: Literal["medical", "fire", "police"] = "medical"


class TrafficPredictRequest(BaseModel):
    zone_name: str = "Shivajinagar"
    hour_of_day: int = Field(default=9, ge=0, le=23)
    day_of_week: int = Field(default=1, ge=0, le=6)
    road_type: Literal["highway", "arterial", "collector", "local"] = "arterial"
    weather: Literal["clear", "rain", "heavy_rain", "fog"] = "clear"
