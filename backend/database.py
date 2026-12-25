"""
MachineGuard — Database Module
SQLAlchemy async engine, table definitions, and CRUD helpers.
"""

from __future__ import annotations

from datetime import datetime, timezone

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from config import DATABASE_URL

# =====================================================
# ENGINE & SESSION
# =====================================================
engine = create_async_engine(DATABASE_URL, echo=False)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

# =====================================================
# TABLE DEFINITIONS (core metadata style)
# =====================================================
metadata = sa.MetaData()

sensor_readings = sa.Table(
    "sensor_readings",
    metadata,
    sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
    sa.Column("timestamp", sa.String, nullable=False),
    sa.Column("machine_id", sa.String, default="Motor-01"),
    sa.Column("machine_type", sa.String, default="Industrial Motor"),
    sa.Column("temperature", sa.Float, nullable=False),
    sa.Column("temp_status", sa.String, nullable=False),
    sa.Column("vibration", sa.Float, nullable=False),
    sa.Column("vib_status", sa.String, nullable=False),
    sa.Column("health", sa.Float, nullable=False),
    sa.Column("machine_status", sa.String, nullable=False),
    sa.Column("is_demo", sa.Boolean, default=False),
)

ai_analyses = sa.Table(
    "ai_analyses",
    metadata,
    sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
    sa.Column("timestamp", sa.String, nullable=False),
    sa.Column("machine_id", sa.String, nullable=False),
    sa.Column("risk_level", sa.String, default="UNKNOWN"),
    sa.Column("condition", sa.String, default="UNKNOWN"),
    sa.Column("summary", sa.String, default=""),
    sa.Column("possible_issue", sa.String, nullable=True),
    sa.Column("recommendation", sa.String, default=""),
)

alerts_table = sa.Table(
    "alerts",
    metadata,
    sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
    sa.Column("timestamp", sa.String, nullable=False),
    sa.Column("alert_type", sa.String, nullable=False),
    sa.Column("message", sa.String, nullable=False),
    sa.Column("machine_id", sa.String, default="Motor-01"),
)

machines_table = sa.Table(
    "machines",
    metadata,
    sa.Column("id", sa.String, primary_key=True),
    sa.Column("name", sa.String, nullable=False),
    sa.Column("type", sa.String, nullable=False),
    sa.Column("location", sa.String, default="Production Area"),
)


# =====================================================
# INIT
# =====================================================
async def init_db():
    """Create all tables if they don't exist."""
    async with engine.begin() as conn:
        await conn.run_sync(metadata.create_all)
    # Seed default machine
    async with async_session() as session:
        result = await session.execute(
            sa.select(machines_table).where(machines_table.c.id == "Motor-01")
        )
        if result.first() is None:
            await session.execute(
                machines_table.insert().values(
                    id="Motor-01",
                    name="Motor-01",
                    type="Industrial Motor",
                    location="Production Area",
                )
            )
            await session.commit()


# =====================================================
# CRUD — SENSOR READINGS
# =====================================================
async def save_reading(data: dict) -> int:
    """Insert a sensor reading and return its id."""
    async with async_session() as session:
        result = await session.execute(sensor_readings.insert().values(**data))
        await session.commit()
        return result.inserted_primary_key[0]


async def get_recent_readings(machine_id: str = "Motor-01", limit: int = 50) -> list[dict]:
    """Return the most recent N readings for a machine."""
    async with async_session() as session:
        result = await session.execute(
            sa.select(sensor_readings)
            .where(sensor_readings.c.machine_id == machine_id)
            .order_by(sensor_readings.c.id.desc())
            .limit(limit)
        )
        rows = result.fetchall()
        return [dict(r._mapping) for r in reversed(rows)]


async def get_readings_paginated(
    machine_id: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    page: int = 1,
    page_size: int = 50,
) -> dict:
    """Return paginated readings with optional filters."""
    async with async_session() as session:
        query = sa.select(sensor_readings)
        count_query = sa.select(sa.func.count()).select_from(sensor_readings)

        if machine_id:
            query = query.where(sensor_readings.c.machine_id == machine_id)
            count_query = count_query.where(sensor_readings.c.machine_id == machine_id)
        if start_date:
            query = query.where(sensor_readings.c.timestamp >= start_date)
            count_query = count_query.where(sensor_readings.c.timestamp >= start_date)
        if end_date:
            query = query.where(sensor_readings.c.timestamp <= end_date)
            count_query = count_query.where(sensor_readings.c.timestamp <= end_date)

        total_result = await session.execute(count_query)
        total = total_result.scalar()

        query = (
            query.order_by(sensor_readings.c.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        result = await session.execute(query)
        rows = result.fetchall()

        return {
            "readings": [dict(r._mapping) for r in rows],
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
        }


# =====================================================
# CRUD — AI ANALYSES
# =====================================================
async def save_analysis(data: dict) -> int:
    async with async_session() as session:
        result = await session.execute(ai_analyses.insert().values(**data))
        await session.commit()
        return result.inserted_primary_key[0]


async def get_latest_analysis(machine_id: str = "Motor-01") -> dict | None:
    async with async_session() as session:
        result = await session.execute(
            sa.select(ai_analyses)
            .where(ai_analyses.c.machine_id == machine_id)
            .order_by(ai_analyses.c.id.desc())
            .limit(1)
        )
        row = result.first()
        return dict(row._mapping) if row else None


async def get_analysis_history(machine_id: str = "Motor-01", limit: int = 20) -> list[dict]:
    async with async_session() as session:
        result = await session.execute(
            sa.select(ai_analyses)
            .where(ai_analyses.c.machine_id == machine_id)
            .order_by(ai_analyses.c.id.desc())
            .limit(limit)
        )
        return [dict(r._mapping) for r in result.fetchall()]


# =====================================================
# CRUD — ALERTS
# =====================================================
async def save_alert(data: dict) -> int:
    async with async_session() as session:
        result = await session.execute(alerts_table.insert().values(**data))
        await session.commit()
        return result.inserted_primary_key[0]


async def get_recent_alerts(machine_id: str = "Motor-01", limit: int = 20) -> list[dict]:
    async with async_session() as session:
        result = await session.execute(
            sa.select(alerts_table)
            .where(alerts_table.c.machine_id == machine_id)
            .order_by(alerts_table.c.id.desc())
            .limit(limit)
        )
        return [dict(r._mapping) for r in result.fetchall()]


# =====================================================
# CRUD — MACHINES
# =====================================================
async def get_machines() -> list[dict]:
    async with async_session() as session:
        result = await session.execute(sa.select(machines_table))
        return [dict(r._mapping) for r in result.fetchall()]


async def upsert_machine(data: dict):
    async with async_session() as session:
        existing = await session.execute(
            sa.select(machines_table).where(machines_table.c.id == data["id"])
        )
        if existing.first():
            await session.execute(
                machines_table.update()
                .where(machines_table.c.id == data["id"])
                .values(**data)
            )
        else:
            await session.execute(machines_table.insert().values(**data))
        await session.commit()
