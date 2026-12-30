from django.contrib import admin
from .models import ServiceLocation


@admin.register(ServiceLocation)
class ServiceLocationAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "phone", "open_24_7", "latitude", "longitude", "is_sample_data")
    list_filter = ("category", "open_24_7", "is_sample_data")
    search_fields = ("name", "address")
