"""Emergency route recommendation blueprint."""
from flask import Blueprint, current_app, request
from blueprints import api_response
from ml.route_recommender import recommend_emergency_route

emergency_bp = Blueprint("emergency", __name__)


def _parse_coord(raw: dict, name: str, lo: float, hi: float) -> tuple[float | None, str | None]:
    if name not in raw:
        return None, f"Missing required coordinate '{name}'."
    try:
        val = float(raw[name])
    except (ValueError, TypeError):
        return None, f"Coordinate '{name}' must be a valid number."
    if val < lo or val > hi:
        return None, f"Coordinate '{name}' must be between {lo} and {hi}."
    return val, None


@emergency_bp.route("/emergency/route", methods=["POST"])
def emergency_route():
    raw = request.get_json(silent=True)
    if not isinstance(raw, dict):
        return api_response(success=False, message="Request body must be valid JSON.", status_code=400)

    o_lat, err = _parse_coord(raw, "origin_lat", -90.0, 90.0)
    if err:
        return api_response(success=False, message=err, status_code=400)
    o_lon, err = _parse_coord(raw, "origin_lon", -180.0, 180.0)
    if err:
        return api_response(success=False, message=err, status_code=400)
    d_lat, err = _parse_coord(raw, "dest_lat", -90.0, 90.0)
    if err:
        return api_response(success=False, message=err, status_code=400)
    d_lon, err = _parse_coord(raw, "dest_lon", -180.0, 180.0)
    if err:
        return api_response(success=False, message=err, status_code=400)

    severity = str(raw.get("severity", "High")).strip()
    if severity not in ("Low", "Medium", "High", "Critical"):
        return api_response(
            success=False,
            message="Field 'severity' must be one of ['Low', 'Medium', 'High', 'Critical'].",
            status_code=400,
        )

    traffic_level = str(raw.get("traffic_level", "Medium")).strip()
    if traffic_level not in ("Low", "Medium", "High"):
        return api_response(
            success=False,
            message="Field 'traffic_level' must be one of ['Low', 'Medium', 'High'].",
            status_code=400,
        )

    svc_cfg = current_app.extensions["service_config"]
    result = recommend_emergency_route(
        origin_lat=o_lat,
        origin_lon=o_lon,
        dest_lat=d_lat,
        dest_lon=d_lon,
        severity=severity,
        traffic_level=traffic_level,
        osrm_base_url=svc_cfg.OSRM_BASE_URL,
        osrm_timeout=svc_cfg.OSRM_TIMEOUT,
    )
    return api_response(
        success=True,
        message="Emergency route recommendation computed.",
        data=result,
        meta={"route_source": result["route_source"]},
    )
