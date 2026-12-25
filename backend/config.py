"""
MachineGuard — Configuration Module
Loads environment variables and provides app-wide settings.
"""

import os
from dotenv import load_dotenv

load_dotenv()


# =====================================================
# SERIAL PORT
# =====================================================
SERIAL_PORT = os.getenv("SERIAL_PORT", "COM3")
BAUD_RATE = int(os.getenv("BAUD_RATE", "115200"))

# =====================================================
# MODE
# =====================================================
DEMO_MODE = os.getenv("DEMO_MODE", "true").lower() == "true"

# =====================================================
# AI API
# =====================================================
AI_API_KEY = os.getenv("AI_API_KEY", "")
AI_MODEL = os.getenv("AI_MODEL", "gemini-2.0-flash")
AI_ANALYSIS_INTERVAL = int(os.getenv("AI_ANALYSIS_INTERVAL", "60"))

# =====================================================
# SERVER
# =====================================================
BACKEND_HOST = os.getenv("BACKEND_HOST", "0.0.0.0")
BACKEND_PORT = int(os.getenv("BACKEND_PORT", "8000"))

# =====================================================
# DATABASE
# =====================================================
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./machine_data.db")

# =====================================================
# SENSOR THRESHOLDS (configurable)
# =====================================================
THRESHOLDS = {
    "temperature": {
        "normal_max": 50.0,
        "warning_max": 65.0,
        "alert_max": 80.0,
    },
    "vibration": {
        "normal_max": 0.15,
        "warning_max": 0.30,
        "alert_max": 0.50,
    },
}
