from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class RouteRequest(BaseModel):
    start_lat: float
    start_lng: float
    destination_lat: float
    destination_lng: float


@app.get("/")
def home():
    return {
        "message": "SmartRoute backend is running!"
    }


@app.post("/route")
def calculate_route(request: RouteRequest):
    return {
        "message": "Route request received successfully!",
        "start": {
            "latitude": request.start_lat,
            "longitude": request.start_lng,
        },
        "destination": {
            "latitude": request.destination_lat,
            "longitude": request.destination_lng,
        },
    }