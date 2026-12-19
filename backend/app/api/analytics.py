from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.core.database import get_db
from app.models.route import RouteHistory
from app.services.ml_traffic import traffic_ml_service

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("/summary")
def analytics_summary(db: Session = Depends(get_db)):
    total_routes = db.query(func.count(RouteHistory.id)).scalar() or 0
    avg_dist = db.query(func.avg(RouteHistory.distance_km)).scalar() or 0.0
    total_fuel = db.query(func.sum(RouteHistory.fuel_liters)).scalar() or 0.0
    total_co2 = db.query(func.sum(RouteHistory.co2_kg)).scalar() or 0.0

    return {
        "total_routes_calculated": total_routes,
        "average_distance_km": round(float(avg_dist), 2),
        "total_fuel_liters": round(float(total_fuel), 2),
        "total_co2_kg": round(float(total_co2), 2),
        "ml_model_metrics": traffic_ml_service.metrics,
    }
