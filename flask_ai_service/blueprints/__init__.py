"""Flask blueprints for the TrafficGuard AI microservice."""
from flask import jsonify


def api_response(success: bool, data=None, message: str = "", status_code: int = 200, meta=None):
    """Consistent JSON response envelope for every Flask API endpoint."""
    payload = {
        "success": success,
        "message": message,
        "data": data,
        "meta": meta or {},
    }
    return jsonify(payload), status_code
