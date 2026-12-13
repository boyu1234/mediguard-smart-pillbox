"""G7 End-to-End Flow, Idempotency, Offline Sync, and Failure Handling Tests."""
from __future__ import annotations

from fastapi.testclient import TestClient


def test_complete_medication_and_remote_unlock_flow(
    client: TestClient,
    caregiver_headers: dict[str, str],
    device_headers: dict[str, str],
):
    # Step 1: 照護者新增一筆新排程
    sched_resp = client.post(
        "/api/schedules",
        headers=caregiver_headers,
        json={
            "device_code": "MEDIBOX-001",
            "med_name": "睡前助眠保健品",
            "dosage": "1 顆",
            "scheduled_time": "22:00",
            "window_minutes": 45,
        },
    )
    assert sched_resp.status_code == 201
    sched_id = sched_resp.json()["id"]

    # Step 2: 照護者送出遠端緊急解鎖指令
    unlock_resp = client.post(
        "/api/devices/MEDIBOX-001/remote-unlock",
        headers=caregiver_headers,
        json={"reason": "長輩提前外出需先領藥"},
    )
    assert unlock_resp.status_code == 200

    # Step 3: ESP32-S3 第一次同步 -> 取得最新排程與一次性 UNLOCK 指令
    sync1 = client.get("/api/device/sync/MEDIBOX-001", headers=device_headers)
    assert sync1.status_code == 200
    body1 = sync1.json()
    assert body1["command"] == "UNLOCK"
    assert any(s["id"] == sched_id for s in body1["schedules"])

    # Step 4: ESP32-S3 第二次同步 -> 指令已被原子清除，避免重複觸發舵機（G7 併發/重複驗證）
    sync2 = client.get("/api/device/sync/MEDIBOX-001", headers=device_headers)
    assert sync2.status_code == 200
    assert sync2.json()["command"] is None

    # Step 5: ESP32-S3 上傳正常與異常溫溼度遙測
    t_ok = client.post(
        "/api/device/telemetry",
        headers=device_headers,
        json={
            "device_code": "MEDIBOX-001",
            "temperature": 26.5,
            "humidity": 58.0,
            "light_raw": 2100,
            "is_locked": False,
        },
    )
    assert t_ok.status_code == 201
    assert t_ok.json()["alert_level"] == "normal"
    assert t_ok.json()["lid_is_open"] is True

    # Step 6: 模擬 DHT11 壞封包（超出物理範圍）-> 後端拒絕並紀錄錯誤，不污染資料庫
    t_bad = client.post(
        "/api/device/telemetry",
        headers=device_headers,
        json={
            "device_code": "MEDIBOX-001",
            "temperature": 120.0,
            "humidity": 250.0,
            "light_raw": 300,
            "is_locked": True,
        },
    )
    assert t_bad.status_code == 422

    # 驗證錯誤稽核紀錄確實 commit 入庫（回歸測試：避免 HTTPException 導致 audit_logs 被 rollback）
    audits = client.get("/api/audit-logs", headers=caregiver_headers).json()
    assert any(
        a["action"] == "telemetry_ingest" and a["status"] == "error" for a in audits
    )

    # Step 7: ESP32-S3 離線恢復後補傳服藥事件，並模擬 Wi-Fi 不穩重複送出同一筆 event_uuid
    event_payload = {
        "event_uuid": "esp32-offline-uuid-0001",
        "device_code": "MEDIBOX-001",
        "schedule_id": sched_id,
        "event_type": "offline_synced",
        "lid_opened_confirmed": True,
        "button_confirmed": True,
        "note": "Wi-Fi 斷線期間於本機佇列暫存，連線恢復後補傳",
    }
    ev1 = client.post("/api/device/events", headers=device_headers, json=event_payload)
    assert ev1.status_code == 200
    assert ev1.json()["duplicate"] is False

    # 重送相同 event_uuid（冪等保護）
    ev2 = client.post("/api/device/events", headers=device_headers, json=event_payload)
    assert ev2.status_code == 200
    assert ev2.json()["duplicate"] is True
    assert ev2.json()["id"] == ev1.json()["id"]

    # Step 8: 驗證儀表板僅呈現一筆該 UUID 紀錄，且遵從率為 100%
    dash = client.get("/api/dashboard", headers=caregiver_headers).json()
    matching_events = [
        row for row in dash["adherence_logs"] if row["event_uuid"] == "esp32-offline-uuid-0001"
    ]
    assert len(matching_events) == 1
    assert dash["summary"]["adherence_rate"] == 100.0


def test_duplicate_schedule_rejected_with_409(
    client: TestClient,
    caregiver_headers: dict[str, str],
):
    payload = {
        "device_code": "MEDIBOX-001",
        "med_name": "降血壓藥（脈優 Norvasc 5mg）",
        "dosage": "1 顆",
        "scheduled_time": "08:00",
        "window_minutes": 30,
    }
    resp = client.post("/api/schedules", headers=caregiver_headers, json=payload)
    assert resp.status_code == 409
