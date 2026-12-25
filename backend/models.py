"""
MachineGuard — Pydantic Models
Data validation and serialization schemas.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


# =====================================================
# SENSOR READING
# =====================================================
class SensorReading(BaseModel):
    """A single sensor reading from the ESP32."""
    temperature: float
    tempStatus: str
    vibration: float
    vibStatus: str
    health: float
    machineStatus: str


class SensorReadingDB(BaseModel):
    """A sensor reading as stored in the database."""
    id: int
    timestamp: str
    machine_id: str = "Motor-01"
    machine_type: str = "Industrial Motor"
    temperature: float
    temp_status: str
    vibration: float
    vib_status: str
    health: float
    machine_status: str
    is_demo: bool = False

    class Config:
        from_attributes = True


# =====================================================
# MACHINE CONFIGURATION
# =====================================================
class MachineConfig(BaseModel):
    """Machine being monitored."""
    id: str = "Motor-01"
    name: str = "Motor-01"
    type: str = "Industrial Motor"
    location: str = "Production Area"


# =====================================================
# AI ANALYSIS
# =====================================================
class AIAnalysisRequest(BaseModel):
    """Request payload for AI analysis."""
    machine_id: str = "Motor-01"


class AIAnalysisResult(BaseModel):
    """Structured AI analysis output."""
    risk_level: str = "UNKNOWN"
    condition: str = "UNKNOWN"
    summary: str = ""
    possible_issue: Optional[str] = None
    recommendation: str = ""
    confidence: Optional[float] = None
    timestamp: str = ""
    machine_id: str = ""


# =====================================================
# ALERT
# =====================================================
class Alert(BaseModel):
    """An alert event."""
    id: Optional[int] = None
    timestamp: str
    alert_type: str  # NORMAL, WARNING, ALERT, CRITICAL
    message: str
    machine_id: str = "Motor-01"


# =====================================================
# CONNECTION STATUS
# =====================================================
class ConnectionStatus(BaseModel):
    """Backend / ESP32 connection status."""
    connected: bool = False
    demo_mode: bool = True
    serial_port: str = ""
    last_reading_time: Optional[str] = None
    uptime_seconds: float = 0


# =====================================================
# DASHBOARD BROADCAST MESSAGE
# =====================================================
class DashboardMessage(BaseModel):
    """WebSocket message sent to frontend."""
    type: str  # "reading", "alert", "status", "ai_analysis"
    data: dict
