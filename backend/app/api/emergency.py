from fastapi import APIRouter
from app.schemas.route_schema import EmergencyRequest, RouteRequest
from app.services.pune_graph import PUNE_NODES, haversine_km, pune_graph
from app.services.routing_service import calculate_smart_routes

router = APIRouter(prefix="/api/emergency", tags=["Emergency"])


@router.post("/route")
def emergency_hospital_route(req: EmergencyRequest):
    hospitals = [
        {"id": k, **v} for k, v in PUNE_NODES.items() if v.get("type") == "hospital"
    ]
    nearest = min(hospitals, key=lambda h: haversine_km(req.lat, req.lng, h["lat"], h["lng"]))

    route_req = RouteRequest(
        start_lat=req.lat,
        start_lng=req.lng,
        destination_lat=nearest["lat"],
        destination_lng=nearest["lng"],
        origin_name="Emergency Location",
        destination_name=nearest["name"],
        algorithm="astar",
        preference="fastest",
    )
    primary, _ = calculate_smart_routes(route_req)

    # Emergency vehicles get priority corridor speedups (~25% faster)
    primary.duration_minutes = round(primary.duration_minutes * 0.75, 1)
    primary.label = f"Emergency Priority -> {nearest['name']}"

    return {
        "success": True,
        "emergency_type": req.emergency_type,
        "nearest_facility": nearest,
        "route": primary,
    }
