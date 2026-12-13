"""Idempotent database seed script for local development and evaluation (G4/G5)."""
from __future__ import annotations

import os
from pathlib import Path

from backend.auth import hash_device_token, hash_password
from backend.config import get_settings
from backend.database import get_db_connection, init_db, utc_now_iso


def seed_database(db_path: Path | None = None) -> dict[str, str]:
    settings = get_settings()
    target_db = db_path or settings.db_path
    init_db(target_db)

    caregiver_user = os.getenv("SEED_CAREGIVER_USERNAME", "caregiver_demo")
    caregiver_pass = os.getenv("SEED_CAREGIVER_PASSWORD", "CaregiverDemo!2026")
    viewer_user = os.getenv("SEED_VIEWER_USERNAME", "viewer_demo")
    viewer_pass = os.getenv("SEED_VIEWER_PASSWORD", "ViewerDemo!2026")
    device_code = os.getenv("SEED_DEVICE_CODE", "MEDIBOX-001")
    device_token = os.getenv("SEED_DEVICE_TOKEN", "demo-device-token-replace-in-prod")

    now = utc_now_iso()
    with get_db_connection(target_db) as conn:
        # Caregiver account
        row = conn.execute("SELECT id FROM users WHERE username = ?", (caregiver_user,)).fetchone()
        if not row:
            cur = conn.execute(
                """
                INSERT INTO users (username, password_hash, display_name, role, created_at)
                VALUES (?, ?, ?, 'caregiver', ?)
                """,
                (caregiver_user, hash_password(caregiver_pass), "王小明（主要照護者）", now),
            )
            caregiver_id = cur.lastrowid
        else:
            caregiver_id = row["id"]

        # Viewer account (read-only family observer for G5 RBAC test)
        row_v = conn.execute("SELECT id FROM users WHERE username = ?", (viewer_user,)).fetchone()
        if not row_v:
            conn.execute(
                """
                INSERT INTO users (username, password_hash, display_name, role, created_at)
                VALUES (?, ?, ?, 'viewer', ?)
                """,
                (viewer_user, hash_password(viewer_pass), "王小華（家屬檢視者）", now),
            )

        # Default ESP32-S3 pillbox device
        dev = conn.execute("SELECT id FROM devices WHERE device_code = ?", (device_code,)).fetchone()
        if not dev:
            cur_d = conn.execute(
                """
                INSERT INTO devices (
                    device_code, name, api_token_hash, temp_max, humidity_max,
                    light_open_threshold, is_locked, pending_command, last_seen_at
                )
                VALUES (?, ?, ?, 30.0, 65.0, 1800, 1, NULL, NULL)
                """,
                (device_code, "客廳一號智慧藥盒（ESP32-S3）", hash_device_token(device_token)),
            )
            device_id = cur_d.lastrowid
        else:
            device_id = dev["id"]

        # Default schedules (only if none exist yet)
        sched_count = conn.execute(
            "SELECT COUNT(*) AS c FROM medication_schedules WHERE device_id = ?", (device_id,)
        ).fetchone()["c"]
        if sched_count == 0:
            defaults = [
                ("降血壓藥（脈優 Norvasc 5mg）", "1 顆", "08:00", 30),
                ("血糖控制藥（Metformin）", "1 顆", "12:30", 30),
                ("血脂調理藥（維妥力）", "1 顆", "20:00", 45),
            ]
            for med_name, dosage, sched_time, window_min in defaults:
                conn.execute(
                    """
                    INSERT INTO medication_schedules (
                        device_id, med_name, dosage, scheduled_time, window_minutes,
                        is_active, created_by, created_at
                    )
                    VALUES (?, ?, ?, ?, ?, 1, ?, ?)
                    """,
                    (device_id, med_name, dosage, sched_time, window_min, caregiver_id, now),
                )

    return {
        "db_path": str(target_db),
        "caregiver_username": caregiver_user,
        "viewer_username": viewer_user,
        "device_code": device_code,
    }


if __name__ == "__main__":
    info = seed_database()
    print("Seed completed:", info)
