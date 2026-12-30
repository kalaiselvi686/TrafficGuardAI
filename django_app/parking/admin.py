from django.contrib import admin
from .models import ParkingLot, ParkingReservation, ParkingSlot


class ParkingSlotInline(admin.TabularInline):
    model = ParkingSlot
    extra = 2


@admin.register(ParkingLot)
class ParkingLotAdmin(admin.ModelAdmin):
    list_display = ("name", "address", "hourly_rate", "has_ev_charging", "total_spaces", "available_spaces", "is_active")
    inlines = [ParkingSlotInline]


@admin.register(ParkingSlot)
class ParkingSlotAdmin(admin.ModelAdmin):
    list_display = ("slot_code", "lot", "floor", "slot_type", "status")
    list_filter = ("lot", "status", "slot_type")
    search_fields = ("slot_code",)


@admin.register(ParkingReservation)
class ParkingReservationAdmin(admin.ModelAdmin):
    list_display = ("slot", "user", "vehicle_number", "expected_hours", "estimated_fee", "is_active", "reserved_at", "released_at")
    list_filter = ("is_active", "slot__lot")
    search_fields = ("vehicle_number", "user__username")
