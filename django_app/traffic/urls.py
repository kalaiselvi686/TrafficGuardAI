from django.urls import path
from . import views

app_name = "traffic"

urlpatterns = [
    path("prediction/", views.traffic_prediction_view, name="prediction"),
    path("vehicles/", views.vehicle_detection_view, name="vehicle_detection"),
    path("damage/", views.road_damage_view, name="road_damage"),
    path("damage/<int:pk>/status/", views.update_damage_status_view, name="damage_status"),
    path("signals/", views.smart_signals_view, name="smart_signals"),
    path("records/", views.traffic_records_view, name="records"),
]
