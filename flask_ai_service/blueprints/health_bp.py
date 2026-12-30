"""Health check blueprint."""
from datetime import datetime, timezone
from flask import Blueprint, current_app
from blueprints import api_response

health_bp = Blueprint("health", __name__)


@health_bp.route("/health", methods=["GET"])
def health_check():
    registry = current_app.extensions["model_registry"]
    status = registry.status_summary()
    return api_response(
        success=True,
        message="TrafficGuard AI Flask microservice is running.",
        data={
            "service": "trafficguard-flask-ai",
            "status": "healthy" if status["traffic_rf_model_loaded"] else "degraded",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "models": status,
        },
    )
