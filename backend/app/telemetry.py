"""AEGIS telemetry assessment + heal planning (Step 4).

Watches robot health signals — motor current, vibration, temperature,
position error — scores health, flags anomalies, and produces a heal
plan: enter safe mode, diagnose, recover, and re-test in the twin
before returning to full operation. Simulated signals; the same
assessment API would consume real ESP32/ROS 2 telemetry.
"""
from __future__ import annotations

# signal: (warning threshold, critical threshold, unit, label)
LIMITS = {
    "motor_current_a": (1.6, 2.4, "A", "Motor current"),
    "vibration_mm_s": (4.5, 7.1, "mm/s", "Vibration"),
    "temperature_c": (65, 80, "°C", "Motor temperature"),
    "position_error_deg": (2.0, 4.0, "°", "Position error"),
}

HEAL_STEPS = {
    "motor_current_a": "Reduce joint speed and load; check for mechanical binding",
    "vibration_mm_s": "Inspect bearing/gearbox; tighten mounts; re-balance payload",
    "temperature_c": "Pause duty cycle; allow cooldown; check ventilation",
    "position_error_deg": "Recalibrate joint encoder against twin reference",
}


def assess_telemetry(sample: dict) -> dict:
    """Score one telemetry sample and plan healing if needed."""
    anomalies = []
    penalty = 0
    for key, (warn, crit, unit, label) in LIMITS.items():
        value = sample.get(key)
        if not isinstance(value, (int, float)):
            continue
        if value >= crit:
            anomalies.append({"signal": key, "label": label, "value": value,
                              "unit": unit, "level": "critical",
                              "limit": crit})
            penalty += 35
        elif value >= warn:
            anomalies.append({"signal": key, "label": label, "value": value,
                              "unit": unit, "level": "warning",
                              "limit": warn})
            penalty += 15

    health = max(0, 100 - penalty)
    if any(a["level"] == "critical" for a in anomalies):
        status = "fault"
    elif anomalies:
        status = "warning"
    else:
        status = "healthy"

    heal_plan: list[str] = []
    if status == "fault":
        heal_plan.append("Enter safe mode: stop motion, hold position, alert operator")
    if anomalies:
        for a in anomalies:
            step = HEAL_STEPS[a["signal"]]
            if step not in heal_plan:
                heal_plan.append(step)
        heal_plan.append("Re-test recovery in digital twin before resuming")
        heal_plan.append("Resume at reduced speed; monitor telemetry for 60s")

    return {
        "status": status,
        "health_score": health,
        "anomalies": anomalies,
        "heal_plan": heal_plan,
        "safe_mode": status == "fault",
    }
