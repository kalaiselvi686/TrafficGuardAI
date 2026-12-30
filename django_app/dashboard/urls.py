from django.urls import path
from . import views

app_name = "dashboard"

urlpatterns = [
    path("", views.home_view, name="home"),
    path("api/ai-health/", views.api_ai_health, name="api_ai_health"),
    path("offline-safety/", views.offline_safety_view, name="offline_safety"),
]
