from fastapi import APIRouter
from app.services.ml_traffic import traffic_ml_service
from app.services.pune_graph import pune_graph

router = APIRouter(prefix="/api", tags=["Health"])


@router.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "SmartRoute Python Backend",
        "graph_nodes": pune_graph.graph.number_of_nodes(),
        "graph_edges": pune_graph.graph.number_of_edges(),
        "ml_model_loaded": traffic_ml_service.model is not None,
        "ml_metrics": traffic_ml_service.metrics,
    }
