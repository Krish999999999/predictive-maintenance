"""
MachineGuard — Demo Mode
Generates realistic simulated sensor data for testing without physical ESP32.
All demo data is clearly tagged as demo.
"""

from __future__ import annotations

import asyncio
import math
import random
import logging
from datetime import datetime, timezone

logger = logging.getLogger("machineguard.demo")


class DemoDataGenerator:
    """
    Generates realistic sensor data with gradual trends and occasional anomalies.
    Simulates a machine running through normal operation with slight variation.
    """

    def __init__(self, on_reading=None, interval: float = 2.0):
        self.on_reading = on_reading
        self.interval = interval
        self._running = False
        self._task: asyncio.Task | None = None
        self._tick = 0

        # Base values with slow drift
        self._base_temp = 32.0
        self._base_vib = 0.08
        self._trend = "stable"  # stable, degrading, recovering
        self._trend_counter = 0

    async def start(self):
        """Start generating demo data."""
        self._running = True
        self._task = asyncio.create_task(self._generate_loop())
        logger.info("Demo mode started")

    async def stop(self):
        """Stop generating demo data."""
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

    async def _generate_loop(self):
        while self._running:
            try:
                reading = self._generate_reading()
                if self.on_reading:
                    await self.on_reading(reading)
                self._tick += 1
                await asyncio.sleep(self.interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Demo generator error: {e}")
                await asyncio.sleep(1)

    def _generate_reading(self) -> dict:
        """Generate one realistic sensor reading."""
        self._update_trend()

        # Temperature: base + slow sine drift + noise
        temp_drift = 2.0 * math.sin(self._tick * 0.02)
        temp_noise = random.gauss(0, 0.3)
        temperature = self._base_temp + temp_drift + temp_noise
        temperature = round(max(20, min(90, temperature)), 1)

        # Vibration: base + noise + occasional spikes
        vib_noise = abs(random.gauss(0, 0.015))
        vibration = self._base_vib + vib_noise
        # Occasional small spike (5% chance)
        if random.random() < 0.05:
            vibration += random.uniform(0.03, 0.08)
        vibration = round(max(0.01, min(2.0, vibration)), 4)

        # Calculate status using ESP32 thresholds
        temp_status = self._get_temp_status(temperature)
        vib_status = self._get_vib_status(vibration)
        health = self._calculate_health(temperature, vibration)
        machine_status = self._get_machine_status(health)

        return {
            "temperature": temperature,
            "tempStatus": temp_status,
            "vibration": vibration,
            "vibStatus": vib_status,
            "health": health,
            "machineStatus": machine_status,
        }

    def _update_trend(self):
        """Update the simulated trend every ~100 readings."""
        self._trend_counter += 1
        if self._trend_counter > 100:
            self._trend_counter = 0
            self._trend = random.choice(["stable", "stable", "stable", "degrading", "recovering"])

        if self._trend == "degrading":
            self._base_temp += 0.02
            self._base_vib += 0.0005
        elif self._trend == "recovering":
            self._base_temp = max(30, self._base_temp - 0.03)
            self._base_vib = max(0.05, self._base_vib - 0.0008)

    @staticmethod
    def _get_temp_status(temp: float) -> str:
        if temp <= 50:
            return "NORMAL"
        elif temp <= 65:
            return "WARNING"
        elif temp <= 80:
            return "ALERT"
        return "CRITICAL"

    @staticmethod
    def _get_vib_status(vib: float) -> str:
        if vib <= 0.15:
            return "NORMAL"
        elif vib <= 0.30:
            return "WARNING"
        elif vib <= 0.50:
            return "ALERT"
        return "CRITICAL"

    @staticmethod
    def _calculate_health(temp: float, vib: float) -> float:
        # Temperature score
        if temp <= 40:
            t_score = 100
        elif temp <= 50:
            t_score = 90
        elif temp <= 65:
            t_score = 70
        elif temp <= 80:
            t_score = 40
        else:
            t_score = 10

        # Vibration score
        if vib <= 0.10:
            v_score = 100
        elif vib <= 0.15:
            v_score = 90
        elif vib <= 0.30:
            v_score = 70
        elif vib <= 0.50:
            v_score = 40
        else:
            v_score = 10

        return round(t_score * 0.5 + v_score * 0.5, 1)

    @staticmethod
    def _get_machine_status(health: float) -> str:
        if health >= 90:
            return "EXCELLENT"
        elif health >= 75:
            return "GOOD"
        elif health >= 50:
            return "WARNING"
        elif health >= 25:
            return "POOR"
        return "CRITICAL"
