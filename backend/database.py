"""SQLite relational database schema & connection management (G3 ERD)."""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    display_name TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('caregiver', 'viewer')),
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS devices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    device_code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    api_token_hash TEXT NOT NULL,
    temp_max REAL NOT NULL DEFAULT 30.0,
    humidity_max REAL NOT NULL DEFAULT 65.0,
    light_open_threshold INTEGER NOT NULL DEFAULT 1800,
    is_locked INTEGER NOT NULL DEFAULT 1,
    pending_command TEXT,
    last_seen_at TEXT
);

CREATE TABLE IF NOT EXISTS medication_schedules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    device_id INTEGER NOT NULL,
    med_name TEXT NOT NULL,
    dosage TEXT NOT NULL,
    scheduled_time TEXT NOT NULL,
    window_minutes INTEGER NOT NULL DEFAULT 30,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_by INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (device_id) REFERENCES devices(id) ON DELETE CASCADE,
    FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS adherence_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_uuid TEXT NOT NULL UNIQUE,
    device_id INTEGER NOT NULL,
    schedule_id INTEGER,
    event_type TEXT NOT NULL CHECK (
        event_type IN ('scheduled_taken', 'missed', 'manual_unlock', 'tamper_open', 'offline_synced')
    ),
    lid_opened_confirmed INTEGER NOT NULL DEFAULT 0,
    button_confirmed INTEGER NOT NULL DEFAULT 0,
    recorded_at TEXT NOT NULL,
    synced_at TEXT NOT NULL,
    note TEXT DEFAULT '',
    FOREIGN KEY (device_id) REFERENCES devices(id) ON DELETE CASCADE,
    FOREIGN KEY (schedule_id) REFERENCES medication_schedules(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS environment_readings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    device_id INTEGER NOT NULL,
    temperature REAL NOT NULL,
    humidity REAL NOT NULL,
    light_raw INTEGER NOT NULL,
    lid_is_open INTEGER NOT NULL DEFAULT 0,
    alert_level TEXT NOT NULL CHECK (alert_level IN ('normal', 'warning', 'critical')),
    recorded_at TEXT NOT NULL,
    FOREIGN KEY (device_id) REFERENCES devices(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    actor_type TEXT NOT NULL CHECK (actor_type IN ('user', 'device', 'system')),
    actor_id TEXT NOT NULL,
    action TEXT NOT NULL,
    target TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('success', 'denied', 'error')),
    detail TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_schedules_device ON medication_schedules(device_id, scheduled_time);
CREATE INDEX IF NOT EXISTS idx_adherence_device_time ON adherence_logs(device_id, recorded_at DESC);
CREATE INDEX IF NOT EXISTS idx_env_device_time ON environment_readings(device_id, recorded_at DESC);
CREATE INDEX IF NOT EXISTS idx_audit_time ON audit_logs(created_at DESC);
"""


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def init_db(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.executescript(SCHEMA_SQL)
        conn.commit()


@contextmanager
def get_db_connection(db_path: Path) -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(db_path, timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def write_audit_log(
    conn: sqlite3.Connection,
    actor_type: str,
    actor_id: str,
    action: str,
    target: str,
    status: str,
    detail: str = "",
) -> None:
    conn.execute(
        """
        INSERT INTO audit_logs (actor_type, actor_id, action, target, status, detail, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (actor_type, actor_id, action, target, status, detail[:300], utc_now_iso()),
    )
