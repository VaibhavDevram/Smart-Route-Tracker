from pathlib import Path
from typing import Dict, Any
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split
from app.config import settings

ROAD_TYPE_MAP = {"highway": 0, "arterial": 1, "collector": 2, "local": 3}
WEATHER_MAP = {"clear": 0, "fog": 1, "rain": 2, "heavy_rain": 3}


class TrafficMLService:
    """Scikit-learn traffic congestion prediction pipeline for Pune."""

    def __init__(self, model_path: Path = settings.ML_MODEL_PATH):
        self.model_path = model_path
        self.model: RandomForestRegressor | None = None
        self.metrics: Dict[str, Any] = {}
        self.load_or_train()

    def _generate_synthetic_pune_dataset(self, n_samples: int = 2400) -> pd.DataFrame:
        rng = np.random.default_rng(42)
        hours = rng.integers(0, 24, size=n_samples)
        days = rng.integers(0, 7, size=n_samples)
        road_types = rng.integers(0, 4, size=n_samples)
        weathers = rng.choice([0, 1, 2, 3], size=n_samples, p=[0.65, 0.1, 0.18, 0.07])

        # Realistic Pune peak hour curve (morning 8-11, evening 17-21)
        morning_peak = np.exp(-0.5 * ((hours - 9.5) / 1.8) ** 2) * 0.45
        evening_peak = np.exp(-0.5 * ((hours - 18.5) / 2.0) ** 2) * 0.55
        weekend_discount = np.where(days >= 5, -0.15, 0.0)
        road_factor = road_types * 0.06
        weather_factor = weathers * 0.09
        noise = rng.normal(0, 0.05, size=n_samples)

        congestion = np.clip(
            0.18 + morning_peak + evening_peak + weekend_discount + road_factor + weather_factor + noise,
            0.05,
            0.98,
        )

        return pd.DataFrame(
            {
                "hour_of_day": hours,
                "day_of_week": days,
                "road_type": road_types,
                "weather": weathers,
                "congestion_index": congestion,
            }
        )

    def train_model(self) -> Dict[str, Any]:
        df = self._generate_synthetic_pune_dataset()
        X = df[["hour_of_day", "day_of_week", "road_type", "weather"]]
        y = df["congestion_index"]

        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        model = RandomForestRegressor(n_estimators=120, max_depth=10, random_state=42)
        model.fit(X_train, y_train)

        preds = model.predict(X_test)
        self.model = model
        self.metrics = {
            "r2_score": round(float(r2_score(y_test, preds)), 4),
            "mae": round(float(mean_absolute_error(y_test, preds)), 4),
            "training_samples": len(X_train),
            "dataset_type": "simulated_pune_traffic_v1",
        }

        self.model_path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump({"model": self.model, "metrics": self.metrics}, self.model_path)
        return self.metrics

    def load_or_train(self):
        if self.model_path.exists():
            payload = joblib.load(self.model_path)
            self.model = payload["model"]
            self.metrics = payload.get("metrics", {})
        else:
            self.train_model()

    def predict(
        self,
        hour_of_day: int,
        day_of_week: int = 1,
        road_type: str = "arterial",
        weather: str = "clear",
    ) -> Dict[str, Any]:
        if self.model is None:
            self.load_or_train()

        features = pd.DataFrame(
            [
                {
                    "hour_of_day": hour_of_day,
                    "day_of_week": day_of_week,
                    "road_type": ROAD_TYPE_MAP.get(road_type, 1),
                    "weather": WEATHER_MAP.get(weather, 0),
                }
            ]
        )
        congestion = float(np.clip(self.model.predict(features)[0], 0.05, 0.98))
        multiplier = round(1.0 + congestion * 1.4, 2)

        if congestion < 0.35:
            level = "low"
        elif congestion < 0.65:
            level = "moderate"
        else:
            level = "high"

        return {
            "congestion_index": round(congestion, 3),
            "traffic_multiplier": multiplier,
            "congestion_level": level,
            "is_simulated": True,
        }


traffic_ml_service = TrafficMLService()
