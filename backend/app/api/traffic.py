from fastapi import APIRouter
from app.schemas.route_schema import TrafficPredictRequest
from app.services.ml_traffic import traffic_ml_service

router = APIRouter(prefix="/api/traffic", tags=["Traffic ML"])


@router.post("/predict")
def predict_traffic(req: TrafficPredictRequest):
    prediction = traffic_ml_service.predict(
        hour_of_day=req.hour_of_day,
        day_of_week=req.day_of_week,
        road_type=req.road_type,
        weather=req.weather,
    )
    return {
        "zone_name": req.zone_name,
        "hour_of_day": req.hour_of_day,
        "weather": req.weather,
        **prediction,
    }


@router.get("/hourly-forecast")
def hourly_traffic_forecast(day_of_week: int = 1, weather: str = "clear"):
    forecast = []
    for hour in range(24):
        pred = traffic_ml_service.predict(
            hour_of_day=hour, day_of_week=day_of_week, road_type="arterial", weather=weather
        )
        forecast.append({"hour": f"{hour:02d}:00", **pred})
    return {"day_of_week": day_of_week, "weather": weather, "is_simulated": True, "forecast": forecast}


@router.post("/retrain")
def retrain_traffic_model():
    metrics = traffic_ml_service.train_model()
    return {"status": "retrained", "metrics": metrics}
