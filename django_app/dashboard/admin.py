from django.contrib import admin
from .models import AccidentHotspot


@admin.register(AccidentHotspot)
class AccidentHotspotAdmin(admin.ModelAdmin):
    list_display = ("name", "risk_level", "reported_incidents", "latitude", "longitude", "is_sample_data")
    list_filter = ("risk_level", "is_sample_data")
    search_fields = ("name", "description")
