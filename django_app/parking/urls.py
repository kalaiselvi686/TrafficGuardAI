from django.urls import path
from . import views

app_name = "parking"

urlpatterns = [
    path("", views.parking_overview_view, name="overview"),
    path("slots/<int:slot_id>/reserve/", views.reserve_slot_view, name="reserve"),
    path("reservations/<int:reservation_id>/release/", views.release_reservation_view, name="release"),
]
