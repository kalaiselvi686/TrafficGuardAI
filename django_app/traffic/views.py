import base64
import json
import uuid
from pathlib import Path

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.files.base import ContentFile
from django.shortcuts import get_object_or_404, redirect, render

from .forms import (
    RoadDamageForm,
    SignalRecommendationForm,
    TrafficPredictionForm,
    TrafficRecordForm,
    VehicleDetectionForm,
)
from .models import (
    RoadDamageReport,
    SignalRecommendationLog,
    TrafficPrediction,
    TrafficRecord,
    VehicleDetectionJob,
)
from .services.flask_client import FlaskAIClient, FlaskAIServiceError


def _save_b64_image(b64_str: str, prefix: str) -> ContentFile:
    raw = base64.b64decode(b64_str)
    return ContentFile(raw, name=f"{prefix}_{uuid.uuid4().hex[:10]}.jpg")


@login_required
def traffic_prediction_view(request):
    client = FlaskAIClient()
    prediction_result = None
    metrics = None
    metrics_error = None

    try:
        metrics = client.get_traffic_metrics()
    except FlaskAIServiceError as exc:
        metrics_error = str(exc)

    if request.method == "POST":
        form = TrafficPredictionForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            payload = {
                "hour": cd["hour"],
                "day_type": cd["day_type"],
                "weather": cd["weather"],
                "junction_type": cd["junction_type"],
                "vehicle_count": cd["vehicle_count"],
                "avg_speed_kmh": cd["avg_speed_kmh"],
                "temperature_c": cd["temperature_c"],
                "visibility_km": cd["visibility_km"],
                "road_incident": int(cd["road_incident"]),
                "public_event": int(cd["public_event"]),
                "signal_green_sec": cd["signal_green_sec"],
            }
            try:
                prediction_result = client.predict_traffic(payload)
                probs = prediction_result["probabilities"]
                TrafficPrediction.objects.create(
                    user=request.user,
                    hour=cd["hour"],
                    day_type=cd["day_type"],
                    weather=cd["weather"],
                    junction_type=cd["junction_type"],
                    vehicle_count=cd["vehicle_count"],
                    avg_speed_kmh=cd["avg_speed_kmh"],
                    temperature_c=cd["temperature_c"],
                    visibility_km=cd["visibility_km"],
                    road_incident=cd["road_incident"],
                    public_event=cd["public_event"],
                    signal_green_sec=cd["signal_green_sec"],
                    predicted_level=prediction_result["prediction"],
                    confidence=prediction_result["confidence"],
                    prob_low=probs.get("Low", 0.0),
                    prob_medium=probs.get("Medium", 0.0),
                    prob_high=probs.get("High", 0.0),
                    advisory=prediction_result.get("advisory", ""),
                )
                messages.success(
                    request,
                    f"AI Prediction: {prediction_result['prediction']} traffic "
                    f"({prediction_result['confidence'] * 100:.1f}% confidence).",
                )
            except FlaskAIServiceError as exc:
                messages.error(request, f"Prediction failed: {exc}")
    else:
        form = TrafficPredictionForm()

    history = TrafficPrediction.objects.all()[:10]
    context = {
        "form": form,
        "result": prediction_result,
        "metrics": metrics,
        "metrics_json": json.dumps(metrics) if metrics else "null",
        "metrics_error": metrics_error,
        "history": history,
        "active_nav": "prediction",
    }
    return render(request, "traffic/prediction.html", context)


@login_required
def vehicle_detection_view(request):
    client = FlaskAIClient()
    latest_job = None

    if request.method == "POST":
        form = VehicleDetectionForm(request.POST, request.FILES)
        if form.is_valid():
            uploaded = form.cleaned_data["media_file"]
            location = form.cleaned_data["location_label"]
            ext = Path(uploaded.name).suffix.lower()
            is_video = ext in {".mp4", ".avi", ".mov", ".mkv", ".webm"}
            try:
                uploaded.seek(0)
                data = client.detect_vehicles(
                    uploaded,
                    uploaded.name,
                    getattr(uploaded, "content_type", "application/octet-stream"),
                )
                uploaded.seek(0)
                counts = data["counts"]
                job = VehicleDetectionJob(
                    user=request.user,
                    location_label=location,
                    media_type="video" if is_video else "image",
                    uploaded_file=uploaded,
                    cars_count=counts.get("car", 0),
                    bikes_count=counts.get("bike", 0),
                    buses_count=counts.get("bus", 0),
                    trucks_count=counts.get("truck", 0),
                    total_vehicles=data["total_vehicles"],
                    estimated_density=data.get("estimated_density", "Low"),
                    is_demo=data.get("is_demo", True),
                    backend_used=data.get("backend_used", "demo_fallback"),
                    notice=data.get("notice", ""),
                )
                if data.get("annotated_image_b64"):
                    job.annotated_image.save(
                        f"veh_{uuid.uuid4().hex[:10]}.jpg",
                        _save_b64_image(data["annotated_image_b64"], "veh"),
                        save=False,
                    )
                job.save()
                latest_job = job
                if job.is_demo:
                    messages.warning(
                        request,
                        "Processed in DEMONSTRATION MODE (pretrained CV weights not found).",
                    )
                else:
                    messages.success(
                        request,
                        f"Detected {job.total_vehicles} vehicles using {job.backend_used}.",
                    )
            except FlaskAIServiceError as exc:
                messages.error(request, f"Vehicle detection error: {exc}")
    else:
        form = VehicleDetectionForm()

    jobs = VehicleDetectionJob.objects.all()[:8]
    if not latest_job and jobs:
        latest_job = jobs[0]

    return render(
        request,
        "traffic/vehicle_detection.html",
        {"form": form, "latest_job": latest_job, "jobs": jobs, "active_nav": "vehicles"},
    )


@login_required
def road_damage_view(request):
    client = FlaskAIClient()
    latest_report = None

    if request.method == "POST":
        form = RoadDamageForm(request.POST, request.FILES)
        if form.is_valid():
            img = form.cleaned_data["road_image"]
            try:
                img.seek(0)
                data = client.detect_road_damage(
                    img, img.name, getattr(img, "content_type", "image/jpeg")
                )
                img.seek(0)
                report = RoadDamageReport(
                    user=request.user,
                    location_name=form.cleaned_data["location_name"],
                    latitude=form.cleaned_data["latitude"],
                    longitude=form.cleaned_data["longitude"],
                    uploaded_image=img,
                    damage_count=data.get("damage_count", 0),
                    overall_severity=data.get("overall_severity", "Minor"),
                    estimated_area_percent=data.get("estimated_area_percent", 0.0),
                    recommendation=data.get("recommendation", ""),
                    findings_json=data.get("findings", []),
                    is_demo=data.get("is_demo", True),
                    backend_used=data.get("backend_used", "demo_fallback"),
                    notice=data.get("notice", ""),
                )
                if data.get("annotated_image_b64"):
                    report.annotated_image.save(
                        f"dmg_{uuid.uuid4().hex[:10]}.jpg",
                        _save_b64_image(data["annotated_image_b64"], "dmg"),
                        save=False,
                    )
                report.save()
                latest_report = report
                if report.is_demo:
                    messages.warning(
                        request,
                        "Road damage scan completed in DEMONSTRATION ANALYSIS mode (not genuine AI).",
                    )
                else:
                    messages.success(
                        request,
                        f"Road damage scan complete: {report.overall_severity} ({report.damage_count} findings).",
                    )
            except FlaskAIServiceError as exc:
                messages.error(request, f"Road damage analysis failed: {exc}")
    else:
        form = RoadDamageForm()

    reports = RoadDamageReport.objects.all()[:10]
    if not latest_report and reports:
        latest_report = reports[0]

    return render(
        request,
        "traffic/road_damage.html",
        {"form": form, "latest_report": latest_report, "reports": reports, "active_nav": "damage"},
    )


@login_required
def update_damage_status_view(request, pk):
    if request.method == "POST":
        report = get_object_or_404(RoadDamageReport, pk=pk)
        new_status = request.POST.get("status")
        if new_status in dict(RoadDamageReport.STATUS_CHOICES):
            report.status = new_status
            report.save(update_fields=["status"])
            messages.success(request, f"Report #{report.pk} marked as {report.get_status_display()}.")
    return redirect("traffic:road_damage")


@login_required
def smart_signals_view(request):
    client = FlaskAIClient()
    latest_result = None

    if request.method == "POST":
        form = SignalRecommendationForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            payload = {
                "north_count": cd["north_count"],
                "south_count": cd["south_count"],
                "east_count": cd["east_count"],
                "west_count": cd["west_count"],
                "weather": cd["weather"],
                "time_of_day": cd["time_of_day"],
                "emergency_active": cd["emergency_active"],
                "emergency_direction": cd["emergency_direction"],
            }
            try:
                latest_result = client.recommend_signals(payload)
                SignalRecommendationLog.objects.create(
                    user=request.user,
                    junction_name=cd["junction_name"],
                    north_count=cd["north_count"],
                    south_count=cd["south_count"],
                    east_count=cd["east_count"],
                    west_count=cd["west_count"],
                    weather=cd["weather"],
                    time_of_day=cd["time_of_day"],
                    emergency_active=cd["emergency_active"],
                    emergency_direction=cd["emergency_direction"] or "",
                    congestion_level=latest_result["congestion_level"],
                    total_cycle_sec=latest_result["total_cycle_sec"],
                    response_json=latest_result,
                )
                messages.success(
                    request,
                    f"Signal plan generated for {cd['junction_name']} "
                    f"({latest_result['total_cycle_sec']}s cycle).",
                )
            except FlaskAIServiceError as exc:
                messages.error(request, f"Signal API error: {exc}")
    else:
        form = SignalRecommendationForm()

    logs = SignalRecommendationLog.objects.all()[:8]
    if not latest_result and logs:
        latest_result = logs[0].response_json

    return render(
        request,
        "traffic/smart_signals.html",
        {
            "form": form,
            "result": latest_result,
            "result_json": json.dumps(latest_result) if latest_result else "null",
            "logs": logs,
            "active_nav": "signals",
        },
    )


@login_required
def traffic_records_view(request):
    if request.method == "POST":
        form = TrafficRecordForm(request.POST)
        if form.is_valid():
            rec = form.save(commit=False)
            rec.recorded_by = request.user
            rec.save()
            messages.success(request, f"Added traffic record for {rec.location_name}.")
            return redirect("traffic:records")
    else:
        form = TrafficRecordForm()
    records = TrafficRecord.objects.all()[:40]
    return render(
        request,
        "traffic/records.html",
        {"form": form, "records": records, "active_nav": "records"},
    )
