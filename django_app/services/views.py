import json
from django.http import JsonResponse
from django.shortcuts import render
from .models import ServiceLocation


def nearby_services_view(request):
    fallback_places = list(ServiceLocation.objects.all())
    fallback_json = json.dumps([
        {
            "id": p.id,
            "name": p.name,
            "category": p.category,
            "category_label": p.get_category_display(),
            "address": p.address,
            "phone": p.phone,
            "lat": p.latitude,
            "lon": p.longitude,
            "open_24_7": p.open_24_7,
            "source": "sample_local_db" if p.is_sample_data else "local_db",
        }
        for p in fallback_places
    ])
    return render(
        request,
        "services/nearby.html",
        {
            "active_nav": "services",
            "fallback_places_json": fallback_json,
            "fallback_count": len(fallback_places),
        },
    )


def local_services_api(request):
    """JSON endpoint returning fallback POIs filtered by category."""
    cat = request.GET.get("category", "").strip()
    qs = ServiceLocation.objects.all()
    if cat in dict(ServiceLocation.CATEGORY_CHOICES):
        qs = qs.filter(category=cat)
    data = [
        {
            "name": p.name,
            "category": p.category,
            "category_label": p.get_category_display(),
            "address": p.address,
            "phone": p.phone,
            "lat": p.latitude,
            "lon": p.longitude,
            "open_24_7": p.open_24_7,
            "source": "sample_local_db" if p.is_sample_data else "local_db",
        }
        for p in qs
    ]
    return JsonResponse({"success": True, "places": data})
