import json
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from traffic.services.flask_client import FlaskAIClient, FlaskAIServiceError
from .forms import EmergencyRequestForm
from .models import EmergencyRequest, EmergencyStatusLog, Hospital


@login_required
def emergency_hub_view(request):
    hospitals = list(Hospital.objects.all())
    active_request = None

    if request.method == "POST":
        form = EmergencyRequestForm(request.POST)
        if form.is_valid():
            emg = form.save(commit=False)
            emg.user = request.user
            emg.status = "dispatched"

            # Call independent Flask AI microservice for route recommendation
            payload = {
                "origin_lat": emg.origin_lat,
                "origin_lon": emg.origin_lon,
                "dest_lat": emg.hospital.latitude,
                "dest_lon": emg.hospital.longitude,
                "severity": emg.severity,
                "traffic_level": emg.traffic_level,
            }
            try:
                route_data = FlaskAIClient().recommend_emergency_route(payload)
                emg.distance_km = route_data.get("distance_km", 0.0)
                emg.eta_minutes = route_data.get("eta_minutes", 0.0)
                emg.route_source = route_data.get("route_source", "simulated_fallback")
                emg.route_coords_json = route_data.get("coordinates", [])
                emg.steps_json = route_data.get("steps", [])
                emg.signal_corridor_advice = route_data.get("signal_corridor_advice", "")
                emg.disclaimer = route_data.get("disclaimer", "")
                messages.success(
                    request,
                    f"Emergency dispatch created (~{emg.distance_km} km, ETA {emg.eta_minutes} min — simulated tracking).",
                )
            except FlaskAIServiceError as exc:
                # Save request safely with clear offline notice rather than losing an emergency dispatch
                emg.route_source = "flask_offline_direct"
                emg.route_coords_json = [
                    [emg.origin_lat, emg.origin_lon],
                    [emg.hospital.latitude, emg.hospital.longitude],
                ]
                emg.steps_json = [
                    "Flask AI routing service was offline; showing direct fallback line.",
                    f"Proceed directly to {emg.hospital.name} ({emg.hospital.address}).",
                ]
                emg.disclaimer = f"Fallback notice: {exc}"
                messages.warning(
                    request,
                    f"Emergency saved, but Flask routing API was unavailable: {exc}",
                )

            emg.save()
            EmergencyStatusLog.objects.create(
                request=emg,
                status="dispatched",
                note="Ambulance dispatched (simulated emergency status tracking started).",
            )
            return redirect("emergency:detail", pk=emg.pk)
    else:
        initial = {
            "requester_name": request.user.get_full_name() or request.user.username,
            "origin_lat": 12.9716,
            "origin_lon": 77.5946,
            "origin_label": "MG Road Metro Junction",
        }
        form = EmergencyRequestForm(initial=initial)

    requests_list = EmergencyRequest.objects.select_related("hospital").all()[:15]
    if requests_list:
        active_request = requests_list[0]

    hospitals_json = json.dumps([
        {
            "id": h.id,
            "name": h.name,
            "address": h.address,
            "lat": h.latitude,
            "lon": h.longitude,
            "phone": h.emergency_phone,
            "capacity": h.capacity_status,
        }
        for h in hospitals
    ])

    return render(
        request,
        "emergency/hub.html",
        {
            "active_nav": "emergency",
            "form": form,
            "hospitals": hospitals,
            "hospitals_json": hospitals_json,
            "requests_list": requests_list,
            "active_request": active_request,
            "active_route_json": json.dumps(active_request.route_coords_json if active_request else []),
        },
    )


@login_required
def emergency_detail_view(request, pk):
    emg = get_object_or_404(EmergencyRequest.objects.select_related("hospital"), pk=pk)
    logs = emg.logs.all()
    return render(
        request,
        "emergency/detail.html",
        {
            "active_nav": "emergency",
            "emg": emg,
            "logs": logs,
            "route_json": json.dumps(emg.route_coords_json),
        },
    )


@login_required
def advance_emergency_status_view(request, pk):
    if request.method == "POST":
        emg = get_object_or_404(EmergencyRequest, pk=pk)
        action = request.POST.get("action", "advance")
        if action == "cancel" and emg.status not in ("completed", "cancelled"):
            emg.status = "cancelled"
            emg.save(update_fields=["status", "updated_at"])
            EmergencyStatusLog.objects.create(
                request=emg, status="cancelled", note="Emergency request cancelled by user."
            )
            messages.info(request, f"Emergency EMG-{emg.pk} cancelled.")
        else:
            nxt = emg.next_status
            if nxt:
                notes_map = {
                    "en_route": "Simulated telemetry: Ambulance en route with beacon active.",
                    "priority_corridor": "Simulated green-corridor signal priority activated along route.",
                    "arrived": "Simulated arrival: Ambulance reached hospital ER bay.",
                    "completed": "Emergency response closed and logged.",
                }
                emg.status = nxt
                emg.save(update_fields=["status", "updated_at"])
                EmergencyStatusLog.objects.create(
                    request=emg, status=nxt, note=notes_map.get(nxt, "")
                )
                messages.success(request, f"Status updated to: {emg.get_status_display()}")
    return redirect("emergency:detail", pk=pk)
