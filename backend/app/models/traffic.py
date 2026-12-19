from sqlalchemy import Column, Integer, String, Float, DateTime
from datetime import datetime, timezone
from app.core.database import Base


class TrafficObservation(Base):
    __tablename__ = "traffic_observations"

    id = Column(Integer, primary_key=True, index=True)
    zone_name = Column(String(120), nullable=False)
    hour_of_day = Column(Integer, nullable=False)
    day_of_week = Column(Integer, nullable=False)
    road_type = Column(String(50), default="arterial")
    weather = Column(String(50), default="clear")
    congestion_index = Column(Float, nullable=False)  # 0.0 (free) to 1.0 (gridlock)
    avg_speed_kmh = Column(Float, nullable=False)
    source = Column(String(50), default="simulated_pune_dataset")
    recorded_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
