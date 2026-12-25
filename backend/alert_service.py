"""
MachineGuard — Alert Service
Generates alerts based on status transitions with deduplication / cooldown.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

import database as db

logger = logging.getLogger("machineguard.alerts")

# Cooldown period in seconds per alert type per machine
ALERT_COOLDOWN = 60

# Track last alert to avoid duplicates
_last_alerts: dict[str, tuple[str, float]] = {}  # key: machine_id -> (status, timestamp)


async def check_and_generate_alerts(reading: dict, machine_id: str = "Motor-01") -> list[dict]:
    """
    Check a new reading and generate alerts if status has changed.
    Returns list of new alert dicts.
    """
    new_alerts = []
    now = datetime.now(timezone.utc)
    now_ts = now.timestamp()
    now_str = now.isoformat()

    # Check temperature status transition
    temp_alert = _check_transition(
        machine_id, "temp", reading.get("tempStatus", "NORMAL"), now_ts
    )
    if temp_alert:
        alert = {
            "timestamp": now_str,
            "alert_type": reading["tempStatus"],
            "message": _temp_message(reading["tempStatus"], reading.get("temperature", 0)),
            "machine_id": machine_id,
        }
        await db.save_alert(alert)
        new_alerts.append(alert)

    # Check vibration status transition
    vib_alert = _check_transition(
        machine_id, "vib", reading.get("vibStatus", "NORMAL"), now_ts
    )
    if vib_alert:
        alert = {
            "timestamp": now_str,
            "alert_type": reading["vibStatus"],
            "message": _vib_message(reading["vibStatus"], reading.get("vibration", 0)),
            "machine_id": machine_id,
        }
        await db.save_alert(alert)
        new_alerts.append(alert)

    # Check overall machine status transition
    machine_alert = _check_transition(
        machine_id, "machine", reading.get("machineStatus", "EXCELLENT"), now_ts
    )
    if machine_alert:
        alert = {
            "timestamp": now_str,
            "alert_type": reading["machineStatus"],
            "message": _machine_message(reading["machineStatus"], reading.get("health", 0)),
            "machine_id": machine_id,
        }
        await db.save_alert(alert)
        new_alerts.append(alert)

    return new_alerts


def _check_transition(machine_id: str, sensor: str, status: str, now_ts: float) -> bool:
    """
    Returns True if an alert should be generated.
    Implements deduplication: only alert on status change or after cooldown.
    """
    key = f"{machine_id}:{sensor}"
    last = _last_alerts.get(key)

    if last is None:
        # First reading — only alert if not NORMAL/EXCELLENT
        if status in ("NORMAL", "EXCELLENT"):
            _last_alerts[key] = (status, now_ts)
            return False
        _last_alerts[key] = (status, now_ts)
        return True

    last_status, last_time = last

    if status != last_status:
        # Status changed
        _last_alerts[key] = (status, now_ts)
        return True

    if status not in ("NORMAL", "EXCELLENT") and (now_ts - last_time) > ALERT_COOLDOWN:
        # Same abnormal status but cooldown expired — remind
        _last_alerts[key] = (status, now_ts)
        return True

    return False


def _temp_message(status: str, value: float) -> str:
    messages = {
        "NORMAL": f"Temperature returned to normal ({value:.1f}°C).",
        "WARNING": f"Temperature elevated to {value:.1f}°C — monitoring recommended.",
        "ALERT": f"Temperature high at {value:.1f}°C — inspection advised.",
        "CRITICAL": f"Temperature critical at {value:.1f}°C — immediate attention required.",
    }
    return messages.get(status, f"Temperature status: {status} ({value:.1f}°C)")


def _vib_message(status: str, value: float) -> str:
    messages = {
        "NORMAL": f"Vibration returned to normal ({value:.4f} g).",
        "WARNING": f"Vibration elevated to {value:.4f} g — monitoring recommended.",
        "ALERT": f"Vibration high at {value:.4f} g — inspection advised.",
        "CRITICAL": f"Vibration critical at {value:.4f} g — immediate attention required.",
    }
    return messages.get(status, f"Vibration status: {status} ({value:.4f} g)")


def _machine_message(status: str, health: float) -> str:
    messages = {
        "EXCELLENT": f"Machine health restored to excellent ({health:.0f}%).",
        "GOOD": f"Machine health is good ({health:.0f}%).",
        "WARNING": f"Machine health declined to warning level ({health:.0f}%).",
        "POOR": f"Machine health is poor ({health:.0f}%) — maintenance recommended.",
        "CRITICAL": f"Machine health is critical ({health:.0f}%) — urgent maintenance required.",
    }
    return messages.get(status, f"Machine status: {status} ({health:.0f}%)")
