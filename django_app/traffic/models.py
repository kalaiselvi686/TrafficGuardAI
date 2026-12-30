from django.conf import settings
from django.db import models


class TrafficRecord(models.Model):
    CONGESTION_CHOICES = [
        ("Low", "Low"),
        ("Medium", "Medium"),
        ("High", "High"),
    ]
    JUNCTION_CHOICES = [
        ("Highway", "Highway"),
        ("Arterial", "Arterial"),
        ("Downtown", "Downtown"),
        ("Residential", "Residential"),
    ]

    location_name = models.CharField(max_length=120)
    junction_type = models.CharField(max_length=30, choices=JUNCTION_CHOICES, default="Arterial")
    latitude = models.FloatField(default=12.9716)
    longitude = models.FloatField(default=77.5946)
    vehicle_count = models.PositiveIntegerField()
    avg_speed_kmh = models.FloatField()
    congestion_level = models.CharField(max_length=12, choices=CONGESTION_CHOICES)
    weather = models.CharField(max_length=20, default="Clear")
    notes = models.TextField(blank=True)
    is_simulated_seed = models.BooleanField(default=False)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-recorded_at"]

    def __str__(self) -> str:
        return f"{self.location_name} — {self.congestion_level} ({self.vehicle_count} veh)"


class TrafficPrediction(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    hour = models.PositiveSmallIntegerField()
    day_type = models.CharField(max_length=20)
    weather = models.CharField(max_length=20)
    junction_type = models.CharField(max_length=30)
    vehicle_count = models.PositiveIntegerField()
    avg_speed_kmh = models.FloatField()
    temperature_c = models.FloatField()
    visibility_km = models.FloatField()
    road_incident = models.BooleanField(default=False)
    public_event = models.BooleanField(default=False)
    signal_green_sec = models.PositiveSmallIntegerField(default=45)

    predicted_level = models.CharField(max_length=15)
    confidence = models.FloatField()
    prob_low = models.FloatField(default=0.0)
    prob_medium = models.FloatField(default=0.0)
    prob_high = models.FloatField(default=0.0)
    advisory = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.junction_type} H{self.hour} -> {self.predicted_level} ({self.confidence:.0%})"


class VehicleDetectionJob(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    location_label = models.CharField(max_length=120, default="City Junction Camera")
    media_type = models.CharField(max_length=12, default="image")
    uploaded_file = models.FileField(upload_to="uploads/vehicles/")
    annotated_image = models.ImageField(upload_to="results/", blank=True, null=True)
    cars_count = models.PositiveIntegerField(default=0)
    bikes_count = models.PositiveIntegerField(default=0)
    buses_count = models.PositiveIntegerField(default=0)
    trucks_count = models.PositiveIntegerField(default=0)
    total_vehicles = models.PositiveIntegerField(default=0)
    estimated_density = models.CharField(max_length=15, default="Low")
    is_demo = models.BooleanField(default=True)
    backend_used = models.CharField(max_length=60, default="demo_fallback")
    notice = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        mode = "DEMO" if self.is_demo else "AI"
        return f"[{mode}] {self.location_label} — {self.total_vehicles} vehicles"


class RoadDamageReport(models.Model):
    SEVERITY_CHOICES = [
        ("None Detected", "None Detected"),
        ("Minor", "Minor"),
        ("Moderate", "Moderate"),
        ("Severe", "Severe"),
    ]
    STATUS_CHOICES = [
        ("open", "Open"),
        ("scheduled", "Repair Scheduled"),
        ("resolved", "Resolved"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    location_name = models.CharField(max_length=140)
    latitude = models.FloatField(default=12.9716)
    longitude = models.FloatField(default=77.5946)
    uploaded_image = models.ImageField(upload_to="uploads/damage/")
    annotated_image = models.ImageField(upload_to="results/", blank=True, null=True)
    damage_count = models.PositiveIntegerField(default=0)
    overall_severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES, default="Minor")
    estimated_area_percent = models.FloatField(default=0.0)
    recommendation = models.TextField(blank=True)
    findings_json = models.JSONField(default=list, blank=True)
    is_demo = models.BooleanField(default=True)
    backend_used = models.CharField(max_length=60, default="demo_fallback")
    notice = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="open")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.location_name} — {self.overall_severity} ({self.damage_count} areas)"


class SignalRecommendationLog(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    junction_name = models.CharField(max_length=120, default="MG Road Intersection")
    north_count = models.PositiveIntegerField(default=20)
    south_count = models.PositiveIntegerField(default=20)
    east_count = models.PositiveIntegerField(default=20)
    west_count = models.PositiveIntegerField(default=20)
    weather = models.CharField(max_length=20, default="Clear")
    time_of_day = models.CharField(max_length=20, default="Day")
    emergency_active = models.BooleanField(default=False)
    emergency_direction = models.CharField(max_length=15, blank=True)
    congestion_level = models.CharField(max_length=15, default="Medium")
    total_cycle_sec = models.PositiveIntegerField(default=120)
    response_json = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        em = f" [EMERG: {self.emergency_direction}]" if self.emergency_active else ""
        return f"{self.junction_name} ({self.total_cycle_sec}s cycle){em}"
