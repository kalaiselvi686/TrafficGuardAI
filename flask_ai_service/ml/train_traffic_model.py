"""Preprocess traffic dataset, train a RandomForestClassifier, and save artifacts.

Usage:
    python ml/train_traffic_model.py
"""
import json
import sys
from pathlib import Path
from datetime import datetime, timezone

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from data.generate_dataset import generate_traffic_dataset

DATA_PATH = BASE_DIR / "data" / "traffic_dataset.csv"
MODELS_DIR = BASE_DIR / "models"
MODEL_PATH = MODELS_DIR / "traffic_rf_model.joblib"
ENCODERS_PATH = MODELS_DIR / "traffic_encoders.joblib"
METRICS_PATH = MODELS_DIR / "traffic_metrics.json"

CATEGORICAL_COLUMNS = ["day_type", "weather", "junction_type"]
NUMERIC_COLUMNS = [
    "hour",
    "vehicle_count",
    "avg_speed_kmh",
    "temperature_c",
    "visibility_km",
    "road_incident",
    "public_event",
    "signal_green_sec",
]
FEATURE_COLUMNS = [
    "hour",
    "day_type",
    "weather",
    "junction_type",
    "vehicle_count",
    "avg_speed_kmh",
    "temperature_c",
    "visibility_km",
    "road_incident",
    "public_event",
    "signal_green_sec",
]
TARGET_COLUMN = "congestion_level"
CLASS_ORDER = ["Low", "Medium", "High"]


def train_and_save() -> dict:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)

    if not DATA_PATH.exists():
        print("Dataset not found. Generating synthetic dataset...")
        df = generate_traffic_dataset()
    else:
        df = pd.read_csv(DATA_PATH)

    # Basic preprocessing: drop duplicates, handle missing values defensively
    df = df.drop_duplicates().copy()
    for col in NUMERIC_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="coerce")
        df[col] = df[col].fillna(df[col].median())
    for col in CATEGORICAL_COLUMNS:
        df[col] = df[col].astype(str).fillna(df[col].mode().iloc[0])

    # Fit LabelEncoders for categorical columns
    encoders: dict[str, LabelEncoder] = {}
    X = df[FEATURE_COLUMNS].copy()
    for col in CATEGORICAL_COLUMNS:
        le = LabelEncoder()
        X[col] = le.fit_transform(X[col])
        encoders[col] = le

    # Encode target with deterministic Low=0, Medium=1, High=2 mapping
    label_to_int = {label: idx for idx, label in enumerate(CLASS_ORDER)}
    y = df[TARGET_COLUMN].map(label_to_int).values

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )

    model = RandomForestClassifier(
        n_estimators=180,
        max_depth=16,
        min_samples_split=4,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1,
        class_weight="balanced",
    )
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    accuracy = float(accuracy_score(y_test, y_pred))
    precision_macro = float(precision_score(y_test, y_pred, average="macro", zero_division=0))
    recall_macro = float(recall_score(y_test, y_pred, average="macro", zero_division=0))
    f1_macro = float(f1_score(y_test, y_pred, average="macro", zero_division=0))
    cm = confusion_matrix(y_test, y_pred, labels=[0, 1, 2]).tolist()
    report = classification_report(
        y_test, y_pred, target_names=CLASS_ORDER, output_dict=True, zero_division=0
    )

    feature_importances = sorted(
        [
            {"feature": feat, "importance": round(float(imp), 4)}
            for feat, imp in zip(FEATURE_COLUMNS, model.feature_importances_)
        ],
        key=lambda item: item["importance"],
        reverse=True,
    )

    class_distribution = {
        label: int((df[TARGET_COLUMN] == label).sum()) for label in CLASS_ORDER
    }

    metrics = {
        "model_name": "RandomForestClassifier",
        "dataset_source": "Synthetic urban traffic dataset (data/traffic_dataset.csv)",
        "is_synthetic_data": True,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "total_samples": int(len(df)),
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "class_labels": CLASS_ORDER,
        "class_distribution": class_distribution,
        "accuracy": round(accuracy, 4),
        "precision_macro": round(precision_macro, 4),
        "recall_macro": round(recall_macro, 4),
        "f1_macro": round(f1_macro, 4),
        "confusion_matrix": cm,
        "classification_report": report,
        "feature_importances": feature_importances,
        "feature_columns": FEATURE_COLUMNS,
        "categorical_choices": {
            col: list(encoders[col].classes_) for col in CATEGORICAL_COLUMNS
        },
    }

    joblib.dump(model, MODEL_PATH)
    joblib.dump(
        {
            "encoders": encoders,
            "class_order": CLASS_ORDER,
            "feature_columns": FEATURE_COLUMNS,
            "categorical_columns": CATEGORICAL_COLUMNS,
        },
        ENCODERS_PATH,
    )
    with open(METRICS_PATH, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    print(f"Model saved to: {MODEL_PATH}")
    print(f"Accuracy: {accuracy:.4f} | Macro F1: {f1_macro:.4f}")
    return metrics


if __name__ == "__main__":
    train_and_save()
