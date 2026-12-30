from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from .models import ParkingLot, ParkingReservation, ParkingSlot

User = get_user_model()


class SmartParkingTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("parker", "p@example.com", "Pass@12345")
        self.other = User.objects.create_user("other", "o@example.com", "Pass@12345")
        self.lot = ParkingLot.objects.create(
            name="Test Lot", address="Main St", hourly_rate=Decimal("50.00")
        )
        self.slot = ParkingSlot.objects.create(lot=self.lot, slot_code="T-01", status="available")

    def test_reserve_and_release_slot(self):
        self.client.force_login(self.user)
        resp = self.client.post(
            reverse("parking:reserve", args=[self.slot.id]),
            {"vehicle_number": "KA-01-XY-9999", "expected_hours": 3},
        )
        self.assertRedirects(resp, reverse("parking:overview"))
        self.slot.refresh_from_db()
        self.assertEqual(self.slot.status, "reserved")
        res = ParkingReservation.objects.get(slot=self.slot)
        self.assertTrue(res.is_active)
        self.assertEqual(res.estimated_fee, Decimal("150.00"))

        # Another user cannot reserve already-reserved slot
        self.client.force_login(self.other)
        self.client.post(
            reverse("parking:reserve", args=[self.slot.id]),
            {"vehicle_number": "KA-02-ZZ-1111", "expected_hours": 1},
        )
        self.assertEqual(ParkingReservation.objects.filter(slot=self.slot, is_active=True).count(), 1)

        # Another non-staff user cannot release someone else's reservation
        self.client.post(reverse("parking:release", args=[res.id]))
        res.refresh_from_db()
        self.assertTrue(res.is_active)

        # Owner releases slot cleanly
        self.client.force_login(self.user)
        self.client.post(reverse("parking:release", args=[res.id]))
        res.refresh_from_db()
        self.slot.refresh_from_db()
        self.assertFalse(res.is_active)
        self.assertEqual(self.slot.status, "available")
