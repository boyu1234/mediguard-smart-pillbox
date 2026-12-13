"""ESP32-S3 hardware simulator for local demo & G7 end-to-end verification.

Usage:
    python scripts/simulate_esp32.py --scenario all
"""
from __future__ import annotations

import argparse
import os
import sys
import uuid

import httpx
from dotenv import load_dotenv

load_dotenv()

BASE_URL = os.getenv("SIM_API_URL", "http://127.0.0.1:8000")
DEVICE_CODE = os.getenv("SEED_DEVICE_CODE", "MEDIBOX-001")
DEVICE_TOKEN = os.getenv("SEED_DEVICE_TOKEN", "demo-device-token-replace-in-prod")


def run_scenarios(scenario: str) -> None:
    headers = {"X-Device-Token": DEVICE_TOKEN}
    with httpx.Client(base_url=BASE_URL, headers=headers, timeout=10.0) as client:
        if scenario in ("sync", "all"):
            r = client.get(f"/api/device/sync/{DEVICE_CODE}")
            print(f"[SYNC] HTTP {r.status_code} -> {r.json()}")

        if scenario in ("normal", "all"):
            r = client.post(
                "/api/device/telemetry",
                json={
                    "device_code": DEVICE_CODE,
                    "temperature": 25.4,
                    "humidity": 52.0,
                    "light_raw": 420,
                    "is_locked": True,
                },
            )
            print(f"[TELEMETRY normal] HTTP {r.status_code} -> {r.json()}")

        if scenario in ("alert", "all"):
            r = client.post(
                "/api/device/telemetry",
                json={
                    "device_code": DEVICE_CODE,
                    "temperature": 36.2,
                    "humidity": 82.0,
                    "light_raw": 2450,
                    "is_locked": False,
                },
            )
            print(f"[TELEMETRY critical alert] HTTP {r.status_code} -> {r.json()}")

        if scenario in ("dose", "all"):
            event_id = f"sim-{uuid.uuid4().hex[:16]}"
            payload = {
                "event_uuid": event_id,
                "device_code": DEVICE_CODE,
                "schedule_id": 1,
                "event_type": "scheduled_taken",
                "lid_opened_confirmed": True,
                "button_confirmed": True,
                "note": "模擬器：開盒＋確認鍵雙重驗證完成",
            }
            r1 = client.post("/api/device/events", json=payload)
            print(f"[EVENT 1st send] HTTP {r1.status_code} -> {r1.json()}")
            # 刻意重送同一筆 event_uuid 驗證 G7 冪等防重複
            r2 = client.post("/api/device/events", json=payload)
            print(f"[EVENT 2nd retry (idempotency)] HTTP {r2.status_code} -> {r2.json()}")

        if scenario in ("bad_sensor", "all"):
            r = client.post(
                "/api/device/telemetry",
                json={
                    "device_code": DEVICE_CODE,
                    "temperature": 99.9,
                    "humidity": 150.0,
                    "light_raw": 500,
                    "is_locked": True,
                },
            )
            print(f"[TELEMETRY corrupted DHT11 rejected] HTTP {r.status_code} -> {r.json()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="MediGuard ESP32-S3 Simulator")
    parser.add_argument(
        "--scenario",
        choices=["all", "sync", "normal", "alert", "dose", "bad_sensor"],
        default="all",
    )
    args = parser.parse_args()
    try:
        run_scenarios(args.scenario)
    except httpx.ConnectError:
        print(f"無法連線至 {BASE_URL}，請先啟動後端：uvicorn backend.main:app --reload", file=sys.stderr)
        sys.exit(1)
