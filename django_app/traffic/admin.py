from django.contrib import admin
from .models import (
    RoadDamageReport,
    SignalRecommendationLog,
    TrafficPrediction,
    TrafficRecord,
    VehicleDetectionJob,
)


@admin.register(TrafficRecord)
class TrafficRecordAdmin(admin.ModelAdmin):
    list_display = ("location_name", "junction_type", "vehicle_count", "avg_speed_kmh", "congestion_level", "recorded_at")
    list_filter = ("congestion_level", "junction_type", "weather")
    search_fields = ("location_name",)


@admin.register(TrafficPrediction)
class TrafficPredictionAdmin(admin.ModelAdmin):
    list_display = ("junction_type", "hour", "vehicle_count", "weather", "predicted_level", "confidence", "created_at")
    list_filter = ("predicted_level", "junction_type", "weather")


@admin.register(VehicleDetectionJob)
class VehicleDetectionJobAdmin(admin.ModelAdmin):
    list_display = ("location_label", "media_type", "total_vehicles", "estimated_density", "is_demo", "backend_used", "created_at")
    list_filter = ("media_type", "is_demo", "estimated_density")


@admin.register(RoadDamageReport)
class RoadDamageReportAdmin(admin.ModelAdmin):
    list_display = ("location_name", "overall_severity", "damage_count", "is_demo", "status", "created_at")
    list_filter = ("overall_severity", "status", "is_demo")
    search_fields = ("location_name",)


@admin.register(SignalRecommendationLog)
class SignalRecommendationLogAdmin(admin.ModelAdmin):
    list_display = ("junction_name", "congestion_level", "total_cycle_sec", "emergency_active", "emergency_direction", "created_at")
    list_filter = ("congestion_level", "emergency_active")
