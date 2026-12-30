"""Smart Traffic Signal duration optimizer and emergency vehicle priority engine."""


def recommend_signal_timings(
    north_count: int,
    south_count: int,
    east_count: int,
    west_count: int,
    weather: str = "Clear",
    time_of_day: str = "Day",
    emergency_active: bool = False,
    emergency_direction: str = "",
) -> dict:
    """Compute recommended green durations per direction using density weighting.

    Returns a complete 4-way signal plan with yellow/all-red clearance intervals
    and simulated emergency corridor override recommendations.
    """
    counts = {
        "North": max(0, int(north_count)),
        "South": max(0, int(south_count)),
        "East": max(0, int(east_count)),
        "West": max(0, int(west_count)),
    }

    total_vehicles = sum(counts.values())
    yellow_sec = 4
    all_red_sec = 2
    min_green = 15
    max_green = 90

    # Target cycle length scales with total traffic density
    if total_vehicles < 30:
        base_cycle = 90
        congestion_level = "Low"
    elif total_vehicles < 90:
        base_cycle = 130
        congestion_level = "Medium"
    else:
        base_cycle = 180
        congestion_level = "High"

    # Bad weather adds slightly longer clearance buffer and conservative green time
    if weather in ("Rain", "Fog"):
        all_red_sec = 3
        base_cycle += 10
    elif weather == "Storm":
        all_red_sec = 4
        base_cycle += 20

    # Nighttime low traffic can use shorter responsive cycles
    if time_of_day == "Night" and total_vehicles < 40:
        base_cycle = max(72, base_cycle - 20)

    usable_green_budget = base_cycle - 4 * (yellow_sec + all_red_sec)
    if usable_green_budget < 4 * min_green:
        usable_green_budget = 4 * min_green

    directions = ["North", "South", "East", "West"]
    if total_vehicles == 0:
        raw_greens = {d: min_green for d in directions}
    else:
        raw_greens = {}
        for d in directions:
            share = counts[d] / total_vehicles
            green = int(round(share * usable_green_budget))
            raw_greens[d] = max(min_green, min(max_green, green))

    # Build phase order sorted by density (highest first), unless emergency overrides
    phase_order = sorted(directions, key=lambda d: counts[d], reverse=True)
    emergency_recommendation = None

    if emergency_active and emergency_direction in directions:
        phase_order = [emergency_direction] + [d for d in phase_order if d != emergency_direction]
        # Give priority corridor extended clear green and trim opposing cross traffic
        raw_greens[emergency_direction] = max(45, min(max_green, raw_greens[emergency_direction] + 20))
        emergency_recommendation = {
            "override_active": True,
            "priority_direction": emergency_direction,
            "action": f"Pre-empt current phase and hold GREEN on {emergency_direction} approach for {raw_greens[emergency_direction]}s.",
            "cross_traffic_action": "Hold all conflicting approaches on ALL-RED clearance until emergency vehicle clears intersection.",
            "estimated_clearance_window_sec": raw_greens[emergency_direction],
            "note": "SIMULATED emergency vehicle preemption (no physical signal controller connected).",
        }

    phases = []
    cumulative = 0
    for idx, direction in enumerate(phase_order, start=1):
        green = raw_greens[direction]
        red_wait = cumulative
        is_priority = emergency_active and direction == emergency_direction
        density_label = (
            "High" if counts[direction] >= 30
            else "Medium" if counts[direction] >= 12
            else "Low"
        )
        phases.append({
            "phase_number": idx,
            "direction": direction,
            "vehicle_count": counts[direction],
            "density_level": density_label,
            "green_sec": green,
            "yellow_sec": yellow_sec,
            "all_red_sec": all_red_sec,
            "phase_start_sec": red_wait,
            "is_emergency_priority": is_priority,
        })
        cumulative += green + yellow_sec + all_red_sec

    return {
        "congestion_level": congestion_level,
        "total_vehicles": total_vehicles,
        "total_cycle_sec": cumulative,
        "weather": weather,
        "time_of_day": time_of_day,
        "recommended_greens": raw_greens,
        "phase_order": phase_order,
        "phases": phases,
        "emergency_active": bool(emergency_active and emergency_direction in directions),
        "emergency_recommendation": emergency_recommendation,
        "explanation": (
            f"Density-proportional green allocation across 4 approaches "
            f"(cycle {cumulative}s, clearance yellow {yellow_sec}s + all-red {all_red_sec}s)."
        ),
        "is_simulated": True,
    }
