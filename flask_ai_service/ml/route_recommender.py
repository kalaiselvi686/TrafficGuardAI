"""Emergency route recommendation engine using OSRM (with graceful offline fallback)."""
import math
import requests


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance in kilometers between two GPS coordinates."""
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (
        math.sin(dphi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    )
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _simulated_corridor_points(lat1: float, lon1: float, lat2: float, lon2: float, steps: int = 8):
    """Create a smooth curved fallback polyline when OSRM routing is unreachable."""
    points = []
    # Subtle perpendicular bend so the fallback looks distinct from a raw straight line
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    for i in range(steps + 1):
        t = i / steps
        bend = math.sin(t * math.pi) * 0.08
        lat = lat1 + dlat * t - dlon * bend
        lon = lon1 + dlon * t + dlat * bend
        points.append([round(lat, 6), round(lon, 6)])
    return points


def recommend_emergency_route(
    origin_lat: float,
    origin_lon: float,
    dest_lat: float,
    dest_lon: float,
    severity: str = "High",
    traffic_level: str = "Medium",
    osrm_base_url: str = "https://router.project-osrm.org",
    osrm_timeout: float = 6.0,
) -> dict:
    """Calculate emergency route coordinates, distance, and ETA.

    Attempts to query the public OSRM routing server first for real road geometry.
    If unavailable or timed out, falls back transparently to a haversine road-factor
    estimate clearly labeled as simulated.
    """
    straight_km = haversine_km(origin_lat, origin_lon, dest_lat, dest_lon)

    route_source = "simulated_fallback"
    distance_km = round(straight_km * 1.28, 2)  # typical urban road winding factor
    base_speed_kmh = {
        "Low": 58.0,
        "Medium": 44.0,
        "High": 30.0,
    }.get(traffic_level, 44.0)

    # Emergency siren corridor advantage factor
    priority_boost = {"Critical": 1.32, "High": 1.22, "Medium": 1.12, "Low": 1.0}.get(severity, 1.18)
    effective_speed_kmh = round(base_speed_kmh * priority_boost, 1)
    eta_minutes = max(1.0, round((distance_km / max(effective_speed_kmh, 5.0)) * 60.0, 1))
    coordinates = _simulated_corridor_points(origin_lat, origin_lon, dest_lat, dest_lon)
    steps_summary = [
        f"Depart origin ({origin_lat:.4f}, {origin_lon:.4f}) with emergency beacon active.",
        "Request simulated green-corridor signal priority at upcoming major junctions.",
        f"Proceed along primary arterial corridor (~{distance_km} km estimated).",
        f"Arrive at destination hospital ({dest_lat:.4f}, {dest_lon:.4f}).",
    ]
    disclaimer = (
        "ESTIMATED FALLBACK ROUTE: External road routing service was unreachable; "
        "distance and ETA are calculated via Haversine × urban road factor (simulated)."
    )

    # Try live OSRM routing if distance is reasonable
    if 0.05 <= straight_km <= 300:
        url = (
            f"{osrm_base_url}/route/v1/driving/"
            f"{origin_lon},{origin_lat};{dest_lon},{dest_lat}"
            "?overview=full&geometries=geojson&steps=true"
        )
        try:
            resp = requests.get(url, timeout=osrm_timeout, headers={"User-Agent": "TrafficGuardAI/1.0"})
            if resp.status_code == 200:
                payload = resp.json()
                routes = payload.get("routes") or []
                if routes:
                    best = routes[0]
                    distance_km = round(best["distance"] / 1000.0, 2)
                    osrm_duration_min = best["duration"] / 60.0
                    # Apply traffic congestion adjustment vs emergency priority boost
                    congestion_mult = {"Low": 0.95, "Medium": 1.15, "High": 1.42}.get(traffic_level, 1.15)
                    eta_minutes = max(1.0, round((osrm_duration_min * congestion_mult) / priority_boost, 1))
                    # Convert GeoJSON [lon, lat] -> Leaflet [lat, lon]
                    coords_lonlat = best["geometry"]["coordinates"]
                    coordinates = [[round(pt[1], 6), round(pt[0], 6)] for pt in coords_lonlat]
                    route_source = "osrm_live_road_geometry"
                    legs = best.get("legs") or []
                    if legs and legs[0].get("steps"):
                        extracted = []
                        for s in legs[0]["steps"][:8]:
                            name = s.get("name") or "unnamed road"
                            maneuver = s.get("maneuver", {}).get("type", "proceed").replace("_", " ").title()
                            dist_m = int(round(s.get("distance", 0)))
                            extracted.append(f"{maneuver} onto {name} ({dist_m} m)")
                        if extracted:
                            steps_summary = extracted
                    disclaimer = (
                        "Road geometry provided by OpenStreetMap/OSRM. ETA is adjusted using "
                        "simulated traffic congestion and emergency priority factors (not live GPS traffic)."
                    )
        except Exception:
            # Keep graceful simulated fallback
            pass

    signal_corridor_advice = {
        "Critical": "Activate FULL green-wave preemption across all intersections along route.",
        "High": "Enable priority green extension on arterial junctions; clear left/right turn lanes.",
        "Medium": "Notify downstream traffic signals for standard emergency clearance.",
        "Low": "Follow normal traffic flow with beacon advisory.",
    }.get(severity, "Notify downstream traffic signals for clearance.")

    return {
        "route_source": route_source,
        "is_simulated_eta": True,
        "distance_km": distance_km,
        "straight_line_km": round(straight_km, 2),
        "eta_minutes": eta_minutes,
        "estimated_avg_speed_kmh": round(distance_km / max(eta_minutes / 60.0, 0.01), 1),
        "severity": severity,
        "traffic_level": traffic_level,
        "coordinates": coordinates,
        "steps": steps_summary,
        "signal_corridor_advice": signal_corridor_advice,
        "disclaimer": disclaimer,
    }
