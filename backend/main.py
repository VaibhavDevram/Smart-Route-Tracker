from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import httpx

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
async def calculate_route(request: RouteRequest):

    start = f"{request.start_lng},{request.start_lat}"
    destination = f"{request.destination_lng},{request.destination_lat}"

    osrm_url = (
        f"https://router.project-osrm.org/route/v1/driving/"
        f"{start};{destination}"
        f"?overview=full&geometries=geojson"
    )

    async with httpx.AsyncClient() as client:
        response = await client.get(osrm_url)

    if response.status_code != 200:
        return {
            "success": False,
            "message": "Routing service failed."
        }

    data = response.json()

    if data.get("code") != "Ok":
        return {
            "success": False,
            "message": "No route found."
        }

    route = data["routes"][0]

    route_coordinates = [
        [latitude, longitude]
        for longitude, latitude in route["geometry"]["coordinates"]
    ]

    return {
        "success": True,
        "distance_km": route["distance"] / 1000,
        "duration_minutes": route["duration"] / 60,
        "route": route_coordinates,
    }