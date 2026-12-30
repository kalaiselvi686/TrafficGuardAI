from django.conf import settings
from django.db import models


class Hospital(models.Model):
    CAPACITY_CHOICES = [
        ("Available", "ER Beds Available"),
        ("Limited", "Limited Capacity"),
        ("Critical", "Near Full"),
    ]

    name = models.CharField(max_length=140)
    address = models.CharField(max_length=220)
    latitude = models.FloatField()
    longitude = models.FloatField()
    emergency_phone = models.CharField(max_length=25, default="108")
    capacity_status = models.CharField(max_length=20, choices=CAPACITY_CHOICES, default="Available")

    def __str__(self) -> str:
        return self.name


class EmergencyRequest(models.Model):
    SEVERITY_CHOICES = [
        ("Low", "Low"),
        ("Medium", "Medium"),
        ("High", "High"),
        ("Critical", "Critical"),
    ]
    TRAFFIC_CHOICES = [
        ("Low", "Low"),
        ("Medium", "Medium"),
        ("High", "High"),
    ]
    STATUS_CHOICES = [
        ("dispatched", "Ambulance Dispatched"),
        ("en_route", "En Route to Hospital"),
        ("priority_corridor", "Green Corridor Priority Active"),
        ("arrived", "Arrived at Hospital"),
        ("completed", "Completed"),
        ("cancelled", "Cancelled"),
    ]
    STATUS_FLOW = ["dispatched", "en_route", "priority_corridor", "arrived", "completed"]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    requester_name = models.CharField(max_length=100)
    incident_type = models.CharField(max_length=100, default="Road Accident / Medical")
    severity = models.CharField(max_length=15, choices=SEVERITY_CHOICES, default="High")
    traffic_level = models.CharField(max_length=15, choices=TRAFFIC_CHOICES, default="Medium")
    origin_label = models.CharField(max_length=140, default="Selected Map Location")
    origin_lat = models.FloatField()
    origin_lon = models.FloatField()
    hospital = models.ForeignKey(Hospital, on_delete=models.PROTECT, related_name="emergency_requests")

    status = models.CharField(max_length=24, choices=STATUS_CHOICES, default="dispatched")
    distance_km = models.FloatField(default=0.0)
    eta_minutes = models.FloatField(default=0.0)
    route_source = models.CharField(max_length=40, default="simulated_fallback")
    route_coords_json = models.JSONField(default=list, blank=True)
    steps_json = models.JSONField(default=list, blank=True)
    signal_corridor_advice = models.TextField(blank=True)
    disclaimer = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"EMG-{self.pk} | {self.severity} -> {self.hospital.name} ({self.get_status_display()})"

    @property
    def next_status(self) -> str | None:
        if self.status in self.STATUS_FLOW:
            idx = self.STATUS_FLOW.index(self.status)
            if idx + 1 < len(self.STATUS_FLOW):
                return self.STATUS_FLOW[idx + 1]
        return None


class EmergencyStatusLog(models.Model):
    request = models.ForeignKey(EmergencyRequest, on_delete=models.CASCADE, related_name="logs")
    status = models.CharField(max_length=24, choices=EmergencyRequest.STATUS_CHOICES)
    note = models.CharField(max_length=240, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"EMG-{self.request_id}: {self.status}"
