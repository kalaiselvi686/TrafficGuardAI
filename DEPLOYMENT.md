# Deployment Guide — GitHub & Render (TrafficGuard AI)

TrafficGuard AI is structured as **two independent web services** so they can be scaled, updated, and deployed separately on Render:

1. **Flask AI Microservice** (`flask_ai_service/`)
2. **Django Main Web Application** (`django_app/`)

> **Important Note:** No live deployment to Render has been executed from this environment. Follow the steps below once your repository is pushed to GitHub.

---

## 1. Push Project to GitHub

```bash
cd TrafficGuardAI
git init
git add .
git commit -m "Initial commit: TrafficGuard AI (Django + Flask)"
git branch -M main
git remote add origin https://github.com/<your-username>/TrafficGuardAI.git
git push -u origin main
```

---

## 2. CRITICAL: SQLite Persistence Limitation on Render

Render's **ephemeral filesystem** wipes local files (including `db.sqlite3` and uploaded `media/` files) whenever a service restarts, redeploys, or spins down on the free tier.

You have **two production-safe options**:

### Option A (Recommended): Render PostgreSQL
1. In Render Dashboard → **New +** → **PostgreSQL** (`trafficguard-db`).
2. Copy the **Internal Database URL**.
3. On your Django Render service, set environment variable:
   ```
   DATABASE_URL=<your-postgres-internal-url>
   ```
   `django_app/trafficguard/settings.py` automatically detects `DATABASE_URL` via `dj-database-url` and switches from SQLite to PostgreSQL.

### Option B: Render Persistent Disk (Paid starter plan)
1. Attach a Persistent Disk mounted at `/var/data` (e.g., 1 GB).
2. Set environment variable on Django service:
   ```
   SQLITE_PATH=/var/data/db.sqlite3
   ```
3. Store uploaded media on a persistent disk or object storage (S3/Cloudinary) for durable file uploads.

---

## 3. Deploy Using `render.yaml` Blueprint (Easiest)

1. Push the repo to GitHub (confirm `render.yaml` is at the repository root).
2. Log into [Render](https://dashboard.render.com/) → **New +** → **Blueprint**.
3. Select your `TrafficGuardAI` repository.
4. Render creates both services:
   - `trafficguard-flask-ai`
   - `trafficguard-django-web`
5. After both services finish building, copy the exact URL of `trafficguard-flask-ai` and verify:
   - Django env var `FLASK_AI_BASE_URL` equals `https://<your-flask-service>.onrender.com` (no trailing slash).
   - Flask env var `ALLOWED_ORIGINS` equals `https://<your-django-service>.onrender.com`.
6. Also note: Render free-tier web services sleep after 15 minutes of inactivity. The first request from Django to Flask after sleep may take ~30–50 seconds; increase `FLASK_AI_TIMEOUT` to `45` if using the free tier.

---

## 4. Manual Deployment Commands Reference

### Flask AI Microservice
- **Root Directory:** `flask_ai_service`
- **Build Command:**
  ```bash
  pip install -r requirements.txt && python ml/train_traffic_model.py
  ```
- **Start Command:**
  ```bash
  gunicorn app:app --bind 0.0.0.0:$PORT --workers 2 --timeout 120
  ```
- **Health Check Path:** `/api/health`

### Django Main Web Application
- **Root Directory:** `django_app`
- **Build Command:**
  ```bash
  bash build.sh
  ```
- **Start Command:**
  ```bash
  gunicorn trafficguard.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --timeout 120
  ```
- **Required Env Vars:** `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`, `DJANGO_ALLOWED_HOSTS`, `FLASK_AI_BASE_URL`, and `DATABASE_URL` (or `SQLITE_PATH`).
- **Optional Env Var:** `GOOGLE_MAPS_API_KEY` (enable Maps JavaScript API, Places API, and Directions API in Google Cloud Console; restrict HTTP referrers to `https://<your-django-service>.onrender.com/*`).
