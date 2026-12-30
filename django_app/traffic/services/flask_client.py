"""HTTP REST client for communicating with the independent Flask AI microservice.

IMPORTANT: Django never imports Flask application code directly. All AI/ML
operations flow strictly through HTTP REST APIs configured via FLASK_AI_BASE_URL.
"""
import logging
from typing import Any

import requests
from django.conf import settings

logger = logging.getLogger(__name__)


class FlaskAIServiceError(Exception):
    """Raised when the Flask AI microservice is unreachable or returns an error."""

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


class FlaskAIClient:
    """Thin, validated HTTP client wrapping all Flask AI REST endpoints."""

    def __init__(self, base_url: str | None = None, timeout: float | None = None):
        self.base_url = (base_url or settings.FLASK_AI_BASE_URL).rstrip("/")
        self.timeout = timeout if timeout is not None else settings.FLASK_AI_TIMEOUT

    def _parse_envelope(self, response: requests.Response) -> dict[str, Any]:
        try:
            payload = response.json()
        except ValueError as exc:
            raise FlaskAIServiceError(
                f"Flask AI service returned invalid JSON (HTTP {response.status_code}).",
                status_code=response.status_code,
            ) from exc

        if not isinstance(payload, dict) or "success" not in payload:
            raise FlaskAIServiceError(
                "Flask AI service returned an unexpected response schema.",
                status_code=response.status_code,
            )

        if not response.ok or not payload.get("success"):
            raise FlaskAIServiceError(
                payload.get("message") or f"Flask AI service error (HTTP {response.status_code}).",
                status_code=response.status_code,
            )

        return payload.get("data") or {}

    def _request(self, method: str, endpoint: str, timeout: float | None = None, **kwargs) -> dict[str, Any]:
        url = f"{self.base_url}{endpoint}"
        req_timeout = timeout if timeout is not None else self.timeout
        try:
            resp = requests.request(method, url, timeout=req_timeout, **kwargs)
        except requests.exceptions.ConnectTimeout as exc:
            raise FlaskAIServiceError(
                f"Connection to Flask AI microservice timed out ({self.base_url}). Ensure it is running."
            ) from exc
        except requests.exceptions.ReadTimeout as exc:
            raise FlaskAIServiceError(
                "Flask AI microservice took too long to process the request."
            ) from exc
        except requests.exceptions.ConnectionError as exc:
            raise FlaskAIServiceError(
                f"Cannot reach Flask AI microservice at {self.base_url}. Start the Flask server first."
            ) from exc
        except requests.exceptions.RequestException as exc:
            raise FlaskAIServiceError(f"HTTP communication error: {exc}") from exc

        return self._parse_envelope(resp)

    def check_health(self) -> dict[str, Any]:
        return self._request("GET", "/api/health", timeout=3.0)

    def get_traffic_metrics(self) -> dict[str, Any]:
        return self._request("GET", "/api/traffic/metrics", timeout=6.0)

    def predict_traffic(self, payload: dict[str, Any]) -> dict[str, Any]:
        data = self._request("POST", "/api/traffic/predict", json=payload)
        if "prediction" not in data or "probabilities" not in data:
            raise FlaskAIServiceError("Prediction response missing required fields.")
        return data

    def detect_vehicles(self, file_obj, filename: str, content_type: str = "application/octet-stream") -> dict[str, Any]:
        files = {"file": (filename, file_obj, content_type)}
        data = self._request("POST", "/api/vehicles/detect", files=files, timeout=max(self.timeout, 30.0))
        if "counts" not in data or "total_vehicles" not in data:
            raise FlaskAIServiceError("Vehicle detection response missing count fields.")
        return data

    def detect_road_damage(self, file_obj, filename: str, content_type: str = "image/jpeg") -> dict[str, Any]:
        files = {"file": (filename, file_obj, content_type)}
        data = self._request("POST", "/api/damage/detect", files=files, timeout=max(self.timeout, 25.0))
        if "overall_severity" not in data or "findings" not in data:
            raise FlaskAIServiceError("Road damage response missing severity fields.")
        return data

    def recommend_signals(self, payload: dict[str, Any]) -> dict[str, Any]:
        data = self._request("POST", "/api/signals/recommend", json=payload)
        if "phases" not in data or "recommended_greens" not in data:
            raise FlaskAIServiceError("Signal recommendation response missing timing fields.")
        return data

    def recommend_emergency_route(self, payload: dict[str, Any]) -> dict[str, Any]:
        data = self._request("POST", "/api/emergency/route", json=payload, timeout=12.0)
        if "coordinates" not in data or "distance_km" not in data:
            raise FlaskAIServiceError("Emergency route response missing geometry fields.")
        return data
