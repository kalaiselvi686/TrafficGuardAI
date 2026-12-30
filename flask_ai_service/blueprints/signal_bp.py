"""Smart traffic signals recommendation blueprint."""
from flask import Blueprint, request
from blueprints import api_response
from ml.signal_optimizer import recommend_signal_timings

signal_bp = Blueprint("signal", __name__)


@signal_bp.route("/signals/recommend", methods=["POST"])
def recommend_signals():
    raw = request.get_json(silent=True)
    if not isinstance(raw, dict):
        return api_response(success=False, message="Request body must be valid JSON.", status_code=400)

    directions = ("north_count", "south_count", "east_count", "west_count")
    counts = {}
    for field in directions:
        if field not in raw:
            return api_response(success=False, message=f"Missing field '{field}'.", status_code=400)
        try:
            val = int(raw[field])
        except (ValueError, TypeError):
            return api_response(success=False, message=f"Field '{field}' must be an integer.", status_code=400)
        if val < 0 or val > 400:
            return api_response(success=False, message=f"Field '{field}' must be between 0 and 400.", status_code=400)
        counts[field] = val

    weather = str(raw.get("weather", "Clear")).strip()
    if weather not in ("Clear", "Rain", "Fog", "Storm"):
        return api_response(
            success=False,
            message="Field 'weather' must be one of ['Clear', 'Rain', 'Fog', 'Storm'].",
            status_code=400,
        )

    time_of_day = str(raw.get("time_of_day", "Day")).strip()
    if time_of_day not in ("Day", "Peak", "Night"):
        return api_response(
            success=False,
            message="Field 'time_of_day' must be one of ['Day', 'Peak', 'Night'].",
            status_code=400,
        )

    emergency_active = bool(raw.get("emergency_active", False))
    emergency_direction = str(raw.get("emergency_direction", "")).strip()
    if emergency_active and emergency_direction not in ("North", "South", "East", "West"):
        return api_response(
            success=False,
            message="When emergency_active is true, 'emergency_direction' must be North, South, East, or West.",
            status_code=400,
        )

    result = recommend_signal_timings(
        north_count=counts["north_count"],
        south_count=counts["south_count"],
        east_count=counts["east_count"],
        west_count=counts["west_count"],
        weather=weather,
        time_of_day=time_of_day,
        emergency_active=emergency_active,
        emergency_direction=emergency_direction,
    )
    return api_response(
        success=True,
        message="Signal timing recommendations generated.",
        data=result,
        meta={"is_simulated": True},
    )
