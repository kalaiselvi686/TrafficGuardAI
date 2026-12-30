from django.conf import settings
from emergency.models import EmergencyRequest


def global_status(request):
    """Lightweight global template context for active alerts & config."""
    try:
        active_emergencies_count = EmergencyRequest.objects.filter(
            status__in=["dispatched", "en_route", "priority_corridor"]
        ).count()
    except Exception:
        active_emergencies_count = 0

    return {
        "flask_ai_base_url": settings.FLASK_AI_BASE_URL,
        "default_map_lat": settings.DEFAULT_MAP_LAT,
        "default_map_lon": settings.DEFAULT_MAP_LON,
        "default_map_zoom": settings.DEFAULT_MAP_ZOOM,
        "active_emergencies_count": active_emergencies_count,
        "google_maps_api_key": settings.GOOGLE_MAPS_API_KEY,
        "google_maps_enabled": bool(settings.GOOGLE_MAPS_API_KEY),
    }
