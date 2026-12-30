from decimal import Decimal
from django.conf import settings
from django.db import models
from django.utils import timezone


class ParkingLot(models.Model):
    name = models.CharField(max_length=120)
    address = models.CharField(max_length=220)
    latitude = models.FloatField(default=12.9716)
    longitude = models.FloatField(default=77.5946)
    hourly_rate = models.DecimalField(max_digits=7, decimal_places=2, default=Decimal("40.00"))
    has_ev_charging = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return self.name

    @property
    def total_spaces(self) -> int:
        return self.slots.count()

    @property
    def available_spaces(self) -> int:
        return self.slots.filter(status="available").count()

    @property
    def reserved_spaces(self) -> int:
        return self.slots.filter(status="reserved").count()

    @property
    def occupancy_percent(self) -> int:
        total = self.total_spaces
        if total == 0:
            return 0
        return int(round(((total - self.available_spaces) / total) * 100))


class ParkingSlot(models.Model):
    SLOT_TYPES = [
        ("standard", "Standard Car"),
        ("ev", "EV Charging"),
        ("bike", "Two-Wheeler"),
        ("accessible", "Accessible"),
    ]
    STATUS_CHOICES = [
        ("available", "Available"),
        ("reserved", "Reserved"),
        ("maintenance", "Maintenance"),
    ]

    lot = models.ForeignKey(ParkingLot, on_delete=models.CASCADE, related_name="slots")
    slot_code = models.CharField(max_length=20)
    floor = models.CharField(max_length=20, default="G")
    slot_type = models.CharField(max_length=20, choices=SLOT_TYPES, default="standard")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="available")

    class Meta:
        unique_together = ("lot", "slot_code")
        ordering = ["lot", "floor", "slot_code"]

    def __str__(self) -> str:
        return f"{self.lot.name} - {self.slot_code} ({self.status})"


class ParkingReservation(models.Model):
    slot = models.ForeignKey(ParkingSlot, on_delete=models.CASCADE, related_name="reservations")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="parking_reservations"
    )
    vehicle_number = models.CharField(max_length=24)
    expected_hours = models.PositiveSmallIntegerField(default=2)
    estimated_fee = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal("0.00"))
    reserved_at = models.DateTimeField(default=timezone.now)
    released_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-reserved_at"]

    def __str__(self) -> str:
        state = "Active" if self.is_active else "Released"
        return f"{self.slot.slot_code} | {self.vehicle_number} ({state})"
