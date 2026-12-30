from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from .models import EmergencyRequest, Hospital

User = get_user_model()


class EmergencyAssistanceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("emt", "e@example.com", "Pass@12345")
        self.hospital = Hospital.objects.create(
            name="City General", address="Center Rd", latitude=12.96, longitude=77.59
        )

    @patch("emergency.views.FlaskAIClient.recommend_emergency_route")
    def test_create_emergency_and_advance_status(self, mock_route):
        mock_route.return_value = {
            "distance_km": 4.2,
            "eta_minutes": 7.5,
            "route_source": "simulated_fallback",
            "coordinates": [[12.97, 77.60], [12.96, 77.59]],
            "steps": ["Depart origin", "Arrive at City General"],
            "signal_corridor_advice": "Green wave active.",
            "disclaimer": "Simulated route.",
        }
        self.client.force_login(self.user)
        resp = self.client.post(
            reverse("emergency:hub"),
            {
                "requester_name": "Ravi",
                "incident_type": "Road Collision",
                "severity": "Critical",
                "traffic_level": "High",
                "origin_label": "MG Road",
                "origin_lat": 12.97,
                "origin_lon": 77.60,
                "hospital": self.hospital.id,
            },
        )
        emg = EmergencyRequest.objects.get(requester_name="Ravi")
        self.assertRedirects(resp, reverse("emergency:detail", args=[emg.pk]))
        self.assertEqual(emg.status, "dispatched")
        self.assertEqual(emg.distance_km, 4.2)
        self.assertEqual(emg.logs.count(), 1)

        # Advance status twice: dispatched -> en_route -> priority_corridor
        self.client.post(reverse("emergency:update_status", args=[emg.pk]), {"action": "advance"})
        self.client.post(reverse("emergency:update_status", args=[emg.pk]), {"action": "advance"})
        emg.refresh_from_db()
        self.assertEqual(emg.status, "priority_corridor")
        self.assertEqual(emg.logs.count(), 3)
