import asyncio
from datetime import datetime
from difflib import get_close_matches
from typing import List, Optional
import httpx
from app.schemas.route_schema import GeocodeResult, RouteOption, RouteRequest, RouteStep
from app.services.ml_traffic import traffic_ml_service
from app.services.pune_graph import PUNE_NODES, haversine_km, pune_graph


def _compute_route_metrics(
    node_path: List[str],
    request: RouteRequest,
    route_id: str,
    label: str,
    preference: str,
    traffic_multiplier: float,
    congestion_level: str,
) -> RouteOption:
    total_dist = 0.0
    total_time_min = 0.0
    safety_scores = []
    coordinates: List[List[float]] = []
    waypoints: List[str] = []

    for i, node_id in enumerate(node_path):
        node = pune_graph.graph.nodes[node_id]
        coordinates.append([node["lat"], node["lng"]])
        waypoints.append(node["name"])
        if i > 0:
            edge = pune_graph.graph[node_path[i - 1]][node_id]
            dist = edge["distance_km"]
            speed = max(12.0, edge["speed_limit_kmh"] / traffic_multiplier)
            total_dist += dist
            total_time_min += (dist / speed) * 60.0
            safety_scores.append(edge["safety_rating"])

    # Add connector distance from exact clicked points to nearest graph nodes
    if node_path:
        first = pune_graph.graph.nodes[node_path[0]]
        last = pune_graph.graph.nodes[node_path[-1]]
        start_conn = haversine_km(request.start_lat, request.start_lng, first["lat"], first["lng"])
        end_conn = haversine_km(request.destination_lat, request.destination_lng, last["lat"], last["lng"])
        total_dist += start_conn + end_conn
        total_time_min += ((start_conn + end_conn) / 25.0) * 60.0
        coordinates.insert(0, [request.start_lat, request.start_lng])
        coordinates.append([request.destination_lat, request.destination_lng])

    fuel_liters = round(total_dist / max(1.0, request.vehicle_mileage_kmpl), 3)
    co2_kg = round(fuel_liters * 2.31, 3)  # ~2.31 kg CO2 per liter of petrol
    avg_safety = round(sum(safety_scores) / len(safety_scores), 2) if safety_scores else 0.85

    return RouteOption(
        route_id=route_id,
        label=label,
        algorithm=request.algorithm,
        preference=preference,
        distance_km=round(total_dist, 2),
        duration_minutes=round(total_time_min, 1),
        fuel_liters=fuel_liters,
        co2_kg=co2_kg,
        safety_score=avg_safety,
        congestion_level=congestion_level,
        traffic_multiplier=traffic_multiplier,
        node_count=len(node_path),
        waypoints=waypoints,
        coordinates=coordinates,
        source=f"pune_road_graph_{request.algorithm}",
    )


def calculate_smart_routes(request: RouteRequest) -> tuple[RouteOption, List[RouteOption]]:
    hour = request.hour_of_day if request.hour_of_day is not None else datetime.now().hour
    day = datetime.now().weekday()
    traffic = traffic_ml_service.predict(
        hour_of_day=hour, day_of_week=day, road_type="arterial", weather=request.weather
    )
    multiplier = traffic["traffic_multiplier"]
    congestion_level = traffic["congestion_level"]

    start_node = pune_graph.find_nearest_node(request.start_lat, request.start_lng)
    end_node = pune_graph.find_nearest_node(request.destination_lat, request.destination_lng)

    solver = pune_graph.astar if request.algorithm == "astar" else pune_graph.dijkstra

    primary_path = solver(start_node, end_node, request.preference, multiplier)
    primary = _compute_route_metrics(
        primary_path,
        request,
        route_id=f"primary-{request.preference}",
        label=f"Recommended ({request.preference.title()})",
        preference=request.preference,
        traffic_multiplier=multiplier,
        congestion_level=congestion_level,
    )

    # Enhance geometry, travel-mode ETA, balanced route selection & turn-by-turn steps via OSRM
    mode = getattr(request, "travel_mode", "bike")
    osrm_profile = "foot" if mode in ("walk", "run") else ("cycling" if mode == "cycle" else "driving")
    try:
        osrm_url = (
            f"https://router.project-osrm.org/route/v1/{osrm_profile}/"
            f"{request.start_lng},{request.start_lat};{request.destination_lng},{request.destination_lat}"
            f"?overview=full&geometries=geojson&alternatives=true&steps=true"
        )
        with httpx.Client(timeout=5.0) as client:
            resp = client.get(osrm_url)
            if resp.status_code == 200:
                data = resp.json()
                if data.get("code") == "Ok" and data.get("routes"):
                    candidates = []
                    for r in data["routes"]:
                        dist_km = r["distance"] / 1000.0
                        base_min = r["duration"] / 60.0
                        if mode == "car":
                            dur_min = base_min * multiplier
                        elif mode == "bike":
                            # Motorcycles weave through moderate city traffic slightly quicker than cars
                            dur_min = base_min * (0.85 + 0.15 * max(0.0, multiplier - 1.0)) * min(multiplier, 1.45)
                        elif mode == "cycle":
                            dur_min = max(1.0, (dist_km / 15.0) * 60.0)
                        elif mode == "run":
                            dur_min = max(1.0, (dist_km / 10.0) * 60.0)
                        else:  # walk
                            dur_min = max(1.0, (dist_km / 5.0) * 60.0)

                        avg_speed = (dist_km / max(0.01, dur_min / 60.0)) if dur_min > 0 else 30.0
                        efficiency = 1.0 if 40 <= avg_speed <= 65 else (1.18 if avg_speed < 25 else 1.08)
                        fuel_l = 0.0 if mode in ("walk", "run", "cycle") else (dist_km / max(1.0, request.vehicle_mileage_kmpl)) * efficiency
                        candidates.append((r, dist_km, dur_min, fuel_l))

                    max_dist = max(c[1] for c in candidates) or 1.0
                    max_dur = max(c[2] for c in candidates) or 1.0
                    max_fuel = max(c[3] for c in candidates) or 1.0

                    # Prioritize shortest practical road route for daily commuters
                    if mode in ("walk", "run", "cycle"):
                        best_r, best_dist, best_dur, best_fuel = min(
                            candidates,
                            key=lambda c: 0.85 * (c[1] / max_dist) + 0.15 * (c[2] / max_dur),
                        )
                    else:
                        best_r, best_dist, best_dur, best_fuel = min(
                            candidates,
                            key=lambda c: 0.65 * (c[1] / max_dist) + 0.25 * (c[2] / max_dur) + 0.10 * (c[3] / max_fuel),
                        )

                    primary.coordinates = [
                        [lat, lng] for lng, lat in best_r["geometry"]["coordinates"]
                    ]
                    primary.distance_km = round(best_dist, 2)
                    primary.duration_minutes = round(best_dur, 1)
                    primary.fuel_liters = round(best_fuel, 3)
                    primary.co2_kg = round(best_fuel * 2.31, 3)
                    primary.source = f"osrm_{mode}_ml_traffic"

                    steps: List[RouteStep] = []
                    for leg in best_r.get("legs", []):
                        for s in leg.get("steps", []):
                            m = s.get("maneuver", {})
                            m_type = m.get("type", "continue")
                            modifier = m.get("modifier", "")
                            road = (s.get("name") or "").strip()
                            if m_type == "depart":
                                text = f"Head {modifier or 'straight'}" + (f" on {road}" if road else "")
                            elif m_type == "arrive":
                                text = "Arrive at destination"
                            elif m_type == "roundabout":
                                exit_num = m.get("exit")
                                text = f"Take roundabout exit {exit_num}" if exit_num else "Enter roundabout"
                                if road:
                                    text += f" onto {road}"
                            elif m_type == "turn":
                                text = f"Turn {modifier}" if modifier else "Turn"
                                if road:
                                    text += f" onto {road}"
                            elif m_type == "merge":
                                text = f"Merge {modifier}".strip() + (f" onto {road}" if road else "")
                            elif m_type == "fork":
                                text = f"Keep {modifier or 'straight'} at fork" + (f" onto {road}" if road else "")
                            else:
                                text = f"Continue {modifier or 'straight'}" + (f" on {road}" if road else "")

                            loc = m.get("location", [])
                            steps.append(
                                RouteStep(
                                    instruction=text,
                                    road_name=road,
                                    distance_m=round(float(s.get("distance", 0.0)), 1),
                                    duration_s=round(float(s.get("duration", 0.0)) * multiplier, 1),
                                    maneuver_type=m_type,
                                    modifier=modifier,
                                    location=[loc[1], loc[0]] if len(loc) == 2 else [],
                                )
                            )
                    primary.steps = steps
    except Exception:
        pass

    alternatives: List[RouteOption] = []
    for pref, label in [
        ("fastest", "Fastest Route"),
        ("shortest", "Shortest Distance"),
        ("eco", "Eco / Fuel Saver"),
        ("safest", "Safest Route"),
    ]:
        if pref == request.preference:
            continue
        alt_path = solver(start_node, end_node, pref, multiplier)
        if alt_path:
            alternatives.append(
                _compute_route_metrics(
                    alt_path,
                    request,
                    route_id=f"alt-{pref}",
                    label=label,
                    preference=pref,
                    traffic_multiplier=multiplier,
                    congestion_level=congestion_level,
                )
            )

    return primary, alternatives


# Additional PCMC / Pune District localities for instant & typo-tolerant search
EXTENDED_PUNE_PLACES = [
    {"name": "Akurdi", "lat": 18.6492, "lng": 73.7634},
    {"name": "Walhekarwadi", "lat": 18.6366, "lng": 73.7695},
    {"name": "Nigdi", "lat": 18.6517, "lng": 73.7689},
    {"name": "Talegaon Dabhade", "lat": 18.7350, "lng": 73.6756},
    {"name": "Dehu Road", "lat": 18.6852, "lng": 73.7294},
    {"name": "Ravet", "lat": 18.6512, "lng": 73.7432},
    {"name": "Tathawade", "lat": 18.6214, "lng": 73.7483},
    {"name": "Punawale", "lat": 18.6345, "lng": 73.7336},
    {"name": "Pimple Saudagar", "lat": 18.5987, "lng": 73.7978},
    {"name": "Pimple Nilakh", "lat": 18.5790, "lng": 73.7880},
    {"name": "Pimple Gurav", "lat": 18.5877, "lng": 73.8126},
    {"name": "Bhosari", "lat": 18.6285, "lng": 73.8475},
    {"name": "Moshi", "lat": 18.6780, "lng": 73.8495},
    {"name": "Chakan", "lat": 18.7606, "lng": 73.8636},
    {"name": "Alandi", "lat": 18.6776, "lng": 73.8980},
    {"name": "Lohegaon", "lat": 18.5993, "lng": 73.9288},
    {"name": "Wagholi", "lat": 18.5808, "lng": 73.9787},
    {"name": "Sinhagad Road", "lat": 18.4720, "lng": 73.8214},
    {"name": "Dhayari", "lat": 18.4472, "lng": 73.8125},
    {"name": "Narhe", "lat": 18.4460, "lng": 73.8240},
    {"name": "Ambegaon", "lat": 18.4586, "lng": 73.8384},
    {"name": "Undri", "lat": 18.4573, "lng": 73.9112},
    {"name": "Pisoli", "lat": 18.4524, "lng": 73.9035},
    {"name": "Lonavala", "lat": 18.7557, "lng": 73.4091},
]


_GEOCODE_CACHE: dict[str, tuple[float, List[GeocodeResult]]] = {}
_CACHE_TTL_SECONDS = 300.0


def _add_unique(results: List[GeocodeResult], seen: set, item: GeocodeResult):
    key = (item.name.lower(), round(item.lat, 3), round(item.lng, 3))
    if key not in seen:
        seen.add(key)
        results.append(item)


async def geocode_pune(query: str) -> List[GeocodeResult]:
    q = query.strip().lower()
    if not q:
        return []

    now = datetime.now().timestamp()
    cached = _GEOCODE_CACHE.get(q)
    if cached and (now - cached[0]) < _CACHE_TTL_SECONDS:
        return cached[1]

    results: List[GeocodeResult] = []
    seen = set()

    all_local = [{"name": n["name"], "lat": n["lat"], "lng": n["lng"]} for n in PUNE_NODES.values()] + EXTENDED_PUNE_PLACES
    local_by_lower = {p["name"].lower(): p for p in all_local}

    # 1. Exact / substring match in local Pune & PCMC index
    for p in all_local:
        if q in p["name"].lower():
            _add_unique(
                results,
                seen,
                GeocodeResult(
                    name=p["name"],
                    display_name=f"{p['name']}, Pune Region, Maharashtra, India",
                    lat=p["lat"],
                    lng=p["lng"],
                    source="pune_local_index",
                ),
            )

    # 2. High-confidence fuzzy typo match (single-word queries like "akrudi", "talegoan")
    if not results and " " not in q:
        close_names = get_close_matches(q, list(local_by_lower.keys()), n=3, cutoff=0.78)
        for name_key in close_names:
            p = local_by_lower[name_key]
            _add_unique(
                results,
                seen,
                GeocodeResult(
                    name=p["name"],
                    display_name=f"{p['name']}, Pune Region, Maharashtra, India",
                    lat=p["lat"],
                    lng=p["lng"],
                    source="pune_fuzzy_match",
                ),
            )

    if not results and " " not in q:
        word_map = {}
        for p in all_local:
            for w in p["name"].lower().split():
                word_map[w] = p
        close_words = get_close_matches(q, list(word_map.keys()), n=3, cutoff=0.78)
        for w in close_words:
            p = word_map[w]
            _add_unique(
                results,
                seen,
                GeocodeResult(
                    name=p["name"],
                    display_name=f"{p['name']}, Pune Region, Maharashtra, India",
                    lat=p["lat"],
                    lng=p["lng"],
                    source="pune_fuzzy_match",
                ),
            )

    # 3. Fast real-world autocomplete via Photon (Komoot OSM) — handles deep complexes/societies/streets
    if not results:
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                resp = await client.get(
                    "https://photon.komoot.io/api/",
                    params={"q": query, "lat": 18.5204, "lon": 73.8567, "limit": 8},
                )
                if resp.status_code == 200:
                    for feat in resp.json().get("features", []):
                        props = feat.get("properties", {})
                        coords = feat.get("geometry", {}).get("coordinates", [])
                        if len(coords) != 2:
                            continue
                        name = props.get("name") or props.get("street") or props.get("city") or query
                        parts = [
                            p for p in [
                                name,
                                props.get("street"),
                                props.get("district") or props.get("locality"),
                                props.get("city") or props.get("town") or props.get("county"),
                                props.get("state"),
                                props.get("postcode"),
                            ] if p
                        ]
                        _add_unique(
                            results,
                            seen,
                            GeocodeResult(
                                name=name,
                                display_name=", ".join(dict.fromkeys(parts)),
                                lat=float(coords[1]),
                                lng=float(coords[0]),
                                source="photon_osm",
                            ),
                        )
        except Exception:
            pass

    # 4. Fallback to Nominatim ONLY if Photon returned nothing
    if not results:
        try:
            async with httpx.AsyncClient(timeout=2.5) as client:
                resp = await client.get(
                    "https://nominatim.openstreetmap.org/search",
                    params={"q": f"{query}, Pune, Maharashtra", "format": "json", "limit": 6, "countrycodes": "in"},
                    headers={"User-Agent": "SmartRoute-Pune/1.0"},
                )
                if resp.status_code == 200:
                    for item in resp.json():
                        _add_unique(
                            results,
                            seen,
                            GeocodeResult(
                                name=item.get("display_name", query).split(",")[0],
                                display_name=item.get("display_name", query),
                                lat=float(item["lat"]),
                                lng=float(item["lon"]),
                                source="nominatim_osm",
                            ),
                        )
        except Exception:
            pass

    final = results[:8]
    if final:
        _GEOCODE_CACHE[q] = (now, final)
    return final
