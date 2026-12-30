"""Traffic congestion prediction & ML metrics blueprint."""
from flask import Blueprint, current_app, request
from blueprints import api_response

traffic_bp = Blueprint("traffic", __name__)

REQUIRED_FIELDS = {
    "hour": (int, 0, 23),
    "vehicle_count": (int, 0, 500),
    "avg_speed_kmh": (float, 1.0, 160.0),
    "temperature_c": (float, -20.0, 60.0),
    "visibility_km": (float, 0.1, 30.0),
    "road_incident": (int, 0, 1),
    "public_event": (int, 0, 1),
    "signal_green_sec": (int, 10, 180),
}
CATEGORICAL_CHOICES = {
    "day_type": ["Weekday", "Weekend"],
    "weather": ["Clear", "Rain", "Fog", "Storm"],
    "junction_type": ["Highway", "Arterial", "Downtown", "Residential"],
}


def _validate_prediction_payload(raw: dict) -> tuple[dict | None, str | None]:
    if not isinstance(raw, dict):
        return None, "Request body must be a valid JSON object."

    cleaned = {}
    for field, (caster, lo, hi) in REQUIRED_FIELDS.items():
        if field not in raw:
            return None, f"Missing required field: '{field}'."
        try:
            val = caster(raw[field])
        except (ValueError, TypeError):
            return None, f"Field '{field}' must be a valid number."
        if val < lo or val > hi:
            return None, f"Field '{field}' must be between {lo} and {hi}."
        cleaned[field] = val

    for field, allowed in CATEGORICAL_CHOICES.items():
        if field not in raw:
            return None, f"Missing required field: '{field}'."
        val = str(raw[field]).strip()
        if val not in allowed:
            return None, f"Field '{field}' must be one of {allowed}."
        cleaned[field] = val

    return cleaned, None


@traffic_bp.route("/traffic/predict", methods=["POST"])
def predict_traffic():
    raw = request.get_json(silent=True)
    cleaned, err = _validate_prediction_payload(raw)
    if err:
        return api_response(success=False, message=err, status_code=400)

    registry = current_app.extensions["model_registry"]
    try:
        result = registry.predict_traffic(cleaned)
    except ValueError as exc:
        return api_response(success=False, message=str(exc), status_code=400)
    except RuntimeError as exc:
        return api_response(success=False, message=str(exc), status_code=503)

    return api_response(
        success=True,
        message=f"Predicted congestion level: {result['prediction']}",
        data=result,
    )


@traffic_bp.route("/traffic/metrics", methods=["GET"])
def get_traffic_metrics():
    registry = current_app.extensions["model_registry"]
    registry.ensure_loaded()
    if not registry.traffic_metrics:
        return api_response(
            success=False,
            message="Traffic model metrics not available. Train the model first.",
            status_code=503,
        )
    return api_response(
        success=True,
        message="RandomForest evaluation metrics retrieved.",
        data=registry.traffic_metrics,
    )
