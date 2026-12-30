"""Generate a realistic synthetic urban traffic dataset for training.

IMPORTANT:
This dataset is synthetically generated for academic demonstration and
model pipeline validation. It is NOT live sensor data from a real city.
"""
from pathlib import Path
import numpy as np
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent
OUTPUT_CSV = DATA_DIR / "traffic_dataset.csv"

WEATHER_OPTIONS = ["Clear", "Rain", "Fog", "Storm"]
JUNCTION_TYPES = ["Highway", "Arterial", "Downtown", "Residential"]
DAY_TYPES = ["Weekday", "Weekend"]


def generate_traffic_dataset(n_samples: int = 3600, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)

    hours = rng.integers(0, 24, size=n_samples)
    day_types = rng.choice(DAY_TYPES, size=n_samples, p=[0.72, 0.28])
    weathers = rng.choice(WEATHER_OPTIONS, size=n_samples, p=[0.60, 0.22, 0.12, 0.06])
    junctions = rng.choice(JUNCTION_TYPES, size=n_samples, p=[0.25, 0.30, 0.30, 0.15])
    road_incidents = rng.choice([0, 1], size=n_samples, p=[0.88, 0.12])
    public_events = rng.choice([0, 1], size=n_samples, p=[0.90, 0.10])
    signal_green_sec = rng.integers(20, 95, size=n_samples)

    # Base vehicle count influenced by hour, day type, and junction type
    base_count = np.full(n_samples, 30.0)
    # Morning rush (7-10) and evening rush (17-20)
    morning_rush = ((hours >= 7) & (hours <= 10)).astype(float)
    evening_rush = ((hours >= 17) & (hours <= 20)).astype(float)
    midday = ((hours >= 11) & (hours <= 16)).astype(float)
    night = ((hours <= 5) | (hours >= 22)).astype(float)

    base_count += morning_rush * 48.0 + evening_rush * 55.0 + midday * 24.0 - night * 18.0
    base_count += (day_types == "Weekday") * 14.0
    base_count += np.where(junctions == "Downtown", 22.0,
                  np.where(junctions == "Highway", 28.0,
                  np.where(junctions == "Arterial", 12.0, -10.0)))
    base_count += public_events * 30.0
    base_count += road_incidents * 18.0
    base_count += rng.normal(0, 12.0, size=n_samples)

    vehicle_count = np.clip(np.round(base_count), 5, 195).astype(int)

    # Average speed drops with higher vehicle count, bad weather, and incidents
    weather_penalty = np.where(weathers == "Storm", 18.0,
                      np.where(weathers == "Fog", 12.0,
                      np.where(weathers == "Rain", 8.0, 0.0)))
    base_speed = np.where(junctions == "Highway", 78.0,
                 np.where(junctions == "Arterial", 52.0,
                 np.where(junctions == "Downtown", 36.0, 38.0)))
    avg_speed_kmh = base_speed - (vehicle_count * 0.28) - weather_penalty - (road_incidents * 14.0)
    avg_speed_kmh += rng.normal(0, 5.0, size=n_samples)
    avg_speed_kmh = np.clip(np.round(avg_speed_kmh, 1), 6.0, 95.0)

    # Temperature and visibility
    temperature_c = np.clip(np.round(rng.normal(26.0, 7.0, size=n_samples), 1), 5.0, 44.0)
    visibility_km = np.where(weathers == "Fog", rng.uniform(0.3, 2.5, size=n_samples),
                    np.where(weathers == "Storm", rng.uniform(1.0, 4.0, size=n_samples),
                    np.where(weathers == "Rain", rng.uniform(3.0, 7.5, size=n_samples),
                             rng.uniform(7.5, 12.0, size=n_samples))))
    visibility_km = np.round(visibility_km, 1)

    # Composite congestion score to assign Low / Medium / High labels
    score = (
        vehicle_count * 0.65
        + (65.0 - avg_speed_kmh) * 0.55
        + road_incidents * 22.0
        + public_events * 16.0
        + weather_penalty * 0.9
        - (signal_green_sec - 45) * 0.15
        + rng.normal(0, 5.5, size=n_samples)
    )

    congestion_level = np.where(score >= 88.0, "High",
                       np.where(score >= 56.0, "Medium", "Low"))

    df = pd.DataFrame({
        "hour": hours,
        "day_type": day_types,
        "weather": weathers,
        "junction_type": junctions,
        "vehicle_count": vehicle_count,
        "avg_speed_kmh": avg_speed_kmh,
        "temperature_c": temperature_c,
        "visibility_km": visibility_km,
        "road_incident": road_incidents,
        "public_event": public_events,
        "signal_green_sec": signal_green_sec,
        "congestion_level": congestion_level,
    })

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUTPUT_CSV, index=False)
    print(f"Saved synthetic dataset ({len(df)} rows) to {OUTPUT_CSV}")
    print(df["congestion_level"].value_counts().to_dict())
    return df


if __name__ == "__main__":
    generate_traffic_dataset()
