"""
MachineGuard — Serial Reader
Reads sensor data from ESP32 via USB serial port.
Supports both JSON and human-readable text formats.
"""

from __future__ import annotations

import asyncio
import json
import re
import logging
from datetime import datetime, timezone

import serial
import serial.tools.list_ports

logger = logging.getLogger("machineguard.serial")


def list_serial_ports() -> list[dict]:
    """Return a list of available serial ports."""
    ports = serial.tools.list_ports.comports()
    return [
        {
            "port": p.device,
            "description": p.description,
            "manufacturer": p.manufacturer or "",
        }
        for p in ports
    ]


class SerialReader:
    """
    Async wrapper around pyserial that reads lines from the ESP32.
    Calls `on_reading(data_dict)` whenever a valid reading is parsed.
    """

    def __init__(self, port: str, baud_rate: int, on_reading=None):
        self.port = port
        self.baud_rate = baud_rate
        self.on_reading = on_reading
        self._serial: serial.Serial | None = None
        self._running = False
        self._task: asyncio.Task | None = None

    @property
    def is_connected(self) -> bool:
        return self._serial is not None and self._serial.is_open

    def connect(self) -> bool:
        """Open the serial port. Returns True on success."""
        try:
            self._serial = serial.Serial(
                port=self.port,
                baudrate=self.baud_rate,
                timeout=1,
            )
            logger.info(f"Connected to {self.port} at {self.baud_rate} baud")
            return True
        except serial.SerialException as e:
            logger.error(f"Failed to connect to {self.port}: {e}")
            self._serial = None
            return False

    def disconnect(self):
        """Close the serial port."""
        self._running = False
        if self._serial and self._serial.is_open:
            self._serial.close()
            logger.info(f"Disconnected from {self.port}")
        self._serial = None

    async def start(self):
        """Start reading in a background asyncio task."""
        if not self.is_connected:
            if not self.connect():
                return
        self._running = True
        self._task = asyncio.create_task(self._read_loop())

    async def stop(self):
        """Stop the reading loop."""
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        self.disconnect()

    async def _read_loop(self):
        """Main read loop — runs in asyncio, offloads blocking reads to thread."""
        # Buffer for accumulating text-format readings
        text_buffer: dict[str, str] = {}

        while self._running:
            try:
                line = await asyncio.get_event_loop().run_in_executor(
                    None, self._read_line
                )
                if line is None:
                    continue

                # Try JSON parse first (DATA: prefix or raw JSON)
                reading = self._try_parse_json(line)
                if reading:
                    if self.on_reading:
                        await self.on_reading(reading)
                    text_buffer.clear()
                    continue

                # Try accumulating text-format lines
                parsed = self._try_parse_text_line(line)
                if parsed:
                    text_buffer.update(parsed)
                    # Check if we have a complete reading
                    if all(k in text_buffer for k in
                           ["temperature", "tempStatus", "vibration",
                            "vibStatus", "health", "machineStatus"]):
                        if self.on_reading:
                            await self.on_reading(dict(text_buffer))
                        text_buffer.clear()

            except serial.SerialException as e:
                logger.error(f"Serial error: {e}")
                self._running = False
                self.disconnect()
                break
            except Exception as e:
                logger.error(f"Read loop error: {e}")
                await asyncio.sleep(0.5)

    def _read_line(self) -> str | None:
        """Blocking read of one line from serial (called in executor)."""
        if not self._serial or not self._serial.is_open:
            return None
        try:
            raw = self._serial.readline()
            if raw:
                return raw.decode("utf-8", errors="ignore").strip()
        except Exception:
            pass
        return None

    @staticmethod
    def _try_parse_json(line: str) -> dict | None:
        """Try to parse a JSON reading from a line. Supports DATA: prefix."""
        text = line
        if text.upper().startswith("DATA:"):
            text = text[5:].strip()

        if not text.startswith("{"):
            return None

        try:
            data = json.loads(text)
            # Validate required fields
            required = ["temperature", "tempStatus", "vibration",
                        "vibStatus", "health", "machineStatus"]
            if all(k in data for k in required):
                return _validate_reading(data)
        except json.JSONDecodeError:
            pass
        return None

    @staticmethod
    def _try_parse_text_line(line: str) -> dict | None:
        """Parse one line of the human-readable ESP32 output."""
        patterns = {
            r"Temperature\s*:\s*([\d.]+)\s*C": ("temperature", float),
            r"Temp Status\s*:\s*(\w+)": ("tempStatus", str),
            r"Vibration\s*:\s*([\d.]+)\s*g": ("vibration", float),
            r"Vib Status\s*:\s*(\w+)": ("vibStatus", str),
            r"Health\s*:\s*([\d.]+)\s*%": ("health", float),
            r"Machine\s*:\s*(\w+)": ("machineStatus", str),
        }
        for pattern, (key, converter) in patterns.items():
            m = re.search(pattern, line, re.IGNORECASE)
            if m:
                try:
                    return {key: converter(m.group(1))}
                except ValueError:
                    pass
        return None


def _validate_reading(data: dict) -> dict | None:
    """Validate that sensor values are reasonable."""
    try:
        temp = float(data["temperature"])
        vib = float(data["vibration"])
        health = float(data["health"])

        # Basic sanity checks
        if not (-40 <= temp <= 150):
            logger.warning(f"Temperature out of range: {temp}")
            return None
        if not (0 <= vib <= 50):
            logger.warning(f"Vibration out of range: {vib}")
            return None
        if not (0 <= health <= 100):
            logger.warning(f"Health out of range: {health}")
            return None

        return {
            "temperature": round(temp, 2),
            "tempStatus": str(data["tempStatus"]).upper(),
            "vibration": round(vib, 4),
            "vibStatus": str(data["vibStatus"]).upper(),
            "health": round(health, 1),
            "machineStatus": str(data["machineStatus"]).upper(),
        }
    except (ValueError, TypeError) as e:
        logger.warning(f"Invalid reading data: {e}")
        return None
