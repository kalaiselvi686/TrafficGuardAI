"""Thread-safe lazy loader for ML models and computer vision backends."""
import json
import logging
import threading
from typing import Any

import joblib
import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


class ModelRegistry:
    """Safely loads and caches trained ML models and reports runtime status."""

    def __init__(self, config: Any):
        self.config = config
        self._lock = threading.Lock()
        self.traffic_model = None
        self.traffic_meta = None
        self.traffic_metrics = None
        self.traffic_load_error: str | None = None
        self._loaded = False

    def load_all(self) -> None:
        with self._lock:
            self._load_traffic_model()
            self._loaded = True

    def _load_traffic_model(self) -> None:
        model_path = self.config.TRAFFIC_MODEL_PATH
        enc_path = self.config.TRAFFIC_ENCODERS_PATH
        metrics_path = self.config.TRAFFIC_METRICS_PATH

        try:
            if not model_path.exists() or not enc_path.exists():
                self.traffic_load_error = (
                    f"Model artifacts not found at {model_path}. "
                    "Run 'python ml/train_traffic_model.py' to train the model."
                )
                self.traffic_model = None
                self.traffic_meta = None
                return

            self.traffic_model = joblib.load(model_path)
            self.traffic_meta = joblib.load(enc_path)
            if metrics_path.exists():
                with open(metrics_path, "r", encoding="utf-8") as f:
                    self.traffic_metrics = json.load(f)
            self.traffic_load_error = None
            logger.info("Loaded RandomForest traffic model successfully.")
        except Exception as exc:  # pragma: no cover
            self.traffic_load_error = f"Failed to load traffic model: {exc}"
            self.traffic_model = None
            self.traffic_meta = None
            logger.exception("Error loading traffic model")

    def ensure_loaded(self) -> None:
        if not self._loaded:
            self.load_all()

    def predict_traffic(self, payload: dict) -> dict:
        self.ensure_loaded()
        if self.traffic_model is None or self.traffic_meta is None:
            raise RuntimeError(self.traffic_load_error or "Traffic model unavailable")

        encoders = self.traffic_meta["encoders"]
        feature_columns = self.traffic_meta["feature_columns"]
        categorical_columns = self.traffic_meta["categorical_columns"]
        class_order = self.traffic_meta["class_order"]

        row = {}
        for col in feature_columns:
            val = payload[col]
            if col in categorical_columns:
                le = encoders[col]
                if val not in le.classes_:
                    raise ValueError(
                        f"Invalid value '{val}' for '{col}'. Allowed: {list(le.classes_)}"
                    )
                row[col] = int(le.transform([val])[0])
            else:
                row[col] = float(val)

        X_input = pd.DataFrame([row], columns=feature_columns)
        pred_idx = int(self.traffic_model.predict(X_input)[0])
        proba = self.traffic_model.predict_proba(X_input)[0]

        probabilities = {
            class_order[i]: round(float(proba[i]), 4)
            for i in range(len(class_order))
        }
        predicted_level = class_order[pred_idx]
        confidence = round(float(np.max(proba)), 4)

        advisories = {
            "Low": "Smooth traffic flow expected. Maintain standard signal timings and normal speed limits.",
            "Medium": "Moderate build-up anticipated. Consider extending arterial green phase by 10–15 seconds.",
            "High": "Heavy congestion predicted. Activate adaptive signal priority, divert non-essential traffic, and keep emergency lanes clear.",
        }

        return {
            "prediction": predicted_level,
            "confidence": confidence,
            "probabilities": probabilities,
            "advisory": advisories[predicted_level],
            "model_info": {
                "algorithm": "RandomForestClassifier",
                "is_synthetic_training_data": True,
            },
            "input_used": payload,
        }

    def status_summary(self) -> dict:
        self.ensure_loaded()
        try:
            import cv2  # type: ignore
            opencv_available = True
            opencv_version = cv2.__version__
        except ImportError:
            opencv_available = False
            opencv_version = None

        vehicle_caffe_ready = (
            self.config.VEHICLE_PROTOTXT_PATH.exists()
            and self.config.VEHICLE_CAFFEMODEL_PATH.exists()
            and opencv_available
        )
        vehicle_yolo_ready = self.config.VEHICLE_YOLO_PATH.exists()
        damage_onnx_ready = self.config.ROAD_DAMAGE_MODEL_PATH.exists() and opencv_available

        return {
            "traffic_rf_model_loaded": self.traffic_model is not None,
            "traffic_load_error": self.traffic_load_error,
            "opencv_available": opencv_available,
            "opencv_version": opencv_version,
            "vehicle_detection_mode": (
                "pretrained_yolo" if vehicle_yolo_ready
                else "pretrained_mobilenet_ssd" if vehicle_caffe_ready
                else "demo_fallback"
            ),
            "road_damage_mode": (
                "pretrained_onnx" if damage_onnx_ready else "demo_fallback"
            ),
        }
