from django.urls import path
from . import views

app_name = "services"

urlpatterns = [
    path("", views.nearby_services_view, name="nearby"),
    path("api/local/", views.local_services_api, name="local_api"),
]
