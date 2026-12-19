from sqlalchemy import Column, Integer, String, Float, DateTime, Text
from datetime import datetime, timezone
from app.core.database import Base


class RouteHistory(Base):
    __tablename__ = "route_history"

    id = Column(Integer, primary_key=True, index=True)
    origin_name = Column(String(255), nullable=False)
    destination_name = Column(String(255), nullable=False)
    origin_lat = Column(Float, nullable=False)
    origin_lng = Column(Float, nullable=False)
    destination_lat = Column(Float, nullable=False)
    destination_lng = Column(Float, nullable=False)
    algorithm = Column(String(50), default="astar")
    preference = Column(String(50), default="fastest")
    distance_km = Column(Float, nullable=False)
    duration_minutes = Column(Float, nullable=False)
    fuel_liters = Column(Float, nullable=False)
    co2_kg = Column(Float, nullable=False)
    congestion_level = Column(String(50), default="moderate")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class SavedLocation(Base):
    __tablename__ = "saved_locations"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    category = Column(String(50), default="custom")
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    notes = Column(Text, default="")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
