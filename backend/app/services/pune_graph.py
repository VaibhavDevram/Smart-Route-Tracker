import heapq
import math
from typing import Dict, List, Optional, Tuple
import networkx as nx


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Calculate great-circle distance in kilometers between two coordinates."""
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


# Key Pune intersections, landmarks, and hospitals
PUNE_NODES: Dict[str, dict] = {
    "shivajinagar": {"name": "Shivajinagar", "lat": 18.5308, "lng": 73.8475, "type": "hub"},
    "deccan": {"name": "Deccan Gymkhana", "lat": 18.5158, "lng": 73.8414, "type": "hub"},
    "swargate": {"name": "Swargate", "lat": 18.5018, "lng": 73.8636, "type": "hub"},
    "katraj": {"name": "Katraj", "lat": 18.4529, "lng": 73.8652, "type": "suburb"},
    "kothrud": {"name": "Kothrud", "lat": 18.5074, "lng": 73.8077, "type": "suburb"},
    "warje": {"name": "Warje", "lat": 18.4865, "lng": 73.7966, "type": "highway_junction"},
    "baner": {"name": "Baner", "lat": 18.5590, "lng": 73.7868, "type": "suburb"},
    "balewadi": {"name": "Balewadi", "lat": 18.5754, "lng": 73.7798, "type": "suburb"},
    "hinjewadi_1": {"name": "Hinjewadi Phase 1", "lat": 18.5913, "lng": 73.7389, "type": "it_park"},
    "hinjewadi_2": {"name": "Hinjewadi Phase 2", "lat": 18.5978, "lng": 73.7188, "type": "it_park"},
    "wakad": {"name": "Wakad", "lat": 18.5987, "lng": 73.7688, "type": "highway_junction"},
    "pimpri": {"name": "Pimpri", "lat": 18.6298, "lng": 73.7997, "type": "hub"},
    "chinchwad": {"name": "Chinchwad", "lat": 18.6492, "lng": 73.7707, "type": "hub"},
    "aundh": {"name": "Aundh", "lat": 18.5580, "lng": 73.8075, "type": "suburb"},
    "university": {"name": "Pune University Circle", "lat": 18.5529, "lng": 73.8266, "type": "hub"},
    "pune_station": {"name": "Pune Railway Station", "lat": 18.5289, "lng": 73.8744, "type": "hub"},
    "camp": {"name": "Camp (MG Road)", "lat": 18.5136, "lng": 73.8794, "type": "hub"},
    "koregaon_park": {"name": "Koregaon Park", "lat": 18.5362, "lng": 73.8939, "type": "suburb"},
    "kalyani_nagar": {"name": "Kalyani Nagar", "lat": 18.5463, "lng": 73.9033, "type": "suburb"},
    "viman_nagar": {"name": "Viman Nagar", "lat": 18.5679, "lng": 73.9143, "type": "suburb"},
    "kharadi": {"name": "Kharadi", "lat": 18.5515, "lng": 73.9348, "type": "it_park"},
    "magarpatta": {"name": "Magarpatta City", "lat": 18.5150, "lng": 73.9267, "type": "it_park"},
    "hadapsar": {"name": "Hadapsar", "lat": 18.5089, "lng": 73.9259, "type": "hub"},
    "wanowrie": {"name": "Wanowrie", "lat": 18.4945, "lng": 73.9012, "type": "suburb"},
    "kondhwa": {"name": "Kondhwa", "lat": 18.4697, "lng": 73.8888, "type": "suburb"},
    "bibwewadi": {"name": "Bibwewadi", "lat": 18.4728, "lng": 73.8644, "type": "suburb"},
    # Major Hospitals for Emergency Routing
    "ruby_hall": {"name": "Ruby Hall Clinic", "lat": 18.5333, "lng": 73.8772, "type": "hospital"},
    "sassoon": {"name": "Sassoon General Hospital", "lat": 18.5262, "lng": 73.8716, "type": "hospital"},
    "jehangir": {"name": "Jehangir Hospital", "lat": 18.5299, "lng": 73.8761, "type": "hospital"},
    "deenanath": {"name": "Deenanath Mangeshkar Hospital", "lat": 18.5023, "lng": 73.8330, "type": "hospital"},
}

# Road connections: (node_a, node_b, road_type, speed_limit_kmh, safety_rating)
PUNE_EDGES: List[Tuple[str, str, str, float, float]] = [
    ("shivajinagar", "deccan", "arterial", 40.0, 0.88),
    ("shivajinagar", "university", "arterial", 45.0, 0.90),
    ("shivajinagar", "pune_station", "arterial", 40.0, 0.85),
    ("shivajinagar", "swargate", "arterial", 38.0, 0.84),
    ("deccan", "kothrud", "arterial", 40.0, 0.87),
    ("deccan", "swargate", "arterial", 35.0, 0.82),
    ("deccan", "deenanath", "collector", 35.0, 0.92),
    ("deenanath", "kothrud", "collector", 35.0, 0.90),
    ("deenanath", "warje", "arterial", 45.0, 0.86),
    ("kothrud", "warje", "arterial", 45.0, 0.86),
    ("kothrud", "baner", "collector", 40.0, 0.84),
    ("warje", "katraj", "highway", 65.0, 0.82),
    ("warje", "baner", "highway", 70.0, 0.85),
    ("swargate", "katraj", "arterial", 42.0, 0.80),
    ("swargate", "bibwewadi", "collector", 35.0, 0.85),
    ("swargate", "camp", "arterial", 38.0, 0.86),
    ("bibwewadi", "katraj", "collector", 38.0, 0.84),
    ("bibwewadi", "kondhwa", "collector", 35.0, 0.82),
    ("kondhwa", "wanowrie", "collector", 35.0, 0.84),
    ("wanowrie", "camp", "arterial", 40.0, 0.87),
    ("wanowrie", "hadapsar", "arterial", 45.0, 0.83),
    ("camp", "pune_station", "arterial", 35.0, 0.88),
    ("camp", "koregaon_park", "collector", 35.0, 0.91),
    ("camp", "hadapsar", "arterial", 45.0, 0.81),
    ("pune_station", "sassoon", "local", 30.0, 0.93),
    ("pune_station", "jehangir", "local", 30.0, 0.94),
    ("pune_station", "ruby_hall", "local", 30.0, 0.94),
    ("ruby_hall", "koregaon_park", "collector", 38.0, 0.92),
    ("koregaon_park", "kalyani_nagar", "arterial", 42.0, 0.90),
    ("kalyani_nagar", "viman_nagar", "arterial", 45.0, 0.91),
    ("kalyani_nagar", "kharadi", "arterial", 50.0, 0.87),
    ("viman_nagar", "kharadi", "arterial", 50.0, 0.88),
    ("kharadi", "magarpatta", "arterial", 48.0, 0.85),
    ("magarpatta", "hadapsar", "arterial", 42.0, 0.84),
    ("university", "aundh", "arterial", 45.0, 0.90),
    ("university", "baner", "arterial", 48.0, 0.88),
    ("aundh", "baner", "collector", 40.0, 0.89),
    ("aundh", "pimpri", "arterial", 50.0, 0.85),
    ("baner", "balewadi", "arterial", 50.0, 0.89),
    ("balewadi", "wakad", "highway", 65.0, 0.86),
    ("wakad", "hinjewadi_1", "arterial", 45.0, 0.83),
    ("hinjewadi_1", "hinjewadi_2", "arterial", 40.0, 0.85),
    ("wakad", "pimpri", "arterial", 50.0, 0.84),
    ("pimpri", "chinchwad", "highway", 60.0, 0.86),
    ("chinchwad", "hinjewadi_2", "collector", 42.0, 0.82),
]


class PuneRoadGraph:
    """In-memory NetworkX road graph for Pune with Dijkstra and A* routing."""

    def __init__(self):
        self.graph = nx.Graph()
        self._build_graph()

    def _build_graph(self):
        for node_id, attrs in PUNE_NODES.items():
            self.graph.add_node(node_id, **attrs)

        for u, v, road_type, speed_limit, safety in PUNE_EDGES:
            n1, n2 = PUNE_NODES[u], PUNE_NODES[v]
            dist_km = haversine_km(n1["lat"], n1["lng"], n2["lat"], n2["lng"]) * 1.18  # road curvature factor
            self.graph.add_edge(
                u,
                v,
                distance_km=round(dist_km, 3),
                road_type=road_type,
                speed_limit_kmh=speed_limit,
                safety_rating=safety,
            )

    def find_nearest_node(self, lat: float, lng: float, node_type: Optional[str] = None) -> str:
        best_node = None
        best_dist = float("inf")
        for node_id, attrs in self.graph.nodes(data=True):
            if node_type and attrs.get("type") != node_type:
                continue
            d = haversine_km(lat, lng, attrs["lat"], attrs["lng"])
            if d < best_dist:
                best_dist = d
                best_node = node_id
        return best_node or "shivajinagar"

    def _edge_cost(self, u: str, v: str, preference: str, traffic_multiplier: float) -> float:
        edge = self.graph[u][v]
        dist = edge["distance_km"]
        speed = max(10.0, edge["speed_limit_kmh"] / traffic_multiplier)
        time_min = (dist / speed) * 60.0

        if preference == "shortest":
            return dist
        elif preference == "eco":
            # Penalize stop-and-go local roads and high congestion
            return dist * (1.0 + 0.25 * (traffic_multiplier - 1.0))
        elif preference == "safest":
            safety_penalty = 1.0 / max(0.5, edge["safety_rating"])
            return time_min * safety_penalty
        return time_min  # fastest

    def dijkstra(
        self, start: str, goal: str, preference: str = "fastest", traffic_multiplier: float = 1.0
    ) -> List[str]:
        pq: List[Tuple[float, str]] = [(0.0, start)]
        distances: Dict[str, float] = {start: 0.0}
        previous: Dict[str, Optional[str]] = {start: None}

        while pq:
            curr_cost, u = heapq.heappop(pq)
            if u == goal:
                break
            if curr_cost > distances.get(u, float("inf")):
                continue
            for v in self.graph.neighbors(u):
                cost = curr_cost + self._edge_cost(u, v, preference, traffic_multiplier)
                if cost < distances.get(v, float("inf")):
                    distances[v] = cost
                    previous[v] = u
                    heapq.heappush(pq, (cost, v))

        return self._reconstruct_path(previous, start, goal)

    def astar(
        self, start: str, goal: str, preference: str = "fastest", traffic_multiplier: float = 1.0
    ) -> List[str]:
        goal_attrs = self.graph.nodes[goal]
        pq: List[Tuple[float, str]] = [(0.0, start)]
        g_score: Dict[str, float] = {start: 0.0}
        previous: Dict[str, Optional[str]] = {start: None}

        while pq:
            _, u = heapq.heappop(pq)
            if u == goal:
                break
            for v in self.graph.neighbors(u):
                tentative_g = g_score[u] + self._edge_cost(u, v, preference, traffic_multiplier)
                if tentative_g < g_score.get(v, float("inf")):
                    g_score[v] = tentative_g
                    previous[v] = u
                    v_attrs = self.graph.nodes[v]
                    h = haversine_km(v_attrs["lat"], v_attrs["lng"], goal_attrs["lat"], goal_attrs["lng"])
                    if preference != "shortest":
                        h = (h / 60.0) * 60.0  # optimistic 60 km/h heuristic in minutes
                    heapq.heappush(pq, (tentative_g + h, v))

        return self._reconstruct_path(previous, start, goal)

    @staticmethod
    def _reconstruct_path(previous: Dict[str, Optional[str]], start: str, goal: str) -> List[str]:
        if goal not in previous:
            return []
        path = []
        curr: Optional[str] = goal
        while curr is not None:
            path.append(curr)
            curr = previous[curr]
        path.reverse()
        return path if path and path[0] == start else []


pune_graph = PuneRoadGraph()
