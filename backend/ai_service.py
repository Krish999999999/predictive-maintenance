"""
MachineGuard — AI Service
Integrates with Google Gemini API to provide predictive maintenance analysis.
Never fakes a response if the API is unavailable.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

import httpx

from config import AI_API_KEY, AI_MODEL

logger = logging.getLogger("machineguard.ai")

GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/models"


def is_ai_available() -> bool:
    """Check if AI API key is configured."""
    return bool(AI_API_KEY) and AI_API_KEY != "YOUR_API_KEY_HERE"


async def analyze(
    machine_name: str,
    machine_type: str,
    current_reading: dict,
    recent_readings: list[dict],
) -> dict:
    """
    Send sensor data to Gemini API and get structured predictive analysis.
    Returns a structured dict or an error dict — never a fake response.
    """
    if not is_ai_available():
        return {
            "risk_level": "UNAVAILABLE",
            "condition": "UNAVAILABLE",
            "summary": "AI analysis is unavailable. Configure AI_API_KEY in .env to enable.",
            "possible_issue": None,
            "recommendation": "Set up your Google Gemini API key to enable AI analysis.",
            "confidence": None,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "machine_id": machine_name,
            "error": True,
        }

    # Build the analysis prompt
    prompt = _build_prompt(machine_name, machine_type, current_reading, recent_readings)

    # Fallback model chain: if primary model is overloaded/unavailable, try alternatives
    # flash-lite models are less congested and confirmed working
    FALLBACK_MODELS = [
        AI_MODEL,
        "gemini-3.5-flash-lite",
        "gemini-3.1-flash-lite",
        "gemini-flash-lite-latest",
        "gemini-3.8-flash",
        "gemini-3.7-flash",
        "gemini-3.6-flash",
        "gemini-3.5-flash",
    ]
    # Deduplicate while preserving order
    seen = set()
    models_to_try = []
    for m in FALLBACK_MODELS:
        if m not in seen:
            seen.add(m)
            models_to_try.append(m)

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            last_error = None
            for model in models_to_try:
                logger.info(f"Trying AI model: {model}")
                response = await client.post(
                    f"{GEMINI_API_URL}/{model}:generateContent?key={AI_API_KEY}",
                    json={
                        "contents": [{"parts": [{"text": prompt}]}],
                        "generationConfig": {
                            "temperature": 0.3,
                            "responseMimeType": "application/json",
                        },
                    },
                )

                if response.status_code == 503:
                    logger.warning(f"Model {model} returned 503 (overloaded), trying next fallback...")
                    last_error = f"Model {model} is overloaded (503)"
                    import asyncio
                    await asyncio.sleep(1)
                    continue

                if response.status_code == 429:
                    logger.warning(f"Model {model} returned 429 (rate limited), trying next fallback...")
                    last_error = f"Model {model} rate limited (429)"
                    import asyncio
                    await asyncio.sleep(2)
                    continue

                if response.status_code == 404:
                    logger.warning(f"Model {model} returned 404 (not available/deprecated), trying next fallback...")
                    last_error = f"Model {model} not available (404)"
                    continue

                if response.status_code != 200:
                    logger.error(f"Gemini API error {response.status_code} with model {model}: {response.text}")
                    last_error = f"Model {model} error ({response.status_code})"
                    continue

                result = response.json()
                text = result["candidates"][0]["content"]["parts"][0]["text"]

                # Parse the JSON response
                analysis = json.loads(text)
                logger.info(f"AI analysis successful using model: {model}")
                return _normalize_analysis(analysis, machine_name)

            # All models failed with 503/429
            return _error_result(machine_name, f"All AI models are currently overloaded. Last error: {last_error}. Please try again in a minute.")

    except httpx.TimeoutException:
        logger.error("Gemini API timeout")
        return _error_result(machine_name, "AI API request timed out")
    except (KeyError, IndexError, json.JSONDecodeError) as e:
        logger.error(f"Failed to parse Gemini response: {e}")
        return _error_result(machine_name, "Failed to parse AI response")
    except Exception as e:
        logger.error(f"AI analysis error: {e}")
        return _error_result(machine_name, f"AI analysis error: {str(e)}")


def _build_prompt(
    machine_name: str,
    machine_type: str,
    current: dict,
    history: list[dict],
) -> str:
    """Build a structured prompt for the AI model."""

    # Compute trend info from history
    trend_info = ""
    if len(history) >= 5:
        temps = [r.get("temperature", 0) for r in history[-20:]]
        vibs = [r.get("vibration", 0) for r in history[-20:]]
        healths = [r.get("health", 0) for r in history[-20:]]

        temp_trend = "stable"
        if len(temps) >= 5:
            first_half = sum(temps[:len(temps)//2]) / max(1, len(temps)//2)
            second_half = sum(temps[len(temps)//2:]) / max(1, len(temps) - len(temps)//2)
            if second_half - first_half > 2:
                temp_trend = "increasing"
            elif first_half - second_half > 2:
                temp_trend = "decreasing"

        vib_trend = "stable"
        if len(vibs) >= 5:
            first_half = sum(vibs[:len(vibs)//2]) / max(1, len(vibs)//2)
            second_half = sum(vibs[len(vibs)//2:]) / max(1, len(vibs) - len(vibs)//2)
            if second_half - first_half > 0.03:
                vib_trend = "increasing"
            elif first_half - second_half > 0.03:
                vib_trend = "decreasing"

        trend_info = f"""
Trend Analysis (last {len(history)} readings):
- Temperature trend: {temp_trend} (range: {min(temps):.1f}°C – {max(temps):.1f}°C, avg: {sum(temps)/len(temps):.1f}°C)
- Vibration trend: {vib_trend} (range: {min(vibs):.4f}g – {max(vibs):.4f}g, avg: {sum(vibs)/len(vibs):.4f}g)
- Health score range: {min(healths):.0f}% – {max(healths):.0f}% (avg: {sum(healths)/len(healths):.0f}%)
"""

    # Build recent readings summary
    recent_summary = ""
    if history:
        last_5 = history[-5:]
        lines = []
        for r in last_5:
            lines.append(
                f"  - Temp: {r.get('temperature', '?')}°C ({r.get('temp_status', r.get('tempStatus', '?'))}), "
                f"Vib: {r.get('vibration', '?')}g ({r.get('vib_status', r.get('vibStatus', '?'))}), "
                f"Health: {r.get('health', '?')}%"
            )
        recent_summary = "Recent readings (newest last):\n" + "\n".join(lines)

    prompt = f"""You are an industrial machine health analyst. Analyze the following sensor data and provide a predictive maintenance assessment.

IMPORTANT RULES:
- This is a college prototype using ESP32 + MPU6050 + DS18B20 sensors
- Do NOT fabricate confidence percentages or maintenance dates
- Only assess what the data actually shows
- Distinguish between observed conditions and predictions
- Be honest about limitations of the data

Machine Information:
- Name: {machine_name}
- Type: {machine_type}

Current Reading:
- Temperature: {current.get('temperature', '?')}°C (Status: {current.get('tempStatus', current.get('temp_status', '?'))})
- Vibration RMS: {current.get('vibration', '?')}g (Status: {current.get('vibStatus', current.get('vib_status', '?'))})
- Health Score: {current.get('health', '?')}% (Calculated by ESP32)
- Machine Status: {current.get('machineStatus', current.get('machine_status', '?'))}

Thresholds (configured in ESP32):
Temperature: NORMAL ≤50°C, WARNING ≤65°C, ALERT ≤80°C, CRITICAL >80°C
Vibration: NORMAL ≤0.15g, WARNING ≤0.30g, ALERT ≤0.50g, CRITICAL >0.50g

{trend_info}
{recent_summary}

Respond with ONLY a JSON object in this exact format:
{{
    "risk_level": "LOW" or "MODERATE" or "HIGH" or "CRITICAL",
    "condition": "HEALTHY" or "DEGRADING" or "NEEDS_ATTENTION" or "CRITICAL",
    "summary": "Brief 1-2 sentence assessment of current machine state based on the sensor data.",
    "possible_issue": "Describe any potential issue if data suggests one, or null if none detected.",
    "recommendation": "Specific actionable maintenance recommendation based on the data."
}}
"""
    return prompt


def _normalize_analysis(data: dict, machine_id: str) -> dict:
    """Normalize the AI response to our expected schema."""
    return {
        "risk_level": data.get("risk_level", "UNKNOWN"),
        "condition": data.get("condition", "UNKNOWN"),
        "summary": data.get("summary", "No summary available."),
        "possible_issue": data.get("possible_issue"),
        "recommendation": data.get("recommendation", "Continue monitoring."),
        "confidence": None,  # Never fabricate this
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "machine_id": machine_id,
    }


def _error_result(machine_id: str, message: str) -> dict:
    """Return a structured error result."""
    return {
        "risk_level": "UNAVAILABLE",
        "condition": "UNAVAILABLE",
        "summary": message,
        "possible_issue": None,
        "recommendation": "Check AI API configuration and try again.",
        "confidence": None,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "machine_id": machine_id,
        "error": True,
    }
