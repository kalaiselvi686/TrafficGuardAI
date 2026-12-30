from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import ReserveSlotForm
from .models import ParkingLot, ParkingReservation, ParkingSlot


@login_required
def parking_overview_view(request):
    lots = list(ParkingLot.objects.filter(is_active=True).prefetch_related("slots"))
    selected_lot_id = request.GET.get("lot")
    status_filter = request.GET.get("status", "")
    type_filter = request.GET.get("type", "")

    slots_qs = ParkingSlot.objects.select_related("lot").all()
    if selected_lot_id and selected_lot_id.isdigit():
        slots_qs = slots_qs.filter(lot_id=int(selected_lot_id))
    if status_filter in ("available", "reserved", "maintenance"):
        slots_qs = slots_qs.filter(status=status_filter)
    if type_filter in ("standard", "ev", "bike", "accessible"):
        slots_qs = slots_qs.filter(slot_type=type_filter)

    total_slots = ParkingSlot.objects.count()
    available_slots = ParkingSlot.objects.filter(status="available").count()
    reserved_slots = ParkingSlot.objects.filter(status="reserved").count()
    maintenance_slots = ParkingSlot.objects.filter(status="maintenance").count()

    my_reservations = ParkingReservation.objects.select_related("slot", "slot__lot").filter(
        user=request.user
    )[:12]
    active_all = ParkingReservation.objects.select_related("slot", "slot__lot", "user").filter(
        is_active=True
    )[:20]

    reserve_form = ReserveSlotForm()

    return render(
        request,
        "parking/overview.html",
        {
            "active_nav": "parking",
            "lots": lots,
            "slots": slots_qs[:80],
            "selected_lot_id": selected_lot_id or "",
            "status_filter": status_filter,
            "type_filter": type_filter,
            "total_slots": total_slots,
            "available_slots": available_slots,
            "reserved_slots": reserved_slots,
            "maintenance_slots": maintenance_slots,
            "my_reservations": my_reservations,
            "active_all": active_all,
            "reserve_form": reserve_form,
        },
    )


@login_required
def reserve_slot_view(request, slot_id):
    if request.method != "POST":
        return redirect("parking:overview")

    form = ReserveSlotForm(request.POST)
    if not form.is_valid():
        for errs in form.errors.values():
            messages.error(request, errs[0])
        return redirect("parking:overview")

    vehicle_number = form.cleaned_data["vehicle_number"]
    expected_hours = form.cleaned_data["expected_hours"]

    with transaction.atomic():
        slot = get_object_or_404(ParkingSlot.objects.select_for_update().select_related("lot"), pk=slot_id)
        if slot.status != "available":
            messages.error(request, f"Slot {slot.slot_code} is no longer available ({slot.get_status_display()}).")
            return redirect("parking:overview")

        fee = (slot.lot.hourly_rate * Decimal(expected_hours)).quantize(Decimal("0.01"))
        slot.status = "reserved"
        slot.save(update_fields=["status"])

        ParkingReservation.objects.create(
            slot=slot,
            user=request.user,
            vehicle_number=vehicle_number,
            expected_hours=expected_hours,
            estimated_fee=fee,
            is_active=True,
        )

    messages.success(
        request,
        f"Reserved slot {slot.slot_code} at {slot.lot.name} for {vehicle_number} "
        f"({expected_hours}h, est. ₹{fee}).",
    )
    return redirect("parking:overview")


@login_required
def release_reservation_view(request, reservation_id):
    if request.method != "POST":
        return redirect("parking:overview")

    with transaction.atomic():
        reservation = get_object_or_404(
            ParkingReservation.objects.select_for_update().select_related("slot", "slot__lot"),
            pk=reservation_id,
        )
        # Only owner or staff/operator can release a reservation
        is_privileged = request.user.is_staff or (
            hasattr(request.user, "profile") and request.user.profile.role in ("operator", "admin")
        )
        if reservation.user != request.user and not is_privileged:
            messages.error(request, "You do not have permission to release another user's reservation.")
            return redirect("parking:overview")

        if not reservation.is_active:
            messages.info(request, "This reservation was already released.")
            return redirect("parking:overview")

        reservation.is_active = False
        reservation.released_at = timezone.now()
        reservation.save(update_fields=["is_active", "released_at"])

        slot = reservation.slot
        slot.status = "available"
        slot.save(update_fields=["status"])

    messages.success(request, f"Slot {reservation.slot.slot_code} has been released and is now available.")
    return redirect("parking:overview")
