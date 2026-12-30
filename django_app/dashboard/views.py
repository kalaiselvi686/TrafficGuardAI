import json
from pathlib import Path

from django.conf import settings
from django.db.models import Count, Sum
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render

from emergency.models import EmergencyRequest
from parking.models import ParkingSlot
from traffic.models import (
    RoadDamageReport,
    TrafficPrediction,
    TrafficRecord,
    VehicleDetectionJob,
)
from traffic.services.flask_client import FlaskAIClient, FlaskAIServiceError
from .models import AccidentHotspot


def home_view(request):
    records = TrafficRecord.objects.all()
    total_vehicles_recorded = records.aggregate(total=Sum("vehicle_count"))["total"] or 0
    high_congestion_count = records.filter(congestion_level="High").count()
    open_damage_reports = RoadDamageReport.objects.exclude(status="resolved").count()
    active_emergencies = EmergencyRequest.objects.filter(
        status__in=["dispatched", "en_route", "priority_corridor"]
    ).order_by("-created_at")

    total_slots = ParkingSlot.objects.count()
    available_slots = ParkingSlot.objects.filter(status="available").count()
    predictions_count = TrafficPrediction.objects.count()
    detection_jobs_count = VehicleDetectionJob.objects.count()

    # Check Flask AI microservice health quickly (non-blocking UX)
    ai_status = {"online": False, "details": "Offline", "models": {}}
    try:
        health = FlaskAIClient().check_health()
        ai_status = {
            "online": True,
            "details": health.get("status", "healthy"),
            "models": health.get("models", {}),
        }
    except FlaskAIServiceError as exc:
        ai_status["details"] = str(exc)

    # Chart 1: Congestion distribution
    dist_qs = records.values("congestion_level").annotate(count=Count("id"))
    dist_map = {"Low": 0, "Medium": 0, "High": 0}
    for row in dist_qs:
        if row["congestion_level"] in dist_map:
            dist_map[row["congestion_level"]] = row["count"]

    # Chart 2: Vehicle volume by recent junctions
    recent_records = list(records[:8])[::-1]
    junction_labels = [r.location_name[:18] for r in recent_records]
    junction_vehicles = [r.vehicle_count for r in recent_records]
    junction_speeds = [r.avg_speed_kmh for r in recent_records]

    # Chart 3: Road damage severity
    dmg_qs = RoadDamageReport.objects.values("overall_severity").annotate(count=Count("id"))
    dmg_map = {"Severe": 0, "Moderate": 0, "Minor": 0, "None Detected": 0}
    for row in dmg_qs:
        if row["overall_severity"] in dmg_map:
            dmg_map[row["overall_severity"]] = row["count"]

    # Map markers: accident hotspots + road damage reports
    hotspots = list(AccidentHotspot.objects.all())
    damage_reports = list(RoadDamageReport.objects.exclude(status="resolved")[:10])
    map_markers = [
        {
            "type": "hotspot",
            "title": h.name,
            "risk": h.risk_level,
            "lat": h.latitude,
            "lon": h.longitude,
            "info": f"{h.reported_incidents} reported incidents. {h.description}",
            "sample": h.is_sample_data,
        }
        for h in hotspots
    ] + [
        {
            "type": "damage",
            "title": f"Road Damage: {d.location_name}",
            "risk": d.overall_severity,
            "lat": d.latitude,
            "lon": d.longitude,
            "info": f"{d.damage_count} flagged area(s) • {d.get_status_display()}",
            "sample": d.is_demo,
        }
        for d in damage_reports
    ]

    context = {
        "active_nav": "dashboard",
        "total_vehicles_recorded": total_vehicles_recorded,
        "high_congestion_count": high_congestion_count,
        "open_damage_reports": open_damage_reports,
        "active_emergencies_list": active_emergencies[:5],
        "active_emergencies_total": active_emergencies.count(),
        "total_slots": total_slots,
        "available_slots": available_slots,
        "predictions_count": predictions_count,
        "detection_jobs_count": detection_jobs_count,
        "hotspots": hotspots[:8],
        "recent_records": records[:6],
        "recent_damage": damage_reports[:4],
        "ai_status": ai_status,
        "chart_data_json": json.dumps({
            "congestion": dist_map,
            "junction_labels": junction_labels,
            "junction_vehicles": junction_vehicles,
            "junction_speeds": junction_speeds,
            "damage_severity": dmg_map,
            "map_markers": map_markers,
        }),
    }
    return render(request, "dashboard/home.html", context)


def api_ai_health(request):
    """Small JSON endpoint used by the UI navbar to refresh Flask AI health."""
    try:
        health = FlaskAIClient().check_health()
        return JsonResponse({"online": True, "data": health})
    except FlaskAIServiceError as exc:
        return JsonResponse({"online": False, "error": str(exc)}, status=503)


def offline_safety_view(request):
    """Module 9: Voice Assistant & Offline Safety guide cached by Service Worker."""
    emergency_contacts = [
        {"name": "National Emergency Helpline", "number": "112", "desc": "Police, Fire & Ambulance (India)"},
        {"name": "Ambulance / Medical", "number": "108", "desc": "24/7 Emergency Medical Response"},
        {"name": "Police Control Room", "number": "100", "desc": "Traffic accidents & safety threats"},
        {"name": "Fire & Rescue Services", "number": "101", "desc": "Vehicle fires & entrapment rescue"},
        {"name": "Highway Patrol Helpline", "number": "1033", "desc": "National Highway breakdown & crash aid"},
        {"name": "Women Safety Helpline", "number": "1091", "desc": "Immediate roadside assistance"},
    ]
    safety_guides = [
        {
            "title": "Road Accident First 5 Minutes",
            "icon": "bi-bandaid",
            "steps": [
                "Move to a safe shoulder if able and turn on hazard lights immediately.",
                "Dial 112 or 108 and share your landmark or GPS coordinates.",
                "Do NOT move severely injured victims unless there is imminent fire/danger.",
                "Apply firm, clean pressure to stop heavy bleeding while awaiting EMS.",
                "Keep bystanders back so emergency vehicles have a clear approach lane.",
            ],
        },
        {
            "title": "Vehicle Breakdown on Highway",
            "icon": "bi-cone-striped",
            "steps": [
                "Pull completely off the carriageway onto the emergency shoulder.",
                "Switch on hazard blinkers and place a reflective triangle 30–50 m behind.",
                "Exit away from live traffic and wait behind the guardrail.",
                "Call Highway Patrol (1033) or nearby roadside assistance.",
            ],
        },
        {
            "title": "Heavy Rain, Fog & Night Driving",
            "icon": "bi-cloud-rain-heavy",
            "steps": [
                "Use low-beam headlights or fog lamps; never use high-beam in dense fog.",
                "Double your following distance to account for longer braking on wet asphalt.",
                "Avoid sudden braking or swerving through standing water (hydroplaning risk).",
                "Watch carefully for potholes, cyclists, and pedestrians in low visibility.",
            ],
        },
        {
            "title": "CPR Quick Reference (Hands-Only)",
            "icon": "bi-heart-pulse",
            "steps": [
                "Verify the scene is safe and check if the person responds and breathes normally.",
                "Have someone call 108/112 and bring an AED if available.",
                "Place the heel of your hand at the center of the chest; interlock fingers.",
                "Push hard and fast: 100–120 compressions per minute, ~5 cm deep.",
                "Continue until professional responders take over.",
            ],
        },
    ]
    return render(
        request,
        "dashboard/offline_safety.html",
        {
            "active_nav": "safety",
            "emergency_contacts": emergency_contacts,
            "safety_guides": safety_guides,
        },
    )


def service_worker_js(request):
    """Serve sw.js at root scope (/) so it can cache pages across the app."""
    sw_path = Path(settings.BASE_DIR) / "static" / "sw.js"
    content = sw_path.read_text(encoding="utf-8")
    resp = HttpResponse(content, content_type="application/javascript")
    resp["Service-Worker-Allowed"] = "/"
    resp["Cache-Control"] = "no-cache"
    return resp


def manifest_json(request):
    manifest_path = Path(settings.BASE_DIR) / "static" / "manifest.json"
    content = manifest_path.read_text(encoding="utf-8")
    return HttpResponse(content, content_type="application/manifest+json")
