"""Pytest suite for the TrafficGuard AI Flask microservice."""
import io
import sys
from pathlib import Path
from PIL import Image
import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from app import create_app
from config import TestingConfig


@pytest.fixture
def client():
    app = create_app(TestingConfig)
    with app.test_client() as test_client:
        yield test_client


def _make_sample_image_bytes(color=(70, 75, 80), size=(400, 300)) -> io.BytesIO:
    img = Image.new("RGB", size, color=color)
    # Paint a dark rectangle in lower half to give contour detectors something to see
    from PIL import ImageDraw
    draw = ImageDraw.Draw(img)
    draw.ellipse([140, 170, 260, 250], fill=(20, 20, 22))
    draw.rectangle([40, 140, 110, 210], fill=(220, 220, 225))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    buf.seek(0)
    return buf


def test_root_index(client):
    resp = client.get("/")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["success"] is True
    assert "endpoints" in body["data"]


def test_health_endpoint(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["success"] is True
    assert body["data"]["service"] == "trafficguard-flask-ai"
    assert "models" in body["data"]
    assert body["data"]["models"]["traffic_rf_model_loaded"] is True


def test_traffic_metrics_endpoint(client):
    resp = client.get("/api/traffic/metrics")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["success"] is True
    assert body["data"]["accuracy"] > 0.7
    assert body["data"]["is_synthetic_data"] is True
    assert len(body["data"]["confusion_matrix"]) == 3


def test_traffic_predict_high_congestion(client):
    payload = {
        "hour": 18,
        "day_type": "Weekday",
        "weather": "Rain",
        "junction_type": "Downtown",
        "vehicle_count": 150,
        "avg_speed_kmh": 14.5,
        "temperature_c": 26.0,
        "visibility_km": 4.2,
        "road_incident": 1,
        "public_event": 1,
        "signal_green_sec": 30,
    }
    resp = client.post("/api/traffic/predict", json=payload)
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["success"] is True
    assert body["data"]["prediction"] in ("Low", "Medium", "High")
    assert body["data"]["prediction"] == "High"
    assert abs(sum(body["data"]["probabilities"].values()) - 1.0) < 0.02


def test_traffic_predict_low_congestion(client):
    payload = {
        "hour": 2,
        "day_type": "Weekend",
        "weather": "Clear",
        "junction_type": "Residential",
        "vehicle_count": 10,
        "avg_speed_kmh": 55.0,
        "temperature_c": 22.0,
        "visibility_km": 11.0,
        "road_incident": 0,
        "public_event": 0,
        "signal_green_sec": 55,
    }
    resp = client.post("/api/traffic/predict", json=payload)
    assert resp.status_code == 200
    assert resp.get_json()["data"]["prediction"] == "Low"


def test_traffic_predict_validation_error(client):
    resp = client.post("/api/traffic/predict", json={"hour": 99})
    assert resp.status_code == 400
    assert resp.get_json()["success"] is False


def test_vehicle_detect_image_and_extension_validation(client):
    # Invalid extension
    bad = client.post(
        "/api/vehicles/detect",
        data={"file": (io.BytesIO(b"hello"), "notes.txt")},
        content_type="multipart/form-data",
    )
    assert bad.status_code == 415

    # Valid JPEG image
    img_buf = _make_sample_image_bytes()
    resp = client.post(
        "/api/vehicles/detect",
        data={"file": (img_buf, "traffic_test.jpg")},
        content_type="multipart/form-data",
    )
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["success"] is True
    assert set(body["data"]["counts"].keys()) == {"car", "bike", "bus", "truck"}
    assert body["data"]["annotated_image_b64"]
    assert isinstance(body["data"]["is_demo"], bool)


def test_road_damage_detect_image(client):
    img_buf = _make_sample_image_bytes()
    resp = client.post(
        "/api/damage/detect",
        data={"file": (img_buf, "pothole_sample.jpg")},
        content_type="multipart/form-data",
    )
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["success"] is True
    assert "overall_severity" in body["data"]
    assert "annotated_image_b64" in body["data"]
    assert "notice" in body["data"]


def test_signal_recommendations_with_emergency(client):
    payload = {
        "north_count": 55,
        "south_count": 20,
        "east_count": 12,
        "west_count": 30,
        "weather": "Rain",
        "time_of_day": "Peak",
        "emergency_active": True,
        "emergency_direction": "East",
    }
    resp = client.post("/api/signals/recommend", json=payload)
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["success"] is True
    assert body["data"]["phase_order"][0] == "East"
    assert body["data"]["emergency_recommendation"]["override_active"] is True


def test_signal_recommendations_validation(client):
    resp = client.post(
        "/api/signals/recommend",
        json={"north_count": 10, "south_count": 10, "east_count": 10, "west_count": 10, "emergency_active": True},
    )
    assert resp.status_code == 400


def test_emergency_route_endpoint(client, monkeypatch):
    # Force fallback path inside test so it is fast & deterministic offline
    import ml.route_recommender as rr

    def fake_get(*args, **kwargs):
        raise RuntimeError("offline in test")

    monkeypatch.setattr(rr.requests, "get", fake_get)

    payload = {
        "origin_lat": 12.9716,
        "origin_lon": 77.5946,
        "dest_lat": 12.9352,
        "dest_lon": 77.6245,
        "severity": "Critical",
        "traffic_level": "High",
    }
    resp = client.post("/api/emergency/route", json=payload)
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["success"] is True
    assert body["data"]["distance_km"] > 0
    assert body["data"]["eta_minutes"] > 0
    assert len(body["data"]["coordinates"]) >= 2
    assert body["data"]["route_source"] == "simulated_fallback"


def test_404_handler(client):
    resp = client.get("/api/nonexistent")
    assert resp.status_code == 404
    assert resp.get_json()["success"] is False
