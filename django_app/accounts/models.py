from django.conf import settings
from django.db import models


class UserProfile(models.Model):
    ROLE_CHOICES = [
        ("citizen", "Citizen / Commuter"),
        ("operator", "Traffic Operator"),
        ("admin", "System Administrator"),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile"
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="citizen")
    phone = models.CharField(max_length=20, blank=True)
    city = models.CharField(max_length=80, default="Bengaluru")
    badge_id = models.CharField(max_length=40, blank=True)
    emergency_contact = models.CharField(max_length=20, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"{self.user.username} ({self.get_role_display()})"
