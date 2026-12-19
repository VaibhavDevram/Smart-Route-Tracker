from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import analytics, emergency, health, routes, traffic
from app.config import settings
from app.core.database import init_db
from app.services.ml_traffic import traffic_ml_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    traffic_ml_service.load_or_train()
    yield


app = FastAPI(
    title="SmartRoute API",
    description="Intelligent Route Optimisation, Traffic Prediction & Emergency Navigation Platform for Pune",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(routes.router)
app.include_router(traffic.router)
app.include_router(emergency.router)
app.include_router(analytics.router)


@app.get("/")
def root():
    return {
        "message": "SmartRoute Python Backend is running",
        "docs": "/docs",
        "health": "/api/health",
    }
