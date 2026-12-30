"""Root URL configuration for TrafficGuard AI."""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from dashboard.views import manifest_json, service_worker_js

admin.site.site_header = "TrafficGuard AI Administration"
admin.site.site_title = "TrafficGuard AI Admin"
admin.site.index_title = "Smart Traffic & Road Safety Control Center"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("sw.js", service_worker_js, name="service_worker"),
    path("manifest.json", manifest_json, name="manifest_json"),
    path("", include("dashboard.urls")),
    path("accounts/", include("accounts.urls")),
    path("traffic/", include("traffic.urls")),
    path("parking/", include("parking.urls")),
    path("emergency/", include("emergency.urls")),
    path("services/", include("services.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
