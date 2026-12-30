"""Configuration for the independent TrafficGuard AI Flask Microservice."""
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "trafficguard-flask-dev-key-change-in-prod")
    DEBUG = os.getenv("FLASK_DEBUG", "False").lower() in ("true", "1", "yes")
    PORT = int(os.getenv("FLASK_PORT", "5000"))

    MAX_CONTENT_LENGTH = int(os.getenv("MAX_CONTENT_LENGTH_MB", "25")) * 1024 * 1024

    ALLOWED_ORIGINS = [
        origin.strip()
        for origin in os.getenv(
            "ALLOWED_ORIGINS",
            "http://127.0.0.1:8000,http://localhost:8000",
        ).split(",")
        if origin.strip()
    ]

    MODELS_DIR = BASE_DIR / "models"
    DATA_DIR = BASE_DIR / "data"
    TEMP_DIR = BASE_DIR / "temp_uploads"

    TRAFFIC_MODEL_PATH = MODELS_DIR / "traffic_rf_model.joblib"
    TRAFFIC_ENCODERS_PATH = MODELS_DIR / "traffic_encoders.joblib"
    TRAFFIC_METRICS_PATH = MODELS_DIR / "traffic_metrics.json"

    VEHICLE_PROTOTXT_PATH = MODELS_DIR / os.getenv(
        "VEHICLE_MODEL_PROTOTXT", "MobileNetSSD_deploy.prototxt"
    )
    VEHICLE_CAFFEMODEL_PATH = MODELS_DIR / os.getenv(
        "VEHICLE_MODEL_CAFFEMODEL", "MobileNetSSD_deploy.caffemodel"
    )
    VEHICLE_YOLO_PATH = MODELS_DIR / os.getenv("VEHICLE_YOLO_MODEL", "yolov8n.pt")
    ROAD_DAMAGE_MODEL_PATH = MODELS_DIR / os.getenv(
        "ROAD_DAMAGE_MODEL", "road_damage_best.onnx"
    )

    OSRM_BASE_URL = os.getenv("OSRM_BASE_URL", "https://router.project-osrm.org").rstrip("/")
    OSRM_TIMEOUT = float(os.getenv("OSRM_TIMEOUT", "6"))

    ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "bmp"}
    ALLOWED_VIDEO_EXTENSIONS = {"mp4", "avi", "mov", "mkv", "webm"}


class TestingConfig(Config):
    TESTING = True
    DEBUG = False
