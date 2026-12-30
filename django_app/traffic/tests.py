import io
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from PIL import Image
from .models import SignalRecommendationLog, TrafficPrediction
from .services.flask_client import FlaskAIClient, FlaskAIServiceError

User = get_user_model()


class TrafficFlaskIntegrationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("ops", "ops@example.com", "Pass@12345")

    @patch("traffic.views.FlaskAIClient.get_traffic_metrics")
    @patch("traffic.views.FlaskAIClient.predict_traffic")
    def test_prediction_saves_to_db(self, mock_pred, mock_metrics):
        mock_metrics.return_value = {"accuracy": 0.88, "total_samples": 3600, "test_samples": 720,
                                     "precision_macro": 0.88, "recall_macro": 0.88, "f1_macro": 0.88,
                                     "confusion_matrix": [[10, 1, 0], [1, 10, 1], [0, 1, 10]],
                                     "feature_importances": []}
        mock_pred.return_value = {
            "prediction": "High",
            "confidence": 0.91,
            "probabilities": {"Low": 0.02, "Medium": 0.07, "High": 0.91},
            "advisory": "Heavy congestion.",
        }
        self.client.force_login(self.user)
        resp = self.client.post(
            reverse("traffic:prediction"),
            {
                "hour": 18, "day_type": "Weekday", "weather": "Rain", "junction_type": "Downtown",
                "vehicle_count": 140, "avg_speed_kmh": 15.0, "temperature_c": 26.0,
                "visibility_km": 4.0, "signal_green_sec": 35, "road_incident": "on",
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(TrafficPrediction.objects.count(), 1)
        self.assertEqual(TrafficPrediction.objects.first().predicted_level, "High")

    @patch("traffic.views.FlaskAIClient.recommend_signals")
    def test_smart_signals_saves_log(self, mock_sig):
        mock_sig.return_value = {
            "congestion_level": "High",
            "total_vehicles": 160,
            "total_cycle_sec": 180,
            "phase_order": ["East", "North", "South", "West"],
            "phases": [],
            "recommended_greens": {"North": 40, "South": 30, "East": 70, "West": 20},
            "emergency_recommendation": {"override_active": True, "priority_direction": "East", "action": "Hold green", "cross_traffic_action": "Hold red"},
            "explanation": "Optimized.",
        }
        self.client.force_login(self.user)
        resp = self.client.post(
            reverse("traffic:smart_signals"),
            {
                "junction_name": "Main Cross",
                "north_count": 40, "south_count": 30, "east_count": 70, "west_count": 20,
                "weather": "Clear", "time_of_day": "Peak",
                "emergency_active": "on", "emergency_direction": "East",
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(SignalRecommendationLog.objects.count(), 1)

    def test_flask_client_handles_unreachable_service(self):
        client = FlaskAIClient(base_url="http://127.0.0.1:59999", timeout=0.4)
        with self.assertRaises(FlaskAIServiceError):
            client.check_health()

    def test_dashboard_and_offline_safety_pages_load(self):
        self.assertEqual(self.client.get(reverse("dashboard:home")).status_code, 200)
        self.assertEqual(self.client.get(reverse("dashboard:offline_safety")).status_code, 200)
        self.assertEqual(self.client.get(reverse("services:nearby")).status_code, 200)
        self.assertEqual(self.client.get("/sw.js").status_code, 200)

    def test_vehicle_upload_rejects_bad_extension(self):
        self.client.force_login(self.user)
        bad_file = SimpleUploadedFile("script.exe", b"mz", content_type="application/octet-stream")
        resp = self.client.post(
            reverse("traffic:vehicle_detection"),
            {"location_label": "Cam 1", "media_file": bad_file},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Unsupported file format")

    def test_google_maps_toggle_and_key_injection(self):
        # Without API key: Google Maps toggle still renders safely without leaking a fake key
        resp = self.client.get(reverse("dashboard:home"))
        self.assertContains(resp, "dashGmapBtn")
        self.assertContains(resp, "google_maps_helper.js")

        # With API key configured via settings: injected into templates
        with self.settings(GOOGLE_MAPS_API_KEY="TEST_GMAPS_KEY_123"):
            resp_dash = self.client.get(reverse("dashboard:home"))
            self.assertContains(resp_dash, "TEST_GMAPS_KEY_123")
            resp_svc = self.client.get(reverse("services:nearby"))
            self.assertContains(resp_svc, "queryGPlacesBtn")
            self.assertContains(resp_svc, "TEST_GMAPS_KEY_123")
