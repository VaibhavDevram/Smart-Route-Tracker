from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.route import RouteHistory
from app.schemas.route_schema import RouteRequest, RouteResponse
from app.services.pune_graph import PUNE_NODES
from app.services.routing_service import calculate_smart_routes, geocode_pune

router = APIRouter(prefix="/api", tags=["Routing"])


@router.post("/route", response_model=RouteResponse)
def compute_route(request: RouteRequest, db: Session = Depends(get_db)):
    primary, alternatives = calculate_smart_routes(request)

    history = RouteHistory(
        origin_name=request.origin_name,
        destination_name=request.destination_name,
        origin_lat=request.start_lat,
        origin_lng=request.start_lng,
        destination_lat=request.destination_lat,
        destination_lng=request.destination_lng,
        algorithm=request.algorithm,
        preference=request.preference,
        distance_km=primary.distance_km,
        duration_minutes=primary.duration_minutes,
        fuel_liters=primary.fuel_liters,
        co2_kg=primary.co2_kg,
        congestion_level=primary.congestion_level,
    )
    db.add(history)
    db.commit()

    return RouteResponse(
        success=True,
        message="SmartRoute calculated using Pune Road Graph & ML Traffic Predictor.",
        primary_route=primary,
        alternatives=alternatives,
    )


@router.get("/geocode")
async def search_locations(q: str = Query(..., min_length=2)):
    results = await geocode_pune(q)
    return {"query": q, "results": results}


@router.get("/landmarks")
def list_pune_landmarks():
    return {
        "city": "Pune, Maharashtra, India",
        "landmarks": [{"id": k, **v} for k, v in PUNE_NODES.items()],
    }


@router.get("/history")
def get_route_history(limit: int = 15, db: Session = Depends(get_db)):
    records = db.query(RouteHistory).order_by(RouteHistory.created_at.desc()).limit(limit).all()
    return {
        "count": len(records),
        "history": [
            {
                "id": r.id,
                "origin_name": r.origin_name,
                "destination_name": r.destination_name,
                "algorithm": r.algorithm,
                "preference": r.preference,
                "distance_km": r.distance_km,
                "duration_minutes": r.duration_minutes,
                "fuel_liters": r.fuel_liters,
                "co2_kg": r.co2_kg,
                "congestion_level": r.congestion_level,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in records
        ],
    }
