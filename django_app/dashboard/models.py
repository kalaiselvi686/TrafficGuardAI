from django.db import models


class AccidentHotspot(models.Model):
    RISK_CHOICES = [
        ("Low", "Low"),
        ("Medium", "Medium"),
        ("High", "High"),
        ("Critical", "Critical"),
    ]

    name = models.CharField(max_length=140)
    description = models.TextField(blank=True)
    latitude = models.FloatField()
    longitude = models.FloatField()
    risk_level = models.CharField(max_length=15, choices=RISK_CHOICES, default="Medium")
    reported_incidents = models.PositiveIntegerField(default=1)
    is_sample_data = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-reported_incidents", "name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.risk_level})"
