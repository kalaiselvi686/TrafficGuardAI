from django.contrib import admin
from .models import EmergencyRequest, EmergencyStatusLog, Hospital


class EmergencyStatusLogInline(admin.TabularInline):
    model = EmergencyStatusLog
    extra = 0
    readonly_fields = ("status", "note", "created_at")


@admin.register(Hospital)
class HospitalAdmin(admin.ModelAdmin):
    list_display = ("name", "address", "emergency_phone", "capacity_status", "latitude", "longitude")
    list_filter = ("capacity_status",)
    search_fields = ("name", "address")


@admin.register(EmergencyRequest)
class EmergencyRequestAdmin(admin.ModelAdmin):
    list_display = ("id", "requester_name", "severity", "hospital", "status", "distance_km", "eta_minutes", "route_source", "created_at")
    list_filter = ("status", "severity", "traffic_level", "route_source")
    search_fields = ("requester_name", "origin_label", "hospital__name")
    inlines = [EmergencyStatusLogInline]
