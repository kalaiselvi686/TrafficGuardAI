from django.urls import path
from . import views

app_name = "emergency"

urlpatterns = [
    path("", views.emergency_hub_view, name="hub"),
    path("<int:pk>/", views.emergency_detail_view, name="detail"),
    path("<int:pk>/status/", views.advance_emergency_status_view, name="update_status"),
]
