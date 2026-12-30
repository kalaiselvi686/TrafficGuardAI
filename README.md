# TrafficGuard AI — Intelligent Traffic & Road Safety Management System

A complete, full-stack major project combining **Django** (main web application, authentication, ORM, SQLite, admin panel, UI) with an independent **Flask AI/ML Microservice** (Random Forest congestion prediction, OpenCV computer vision pipeline, adaptive signal optimization, and emergency routing) communicating strictly via **HTTP REST APIs**.

---

## Architecture Overview

```
┌─────────────────────────────────────────┐       HTTP REST JSON / Multipart       ┌──────────────────────────────────────────┐
│     Django Main Web App (:8000)         │  ────────────────────────────────────► │    Flask AI Microservice (:5000)         │
│  • accounts   (Auth, Roles, Profile)    │    FLASK_AI_BASE_URL (env variable)    │  • /api/health                           │
│  • dashboard  (KPIs, Charts, Map, PWA)  │  ◄──────────────────────────────────── │  • /api/traffic/predict & /metrics       │
│  • traffic    (ML, CV, Signals, Logs)   │    Consistent JSON envelope + timeout  │  • /api/vehicles/detect (OpenCV/YOLO)    │
│  • parking    (Atomic Reservations)     │                                        │  • /api/damage/detect (ONNX/Demo)        │
│  • emergency  (Routing & Status Track)  │                                        │  • /api/signals/recommend                │
│  • services   (OSM Overpass Discovery)  │                                        │  • /api/emergency/route (OSRM/Fallback)  │
│  • SQLite DB  (via Django ORM)          │                                        │  • RandomForestClassifier (.joblib)      │
└─────────────────────────────────────────┘                                        └──────────────────────────────────────────┘
```

- **Strict separation:** Django NEVER imports Flask modules directly. All AI calls go through [flask_client.py](django_app/traffic/services/flask_client.py) with connection timeouts, validation, and clear error handling.

---

## All 9 Implemented Modules

| # | Module | Key Capabilities |
|---|--------|------------------|
| 1 | **Smart Traffic Dashboard** | Responsive dark navy/blue UI, KPI cards, Chart.js graphs (volume/speed, congestion distribution, damage severity), interactive Leaflet hotspot/damage map, emergency alerts, live Flask AI health badge |
| 2 | **AI Traffic Prediction** | Synthetic dataset (`3,600` rows), preprocessing & `LabelEncoder`, `RandomForestClassifier` (~88% accuracy), saved `.joblib` + metrics JSON, Flask REST API, confusion matrix, feature importance chart & prediction history |
| 3 | **Vehicle Detection** | Upload traffic video or image; counts `car`, `bike`, `bus`, `truck`; supports pretrained YOLOv8 or OpenCV DNN MobileNet-SSD weights; gracefully switches to **clearly labeled Demonstration Mode** when weights are absent |
| 4 | **Road Damage Detection** | Upload road surface image; supports optional pretrained ONNX model (`road_damage_best.onnx`); otherwise runs **clearly labeled Demonstration Analysis** (texture/dark-region heuristic), saves annotated image, severity & repair status |
| 5 | **Smart Parking** | Django ORM lots/slots/reservations, filter by lot/status/type, atomic `transaction.atomic()` + `select_for_update()` reservation and release, ownership checks, occupancy KPIs |
| 6 | **Emergency Assistance** | Select ambulance origin (map click, GPS, or coordinates) & hospital; calls Flask for OSRM road geometry (with Haversine fallback), distance, simulated ETA, timeline status tracking (`Dispatched → En Route → Priority Corridor → Arrived → Completed`) |
| 7 | **Nearby Service Discovery** | Interactive Leaflet + OpenStreetMap map with live **Overpass API** querying for hospitals, petrol stations, EV charging, parking, and roadside aid, plus curated local fallback POIs when offline/rate-limited |
| 8 | **Smart Traffic Signals** | Flask density-adaptive 4-way green timing optimizer, animated traffic light visualizer, weather & time-of-day adjustments, and simulated emergency vehicle preemption |
| 9 | **Voice Assistant & Offline Safety** | Web Speech API (`SpeechRecognition` + `speechSynthesis`) with browser-support detection & quick buttons, plus PWA **Service Worker** (`/sw.js`) caching emergency contacts (112, 108, 100, 101, 1033, 1091) and first-aid/road-safety checklists |

---

## Transparency & Honesty Disclaimers

- **ML Dataset:** `flask_ai_service/data/traffic_dataset.csv` is synthetically generated for academic demonstration — not live city traffic sensor telemetry.
- **Computer Vision Fallbacks:** When pretrained weights (`.caffemodel`, `.pt`, or `.onnx`) are not placed in `flask_ai_service/models/`, both Vehicle Detection and Road Damage Detection explicitly mark their output with `is_demo: true`, yellow warning banners, and overlaid text stating they are **NOT genuine pretrained AI detection**. See [WEIGHTS_README.md](flask_ai_service/models/WEIGHTS_README.md) to drop in real pretrained weights.
- **Simulated Features:** Signal timing preemption, ambulance tracking status updates, and ETA congestion adjustments are simulated.

---

## Local Setup & Running Instructions (Windows PowerShell)

### Step 1 — Start the Flask AI Microservice (Terminal 1)
```powershell
cd TrafficGuardAI\flask_ai_service
pip install -r requirements.txt
python ml/train_traffic_model.py
python app.py
```
Flask runs on: `http://127.0.0.1:5000` (Health check: `http://127.0.0.1:5000/api/health`)

### Step 2 — Start the Django Web Application (Terminal 2)
```powershell
cd TrafficGuardAI\django_app
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo_data
python manage.py runserver 127.0.0.1:8000
```
Django runs on: `http://127.0.0.1:8000`

*(Tip: On Windows you can also run `.\run_all.ps1` from `TrafficGuardAI\` to launch both services in separate windows.)*

### Demo Login Credentials (after `seed_demo_data`)
- **Citizen User:** `demo` / `Demo@12345`
- **Admin User:** `admin` / `Admin@12345` (access `/admin/`)

---

## Optional: Enabling Google Maps Platform

By default, TrafficGuard AI uses **Leaflet + OpenStreetMap** (free, no API key required) plus one-click **"Open in Google Maps" / "Navigate in Google Maps"** deep links across the dashboard, emergency routes, parking lots, and nearby services.

To also unlock the **interactive Google Maps switcher, live Traffic Layer, Google Directions, and Google Places Nearby Search**:
1. Create an API key in [Google Cloud Console](https://console.cloud.google.com/).
2. Enable: **Maps JavaScript API**, **Places API**, and **Directions API**.
3. Create `django_app/.env` (copy from `.env.example`) and add:
   ```env
   GOOGLE_MAPS_API_KEY=your_google_maps_api_key
   ```
4. Restart Django. The **Google Maps** toggle buttons on the Dashboard, Emergency Assistance, and Nearby Services pages will automatically load interactive Google Maps with dark styling and the live Traffic Layer.

---

## Running Automated Tests

### Flask Microservice Tests (pytest)
```powershell
cd TrafficGuardAI\flask_ai_service
pytest -v
```

### Django Application Tests
```powershell
cd TrafficGuardAI\django_app
python manage.py test
```

---

## Deployment

See [DEPLOYMENT.md](DEPLOYMENT.md) and [render.yaml](render.yaml) for GitHub and Render deployment instructions, including SQLite ephemeral storage warnings and PostgreSQL/Persistent Disk configuration.
