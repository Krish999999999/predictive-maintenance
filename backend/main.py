"""
MachineGuard — Main FastAPI Application
Backend server for the AI Predictive Maintenance System.
"""

from __future__ import annotations

import asyncio
import csv
import io
import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

import config
import database as db
import ai_service
import alert_service
from serial_reader import SerialReader, list_serial_ports
from demo_mode import DemoDataGenerator
from websocket_manager import manager

# =====================================================
# LOGGING
# =====================================================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger("machineguard")

# =====================================================
# STATE
# =====================================================
app_state = {
    "serial_reader": None,
    "demo_generator": None,
    "connected": False,
    "demo_mode": config.DEMO_MODE,
    "last_reading": None,
    "last_reading_time": None,
    "current_machine": {
        "id": "Motor-01",
        "name": "Motor-01",
        "type": "Industrial Motor",
        "location": "Production Area",
    },
}


# =====================================================
# READING HANDLER (called by serial reader or demo generator)
# =====================================================
async def on_new_reading(reading: dict):
    """Process a new sensor reading from ESP32 or demo mode."""
    now = datetime.now(timezone.utc).isoformat()
    machine = app_state["current_machine"]

    # Store in database
    db_record = {
        "timestamp": now,
        "machine_id": machine["id"],
        "machine_type": machine["type"],
        "temperature": reading["temperature"],
        "temp_status": reading["tempStatus"],
        "vibration": reading["vibration"],
        "vib_status": reading["vibStatus"],
        "health": reading["health"],
        "machine_status": reading["machineStatus"],
        "is_demo": app_state["demo_mode"],
    }
    await db.save_reading(db_record)

    # Update state
    app_state["last_reading"] = reading
    app_state["last_reading_time"] = now

    # Check for alerts
    new_alerts = await alert_service.check_and_generate_alerts(reading, machine["id"])

    # Broadcast reading to WebSocket clients
    await manager.broadcast({
        "type": "reading",
        "data": {
            **reading,
            "timestamp": now,
            "machine_id": machine["id"],
            "is_demo": app_state["demo_mode"],
        },
    })

    # Broadcast any new alerts
    for alert in new_alerts:
        await manager.broadcast({
            "type": "alert",
            "data": alert,
        })


# =====================================================
# LIFESPAN
# =====================================================
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown logic."""
    # Initialize database
    await db.init_db()
    logger.info("Database initialized")

    # Start data source
    if config.DEMO_MODE:
        logger.info("Starting in DEMO MODE")
        app_state["demo_mode"] = True
        app_state["connected"] = True
        generator = DemoDataGenerator(on_reading=on_new_reading, interval=2.0)
        app_state["demo_generator"] = generator
        await generator.start()
    else:
        logger.info(f"Starting serial reader on {config.SERIAL_PORT}")
        app_state["demo_mode"] = False
        reader = SerialReader(
            port=config.SERIAL_PORT,
            baud_rate=config.BAUD_RATE,
            on_reading=on_new_reading,
        )
        app_state["serial_reader"] = reader
        if reader.connect():
            app_state["connected"] = True
            await reader.start()
        else:
            logger.warning("Could not connect to serial port. Check SERIAL_PORT in .env")
            app_state["connected"] = False

    yield

    # Shutdown
    if app_state.get("demo_generator"):
        await app_state["demo_generator"].stop()
    if app_state.get("serial_reader"):
        await app_state["serial_reader"].stop()
    logger.info("MachineGuard shut down")


# =====================================================
# APP
# =====================================================
app = FastAPI(
    title="MachineGuard API",
    description="AI Predictive Maintenance System Backend",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — allow frontend dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =====================================================
# WEBSOCKET
# =====================================================
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    logger.info(f"WebSocket client connected ({manager.client_count} total)")
    try:
        while True:
            # Keep connection alive, listen for client messages
            data = await websocket.receive_text()
            # Could handle client commands here in the future
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        logger.info(f"WebSocket client disconnected ({manager.client_count} total)")


# =====================================================
# REST API — STATUS
# =====================================================
@app.get("/api/health")
async def health_check():
    return {"status": "ok", "service": "MachineGuard API"}


@app.get("/api/status")
async def get_status():
    return {
        "connected": app_state["connected"],
        "demo_mode": app_state["demo_mode"],
        "serial_port": config.SERIAL_PORT if not app_state["demo_mode"] else "",
        "last_reading_time": app_state["last_reading_time"],
        "last_reading": app_state["last_reading"],
        "current_machine": app_state["current_machine"],
        "ai_available": ai_service.is_ai_available(),
        "websocket_clients": manager.client_count,
    }


# =====================================================
# REST API — READINGS
# =====================================================
@app.get("/api/readings/recent")
async def get_recent_readings(
    machine_id: str = Query("Motor-01"),
    limit: int = Query(50, ge=1, le=500),
):
    readings = await db.get_recent_readings(machine_id, limit)
    return {"readings": readings}


@app.get("/api/readings")
async def get_readings(
    machine_id: str | None = Query(None),
    start_date: str | None = Query(None),
    end_date: str | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
):
    return await db.get_readings_paginated(
        machine_id=machine_id,
        start_date=start_date,
        end_date=end_date,
        page=page,
        page_size=page_size,
    )


@app.get("/api/readings/export")
async def export_readings_csv(
    machine_id: str | None = Query(None),
    start_date: str | None = Query(None),
    end_date: str | None = Query(None),
):
    """Export readings as CSV."""
    result = await db.get_readings_paginated(
        machine_id=machine_id,
        start_date=start_date,
        end_date=end_date,
        page=1,
        page_size=10000,
    )
    readings = result["readings"]

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Timestamp", "Machine ID", "Machine Type",
        "Temperature (°C)", "Temp Status",
        "Vibration (g)", "Vib Status",
        "Health (%)", "Machine Status", "Demo"
    ])
    for r in readings:
        writer.writerow([
            r["timestamp"], r["machine_id"], r["machine_type"],
            r["temperature"], r["temp_status"],
            r["vibration"], r["vib_status"],
            r["health"], r["machine_status"], r["is_demo"],
        ])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=machineguard_readings.csv"},
    )


# =====================================================
# REST API — AI ANALYSIS
# =====================================================
@app.post("/api/ai/analyze")
async def trigger_ai_analysis(machine_id: str = Query("Motor-01")):
    """Trigger an AI analysis for the specified machine."""
    # Get current reading and recent history
    current = app_state.get("last_reading")
    if not current:
        return {"error": True, "message": "No sensor data available yet."}

    recent = await db.get_recent_readings(machine_id, limit=20)
    machine = app_state["current_machine"]

    result = await ai_service.analyze(
        machine_name=machine["name"],
        machine_type=machine["type"],
        current_reading=current,
        recent_readings=recent,
    )

    # Save to database if successful
    if not result.get("error"):
        await db.save_analysis({
            "timestamp": result["timestamp"],
            "machine_id": machine_id,
            "risk_level": result["risk_level"],
            "condition": result["condition"],
            "summary": result["summary"],
            "possible_issue": result.get("possible_issue"),
            "recommendation": result["recommendation"],
        })

    # Broadcast to WebSocket clients
    await manager.broadcast({
        "type": "ai_analysis",
        "data": result,
    })

    return result


@app.get("/api/ai/latest")
async def get_latest_analysis(machine_id: str = Query("Motor-01")):
    analysis = await db.get_latest_analysis(machine_id)
    if analysis:
        return analysis
    return {"message": "No AI analysis available yet."}


@app.get("/api/ai/history")
async def get_analysis_history(
    machine_id: str = Query("Motor-01"),
    limit: int = Query(20, ge=1, le=100),
):
    history = await db.get_analysis_history(machine_id, limit)
    return {"analyses": history}


# =====================================================
# REST API — ALERTS
# =====================================================
@app.get("/api/alerts")
async def get_alerts(
    machine_id: str = Query("Motor-01"),
    limit: int = Query(20, ge=1, le=100),
):
    alerts = await db.get_recent_alerts(machine_id, limit)
    return {"alerts": alerts}


# =====================================================
# REST API — MACHINES
# =====================================================
@app.get("/api/machines")
async def get_machines():
    machines = await db.get_machines()
    return {"machines": machines}


@app.post("/api/machines")
async def update_machine(data: dict):
    """Add or update a machine configuration."""
    required = ["id", "name", "type", "location"]
    if not all(k in data for k in required):
        return {"error": True, "message": "Missing required fields: id, name, type, location"}
    await db.upsert_machine(data)
    app_state["current_machine"] = data
    return {"success": True, "machine": data}


# =====================================================
# REST API — SERIAL PORT MANAGEMENT
# =====================================================
@app.get("/api/serial/ports")
async def get_serial_ports():
    """List available serial ports."""
    ports = list_serial_ports()
    return {"ports": ports}


@app.post("/api/serial/connect")
async def connect_serial(data: dict):
    """Connect to a serial port."""
    port = data.get("port", config.SERIAL_PORT)
    baud = data.get("baud_rate", config.BAUD_RATE)

    # Stop existing connections
    if app_state.get("demo_generator"):
        await app_state["demo_generator"].stop()
        app_state["demo_generator"] = None
    if app_state.get("serial_reader"):
        await app_state["serial_reader"].stop()

    reader = SerialReader(port=port, baud_rate=baud, on_reading=on_new_reading)
    app_state["serial_reader"] = reader
    app_state["demo_mode"] = False

    if reader.connect():
        app_state["connected"] = True
        await reader.start()
        return {"success": True, "port": port, "baud_rate": baud}
    else:
        app_state["connected"] = False
        return {"success": False, "message": f"Could not connect to {port}"}


@app.post("/api/serial/disconnect")
async def disconnect_serial():
    """Disconnect serial and optionally switch to demo mode."""
    if app_state.get("serial_reader"):
        await app_state["serial_reader"].stop()
        app_state["serial_reader"] = None
    app_state["connected"] = False
    return {"success": True}


@app.post("/api/demo/start")
async def start_demo():
    """Switch to demo mode."""
    # Stop serial if running
    if app_state.get("serial_reader"):
        await app_state["serial_reader"].stop()
        app_state["serial_reader"] = None

    if app_state.get("demo_generator"):
        return {"success": True, "message": "Demo mode already running"}

    app_state["demo_mode"] = True
    app_state["connected"] = True
    generator = DemoDataGenerator(on_reading=on_new_reading, interval=2.0)
    app_state["demo_generator"] = generator
    await generator.start()
    return {"success": True, "message": "Demo mode started"}


@app.post("/api/demo/stop")
async def stop_demo():
    """Stop demo mode."""
    if app_state.get("demo_generator"):
        await app_state["demo_generator"].stop()
        app_state["demo_generator"] = None
    app_state["demo_mode"] = False
    app_state["connected"] = False
    return {"success": True, "message": "Demo mode stopped"}


# =====================================================
# ENTRY POINT
# =====================================================
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host=config.BACKEND_HOST,
        port=config.BACKEND_PORT,
        reload=True,
    )
