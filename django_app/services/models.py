from django.db import models


class ServiceLocation(models.Model):
    CATEGORY_CHOICES = [
        ("hospital", "Hospital / Clinic"),
        ("fuel", "Petrol / Fuel Station"),
        ("ev_charging", "EV Charging Station"),
        ("parking", "Parking Facility"),
        ("roadside", "Roadside Assistance"),
    ]

    name = models.CharField(max_length=140)
    category = models.CharField(max_length=25, choices=CATEGORY_CHOICES)
    address = models.CharField(max_length=220, blank=True)
    phone = models.CharField(max_length=30, blank=True)
    latitude = models.FloatField()
    longitude = models.FloatField()
    open_24_7 = models.BooleanField(default=True)
    is_sample_data = models.BooleanField(default=True)

    class Meta:
        ordering = ["category", "name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.get_category_display()})"
